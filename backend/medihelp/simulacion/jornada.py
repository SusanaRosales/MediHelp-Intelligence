from __future__ import annotations

import random
from datetime import timedelta

from medihelp.conexion.servicio import incorporar
from medihelp.contratos import SolicitudAccion
from medihelp.ciclo import ejecutar
from medihelp.errores import ErrorOperativo
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Area, Recurso
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.inteligencia.modelos import Prediccion, Recomendacion
from medihelp.inteligencia.servicio import decidir, recalcular
from medihelp.nucleo.modelos import Episodio, GemeloEstado
from medihelp.nucleo.ocupacion import ocupacion_hospital
from medihelp.recorrido.servicio import parametro
from medihelp.tiempo import instante


def _ocupadas(db) -> int:
    return ocupacion_hospital(db, HOSPITAL_ID).ocupadas


def _exigir(resultado, contexto: str) -> None:
    if resultado.resultado not in {"aplicado", "repetido"}:
        raise ErrorOperativo(f"{contexto}: {resultado.motivo or resultado.resultado}")


def _cama(db, codigo: str):
    recurso = db.query(Recurso).filter_by(hospital_id=HOSPITAL_ID, codigo=codigo).one()
    return recurso, db.get(GemeloEstado, recurso.id)


def _solicitud(persona: str, accion: str, **extra) -> SolicitudAccion:
    datos = extra.pop("datos", {})
    return SolicitudAccion(
        solicitud_id=extra.pop("solicitud_id", nuevo_id()),
        hospital_id=HOSPITAL_ID,
        persona_id=persona,
        accion=accion,
        fuente=extra.pop("fuente", "torre"),
        dispositivo_id=extra.pop("dispositivo_id", "torre-muro"),
        confirmada=extra.pop("confirmada", True),
        datos=datos,
        **extra,
    )


def _actuar(db, reloj, pub, persona: str, accion: str, contexto: str, **extra):
    resultado = ejecutar(db, reloj, pub, _solicitud(persona, accion, **extra))
    _exigir(resultado, contexto)
    return resultado


def _disponibles(db, area_codigo: str | None = None):
    consulta = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(
            Recurso.hospital_id == HOSPITAL_ID,
            Recurso.tipo == "cama",
            Recurso.activa.is_(True),
            Recurso.es_contingencia.is_(False),
            GemeloEstado.estado == "disponible",
        )
        .order_by(Recurso.codigo)
    )
    if area_codigo:
        area = db.query(Area).filter_by(hospital_id=HOSPITAL_ID, codigo=area_codigo).one()
        consulta = consulta.filter(Recurso.area_id == area.id)
    return consulta.all()


def _admitir(db, reloj, pub, cantidad: int, preferidas: list[str], prefijo: str) -> None:
    tomadas = []
    for area in preferidas:
        for recurso, _gemelo in _disponibles(db, area):
            if len(tomadas) >= cantidad:
                break
            tomadas.append(recurso)
    if len(tomadas) < cantidad:
        ya = {recurso.id for recurso in tomadas}
        for recurso, _gemelo in _disponibles(db):
            if recurso.id in ya:
                continue
            tomadas.append(recurso)
            if len(tomadas) >= cantidad:
                break
    if len(tomadas) < cantidad:
        raise ErrorOperativo(f"Solo hay {len(tomadas)} camas libres y hacían falta {cantidad}.")
    servicios = {
        "urgencias": "urgencias",
        "medicina": "medicina_interna",
        "cirugia": "cirugia_general",
        "uci": "uci",
        "gineco": "ginecologia",
        "pediatria": "pediatria",
        "especial": "aislamiento",
    }
    for indice, recurso in enumerate(tomadas, start=1):
        area = db.get(Area, recurso.area_id)
        incorporar(
            db, reloj, pub, HOSPITAL_ID, "as400",
            {
                "movimiento": "ingreso",
                "hora": reloj.ahora().isoformat(),
                "clave": f"{prefijo}-{indice}-{recurso.codigo}",
                "carga": {
                    "alias": f"Ingreso sintético {prefijo}-{indice}",
                    "identificador": f"PAC-{prefijo}-{indice}",
                    "servicio": servicios[area.codigo],
                    "motivo_operativo": servicios[area.codigo].replace("_", " "),
                    "cama_codigo": recurso.codigo,
                    "orden_clinica": True,
                },
            },
        )


def _esperando(db, reloj, pub, identificador: str, alias: str) -> str:
    resultado = incorporar(
        db, reloj, pub, HOSPITAL_ID, "as400",
        {
            "movimiento": "ingreso",
            "hora": reloj.ahora().isoformat(),
            "clave": f"espera-{identificador}",
            "carga": {
                "alias": alias,
                "identificador": identificador,
                "servicio": "medicina_interna",
                "motivo_operativo": "medicina interna",
                "orden_clinica": True,
            },
        },
    )
    _exigir(resultado, identificador)
    return resultado.episodio_id


def _limpiar(db, reloj, pub, codigos: list[str], persona: str, dispositivo: str) -> None:
    for codigo in codigos:
        recurso, _gemelo = _cama(db, codigo)
        _actuar(
            db, reloj, pub, persona, "iniciar_limpieza", f"iniciar {codigo}",
            recurso_id=recurso.id, dispositivo_id=dispositivo, fuente="estacion",
        )
        _actuar(
            db, reloj, pub, persona, "cerrar_limpieza", f"cerrar {codigo}",
            recurso_id=recurso.id, dispositivo_id=dispositivo, fuente="estacion",
        )


def _aprobar_pendientes(db, reloj, pub, tipo: str) -> list[Recomendacion]:
    filas = (
        db.query(Recomendacion)
        .filter_by(hospital_id=HOSPITAL_ID, tipo=tipo, estado="pendiente")
        .all()
    )
    for fila in filas:
        decision = decidir(
            db, reloj, pub, hospital_id=HOSPITAL_ID, recomendacion_id=fila.id,
            persona_id="p-leon", aprobar=True, solicitud_id=nuevo_id(),
            dispositivo_id="torre-muro", confirmada=True, rfid=None,
        )
        if decision["estado"] != "aprobada":
            raise ErrorOperativo(f"No se aprobó {tipo}: {decision.get('motivo')}")
    return filas


def correr_jornada(db, reloj, publicador=None) -> dict:
    pub = publicador
    if _ocupadas(db) != 142:
        raise ErrorOperativo(f"La mañana no arranca en 142 ocupadas: hay {_ocupadas(db)}.")

    reloj.fijar(instante(7, 12))
    _actuar(
        db, reloj, pub, "p-castro", "registrar_paciente", "registro",
        dispositivo_id="est-admisiones", fuente="estacion",
        datos={
            "alias": "Ana R. Soto",
            "identificador": "PAC-SOTO",
            "servicio": "cirugia_general",
            "motivo_operativo": "cirugia general",
            "episodio_id": "EP-10442",
        },
    )
    reloj.fijar(instante(7, 14))
    recalcular(db, reloj, HOSPITAL_ID)
    reloj.fijar(instante(7, 16))
    _actuar(
        db, reloj, pub, "p-herrera", "avalar_hospitalizacion", "aval",
        episodio_id="EP-10442", fuente="estacion", dispositivo_id="est-piso3",
    )
    reloj.fijar(instante(7, 17))
    recalcular(db, reloj, HOSPITAL_ID)
    propuesta = (
        db.query(Recomendacion)
        .filter_by(hospital_id=HOSPITAL_ID, episodio_id="EP-10442", tipo="asignar_cama", estado="pendiente")
        .one_or_none()
    )
    if propuesta is None or propuesta.parametros.get("codigo") != "C-3-214":
        raise ErrorOperativo("La inteligencia no propuso la cama C-3-214.")
    _recurso, gemelo = _cama(db, "C-3-214")
    if gemelo.estado != "disponible":
        raise ErrorOperativo("La recomendación cambió el estado de la cama.")
    reloj.fijar(instante(7, 18))
    decision = decidir(
        db, reloj, pub, hospital_id=HOSPITAL_ID, recomendacion_id=propuesta.id,
        persona_id="p-leon", aprobar=True, solicitud_id="sol-aprobar-214",
        dispositivo_id="torre-muro", confirmada=True, rfid=None,
    )
    if decision["estado"] != "aprobada" or gemelo.estado != "reservada":
        raise ErrorOperativo(f"La reserva no quedó aplicada: {decision}")
    if _ocupadas(db) != 142:
        raise ErrorOperativo("Reservar la cama no debe contar como ocupación.")

    reloj.fijar(instante(7, 41))
    _actuar(
        db, reloj, pub, "p-ramirez", "confirmar_atencion", "llegada",
        recurso_id=_recurso.id, fuente="estacion", dispositivo_id="est-piso3",
    )
    if _ocupadas(db) != 143:
        raise ErrorOperativo(f"Tras la llegada se esperaban 143 ocupadas y hay {_ocupadas(db)}.")

    reloj.fijar(instante(7, 50))
    programacion = incorporar(
        db, reloj, pub, HOSPITAL_ID, "as400",
        {
            "movimiento": "cirugia",
            "hora": instante(7, 50).isoformat(),
            "clave": "as400-qx-ana",
            "carga": {
                "quirofano_codigo": "QX-2",
                "cirujano_id": "p-perez",
                "anestesiologo_id": "p-salas",
                "episodio_id": "EP-10442",
                "inicio": instante(9, 5).isoformat(),
                "duracion_minutos": 107,
            },
        },
    )
    _exigir(programacion, "programar cirugía")

    reloj.fijar(instante(8, 10))
    _admitir(db, reloj, pub, 8, ["medicina"], "manana")
    if _ocupadas(db) != 151:
        raise ErrorOperativo(f"A media mañana se esperaban 151 ocupadas y hay {_ocupadas(db)}.")

    reloj.fijar(instante(9, 0))
    _qx, _estado_qx = _cama(db, "QX-2")
    _actuar(
        db, reloj, pub, "p-salas", "confirmar_anestesia", "anestesia",
        recurso_id=_qx.id, fuente="estacion", dispositivo_id="est-bloque",
    )
    reloj.fijar(instante(9, 5))
    _actuar(
        db, reloj, pub, "p-perez", "iniciar_cirugia", "inicio cirugía",
        recurso_id=_qx.id, fuente="estacion", dispositivo_id="est-bloque",
        confirmacion_rfid="rfid-perez", senal_rostro="rostro-perez",
    )
    reloj.fijar(instante(10, 52))
    _actuar(
        db, reloj, pub, "p-perez", "cerrar_cirugia", "fin cirugía",
        recurso_id=_qx.id, fuente="estacion", dispositivo_id="est-bloque",
        confirmacion_rfid="rfid-perez",
    )
    reloj.fijar(instante(10, 58))
    _actuar(
        db, reloj, pub, "p-diaz", "iniciar_limpieza", "inicio aseo qx",
        recurso_id=_qx.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
    )
    reloj.fijar(instante(11, 16))
    _actuar(
        db, reloj, pub, "p-diaz", "cerrar_limpieza", "fin aseo qx",
        recurso_id=_qx.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
    )

    reloj.fijar(instante(11, 20))
    _esperando(db, reloj, pub, "PAC-ESPERA-1", "Espera sintética 1")
    _esperando(db, reloj, pub, "PAC-ESPERA-2", "Espera sintética 2")
    reloj.fijar(instante(11, 30))
    recalcular(db, reloj, HOSPITAL_ID)
    limpieza = (
        db.query(Recomendacion)
        .filter_by(hospital_id=HOSPITAL_ID, tipo="priorizar_limpieza", estado="pendiente")
        .one_or_none()
    )
    if limpieza is None:
        raise ErrorOperativo("No se propuso adelantar la limpieza de medicina.")
    _aprobar_pendientes(db, reloj, pub, "priorizar_limpieza")
    reloj.fijar(instante(11, 40))
    _limpiar(db, reloj, pub, limpieza.parametros["codigos"], "p-mora", "est-aseo-med")
    reloj.fijar(instante(11, 50))
    recalcular(db, reloj, HOSPITAL_ID)
    asignaciones = _aprobar_pendientes(db, reloj, pub, "asignar_cama")
    if len(asignaciones) < 2:
        raise ErrorOperativo("No se asignaron las dos esperas de medicina.")
    reloj.fijar(instante(11, 55))
    for fila in asignaciones:
        _actuar(
            db, reloj, pub, "p-ortiz", "confirmar_atencion", fila.parametros["codigo"],
            recurso_id=fila.parametros["recurso_id"], fuente="estacion", dispositivo_id="est-aseo-med",
        )
    if _ocupadas(db) != 153:
        raise ErrorOperativo(f"Tras asignar las esperas se esperaban 153 y hay {_ocupadas(db)}.")

    reloj.fijar(instante(12, 40))
    _admitir(db, reloj, pub, 4, ["gineco", "pediatria", "urgencias"], "tarde")
    if _ocupadas(db) != 157:
        raise ErrorOperativo(f"A las 14:00 se esperaban 157 y hay {_ocupadas(db)}.")

    reloj.fijar(instante(13, 55))
    altas = (
        db.query(Episodio)
        .filter(
            Episodio.hospital_id == HOSPITAL_ID,
            Episodio.estado == "hospitalizado",
            Episodio.servicio == "medicina_interna",
            Episodio.alias_paciente.like("Paciente sintético C-2-%"),
        )
        .order_by(Episodio.id)
        .limit(6)
        .all()
    )
    if len(altas) < 6:
        raise ErrorOperativo("No hay seis episodios de medicina para indicar alta.")
    codigos_alta = []
    for episodio in altas:
        recurso = db.get(Recurso, episodio.cama_id)
        codigos_alta.append(recurso.codigo)
        resultado = incorporar(
            db, reloj, pub, HOSPITAL_ID, "as400",
            {
                "movimiento": "alta_indicada",
                "hora": reloj.ahora().isoformat(),
                "clave": f"alta-{recurso.codigo}",
                "carga": {"cama_codigo": recurso.codigo, "episodio_id": episodio.id},
            },
        )
        _exigir(resultado, f"alta {recurso.codigo}")
    reloj.fijar(instante(14, 10))
    pronostico = recalcular(db, reloj, HOSPITAL_ID)
    if not (
        db.query(Recomendacion)
        .filter_by(hospital_id=HOSPITAL_ID, tipo="priorizar_altas", estado="pendiente")
        .first()
    ):
        raise ErrorOperativo(f"No apareció la recomendación de las 14:10. Pronóstico: {pronostico}")
    _aprobar_pendientes(db, reloj, pub, "priorizar_altas")

    reloj.fijar(instante(15, 20))
    for codigo in codigos_alta:
        resultado = incorporar(
            db, reloj, pub, HOSPITAL_ID, "as400",
            {
                "movimiento": "egreso",
                "hora": reloj.ahora().isoformat(),
                "clave": f"egreso-{codigo}",
                "carga": {"cama_codigo": codigo},
            },
        )
        _exigir(resultado, f"egreso {codigo}")
    if _ocupadas(db) != 151:
        raise ErrorOperativo(f"Tras los egresos se esperaban 151 y hay {_ocupadas(db)}.")
    reloj.fijar(instante(15, 45))
    _limpiar(db, reloj, pub, codigos_alta, "p-mora", "est-aseo-med")
    reloj.fijar(instante(16, 20))
    _admitir(db, reloj, pub, 2, ["urgencias"], "cierre")
    if _ocupadas(db) != 153:
        raise ErrorOperativo(f"A las 16:40 se esperaban 153 y hay {_ocupadas(db)}.")

    reloj.fijar(instante(18, 40))
    recalcular(db, reloj, HOSPITAL_ID)
    reloj.fijar(instante(15, 10, dia=1))
    _actuar(
        db, reloj, pub, "p-castro", "registrar_egreso", "egreso Ana",
        recurso_id=_recurso.id, fuente="estacion", dispositivo_id="est-admisiones",
        confirmacion_rfid="rfid-castro",
    )
    episodio = db.get(Episodio, "EP-10442")
    _recurso, gemelo = _cama(db, "C-3-214")
    if episodio.estado != "cerrado" or gemelo.estado != "pendiente_limpieza":
        raise ErrorOperativo("El egreso de Ana no cerró el episodio ni liberó la cama.")
    if _ocupadas(db) != 152:
        raise ErrorOperativo(f"Tras el egreso de Ana se esperaban 152 y hay {_ocupadas(db)}.")
    horas = [
        pred.valor.get("horas")
        for pred in db.query(Prediccion).filter_by(episodio_id="EP-10442", tipo="estancia").order_by(Prediccion.calculado_en)
    ]
    return {"episodio_id": "EP-10442", "cama": "C-3-214", "horas_estimadas": horas, "ocupadas": _ocupadas(db)}


# --- Recorridos completos del paciente (fase 1: tiempos) -------------------------------------

QUIROFANOS_RECORRIDO = (("QX-1", "p-mejia"), ("QX-3", "p-arango"), ("QX-4", "p-perez"))


def _min(rng: random.Random, bajo: float, alto: float, moda: float | None = None) -> timedelta:
    valor = rng.triangular(bajo, alto, moda if moda is not None else (bajo + alto) / 2)
    return timedelta(minutes=round(valor))


# Quien consintió el rostro lo presenta en la estación del bloque, que tiene la cámara encendida.
ROSTROS_SINTETICOS = {"p-perez": "rostro-perez"}


def _rostro(persona_id: str) -> dict:
    senal = ROSTROS_SINTETICOS.get(persona_id)
    return {"senal_rostro": senal} if senal else {}


class _Agenda:
    """Línea de tiempo de la simulación. Se ejecuta en orden de hora; a igual hora, en orden de alta."""

    def __init__(self) -> None:
        self._pasos: list[tuple] = []

    def en(self, cuando, paso) -> None:
        self._pasos.append((cuando, len(self._pasos), paso))

    def correr(self, reloj, hasta=None) -> None:
        for cuando, _orden, paso in sorted(self._pasos, key=lambda fila: (fila[0], fila[1])):
            if hasta is not None and cuando > hasta:
                break
            reloj.fijar(cuando)
            paso()
        if hasta is not None:
            reloj.fijar(hasta)


def _rfid_punto(db, reloj, pub, punto: str, clave: str, **crudo):
    resultado = incorporar(
        db, reloj, pub, HOSPITAL_ID, "rfid",
        {"clave": clave, "hora": reloj.ahora().isoformat(), "punto": punto, **crudo},
    )
    _exigir(resultado, f"RFID {punto}")
    return resultado


def _camas_cirugia_por_limpiar(db):
    area = db.query(Area).filter_by(hospital_id=HOSPITAL_ID, codigo="cirugia").one()
    return (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(
            Recurso.hospital_id == HOSPITAL_ID,
            Recurso.area_id == area.id,
            Recurso.tipo == "cama",
            GemeloEstado.estado.in_(["pendiente_limpieza", "en_limpieza"]),
        )
        .order_by(Recurso.codigo)
        .all()
    )


def correr_recorridos(
    db, reloj, publicador=None, pacientes: int = 12, semilla: int = 7, dia: int = 0, hasta=None,
) -> dict:
    """Recorridos completos sintéticos: portería → … → salida, con retrasos de cirugía y esperas de facturación.

    Con `hasta`, la jornada se detiene a esa hora: sirve para ver las alertas mientras ocurren.
    """
    pub = publicador
    rng = random.Random(semilla)
    base = instante(6, 40, dia=dia)
    if reloj.ahora() > base:
        raise ErrorOperativo("El reloj ya pasó el inicio de ese día. Elija un día posterior.")
    for codigo, _cirujano in QUIROFANOS_RECORRIDO:
        _recurso, gemelo = _cama(db, codigo)
        if gemelo.estado != "disponible":
            raise ErrorOperativo(f"El quirófano {codigo} no está disponible para la simulación.")

    agenda = _Agenda()
    episodios: dict[int, str] = {}
    camas: dict[int, str] = {}
    ultima = {"salida": None}

    # Las camas de cirugía pendientes de aseo se limpian antes del bloque: así hay oferta para hospitalizar.
    por_limpiar = _camas_cirugia_por_limpiar(db)
    for indice, (cama, gemelo) in enumerate(por_limpiar):
        if gemelo.estado == "pendiente_limpieza":
            agenda.en(base + timedelta(minutes=2), lambda cama=cama: _actuar(
                db, reloj, pub, "p-diaz", "iniciar_limpieza", f"aseo {cama.codigo}",
                recurso_id=cama.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
            ))
        agenda.en(base + timedelta(minutes=25 + indice), lambda cama=cama: _actuar(
            db, reloj, pub, "p-diaz", "cerrar_limpieza", f"fin aseo {cama.codigo}",
            recurso_id=cama.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
        ))
    cupos_hospitalizacion = len(por_limpiar) + len(_disponibles(db, "cirugia"))

    plan = []
    por_quirofano = {codigo: [] for codigo, _c in QUIROFANOS_RECORRIDO}
    for n in range(1, pacientes + 1):
        codigo, cirujano = QUIROFANOS_RECORRIDO[(n - 1) % len(QUIROFANOS_RECORRIDO)]
        por_quirofano[codigo].append((n, cirujano))

    for codigo, casos in por_quirofano.items():
        quirofano, _gemelo = _cama(db, codigo)
        listo = base + timedelta(minutes=10)
        previsto = instante(7, 30, dia=dia)
        for n, cirujano in casos:
            duracion = rng.choice([45, 60, 75, 90, 120])
            tarde = rng.random() < 0.30
            retraso = _min(rng, 15, 60, 25) if tarde else _min(rng, 0, 8, 2)
            anestesia = _min(rng, 10, 25, 15)
            inicio = max(previsto + retraso, listo + timedelta(minutes=1) + anestesia)
            entrada = inicio - anestesia
            preparacion = previsto - timedelta(minutes=10) - _min(rng, 30, 90, 45)
            admision = preparacion - _min(rng, 20, 60, 30)
            porteria = admision - _min(rng, 5, 25, 10)
            fin = inicio + timedelta(minutes=round(duracion * rng.uniform(0.8, 1.2)))
            salida_qx = fin + _min(rng, 5, 15, 8)
            aseo_inicio = salida_qx + _min(rng, 2, 6, 3)
            aseo_fin = aseo_inicio + _min(rng, 20, 35, 25)
            recuperacion = salida_qx + _min(rng, 2, 8, 4)
            salida_recuperacion = recuperacion + _min(rng, 45, 120, 70)
            hospitaliza = rng.random() < 0.30 and cupos_hospitalizacion > 0
            if hospitaliza:
                cupos_hospitalizacion -= 1
                alta = instante(10, 0, dia=dia + 1) + _min(rng, 0, 120, 40)
            else:
                alta = salida_recuperacion + _min(rng, 10, 40, 20)
            boleta = alta + _min(rng, 10, 30, 15)
            espera_larga = rng.random() < 0.25
            facturacion = boleta + (_min(rng, 60, 180, 90) if espera_larga else _min(rng, 15, 55, 30))
            egreso_enf = facturacion + _min(rng, 10, 30, 15)
            traslado = egreso_enf + _min(rng, 5, 25, 10)
            salida = traslado + _min(rng, 5, 15, 8)
            plan.append({
                "n": n, "quirofano": codigo, "previsto": previsto, "inicio": inicio, "hospitaliza": hospitaliza,
                "espera_facturacion": (facturacion - boleta).total_seconds() / 60,
            })

            identificador = f"PAC-REC-{dia}-{n}"
            alias = f"Recorrido sintético {n}"

            def llegada(n=n, identificador=identificador, alias=alias):
                resultado = _rfid_punto(
                    db, reloj, pub, "porteria", f"rec-{dia}-{n}-porteria",
                    carga={"alias": alias, "identificador": identificador, "servicio": "cirugia_general",
                           "motivo_operativo": "cirugia general"},
                )
                episodios[n] = resultado.episodio_id

            agenda.en(porteria, llegada)
            agenda.en(admision, lambda identificador=identificador, alias=alias: _actuar(
                db, reloj, pub, "p-castro", "registrar_paciente", f"admisión {alias}",
                fuente="estacion", dispositivo_id="est-admisiones",
                datos={"alias": alias, "identificador": identificador, "servicio": "cirugia_general",
                       "motivo_operativo": "cirugia general"},
            ))
            agenda.en(listo + timedelta(minutes=1), lambda n=n, codigo=codigo, cirujano=cirujano, previsto=previsto, duracion=duracion: _exigir(
                incorporar(
                    db, reloj, pub, HOSPITAL_ID, "as400",
                    {
                        "movimiento": "cirugia",
                        "hora": reloj.ahora().isoformat(),
                        "clave": f"rec-{dia}-{n}-programa",
                        "carga": {
                            "quirofano_codigo": codigo, "cirujano_id": cirujano, "episodio_id": episodios[n],
                            "inicio": previsto.isoformat(), "duracion_minutos": duracion,
                        },
                    },
                ),
                f"programar {codigo}",
            ))
            agenda.en(preparacion, lambda n=n: _rfid_punto(
                db, reloj, pub, "preparacion", f"rec-{dia}-{n}-preparacion", episodio_id=episodios[n],
            ))
            agenda.en(entrada, lambda n=n, quirofano=quirofano: _actuar(
                db, reloj, pub, "p-lozano", "ingresar_quirofano", "entrada qx",
                recurso_id=quirofano.id, episodio_id=episodios[n], fuente="estacion", dispositivo_id="est-bloque",
            ))
            agenda.en(inicio, lambda quirofano=quirofano, cirujano=cirujano: _actuar(
                db, reloj, pub, cirujano, "iniciar_cirugia", "inicio cirugía",
                recurso_id=quirofano.id, fuente="estacion", dispositivo_id="est-bloque",
                confirmacion_rfid={"p-mejia": "rfid-mejia", "p-arango": "rfid-arango", "p-perez": "rfid-perez"}.get(cirujano, f"rfid-{cirujano}"),
                **_rostro(cirujano),
            ))
            agenda.en(fin, lambda quirofano=quirofano, cirujano=cirujano: _actuar(
                db, reloj, pub, cirujano, "cerrar_cirugia", "fin cirugía",
                recurso_id=quirofano.id, fuente="estacion", dispositivo_id="est-bloque",
            ))
            agenda.en(salida_qx, lambda n=n, quirofano=quirofano: _actuar(
                db, reloj, pub, "p-lozano", "salir_quirofano", "salida qx",
                recurso_id=quirofano.id, episodio_id=episodios[n], fuente="estacion", dispositivo_id="est-bloque",
            ))
            agenda.en(aseo_inicio, lambda quirofano=quirofano: _actuar(
                db, reloj, pub, "p-diaz", "iniciar_limpieza", "aseo qx",
                recurso_id=quirofano.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
            ))
            agenda.en(aseo_fin, lambda quirofano=quirofano: _actuar(
                db, reloj, pub, "p-diaz", "cerrar_limpieza", "fin aseo qx",
                recurso_id=quirofano.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
            ))
            agenda.en(recuperacion, lambda n=n: _rfid_punto(
                db, reloj, pub, "recuperacion", f"rec-{dia}-{n}-recuperacion", episodio_id=episodios[n],
            ))
            destino = "hospitalizacion" if hospitaliza else "ambulatorio"
            if hospitaliza:
                agenda.en(salida_recuperacion - timedelta(minutes=10), lambda n=n, cirujano=cirujano: _actuar(
                    db, reloj, pub, cirujano, "avalar_hospitalizacion", "aval",
                    episodio_id=episodios[n], fuente="estacion", dispositivo_id="est-bloque",
                ))
            agenda.en(salida_recuperacion, lambda n=n, destino=destino: _actuar(
                db, reloj, pub, "p-lozano", "salir_recuperacion", "salida recuperación",
                episodio_id=episodios[n], fuente="estacion", dispositivo_id="est-bloque", datos={"destino": destino},
            ))
            if hospitaliza:
                def asignar(n=n):
                    cama, _g = _disponibles(db, "cirugia")[0]
                    camas[n] = cama.id
                    _actuar(
                        db, reloj, pub, "p-leon", "asignar_cama", f"cama {cama.codigo}",
                        recurso_id=cama.id, episodio_id=episodios[n],
                    )

                agenda.en(salida_recuperacion + timedelta(minutes=5), asignar)
                agenda.en(salida_recuperacion + timedelta(minutes=20), lambda n=n: _actuar(
                    db, reloj, pub, "p-ramirez", "confirmar_atencion", "llegada a piso",
                    recurso_id=camas[n], fuente="estacion", dispositivo_id="est-piso3",
                ))
            agenda.en(alta, lambda n=n, cirujano=cirujano: _actuar(
                db, reloj, pub, cirujano, "registrar_alta_medica", "alta médica",
                episodio_id=episodios[n], fuente="estacion", dispositivo_id="est-bloque",
            ))
            for hora, persona, accion in (
                (boleta, "p-rios", "emitir_boleta_salida"),
                (facturacion, "p-rios", "verificar_facturacion"),
                (egreso_enf, "p-lozano", "egreso_enfermeria"),
                (traslado, "p-quintero", "iniciar_traslado"),
            ):
                agenda.en(hora, lambda n=n, persona=persona, accion=accion: _actuar(
                    db, reloj, pub, persona, accion, accion, episodio_id=episodios[n], fuente="estacion",
                    dispositivo_id="torre-muro",
                ))
            agenda.en(salida, lambda n=n: _rfid_punto(
                db, reloj, pub, "salida", f"rec-{dia}-{n}-salida", episodio_id=episodios[n],
            ))
            if hospitaliza:
                agenda.en(salida + timedelta(minutes=5), lambda n=n: _actuar(
                    db, reloj, pub, "p-castro", "registrar_egreso", "egreso cama",
                    recurso_id=camas[n], fuente="estacion", dispositivo_id="est-admisiones",
                    confirmacion_rfid="rfid-castro",
                ))
            ultima["salida"] = max(ultima["salida"] or salida, salida)

            listo = aseo_fin
            # El bloque planea 60 min entre casos: salida, aseo del quirófano y anestesia del siguiente.
            previsto = previsto + timedelta(minutes=duracion + 60)

    agenda.correr(reloj, hasta)
    margen = parametro(db, HOSPITAL_ID, "margen_inicio_cirugia")
    tardias = [
        fila for fila in plan if (fila["inicio"] - fila["previsto"]).total_seconds() / 60 > margen
    ]
    return {
        "dia": dia,
        "episodios": [episodios[fila["n"]] for fila in sorted(plan, key=lambda fila: fila["n"]) if fila["n"] in episodios],
        "cirugias_tardias": len(tardias),
        "esperas_facturacion_largas": sum(1 for fila in plan if fila["espera_facturacion"] > 60),
        "hospitalizados": sum(1 for fila in plan if fila["hospitaliza"]),
        "ultima_salida": ultima["salida"],
    }


def correr_paciente_nuevo(db, reloj, publicador=None) -> dict:
    """Recorre el alta de un paciente sintético nuevo, con tratamientos, procedimiento y cirugía."""
    from medihelp.historia.gemelo import id_recurso_paciente
    from medihelp.historia.servicio import asegurar_historia
    from medihelp.nucleo.modelos import Paciente

    pub = publicador
    asegurar_historia(db, HOSPITAL_ID, reloj.ahora())
    identificador = "PAC-NUEVO-001"
    alias = "Camila Restrepo"
    if db.query(Paciente).filter_by(hospital_id=HOSPITAL_ID, identificador=identificador).one_or_none() is not None:
        identificador = f"PAC-NUEVO-{nuevo_id()[:6].upper()}"

    def avanzar(minutos: int) -> None:
        if hasattr(reloj, "avanzar"):
            reloj.avanzar(minutes=minutos)
        elif hasattr(reloj, "fijar"):
            reloj.fijar(reloj.ahora() + timedelta(minutes=minutos))

    avanzar(5)
    llegada = _actuar(
        db, reloj, pub, "p-rincon", "registrar_llegada", "llegada",
        dispositivo_id="est-admisiones", fuente="estacion",
        datos={"alias": alias, "identificador": identificador, "servicio": "cirugia_general", "motivo_operativo": "cirugia general"},
    )
    episodio_id = llegada.episodio_id
    avanzar(8)
    registro = _actuar(
        db, reloj, pub, "p-castro", "registrar_paciente", "registro",
        dispositivo_id="est-admisiones", fuente="estacion",
        datos={
            "alias": alias,
            "identificador": identificador,
            "servicio": "cirugia_general",
            "motivo_operativo": "cirugia general",
            "episodio_id": episodio_id,
        },
    )
    episodio_id = registro.episodio_id or episodio_id
    avanzar(6)
    _actuar(
        db, reloj, pub, "p-herrera", "avalar_hospitalizacion", "aval",
        episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-piso3",
    )
    disponibles = _disponibles(db, "cirugia")
    if not disponibles:
        raise ErrorOperativo("No hay una cama de cirugía disponible para el paciente nuevo.")
    cama, _gemelo = disponibles[0]
    avanzar(4)
    _actuar(
        db, reloj, pub, "p-leon", "asignar_cama", "asignar cama",
        recurso_id=cama.id, episodio_id=episodio_id,
    )
    avanzar(12)
    _actuar(
        db, reloj, pub, "p-ramirez", "confirmar_atencion", "llegada a piso",
        recurso_id=cama.id, fuente="estacion", dispositivo_id="est-piso3",
    )
    tratamientos = [
        ("Valoración inicial", "Ingreso a piso y revisión de signos."),
        ("Analgesia", "Esquema de analgesia indicado por el equipo tratante."),
        ("Control de signos", "Control de signos vitales en el turno."),
    ]
    for nombre, detalle in tratamientos:
        avanzar(7)
        _actuar(
            db, reloj, pub, "p-ramirez", "registrar_tratamiento", nombre,
            recurso_id=cama.id, episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-piso3",
            confirmacion_rfid="rfid-ramirez",
            datos={"nombre": nombre, "detalle": detalle},
        )
    avanzar(8)
    _actuar(
        db, reloj, pub, "p-perez", "registrar_procedimiento", "procedimiento",
        recurso_id=cama.id, episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
        confirmacion_rfid="rfid-perez",
        datos={"nombre": "Curación de herida", "detalle": "Procedimiento menor registrado en la estación."},
    )
    quirofano = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == HOSPITAL_ID, Recurso.tipo == "quirofano", GemeloEstado.estado == "disponible")
        .order_by(Recurso.codigo)
        .first()
    )
    if quirofano is None:
        raise ErrorOperativo("No hay un quirófano disponible para el paciente nuevo.")
    sala = quirofano[0]
    avanzar(10)
    _actuar(
        db, reloj, pub, "p-leon", "programar_cirugia", "programar cirugía",
        recurso_id=sala.id, episodio_id=episodio_id,
        datos={
            "cirujano_id": "p-perez",
            "anestesiologo_id": "p-salas",
            "episodio_id": episodio_id,
            "inicio": reloj.ahora().isoformat(),
            "duracion_minutos": 70,
        },
    )
    avanzar(8)
    _actuar(
        db, reloj, pub, "p-salas", "confirmar_anestesia", "anestesia",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(6)
    _actuar(
        db, reloj, pub, "p-lozano", "ingresar_preparacion", "preparación",
        episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(8)
    _actuar(
        db, reloj, pub, "p-lozano", "ingresar_quirofano", "entrada quirófano",
        recurso_id=sala.id, episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(6)
    _actuar(
        db, reloj, pub, "p-perez", "iniciar_cirugia", "inicio cirugía",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-bloque",
        confirmacion_rfid="rfid-perez", senal_rostro="rostro-perez",
    )
    avanzar(4)
    _actuar(
        db, reloj, pub, "p-salas", "iniciar_anestesia", "inicio anestesia",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(55)
    _actuar(
        db, reloj, pub, "p-salas", "cerrar_anestesia", "fin anestesia",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(3)
    _actuar(
        db, reloj, pub, "p-perez", "cerrar_cirugia", "fin cirugía",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-bloque",
        confirmacion_rfid="rfid-perez",
    )
    avanzar(5)
    _actuar(
        db, reloj, pub, "p-lozano", "salir_quirofano", "salida quirófano",
        recurso_id=sala.id, episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(6)
    _actuar(
        db, reloj, pub, "p-lozano", "ingresar_recuperacion", "recuperación",
        episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(25)
    _actuar(
        db, reloj, pub, "p-lozano", "salir_recuperacion", "salida recuperación",
        episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
        datos={"destino": "hospitalizacion"},
    )
    avanzar(8)
    _actuar(
        db, reloj, pub, "p-diaz", "iniciar_limpieza", "aseo quirófano",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
    )
    avanzar(18)
    _actuar(
        db, reloj, pub, "p-diaz", "cerrar_limpieza", "fin aseo quirófano",
        recurso_id=sala.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
    )
    avanzar(10)
    _actuar(
        db, reloj, pub, "p-herrera", "registrar_consideracion", "consideración",
        episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-piso3",
        datos={"texto": "Evolución favorable. Se mantiene observación en piso."},
    )
    avanzar(20)
    _actuar(
        db, reloj, pub, "p-perez", "registrar_alta_medica", "alta médica",
        episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-bloque",
    )
    avanzar(12)
    _actuar(
        db, reloj, pub, "p-castro", "registrar_egreso", "egreso",
        recurso_id=cama.id, episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-admisiones",
        confirmacion_rfid="rfid-castro",
    )
    avanzar(8)
    _actuar(
        db, reloj, pub, "p-diaz", "iniciar_limpieza", "aseo cama",
        recurso_id=cama.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
    )
    avanzar(20)
    _actuar(
        db, reloj, pub, "p-diaz", "cerrar_limpieza", "fin aseo cama",
        recurso_id=cama.id, fuente="estacion", dispositivo_id="est-aseo-bloque",
    )
    paciente = db.query(Paciente).filter_by(hospital_id=HOSPITAL_ID, identificador=identificador).one()
    return {
        "paciente_id": paciente.id,
        "alias": paciente.alias,
        "identificador": paciente.identificador,
        "episodio_id": episodio_id,
        "cama": cama.codigo,
        "quirofano": sala.codigo,
        "recurso_id": id_recurso_paciente(paciente.id),
        "pdf": f"/api/pacientes/{paciente.id}/historia.pdf",
        "gemelo": f"/control/gemelo/paciente/{paciente.id}",
    }
