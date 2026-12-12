from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from medihelp.contratos import PermisoEfectivo
from medihelp.tiempo import asegurar


@dataclass(frozen=True)
class AsignacionVista:
    area_id: str | None
    turno: str | None
    tipo_recurso: str | None
    vigencia_inicio: datetime | None
    vigencia_fin: datetime | None


@dataclass(frozen=True)
class DelegacionVista:
    id: str
    area_id: str | None
    tipo_recurso: str | None
    inicio: datetime
    vencimiento: datetime | None
    estado: str
    delegante_tiene: bool


@dataclass(frozen=True)
class ContextoPermiso:
    persona_activa: bool
    accion: str
    responsabilidad: str
    ahora: datetime
    turno_actual: str
    area_objetivo: str | None
    tipo_recurso: str | None
    asignaciones: tuple[AsignacionVista, ...]
    delegaciones: tuple[DelegacionVista, ...]
    critica: bool
    exige_rfid: bool
    confirmada: bool
    rfid_valida: bool
    exige_rostro: bool
    rostro_valido: bool
    requiere_asignacion: bool
    asignado_al_recurso: bool


def _cubre(
    area_asig: str | None,
    turno_asig: str | None,
    tipo_asig: str | None,
    inicio: datetime | None,
    fin: datetime | None,
    ctx: ContextoPermiso,
) -> bool:
    if area_asig and area_asig != ctx.area_objetivo:
        return False
    if turno_asig and turno_asig != ctx.turno_actual:
        return False
    if tipo_asig and ctx.tipo_recurso and tipo_asig != ctx.tipo_recurso:
        return False
    ahora = asegurar(ctx.ahora)
    if inicio and ahora < asegurar(inicio):
        return False
    if fin and ahora > asegurar(fin):
        return False
    return True


def resolver_permiso(ctx: ContextoPermiso) -> PermisoEfectivo:
    if not ctx.persona_activa:
        return PermisoEfectivo(permitido=False, motivo="La persona no está activa.")
    if ctx.exige_rfid and not ctx.rfid_valida:
        return PermisoEfectivo(
            permitido=False,
            responsabilidad=ctx.responsabilidad,
            motivo="Esta acción se confirma con la credencial RFID.",
        )
    if ctx.exige_rostro and not ctx.rostro_valido:
        return PermisoEfectivo(
            permitido=False,
            responsabilidad=ctx.responsabilidad,
            motivo="En esta estación la cirugía se confirma con el rostro y con la credencial.",
        )
    if ctx.critica and not ctx.exige_rfid and not ctx.confirmada:
        return PermisoEfectivo(
            permitido=False,
            responsabilidad=ctx.responsabilidad,
            motivo="Esta acción pide una confirmación explícita.",
        )
    if ctx.requiere_asignacion and not ctx.asignado_al_recurso:
        return PermisoEfectivo(
            permitido=False,
            responsabilidad=ctx.responsabilidad,
            motivo="La persona no está asignada a esta cirugía.",
        )
    for asig in ctx.asignaciones:
        if _cubre(asig.area_id, asig.turno, asig.tipo_recurso, asig.vigencia_inicio, asig.vigencia_fin, ctx):
            return PermisoEfectivo(
                permitido=True,
                responsabilidad=ctx.responsabilidad,
                vigencia=asig.vigencia_fin,
            )
    for deleg in ctx.delegaciones:
        if deleg.estado != "vigente" or not deleg.delegante_tiene:
            continue
        if _cubre(deleg.area_id, None, deleg.tipo_recurso, deleg.inicio, deleg.vencimiento, ctx):
            return PermisoEfectivo(
                permitido=True,
                responsabilidad=ctx.responsabilidad,
                delegacion_id=deleg.id,
                vigencia=deleg.vencimiento,
            )
    return PermisoEfectivo(
        permitido=False,
        responsabilidad=ctx.responsabilidad,
        motivo="No hay una responsabilidad vigente para esta acción, en este turno y sobre este recurso.",
    )
