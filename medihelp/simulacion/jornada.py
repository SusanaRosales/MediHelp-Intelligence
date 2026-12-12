from __future__ import annotations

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
