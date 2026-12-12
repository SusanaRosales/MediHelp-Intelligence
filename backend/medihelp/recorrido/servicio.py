"""Recorrido del paciente: catálogo de hitos, registro por episodio y duración de cada tramo.

Un hito nunca se escribe solo: nace de un Evento aplicado del núcleo. `ciclo.ejecutar`
llama a `anotar_hito` después de que la acción quedó aplicada.
"""

from __future__ import annotations

from datetime import datetime

from medihelp.credenciales import huella
from medihelp.errores import ErrorOperativo
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import (
    Area,
    AsignacionResponsabilidad,
    Credencial,
    Hospital,
    Persona,
    Recurso,
    Responsabilidad,
    TransicionEstado,
)
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, ProgramacionCirugia
from medihelp.nucleo.motor import foto_de
from medihelp.nucleo.reglas import CATALOGO, HITOS_INICIALES, PARAMETROS_INICIALES, TRANSICIONES_INICIALES
from medihelp.recorrido.modelos import HitoCatalogo, HitoEpisodio, ParametroRecorrido
from medihelp.tiempo import asegurar

CONFIANZA_ADAPTADOR = 0.95

# Personal sintético del recorrido: id, nombre, cargo, especialidad, área, credencial, sistema.
PERSONAL_RECORRIDO = (
    ("p-rincon", "G. Rincón", "Vigilancia de portería", "portería", None, "rfid-rincon", False),
    ("p-lozano", "E. Lozano", "Enfermería del bloque", "enfermería", "bloque", "rfid-lozano", False),
    ("p-rios", "V. Ríos", "Facturación", "facturación", None, "rfid-rios", False),
    ("p-quintero", "H. Quintero", "Camillero", "traslado", None, "rfid-quintero", False),
    ("p-mejia", "Dr. Mejía", "Cirugía general", "cirugía general", "bloque", "rfid-mejia", False),
    ("p-arango", "Dra. Arango", "Cirugía general", "cirugía general", "bloque", "rfid-arango", False),
    ("p-rfid", "Lectores RFID del recorrido", "Sistema de origen", "puntos de control", None, "rfid-lectores", True),
)

ASIGNACIONES_RECORRIDO: dict[str, list] = {
    "p-rincon": ["registrar_llegada", "registrar_salida"],
    "p-lozano": [
        "ingresar_preparacion",
        ("ingresar_quirofano", "bloque"),
        ("salir_quirofano", "bloque"),
        "ingresar_recuperacion",
        "salir_recuperacion",
        "egreso_enfermeria",
    ],
    "p-rios": ["emitir_boleta_salida", "verificar_facturacion"],
    "p-quintero": ["iniciar_traslado"],
    "p-mejia": [("iniciar_cirugia", "bloque"), ("cerrar_cirugia", "bloque"), "avalar_hospitalizacion", "registrar_alta_medica"],
    "p-arango": [("iniciar_cirugia", "bloque"), ("cerrar_cirugia", "bloque"), "avalar_hospitalizacion", "registrar_alta_medica"],
    "p-perez": ["registrar_alta_medica"],
    "p-diaz": [("iniciar_limpieza", "cirugia"), ("cerrar_limpieza", "cirugia")],
    "p-rfid": [
        "registrar_llegada", "ingresar_preparacion", "ingresar_quirofano", "salir_quirofano",
        "ingresar_recuperacion", "iniciar_traslado", "registrar_salida",
    ],
}


def _responsabilidades(db, hospital_id: str) -> dict[str, Responsabilidad]:
    filas = {fila.accion: fila for fila in db.query(Responsabilidad).filter_by(hospital_id=hospital_id)}
    for accion in CATALOGO:
        if accion.codigo in filas:
            continue
        fila = Responsabilidad(
            id=f"resp-{accion.codigo}" if db.get(Responsabilidad, f"resp-{accion.codigo}") is None else nuevo_id(),
            hospital_id=hospital_id,
            codigo=accion.codigo,
            descripcion=accion.descripcion,
            accion=accion.codigo,
            critica=accion.critica,
            exige_rfid=accion.exige_rfid,
            rostro_si_camara=accion.rostro_si_camara,
            activa=True,
        )
        db.add(fila)
        filas[accion.codigo] = fila
    db.flush()
    return filas


def _transiciones(db, hospital_id: str) -> None:
    existentes = {
        (fila.tipo_recurso, fila.accion, fila.origen, fila.destino)
        for fila in db.query(TransicionEstado).filter_by(hospital_id=hospital_id)
    }
    for clave in TRANSICIONES_INICIALES:
        if clave in existentes:
            continue
        tipo, accion, origen, destino = clave
        db.add(
            TransicionEstado(
                id=nuevo_id(), hospital_id=hospital_id, tipo_recurso=tipo, accion=accion, origen=origen, destino=destino,
            )
        )


def _personal(db, reloj_ahora: datetime, hospital_id: str, areas: dict[str, Area]) -> None:
    for pid, nombre, cargo, especialidad, area, token, sistema in PERSONAL_RECORRIDO:
        if db.get(Persona, pid) is not None:
            continue
        area_id = areas[area].id if area and area in areas else None
        db.add(
            Persona(
                id=pid, hospital_id=hospital_id, nombre=nombre, cargo=cargo, especialidad=especialidad,
                area_id=area_id, turno="manana", identificacion=f"CC-{pid.upper()}", activa=True,
                es_sistema=sistema, consentimiento_rostro=False,
            )
        )
        db.flush()
        db.add(Credencial(id=f"cred-rfid-{pid}", persona_id=pid, tipo="rfid", huella=huella(token)))
        db.add(Credencial(id=f"cred-clave-{pid}", persona_id=pid, tipo="clave", huella=huella(token.replace("rfid-", ""))))
        if sistema:
            continue
        recurso = Recurso(
            id=f"rec-{pid}", hospital_id=hospital_id, tipo="personal", codigo=nombre, nombre=nombre,
            area_id=area_id, habitacion_id=None, tipo_cama=None,
            es_contingencia=False, contingencia_abierta=False, activa=True, persona_id=pid,
        )
        db.add(recurso)
        db.flush()
        gemelo = GemeloEstado(
            recurso_id=recurso.id, hospital_id=hospital_id, estado="disponible", version=1,
            episodio_id=None, alias_paciente=None, responsable_id=None, ocupada_desde=None,
            disponible_estimada=None, actualizado_en=reloj_ahora, detalle={},
        )
        db.add(gemelo)
        db.add(
            Evento(
                id=nuevo_id(), solicitud_id=f"genesis-{recurso.id}", hospital_id=hospital_id, tipo="alta_recurso",
                ocurrido_en=reloj_ahora, autor_tipo="sistema", autor_id="p-ruiz", autor_nombre="A. Ruiz",
                recurso_id=recurso.id, episodio_id=None, estado_anterior=None, estado_nuevo="disponible",
                fuente="adaptador", resultado="aplicado", dispositivo_id=None, carga={"foto": foto_de(gemelo)},
                version_gemelo=1, motivo=None,
            )
        )
    db.flush()


def _asignaciones(db, hospital_id: str, responsabilidades: dict[str, Responsabilidad], areas: dict[str, Area]) -> None:
    for pid, items in ASIGNACIONES_RECORRIDO.items():
        if db.get(Persona, pid) is None:
            continue
        for item in items:
            accion, area = item if isinstance(item, tuple) else (item, None)
            responsabilidad = responsabilidades[accion]
            area_id = areas[area].id if area else None
            ya = (
                db.query(AsignacionResponsabilidad)
                .filter_by(persona_id=pid, responsabilidad_id=responsabilidad.id, area_id=area_id)
                .first()
            )
            if ya is not None:
                continue
            db.add(
                AsignacionResponsabilidad(
                    id=nuevo_id(), hospital_id=hospital_id, persona_id=pid, responsabilidad_id=responsabilidad.id,
                    area_id=area_id, turno=None, tipo_recurso=None, vigencia_inicio=None, vigencia_fin=None, activa=True,
                )
            )
    db.flush()


def asegurar_recorrido(db, hospital_id: str, ahora: datetime) -> None:
    """Deja el catálogo de hitos, los parámetros, las acciones nuevas y su personal. Idempotente."""
    if db.get(Hospital, hospital_id) is None:
        return
    for codigo, nombre, orden, acciones in HITOS_INICIALES:
        if db.query(HitoCatalogo).filter_by(hospital_id=hospital_id, codigo=codigo).one_or_none() is None:
            db.add(
                HitoCatalogo(
                    id=nuevo_id(), hospital_id=hospital_id, codigo=codigo, nombre=nombre, orden=orden,
                    acciones=list(acciones), activo=True,
                )
            )
    for codigo, descripcion, minutos in PARAMETROS_INICIALES:
        if db.query(ParametroRecorrido).filter_by(hospital_id=hospital_id, codigo=codigo).one_or_none() is None:
            db.add(
                ParametroRecorrido(
                    id=nuevo_id(), hospital_id=hospital_id, codigo=codigo, descripcion=descripcion, minutos=minutos,
                )
            )
    responsabilidades = _responsabilidades(db, hospital_id)
    _transiciones(db, hospital_id)
    areas = {area.codigo: area for area in db.query(Area).filter_by(hospital_id=hospital_id)}
    _personal(db, ahora, hospital_id, areas)
    _asignaciones(db, hospital_id, responsabilidades, areas)
    db.flush()


def catalogo(db, hospital_id: str) -> list[HitoCatalogo]:
    return (
        db.query(HitoCatalogo)
        .filter_by(hospital_id=hospital_id, activo=True)
        .order_by(HitoCatalogo.orden)
        .all()
    )


def hito_de_accion(db, hospital_id: str, accion: str) -> HitoCatalogo | None:
    for fila in catalogo(db, hospital_id):
        if accion in (fila.acciones or []):
            return fila
    return None


def hito_registrado(db, episodio_id: str, codigo: str) -> HitoEpisodio | None:
    return db.query(HitoEpisodio).filter_by(episodio_id=episodio_id, hito_codigo=codigo).one_or_none()


def parametro(db, hospital_id: str, codigo: str) -> int:
    fila = db.query(ParametroRecorrido).filter_by(hospital_id=hospital_id, codigo=codigo).one_or_none()
    if fila is not None:
        return fila.minutos
    return next(minutos for clave, _d, minutos in PARAMETROS_INICIALES if clave == codigo)


def _hora_origen(datos: dict, respaldo: datetime) -> datetime:
    valor = datos.get("hora_origen")
    if isinstance(valor, datetime):
        return asegurar(valor)
    if isinstance(valor, str) and valor:
        return asegurar(datetime.fromisoformat(valor))
    return asegurar(respaldo)


def anotar_hito(db, solicitud, evento: Evento, episodio_id: str | None) -> HitoEpisodio | None:
    if not episodio_id or evento is None or evento.resultado != "aplicado":
        return None
    fila = hito_de_accion(db, solicitud.hospital_id, solicitud.accion)
    if fila is None or hito_registrado(db, episodio_id, fila.codigo) is not None:
        return None
    datos = solicitud.datos or {}
    automatico = solicitud.fuente == "adaptador"
    if automatico:
        confianza = float(datos.get("confianza") or CONFIANZA_ADAPTADOR)
        canal = str(datos.get("canal") or "adaptador")
    else:
        confianza = 1.0
        canal = "manual"
    carga = {}
    if datos.get("destino"):
        carga["destino"] = datos["destino"]
    hito = HitoEpisodio(
        id=nuevo_id(),
        hospital_id=solicitud.hospital_id,
        episodio_id=episodio_id,
        hito_codigo=fila.codigo,
        ocurrido_en=_hora_origen(datos, evento.ocurrido_en),
        registrado_en=evento.ocurrido_en,
        fuente=solicitud.fuente,
        canal=canal,
        confianza=max(0.0, min(1.0, confianza)),
        automatico=automatico,
        evento_id=evento.id,
        autor_nombre=evento.autor_nombre,
        carga=carga,
    )
    db.add(hito)
    db.flush()
    return hito


def _minutos(desde: datetime, hasta: datetime) -> float:
    return round((asegurar(hasta) - asegurar(desde)).total_seconds() / 60, 1)


def recorrido(db, episodio_id: str) -> dict:
    episodio = db.get(Episodio, episodio_id)
    if episodio is None:
        raise ErrorOperativo("No se encontró el episodio.")
    filas = catalogo(db, episodio.hospital_id)
    propios = {h.hito_codigo: h for h in db.query(HitoEpisodio).filter_by(episodio_id=episodio_id)}
    hitos = []
    for fila in filas:
        hito = propios.get(fila.codigo)
        if hito is None:
            continue
        hitos.append(
            {
                "codigo": fila.codigo,
                "nombre": fila.nombre,
                "orden": fila.orden,
                "ocurrido_en": asegurar(hito.ocurrido_en),
                "fuente": hito.fuente,
                "canal": hito.canal,
                "confianza": hito.confianza,
                "automatico": hito.automatico,
                "autor": hito.autor_nombre,
                "evento_id": hito.evento_id,
                "carga": dict(hito.carga or {}),
            }
        )
    tramos = [
        {
            "desde": anterior["codigo"],
            "hasta": siguiente["codigo"],
            "nombre": f"{anterior['nombre']} → {siguiente['nombre']}",
            "minutos": _minutos(anterior["ocurrido_en"], siguiente["ocurrido_en"]),
        }
        for anterior, siguiente in zip(hitos, hitos[1:])
    ]
    programa = (
        db.query(ProgramacionCirugia)
        .filter_by(episodio_id=episodio_id)
        .order_by(ProgramacionCirugia.inicio_previsto.desc())
        .first()
    )
    retraso = None
    inicio = propios.get("cirugia_inicio")
    if programa is not None and inicio is not None:
        retraso = _minutos(programa.inicio_previsto, inicio.ocurrido_en)
    return {
        "episodio_id": episodio_id,
        "hitos": hitos,
        "tramos": tramos,
        "total_minutos": _minutos(hitos[0]["ocurrido_en"], hitos[-1]["ocurrido_en"]) if len(hitos) > 1 else 0.0,
        "pendientes": [fila.codigo for fila in filas if fila.codigo not in propios],
        "inicio_previsto_cirugia": asegurar(programa.inicio_previsto) if programa is not None else None,
        "retraso_inicio_cirugia_min": retraso,
    }


def nota_tramo(db, hito: HitoEpisodio) -> str:
    """Frase para el reporte: cuánto tardó desde el hito anterior registrado."""
    filas = catalogo(db, hito.hospital_id)
    orden = {fila.codigo: fila.orden for fila in filas}
    nombres = {fila.codigo: fila.nombre for fila in filas}
    actual = orden.get(hito.hito_codigo, 0)
    previos = [
        h for h in db.query(HitoEpisodio).filter_by(episodio_id=hito.episodio_id)
        if h.id != hito.id and orden.get(h.hito_codigo, 0) < actual
    ]
    nombre = nombres.get(hito.hito_codigo, hito.hito_codigo)
    modo = "automático" if hito.automatico else "manual"
    if not previos:
        return f" Hito «{nombre}» ({modo})."
    previo = max(previos, key=lambda h: orden.get(h.hito_codigo, 0))
    minutos = _minutos(previo.ocurrido_en, hito.ocurrido_en)
    return f" Hito «{nombre}» ({modo}): {minutos:g} min desde {nombres.get(previo.hito_codigo, previo.hito_codigo)}."


def configurar_parametro(db, reloj, hospital_id: str, actor_id: str, codigo: str, minutos: int) -> ParametroRecorrido:
    from medihelp.institucion.servicio import _bitacora, exigir_administracion

    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    fila = db.query(ParametroRecorrido).filter_by(hospital_id=hospital_id, codigo=codigo).one_or_none()
    if fila is None:
        raise ErrorOperativo("Ese parámetro del recorrido no existe.")
    if int(minutos) <= 0:
        raise ErrorOperativo("Los minutos deben ser positivos.")
    anterior = fila.minutos
    fila.minutos = int(minutos)
    _bitacora(db, reloj, hospital_id, actor, "parametro_recorrido", fila.id, {codigo: anterior}, {codigo: fila.minutos})
    db.flush()
    return fila
