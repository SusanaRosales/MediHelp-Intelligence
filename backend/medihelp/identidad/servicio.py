from __future__ import annotations

from medihelp.contratos import PermisoEfectivo, SolicitudAccion
from medihelp.credenciales import coincide
from medihelp.identidad.resolver import AsignacionVista, ContextoPermiso, DelegacionVista, resolver_permiso
from medihelp.institucion.modelos import (
    AsignacionResponsabilidad,
    Credencial,
    Delegacion,
    EstacionDispositivo,
    Persona,
    Responsabilidad,
)
from medihelp.nucleo.modelos import ProgramacionCirugia
from medihelp.nucleo.reglas import ACCIONES_CON_ASIGNACION
from medihelp.reloj import Reloj
from medihelp.tiempo import turno_de


def _credencial_ok(db, persona_id: str, tipo: str, valor: str | None) -> bool:
    if not valor:
        return False
    fila = (
        db.query(Credencial)
        .filter_by(persona_id=persona_id, tipo=tipo)
        .one_or_none()
    )
    return bool(fila and coincide(valor, fila.huella))


def _delegante_tiene(db, delegante_id: str, responsabilidad_id: str, ahora, area_id, turno, tipo) -> bool:
    filas = (
        db.query(AsignacionResponsabilidad)
        .filter_by(persona_id=delegante_id, responsabilidad_id=responsabilidad_id, activa=True)
        .all()
    )
    ctx = ContextoPermiso(
        persona_activa=True,
        accion="",
        responsabilidad="",
        ahora=ahora,
        turno_actual=turno,
        area_objetivo=area_id,
        tipo_recurso=tipo,
        asignaciones=tuple(
            AsignacionVista(f.area_id, f.turno, f.tipo_recurso, f.vigencia_inicio, f.vigencia_fin) for f in filas
        ),
        delegaciones=(),
        critica=False,
        exige_rfid=False,
        confirmada=True,
        rfid_valida=True,
        exige_rostro=False,
        rostro_valido=True,
        requiere_asignacion=False,
        asignado_al_recurso=True,
    )
    return resolver_permiso(ctx).permitido


def _asignado(db, accion: str, persona_id: str, recurso) -> tuple[bool, bool]:
    rol = ACCIONES_CON_ASIGNACION.get(accion)
    if rol is None:
        return False, True
    if recurso is None or recurso.tipo != "quirofano":
        return True, False
    estados = ["programada", "en_curso"] if accion != "cerrar_cirugia" else ["en_curso", "programada"]
    programa = (
        db.query(ProgramacionCirugia)
        .filter(
            ProgramacionCirugia.quirofano_id == recurso.id,
            ProgramacionCirugia.estado.in_(estados),
        )
        .order_by(ProgramacionCirugia.inicio_previsto.desc())
        .first()
    )
    if programa is None:
        return True, False
    if rol == "cirujano":
        return True, programa.cirujano_id == persona_id
    return True, programa.anestesiologo_id == persona_id


def evaluar(db, reloj: Reloj, solicitud: SolicitudAccion, recurso=None, episodio=None) -> PermisoEfectivo:
    ahora = reloj.ahora()
    persona = db.get(Persona, solicitud.persona_id)
    if persona is None or persona.hospital_id != solicitud.hospital_id:
        return PermisoEfectivo(permitido=False, motivo="La persona no pertenece a esta institución.")
    responsabilidad = (
        db.query(Responsabilidad)
        .filter_by(hospital_id=solicitud.hospital_id, accion=solicitud.accion, activa=True)
        .one_or_none()
    )
    if responsabilidad is None:
        return PermisoEfectivo(permitido=False, motivo="Esa acción no está configurada en la institución.")

    vencidas = (
        db.query(Delegacion)
        .filter(
            Delegacion.hospital_id == solicitud.hospital_id,
            Delegacion.estado == "vigente",
            Delegacion.vencimiento.is_not(None),
            Delegacion.vencimiento < ahora,
        )
        .all()
    )
    for fila in vencidas:
        fila.estado = "vencida"

    area_id = None
    if recurso is not None:
        area_id = recurso.area_id
    elif episodio is not None:
        area_id = episodio.area_id
    elif solicitud.datos.get("area_id"):
        area_id = solicitud.datos["area_id"]
    tipo = recurso.tipo if recurso is not None else None
    turno = turno_de(ahora)

    asignaciones = (
        db.query(AsignacionResponsabilidad)
        .filter_by(persona_id=persona.id, responsabilidad_id=responsabilidad.id, activa=True)
        .all()
    )
    delegaciones = (
        db.query(Delegacion)
        .filter_by(
            hospital_id=solicitud.hospital_id,
            delegado_id=persona.id,
            responsabilidad_id=responsabilidad.id,
        )
        .all()
    )
    vistas_deleg = []
    for deleg in delegaciones:
        vistas_deleg.append(
            DelegacionVista(
                id=deleg.id,
                area_id=deleg.area_id,
                tipo_recurso=deleg.tipo_recurso,
                inicio=deleg.inicio,
                vencimiento=deleg.vencimiento,
                estado=deleg.estado,
                delegante_tiene=_delegante_tiene(
                    db, deleg.delegante_id, responsabilidad.id, ahora, area_id, turno, tipo
                ),
            )
        )

    dispositivo = db.get(EstacionDispositivo, solicitud.dispositivo_id) if solicitud.dispositivo_id else None
    exige_rostro = bool(
        responsabilidad.rostro_si_camara
        and dispositivo
        and dispositivo.reconocimiento_facial
        and persona.consentimiento_rostro
    )
    requiere, asignado = _asignado(db, solicitud.accion, persona.id, recurso)
    ctx = ContextoPermiso(
        persona_activa=persona.activa,
        accion=solicitud.accion,
        responsabilidad=responsabilidad.codigo,
        ahora=ahora,
        turno_actual=turno,
        area_objetivo=area_id,
        tipo_recurso=tipo,
        asignaciones=tuple(
            AsignacionVista(a.area_id, a.turno, a.tipo_recurso, a.vigencia_inicio, a.vigencia_fin)
            for a in asignaciones
        ),
        delegaciones=tuple(vistas_deleg),
        critica=responsabilidad.critica,
        exige_rfid=responsabilidad.exige_rfid,
        confirmada=solicitud.confirmada,
        rfid_valida=persona.es_sistema or _credencial_ok(db, persona.id, "rfid", solicitud.confirmacion_rfid),
        exige_rostro=exige_rostro,
        rostro_valido=_credencial_ok(db, persona.id, "rostro", solicitud.senal_rostro),
        requiere_asignacion=requiere,
        asignado_al_recurso=asignado,
    )
    return resolver_permiso(ctx)
