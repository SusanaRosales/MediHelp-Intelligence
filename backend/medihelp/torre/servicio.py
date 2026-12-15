from __future__ import annotations

from datetime import timedelta

from medihelp.contratos import Alerta, CamaPlano, Ocupacion, RespuestaCupo, ResumenTorre
from medihelp.institucion.modelos import Area, Conector, EstacionDispositivo, EstadoOperativo, Hospital, Persona, Recurso
from medihelp.inteligencia.servicio import ultima_ocupacion
from medihelp.inteligencia.modelos import Prediccion, Recomendacion
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, ProgramacionCirugia
from medihelp.recorrido.modelos import HitoEpisodio
from medihelp.recorrido.servicio import parametro
from medihelp.nucleo.ocupacion import camas_contables, ocupacion_hospital
from medihelp.tiempo import asegurar, turno_de, turno_legible


def _nombre_estado(db, hospital_id: str, tipo: str, codigo: str) -> str:
    fila = (
        db.query(EstadoOperativo)
        .filter_by(hospital_id=hospital_id, tipo_recurso=tipo, codigo=codigo)
        .one_or_none()
    )
    return fila.nombre if fila else codigo


def _areas(db, hospital_id: str) -> list[dict]:
    hospital = db.get(Hospital, hospital_id)
    salida = []
    for area in db.query(Area).filter_by(hospital_id=hospital_id).order_by(Area.piso, Area.nombre):
        if area.codigo == "contingencia":
            continue
        camas = [
            (recurso, gemelo)
            for recurso, gemelo in camas_contables(db, hospital_id)
            if recurso.area_id == area.id
        ]
        if not camas and area.codigo != "bloque":
            continue
        ocupadas = sum(1 for _r, gemelo in camas if gemelo.estado == "ocupada")
        total = len(camas)
        porcentaje = (ocupadas / total) if total else 0.0
        salida.append(
            {
                "id": area.id,
                "codigo": area.codigo,
                "nombre": area.nombre,
                "piso": area.piso,
                "ocupadas": ocupadas,
                "total": total,
                "porcentaje": porcentaje,
                "porcentaje_entero": int(round(porcentaje * 100)) if total else 0,
                "sobre_aviso": porcentaje >= hospital.aviso_saturacion if total else False,
                "holgura": porcentaje < hospital.piso_holgura if total else False,
                "enfermeras": area.enfermeras_en_turno,
                "tope_carga": area.tope_carga_enfermeria,
            }
        )
    return salida


def _minutos(delta: timedelta) -> int:
    return int(delta.total_seconds() // 60)


def _alertas_quirofano(db, ahora, hospital_id: str) -> list[Alerta]:
    """Compara la hora programada con el hito real de inicio de cirugía."""
    margen = timedelta(minutes=parametro(db, hospital_id, "margen_inicio_cirugia"))
    alertas: list[Alerta] = []
    programas = (
        db.query(ProgramacionCirugia)
        .filter(
            ProgramacionCirugia.hospital_id == hospital_id,
            ProgramacionCirugia.estado.in_(["programada", "en_curso"]),
        )
        .order_by(ProgramacionCirugia.inicio_previsto)
        .all()
    )
    for programa in programas:
        previsto = asegurar(programa.inicio_previsto)
        quirofano = db.get(Recurso, programa.quirofano_id)
        codigo = quirofano.codigo if quirofano else "el quirófano"
        if programa.estado == "programada":
            atraso = ahora - previsto
            if atraso > margen:
                alertas.append(
                    Alerta(
                        codigo="cirugia_sin_iniciar",
                        texto=(
                            f"La cirugía programada en {codigo} a las {previsto.strftime('%H:%M')} no ha iniciado. "
                            f"Lleva {_minutos(atraso)} min de retraso."
                        ),
                        hora=previsto,
                        recurso_id=programa.quirofano_id,
                        severidad="aviso",
                    )
                )
            continue
        if not programa.episodio_id:
            continue
        inicio = (
            db.query(HitoEpisodio)
            .filter_by(episodio_id=programa.episodio_id, hito_codigo="cirugia_inicio")
            .one_or_none()
        )
        if inicio is None:
            continue
        real = asegurar(inicio.ocurrido_en)
        if real - previsto > margen:
            alertas.append(
                Alerta(
                    codigo="cirugia_inicio_tardio",
                    texto=(
                        f"La cirugía en {codigo} inició a las {real.strftime('%H:%M')}, "
                        f"{_minutos(real - previsto)} min después de lo programado ({previsto.strftime('%H:%M')})."
                    ),
                    hora=real,
                    recurso_id=programa.quirofano_id,
                    severidad="espera",
                )
            )
    return alertas


def _alertas_alta(db, ahora, hospital_id: str) -> list[Alerta]:
    """Alta médica declarada y paciente que sigue sin salida física."""
    umbral = timedelta(minutes=parametro(db, hospital_id, "alta_sin_salida"))
    salidas = {
        fila.episodio_id
        for fila in db.query(HitoEpisodio).filter_by(hospital_id=hospital_id, hito_codigo="salida")
    }
    alertas: list[Alerta] = []
    altas = (
        db.query(HitoEpisodio)
        .filter_by(hospital_id=hospital_id, hito_codigo="alta_medica")
        .order_by(HitoEpisodio.ocurrido_en)
        .all()
    )
    for alta in altas:
        if alta.episodio_id in salidas:
            continue
        episodio = db.get(Episodio, alta.episodio_id)
        if episodio is None or episodio.estado == "cerrado":
            continue
        momento = asegurar(alta.ocurrido_en)
        if ahora - momento > umbral:
            alertas.append(
                Alerta(
                    codigo="alta_sin_salida",
                    texto=(
                        f"{episodio.alias_paciente} tiene alta médica desde las {momento.strftime('%H:%M')} "
                        f"y sigue sin salida física ({_minutos(ahora - momento)} min)."
                    ),
                    hora=momento,
                    recurso_id=episodio.cama_id,
                    severidad="espera",
                )
            )
    return alertas


def _alertas(db, reloj, hospital_id: str, areas: list[dict]) -> list[Alerta]:
    ahora = reloj.ahora()
    hospital = db.get(Hospital, hospital_id)
    alertas: list[Alerta] = []
    for area in areas:
        if area["sobre_aviso"]:
            alertas.append(
                Alerta(
                    codigo="saturacion",
                    texto=f"{area['nombre']} está en {area['porcentaje_entero']} %, por encima del aviso.",
                    hora=ahora,
                    severidad="aviso",
                )
            )
        elif area["holgura"] and area["total"]:
            alertas.append(
                Alerta(
                    codigo="holgura",
                    texto=f"{area['nombre']} está en {area['porcentaje_entero']} %, bajo el piso de holgura.",
                    hora=ahora,
                    severidad="espera",
                )
            )
    alertas.extend(_alertas_quirofano(db, ahora, hospital_id))
    alertas.extend(_alertas_alta(db, ahora, hospital_id))
    umbral = {
        "cama": hospital.minutos_limpieza_cama,
        "quirofano": hospital.minutos_limpieza_quirofano,
    }
    filas = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id, GemeloEstado.estado == "en_limpieza")
        .all()
    )
    for recurso, gemelo in filas:
        inicio = (gemelo.detalle or {}).get("limpieza_inicio")
        if not inicio:
            continue
        from datetime import datetime

        momento = datetime.fromisoformat(inicio)
        if ahora - momento > timedelta(minutes=umbral.get(recurso.tipo, 40)):
            alertas.append(
                Alerta(
                    codigo="limpieza_larga",
                    texto=f"{recurso.codigo} lleva más del tiempo previsto en limpieza.",
                    hora=momento,
                    recurso_id=recurso.id,
                    severidad="espera",
                )
            )
    predicciones = (
        db.query(Prediccion)
        .filter(Prediccion.hospital_id == hospital_id, Prediccion.tipo == "estancia", Prediccion.episodio_id.is_not(None))
        .all()
    )
    vistos = set()
    for pred in predicciones:
        egreso = (pred.valor or {}).get("egreso_estimado")
        if not egreso or pred.episodio_id in vistos:
            continue
        from datetime import datetime

        if datetime.fromisoformat(egreso) >= ahora:
            continue
        episodio = db.get(Episodio, pred.episodio_id)
        if episodio is None or episodio.estado != "hospitalizado" or not episodio.cama_id:
            continue
        vistos.add(pred.episodio_id)
        alertas.append(
            Alerta(
                codigo="egreso_vencido",
                texto=f"La estancia estimada de {episodio.alias_paciente} ya venció y la cama sigue ocupada.",
                hora=datetime.fromisoformat(egreso),
                recurso_id=episodio.cama_id,
                severidad="espera",
            )
        )
    for conector in db.query(Conector).filter_by(hospital_id=hospital_id):
        if conector.estado == "retrasado" or conector.ultimo_error:
            alertas.append(
                Alerta(
                    codigo="conector",
                    texto=f"Conector {conector.tipo}: {conector.ultimo_error or 'retrasado'}.",
                    hora=conector.ultimo_hecho_en,
                    severidad="aviso",
                )
            )
    # Primero los avisos: el recorte no debe dejar fuera una cirugía que no inicia.
    alertas.sort(key=lambda alerta: alerta.severidad != "aviso")
    return alertas[:12]


def resumen(db, reloj, hospital_id: str) -> ResumenTorre:
    hospital = db.get(Hospital, hospital_id)
    ahora = reloj.ahora()
    ocupacion = ocupacion_hospital(db, hospital_id)
    areas = _areas(db, hospital_id)
    quirofanos: dict[str, int] = {}
    personal: dict[str, int] = {}
    equipos = 0
    filas = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id)
        .all()
    )
    for recurso, gemelo in filas:
        if recurso.tipo == "quirofano":
            quirofanos[gemelo.estado] = quirofanos.get(gemelo.estado, 0) + 1
        elif recurso.tipo == "personal":
            personal[gemelo.estado] = personal.get(gemelo.estado, 0) + 1
        elif recurso.tipo == "equipo" and gemelo.estado == "disponible":
            equipos += 1
    cambios = []
    eventos = (
        db.query(Evento)
        .filter_by(hospital_id=hospital_id, resultado="aplicado")
        .order_by(Evento.ocurrido_en.desc())
        .limit(8)
        .all()
    )
    for evento in eventos:
        if evento.tipo == "alta_recurso":
            continue
        recurso = db.get(Recurso, evento.recurso_id) if evento.recurso_id else None
        cambios.append(
            {
                "hora": evento.ocurrido_en,
                "autor": evento.autor_nombre,
                "accion": evento.tipo,
                "recurso": recurso.codigo if recurso else None,
                "estado": evento.estado_nuevo,
            }
        )
    conectores = [
        {
            "tipo": conector.tipo,
            "estado": conector.estado,
            "ultimo_hecho_en": conector.ultimo_hecho_en,
            "ultimo_error": conector.ultimo_error,
        }
        for conector in db.query(Conector).filter_by(hospital_id=hospital_id).order_by(Conector.tipo)
    ]
    turno = turno_de(ahora)
    return ResumenTorre(
        hospital_id=hospital.id,
        hospital=hospital.nombre,
        es_simulacion=hospital.es_simulacion,
        ahora=ahora,
        turno=turno,
        turno_legible=turno_legible(turno),
        ocupacion=ocupacion,
        meta=hospital.meta_ocupacion,
        banda_baja=hospital.banda_baja,
        banda_alta=hospital.banda_alta,
        aviso=hospital.aviso_saturacion,
        areas=areas,
        quirofanos=quirofanos,
        personal=personal,
        equipos_disponibles=equipos,
        alertas=_alertas(db, reloj, hospital_id, areas),
        cambios=cambios,
        recomendaciones_pendientes=db.query(Recomendacion).filter_by(hospital_id=hospital_id, estado="pendiente").count(),
        conectores=conectores,
        pronostico=ultima_ocupacion(db, hospital_id),
    )


def plano(db, hospital_id: str, piso: int | None = None, area: str | None = None, estado: str | None = None, tipo_cama: str | None = None) -> dict:
    areas = {fila.id: fila for fila in db.query(Area).filter_by(hospital_id=hospital_id)}
    camas = []
    quirofanos = []
    filas = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id, Recurso.activa.is_(True))
        .all()
    )
    for recurso, gemelo in filas:
        zona = areas.get(recurso.area_id)
        if piso is not None and zona and zona.piso != piso:
            continue
        if area and zona and zona.codigo != area:
            continue
        if estado and gemelo.estado != estado:
            continue
        if recurso.tipo == "cama":
            if recurso.es_contingencia and not recurso.contingencia_abierta:
                continue
            if tipo_cama and recurso.tipo_cama != tipo_cama:
                continue
            hab = recurso.habitacion_id
            camas.append(
                CamaPlano(
                    recurso_id=recurso.id,
                    codigo=recurso.codigo,
                    habitacion=hab.split("-")[-1] if False else (zona and None),
                    area=zona.nombre if zona else "",
                    area_codigo=zona.codigo if zona else "",
                    piso=zona.piso if zona else 0,
                    tipo_cama=recurso.tipo_cama,
                    estado=gemelo.estado,
                    estado_nombre=_nombre_estado(db, hospital_id, "cama", gemelo.estado),
                    es_contingencia=recurso.es_contingencia,
                    prioridad=int((gemelo.detalle or {}).get("prioridad") or 0),
                    disponible_estimada=gemelo.disponible_estimada,
                ).model_copy(update={"habitacion": _habitacion(db, recurso)})
            )
        elif recurso.tipo == "quirofano":
            quirofanos.append(
                {
                    "recurso_id": recurso.id,
                    "codigo": recurso.codigo,
                    "nombre": recurso.nombre,
                    "estado": gemelo.estado,
                    "estado_nombre": _nombre_estado(db, hospital_id, "quirofano", gemelo.estado),
                    "disponible_estimada": gemelo.disponible_estimada,
                    "area": zona.nombre if zona else "",
                }
            )
    camas.sort(key=lambda cama: cama.codigo)
    return {"camas": camas, "quirofanos": quirofanos}


def _habitacion(db, recurso: Recurso) -> str | None:
    if not recurso.habitacion_id:
        return None
    from medihelp.institucion.modelos import Habitacion

    hab = db.get(Habitacion, recurso.habitacion_id)
    return hab.codigo if hab else None


def puede_ver_paciente(db, persona_id: str | None) -> bool:
    if not persona_id:
        return False
    persona = db.get(Persona, persona_id)
    if persona is None or not persona.activa:
        return False
    from medihelp.institucion.modelos import AsignacionResponsabilidad, Responsabilidad

    acciones = {"asignar_cama", "confirmar_atencion", "registrar_paciente", "avalar_hospitalizacion", "iniciar_cirugia", "registrar_egreso"}
    filas = (
        db.query(Responsabilidad)
        .join(AsignacionResponsabilidad, AsignacionResponsabilidad.responsabilidad_id == Responsabilidad.id)
        .filter(AsignacionResponsabilidad.persona_id == persona_id, AsignacionResponsabilidad.activa.is_(True))
        .all()
    )
    return any(fila.accion in acciones for fila in filas)


def detalle(db, hospital_id: str, recurso_id: str, persona_id: str | None = None) -> dict:
    recurso = db.get(Recurso, recurso_id)
    gemelo = db.get(GemeloEstado, recurso_id)
    if recurso is None or gemelo is None or recurso.hospital_id != hospital_id:
        from medihelp.errores import ErrorOperativo

        raise ErrorOperativo("No se encontró el recurso.")
    area = db.get(Area, recurso.area_id) if recurso.area_id else None
    ver = puede_ver_paciente(db, persona_id)
    eventos = (
        db.query(Evento)
        .filter_by(recurso_id=recurso.id, resultado="aplicado")
        .order_by(Evento.ocurrido_en.desc())
        .limit(40)
        .all()
    )
    nota = dict(gemelo.detalle or {})
    return {
        "recurso_id": recurso.id,
        "codigo": recurso.codigo,
        "tipo": recurso.tipo,
        "nombre": recurso.nombre,
        "area": area.nombre if area else None,
        "area_codigo": area.codigo if area else None,
        "piso": area.piso if area else None,
        "habitacion": _habitacion(db, recurso),
        "tipo_cama": recurso.tipo_cama,
        "estado": gemelo.estado,
        "estado_nombre": _nombre_estado(db, hospital_id, recurso.tipo, gemelo.estado),
        "version": gemelo.version,
        "actualizado_en": gemelo.actualizado_en,
        "paciente": gemelo.alias_paciente if ver else None,
        "paciente_id": (gemelo.detalle or {}).get("paciente_id") if recurso.tipo == "paciente" else None,
        "episodio_id": gemelo.episodio_id if ver else None,
        "responsable_id": gemelo.responsable_id,
        "ocupada_desde": gemelo.ocupada_desde,
        "disponible_estimada": gemelo.disponible_estimada,
        "estimacion": gemelo.disponible_estimada is not None,
        "prioridad": int(nota.get("prioridad") or 0),
        "restricciones": {
            "contingencia": recurso.es_contingencia,
            "contingencia_abierta": recurso.contingencia_abierta,
            "exige_inspeccion": bool(area and area.exige_inspeccion),
            "prioridad_limpieza": int(nota.get("prioridad") or 0),
            "mantenimiento": nota.get("mantenimiento"),
            "activa": recurso.activa,
        },
        "historial": [
            {
                "hora": evento.ocurrido_en,
                "autor": evento.autor_nombre,
                "accion": evento.tipo,
                "estado_anterior": evento.estado_anterior,
                "estado_nuevo": evento.estado_nuevo,
                "fuente": evento.fuente,
                "resultado": evento.resultado,
            }
            for evento in eventos
        ],
    }


def listar_gemelos(db, hospital_id: str, tipo: str | None = None, q: str | None = None, persona_id: str | None = None) -> list[dict]:
    ver = puede_ver_paciente(db, persona_id)
    areas = {area.id: area for area in db.query(Area).filter_by(hospital_id=hospital_id)}
    consulta = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id, Recurso.activa.is_(True))
    )
    if tipo:
        consulta = consulta.filter(Recurso.tipo == tipo)
    filas = []
    busqueda = (q or "").strip().lower()
    for recurso, gemelo in consulta.all():
        if busqueda and busqueda not in recurso.codigo.lower() and busqueda not in recurso.nombre.lower():
            continue
        area = areas.get(recurso.area_id)
        filas.append(
            {
                "recurso_id": recurso.id,
                "codigo": recurso.codigo,
                "nombre": recurso.nombre,
                "tipo": recurso.tipo,
                "estado": gemelo.estado,
                "estado_nombre": _nombre_estado(db, hospital_id, recurso.tipo, gemelo.estado),
                "area": area.nombre if area else None,
                "piso": area.piso if area else None,
                "habitacion": _habitacion(db, recurso),
                "tipo_cama": recurso.tipo_cama,
                "version": gemelo.version,
                "actualizado_en": gemelo.actualizado_en,
                "paciente": gemelo.alias_paciente if ver else None,
                "paciente_id": (gemelo.detalle or {}).get("paciente_id") if recurso.tipo == "paciente" else None,
                "es_contingencia": recurso.es_contingencia,
                "disponible_estimada": gemelo.disponible_estimada,
            }
        )
    filas.sort(key=lambda fila: (fila["tipo"], fila["codigo"]))
    return filas


def cupo(db, reloj, hospital_id: str, tipo_cama: str) -> RespuestaCupo:
    ocupacion: Ocupacion = ocupacion_hospital(db, hospital_id)
    ahora = reloj.ahora()
    disponibles = 0
    proxima = None
    filas = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.hospital_id == hospital_id, Recurso.tipo == "cama", Recurso.tipo_cama == tipo_cama, Recurso.activa.is_(True))
        .all()
    )
    for recurso, gemelo in filas:
        if recurso.es_contingencia and not recurso.contingencia_abierta:
            continue
        if gemelo.estado == "disponible":
            disponibles += 1
        if gemelo.disponible_estimada and (proxima is None or gemelo.disponible_estimada < proxima):
            proxima = gemelo.disponible_estimada
    puede = (not ocupacion.sobre_aviso) and disponibles > 0
    if ocupacion.sobre_aviso:
        texto = (
            f"Ocupación {ocupacion.porcentaje_entero} %, por encima del aviso. "
            "Conviene desviar la urgencia. El ingreso de quien ya está en la sede no se bloquea."
        )
    elif disponibles:
        texto = (
            f"Hay cupo. {disponibles} cama(s) {tipo_cama} disponibles. "
            f"Ocupación {ocupacion.ocupadas}/{ocupacion.denominador}, {ocupacion.porcentaje_entero} % frente a la meta del 85 %."
        )
    elif proxima and proxima <= ahora + timedelta(hours=2):
        texto = (
            f"No hay una cama {tipo_cama} libre ahora. "
            f"La próxima liberación estimada es a las {proxima.strftime('%H:%M')}."
        )
    else:
        texto = f"No hay una cama {tipo_cama} libre ni una liberación estimada en las próximas dos horas."
    return RespuestaCupo(
        tipo_cama=tipo_cama,
        puede_recibir=puede,
        ocupacion=ocupacion,
        camas_disponibles_tipo=disponibles,
        proxima_liberacion=proxima,
        texto=texto,
    )


def dispositivos(db, hospital_id: str) -> list[dict]:
    areas = {area.id: area.nombre for area in db.query(Area).filter_by(hospital_id=hospital_id)}
    return [
        {
            "id": estacion.id,
            "nombre": estacion.nombre,
            "area": areas.get(estacion.area_id),
            "tiene_rfid": estacion.tiene_rfid,
            "reconocimiento_facial": estacion.reconocimiento_facial,
        }
        for estacion in db.query(EstacionDispositivo).filter_by(hospital_id=hospital_id)
    ]
