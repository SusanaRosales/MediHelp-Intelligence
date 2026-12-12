from __future__ import annotations

from dataclasses import dataclass, field

from medihelp.inteligencia.optimizacion import CamaCandidata, elegir_cama, priorizar_limpiezas


@dataclass
class Espera:
    episodio_id: str
    alias: str
    area_id: str
    area_nombre: str
    tipo_cama: str


@dataclass
class CamaPolitica:
    id: str
    codigo: str
    area_id: str
    area_nombre: str
    tipo_cama: str
    estado: str


@dataclass
class Propuesta:
    tipo: str
    accion_codigo: str
    accion_propuesta: str
    motivo: str
    recursos: list[dict] = field(default_factory=list)
    parametros: dict = field(default_factory=dict)
    beneficio: str = ""
    riesgos: str = ""
    confianza: float = 0.6
    impacto: str = ""
    episodio_id: str | None = None


def proyectar(ocupadas: int, dotadas: int, tasa_por_hora: float, horizonte: int, egresos: int) -> float:
    if dotadas <= 0:
        return 0.0
    ingresos = int(round(tasa_por_hora * horizonte))
    proyectadas = max(0, ocupadas + ingresos - egresos)
    return proyectadas / dotadas


def proponer(
    *,
    esperando: list[Espera],
    camas: list[CamaPolitica],
    altas: list[CamaPolitica],
    pronostico_a_tiempo: float,
    pronostico_retrasado: float,
    aviso: float,
    horizonte: int,
    porcentaje_actual: float,
) -> list[Propuesta]:
    propuestas: list[Propuesta] = []
    libres = {cama.codigo: cama for cama in camas if cama.estado == "disponible"}
    grupos: dict[tuple[str, str], list[Espera]] = {}
    for espera in esperando:
        grupos.setdefault((espera.area_id, espera.tipo_cama), []).append(espera)

    for (area_id, tipo), grupo in grupos.items():
        del area_id, tipo
        pool = [
            CamaCandidata(cama.codigo, cama.area_id, cama.tipo_cama, cama.estado)
            for cama in libres.values()
            if cama.area_id == grupo[0].area_id and cama.tipo_cama == grupo[0].tipo_cama
        ]
        if pool:
            for espera in grupo:
                candidatas = [
                    CamaCandidata(cama.codigo, cama.area_id, cama.tipo_cama, cama.estado)
                    for cama in libres.values()
                    if cama.area_id == espera.area_id and cama.tipo_cama == espera.tipo_cama
                ]
                elegida = elegir_cama(candidatas)
                if elegida is None:
                    continue
                cama = libres.pop(elegida.codigo)
                propuestas.append(
                    Propuesta(
                        tipo="asignar_cama",
                        accion_codigo="asignar_cama",
                        accion_propuesta=f"Reservar la cama {cama.codigo} para {espera.alias}.",
                        motivo=(
                            f"Es del tipo {espera.tipo_cama} y del área {espera.area_nombre}. "
                            "La hospitalización ya está avalada y la cama está libre."
                        ),
                        recursos=[{"id": cama.id, "codigo": cama.codigo, "area": espera.area_nombre}],
                        parametros={"recurso_id": cama.id, "episodio_id": espera.episodio_id, "codigo": cama.codigo},
                        beneficio="El ingreso ocupa una cama compatible sin salir del área.",
                        riesgos="La reserva deja de estar en la oferta hasta que se confirme o se libere.",
                        confianza=0.74,
                        impacto=(
                            f"La ocupación actual es {porcentaje_actual:.0%}. "
                            "Esta reserva no cuenta como ocupada hasta la confirmación de enfermería."
                        ),
                        episodio_id=espera.episodio_id,
                    )
                )
            continue
        sucias = [
            cama for cama in camas
            if cama.estado == "pendiente_limpieza" and cama.area_id == grupo[0].area_id and cama.tipo_cama == grupo[0].tipo_cama
        ]
        if not sucias:
            continue
        cupo = min(2, len(sucias), len(grupo))
        elegidas = priorizar_limpiezas(
            [CamaCandidata(cama.codigo, cama.area_id, cama.tipo_cama, cama.estado) for cama in sucias],
            cupo,
        )
        codigos = {item.codigo for item in elegidas}
        elegidas_cama = [cama for cama in sucias if cama.codigo in codigos]
        propuestas.append(
            Propuesta(
                tipo="priorizar_limpieza",
                accion_codigo="priorizar_limpieza",
                accion_propuesta=(
                    "Adelantar la limpieza de "
                    + ", ".join(cama.codigo for cama in elegidas_cama)
                    + f" en {grupo[0].area_nombre}."
                ),
                motivo=(
                    f"Hay {len(grupo)} episodio(s) en espera de cama {grupo[0].tipo_cama} "
                    f"en {grupo[0].area_nombre} y no hay una cama libre de ese tipo. "
                    "Conviene recuperar oferta antes que mover al paciente de área."
                ),
                recursos=[{"id": cama.id, "codigo": cama.codigo, "area": cama.area_nombre} for cama in elegidas_cama],
                parametros={
                    "codigos": [cama.codigo for cama in elegidas_cama],
                    "episodios": [espera.episodio_id for espera in grupo],
                },
                beneficio="Recupera camas del tipo que la espera necesita.",
                riesgos="Otras limpiezas del piso quedan detrás en la lista.",
                confianza=0.7,
                impacto="La ocupación no cambia hasta que la limpieza cierre y alguien asigne la cama.",
                episodio_id=grupo[0].episodio_id,
            )
        )

    if pronostico_retrasado >= aviso and pronostico_a_tiempo < aviso and altas:
        propuestas.append(
            Propuesta(
                tipo="priorizar_altas",
                accion_codigo="priorizar_limpieza",
                accion_propuesta=(
                    "No abrir la contingencia. Priorizar el alta operativa ya indicada y la limpieza de "
                    + ", ".join(cama.codigo for cama in altas[:6])
                    + "."
                ),
                motivo=(
                    f"Si los egresos de las próximas {horizonte} horas se retrasan, la ocupación llega a "
                    f"{pronostico_retrasado:.0%}. Si salen a tiempo, queda en {pronostico_a_tiempo:.0%}. "
                    "El programa no declara ningún egreso."
                ),
                recursos=[{"id": cama.id, "codigo": cama.codigo, "area": cama.area_nombre} for cama in altas[:6]],
                parametros={"codigos": [cama.codigo for cama in altas[:6]]},
                beneficio="Recupera la banda sin abrir camas de contingencia.",
                riesgos="Si el alta indicada no se confirma, la cama sigue ocupada.",
                confianza=0.66,
                impacto=(
                    f"Pronóstico a {horizonte} h con retraso: {pronostico_retrasado:.0%}. "
                    f"A tiempo: {pronostico_a_tiempo:.0%}. El aviso de la sede está en {aviso:.0%}."
                ),
                episodio_id=None,
            )
        )
    elif pronostico_a_tiempo >= aviso:
        propuestas.append(
            Propuesta(
                tipo="abrir_contingencia",
                accion_codigo="abrir_contingencia",
                accion_propuesta="Abrir las camas de contingencia ya configuradas.",
                motivo=(
                    f"Aun con los egresos a tiempo, el pronóstico a {horizonte} h es {pronostico_a_tiempo:.0%}, "
                    "por encima del aviso."
                ),
                recursos=[],
                parametros={},
                beneficio="Amplía la oferta configurada.",
                riesgos="Esas camas salen de la reserva de seguridad.",
                confianza=0.6,
                impacto=f"El aviso está en {aviso:.0%} y el pronóstico a tiempo lo supera.",
                episodio_id=None,
            )
        )
    return propuestas
