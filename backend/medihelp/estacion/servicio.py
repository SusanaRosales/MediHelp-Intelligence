from __future__ import annotations

from medihelp.contratos import AccionNumerada, SenalEstacion, SesionEstacion
from medihelp.credenciales import coincide, emitir_pase
from medihelp.errores import ErrorOperativo
from medihelp.institucion.modelos import (
    Area,
    AsignacionResponsabilidad,
    Credencial,
    Delegacion,
    EstacionDispositivo,
    Persona,
    Recurso,
    Responsabilidad,
)
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, Paciente, ProgramacionCirugia
from medihelp.tiempo import turno_de

DEMO_ALIAS = "Elena Vargas"
DEMO_SERVICIO = "cirugia_general"
DEMO_MOTIVO = "cirugia general"
TRATAMIENTOS_CASO = (
    ("Valoración inicial", "Ingreso a piso y revisión de signos."),
    ("Analgesia", "Esquema de analgesia indicado por el equipo tratante."),
    ("Control de signos", "Control de signos vitales en el turno."),
)
PROCEDIMIENTO_CASO = ("Curación de herida", "Procedimiento menor registrado en la estación.")


def _responsabilidades(db, persona: Persona, ahora) -> list[Responsabilidad]:
    turno = turno_de(ahora)
    propias = (
        db.query(Responsabilidad)
        .join(AsignacionResponsabilidad, AsignacionResponsabilidad.responsabilidad_id == Responsabilidad.id)
        .filter(
            AsignacionResponsabilidad.persona_id == persona.id,
            AsignacionResponsabilidad.activa.is_(True),
            Responsabilidad.activa.is_(True),
        )
        .all()
    )
    delegadas = (
        db.query(Responsabilidad)
        .join(Delegacion, Delegacion.responsabilidad_id == Responsabilidad.id)
        .filter(
            Delegacion.delegado_id == persona.id,
            Delegacion.estado == "vigente",
            Responsabilidad.activa.is_(True),
        )
        .all()
    )
    vistas = {fila.accion: fila for fila in propias}
    for fila in delegadas:
        vistas.setdefault(fila.accion, fila)
    del turno
    return list(vistas.values())


def _areas_de(db, persona: Persona, accion: str) -> set[str | None]:
    responsabilidad = (
        db.query(Responsabilidad)
        .filter_by(hospital_id=persona.hospital_id, accion=accion, activa=True)
        .one_or_none()
    )
    if responsabilidad is None:
        return set()
    filas = (
        db.query(AsignacionResponsabilidad)
        .filter_by(persona_id=persona.id, responsabilidad_id=responsabilidad.id, activa=True)
        .all()
    )
    if not filas:
        return {None}
    return {fila.area_id for fila in filas}


def _en_area(areas: set[str | None], area_id: str | None) -> bool:
    if None in areas:
        return True
    return area_id in areas


def _es_censo(identificador: str | None) -> bool:
    return bool(identificador and identificador.startswith("PAC-C-"))


def _identificador(db, episodio: Episodio) -> str:
    paciente = db.get(Paciente, episodio.paciente_id)
    return paciente.identificador if paciente is not None else ""


def _caso_abierto(db, hospital_id: str) -> Episodio | None:
    return (
        db.query(Episodio)
        .join(Paciente, Paciente.id == Episodio.paciente_id)
        .filter(
            Episodio.hospital_id == hospital_id,
            Episodio.estado != "cerrado",
            ~Paciente.identificador.like("PAC-C-%"),
        )
        .order_by(Episodio.abierto_en.desc())
        .first()
    )


def _identificador_demo(db, hospital_id: str) -> str:
    n = 1
    while n < 100:
        codigo = f"PAC-DEMO-{n:03d}"
        paciente = db.query(Paciente).filter_by(hospital_id=hospital_id, identificador=codigo).one_or_none()
        if paciente is None:
            return codigo
        abierto = (
            db.query(Episodio)
            .filter(Episodio.paciente_id == paciente.id, Episodio.estado != "cerrado")
            .first()
        )
        if abierto is None:
            return codigo
        n += 1
    return f"PAC-DEMO-{n:03d}"


def _nombres_hechos(db, episodio_id: str, tipo: str) -> set[str]:
    hechos = set()
    for evento in db.query(Evento).filter_by(episodio_id=episodio_id, tipo=tipo, resultado="aplicado"):
        nombre = ((evento.carga or {}).get("nombre") or "").strip()
        if nombre:
            hechos.add(nombre)
    return hechos


def _cama_de_limpieza(db, hospital_id: str) -> str | None:
    episodio = (
        db.query(Episodio)
        .join(Paciente, Paciente.id == Episodio.paciente_id)
        .filter(
            Episodio.hospital_id == hospital_id,
            Episodio.estado == "cerrado",
            Episodio.cama_id.isnot(None),
            ~Paciente.identificador.like("PAC-C-%"),
        )
        .order_by(Episodio.cerrado_en.desc())
        .first()
    )
    if episodio is None or episodio.cama_id is None:
        return None
    gemelo = db.get(GemeloEstado, episodio.cama_id)
    if gemelo is not None and gemelo.estado in {"pendiente_limpieza", "en_limpieza"}:
        return episodio.cama_id
    return None


def _cama_libre(db, episodio: Episodio):
    return (
        db.query(Recurso)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(
            Recurso.hospital_id == episodio.hospital_id,
            Recurso.tipo == "cama",
            Recurso.activa.is_(True),
            Recurso.es_contingencia.is_(False),
            Recurso.tipo_cama == episodio.tipo_cama,
            Recurso.area_id == episodio.area_id,
            GemeloEstado.estado == "disponible",
        )
        .order_by(Recurso.codigo)
        .first()
    )


def listar_acciones(db, reloj, persona: Persona, dispositivo: EstacionDispositivo) -> tuple[list[AccionNumerada], int]:
    ahora = reloj.ahora()
    responsabilidades = {fila.accion: fila for fila in _responsabilidades(db, persona, ahora)}
    borradores: list[tuple[int, AccionNumerada]] = []

    def agregar(prioridad: int, accion: str, titulo: str, recurso_id=None, episodio_id=None, datos: dict | None = None):
        meta = responsabilidades.get(accion)
        if meta is None:
            return
        exige_rostro = bool(meta.rostro_si_camara and dispositivo.reconocimiento_facial and persona.consentimiento_rostro)
        borradores.append(
            (
                prioridad,
                AccionNumerada(
                    numero=0,
                    accion=accion,
                    titulo=titulo,
                    recurso_id=recurso_id,
                    episodio_id=episodio_id,
                    critica=meta.critica,
                    exige_rfid=meta.exige_rfid,
                    exige_rostro=exige_rostro,
                    datos=dict(datos or {}),
                ),
            )
        )

    def cubre(accion: str, area_id: str | None) -> bool:
        if accion not in responsabilidades:
            return False
        return _en_area(_areas_de(db, persona, accion), area_id)

    caso = _caso_abierto(db, persona.hospital_id)
    cama_limpia = _cama_de_limpieza(db, persona.hospital_id)
    if caso is None and cubre("registrar_llegada", dispositivo.area_id):
        agregar(
            0,
            "registrar_llegada",
            f"Registrar llegada de {DEMO_ALIAS}",
            datos={
                "alias": DEMO_ALIAS,
                "identificador": _identificador_demo(db, persona.hospital_id),
                "servicio": DEMO_SERVICIO,
                "motivo_operativo": DEMO_MOTIVO,
            },
        )
    elif caso is not None:
        paciente = db.get(Paciente, caso.paciente_id)
        if caso.estado == "en_porteria" and paciente is not None and cubre("registrar_paciente", caso.area_id):
            agregar(
                0,
                "registrar_paciente",
                f"Registrar a {caso.alias_paciente} en admisiones",
                episodio_id=caso.id,
                datos={
                    "alias": paciente.alias,
                    "identificador": paciente.identificador,
                    "servicio": caso.servicio or DEMO_SERVICIO,
                    "motivo_operativo": caso.motivo_operativo or DEMO_MOTIVO,
                    "episodio_id": caso.id,
                },
            )
        elif caso.estado == "en_valoracion" and cubre("avalar_hospitalizacion", caso.area_id):
            agregar(0, "avalar_hospitalizacion", f"Avalar hospitalización de {caso.alias_paciente}", episodio_id=caso.id)
        elif caso.estado == "esperando_cama" and cubre("asignar_cama", caso.area_id):
            cama = _cama_libre(db, caso)
            if cama is not None:
                agregar(0, "asignar_cama", f"Reservar {cama.codigo} para {caso.alias_paciente}", cama.id, caso.id)
        elif caso.estado == "reservado" and caso.cama_id and cubre("confirmar_atencion", caso.area_id):
            cama = db.get(Recurso, caso.cama_id)
            if cama is not None:
                agregar(
                    0,
                    "confirmar_atencion",
                    f"Confirmar llegada de {caso.alias_paciente} en {cama.codigo}",
                    cama.id,
                    caso.id,
                )
        elif caso.estado == "hospitalizado":
            if cubre("registrar_tratamiento", caso.area_id):
                hechos = _nombres_hechos(db, caso.id, "registrar_tratamiento")
                for nombre, detalle in TRATAMIENTOS_CASO:
                    if nombre in hechos:
                        continue
                    agregar(
                        0,
                        "registrar_tratamiento",
                        f"{nombre} de {caso.alias_paciente}",
                        caso.cama_id,
                        caso.id,
                        {"nombre": nombre, "detalle": detalle},
                    )
            if cubre("registrar_procedimiento", caso.area_id):
                nombre, detalle = PROCEDIMIENTO_CASO
                if nombre not in _nombres_hechos(db, caso.id, "registrar_procedimiento"):
                    agregar(
                        0,
                        "registrar_procedimiento",
                        f"{nombre} de {caso.alias_paciente}",
                        caso.cama_id,
                        caso.id,
                        {"nombre": nombre, "detalle": detalle},
                    )
            if caso.alta_indicada_en is None and cubre("registrar_alta_medica", caso.area_id):
                agregar(
                    0,
                    "registrar_alta_medica",
                    f"Registrar alta médica de {caso.alias_paciente}",
                    caso.cama_id,
                    caso.id,
                )
            if caso.cama_id and cubre("registrar_egreso", caso.area_id):
                cama = db.get(Recurso, caso.cama_id)
                if cama is not None:
                    agregar(
                        0,
                        "registrar_egreso",
                        f"Registrar egreso de {caso.alias_paciente} en {cama.codigo}",
                        cama.id,
                        caso.id,
                    )

    if "iniciar_cirugia" in responsabilidades or "cerrar_cirugia" in responsabilidades:
        programas = (
            db.query(ProgramacionCirugia)
            .filter(
                ProgramacionCirugia.hospital_id == persona.hospital_id,
                ProgramacionCirugia.cirujano_id == persona.id,
                ProgramacionCirugia.estado.in_(["programada", "en_curso"]),
            )
            .all()
        )
        for programa in programas:
            quirofano = db.get(Recurso, programa.quirofano_id)
            if programa.estado == "programada":
                agregar(-1, "iniciar_cirugia", f"Iniciar cirugía en {quirofano.codigo}", quirofano.id, programa.episodio_id)
            else:
                agregar(-1, "cerrar_cirugia", f"Cerrar cirugía en {quirofano.codigo}", quirofano.id, programa.episodio_id)

    if "confirmar_anestesia" in responsabilidades or "iniciar_anestesia" in responsabilidades or "cerrar_anestesia" in responsabilidades:
        programas = (
            db.query(ProgramacionCirugia)
            .filter(
                ProgramacionCirugia.hospital_id == persona.hospital_id,
                ProgramacionCirugia.anestesiologo_id == persona.id,
                ProgramacionCirugia.estado.in_(["programada", "en_curso"]),
            )
            .all()
        )
        for programa in programas:
            quirofano = db.get(Recurso, programa.quirofano_id)
            if programa.estado == "programada":
                agregar(1, "confirmar_anestesia", f"Confirmar anestesia en {quirofano.codigo}", quirofano.id, programa.episodio_id)
            else:
                agregar(1, "iniciar_anestesia", f"Iniciar participación en {quirofano.codigo}", quirofano.id, programa.episodio_id)
                agregar(1, "cerrar_anestesia", f"Cerrar participación en {quirofano.codigo}", quirofano.id, programa.episodio_id)

    if "confirmar_atencion" in responsabilidades:
        areas = _areas_de(db, persona, "confirmar_atencion")
        filas = (
            db.query(Recurso, GemeloEstado)
            .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
            .filter(Recurso.hospital_id == persona.hospital_id, Recurso.tipo == "cama", GemeloEstado.estado == "reservada")
            .all()
        )
        for recurso, gemelo in filas:
            if not _en_area(areas, recurso.area_id):
                continue
            if caso is not None and gemelo.episodio_id == caso.id:
                continue
            agregar(2, "confirmar_atencion", f"Confirmar llegada en {recurso.codigo}", recurso.id, gemelo.episodio_id)

    if "iniciar_limpieza" in responsabilidades or "cerrar_limpieza" in responsabilidades:
        areas_ini = _areas_de(db, persona, "iniciar_limpieza") if "iniciar_limpieza" in responsabilidades else set()
        areas_fin = _areas_de(db, persona, "cerrar_limpieza") if "cerrar_limpieza" in responsabilidades else set()
        filas = (
            db.query(Recurso, GemeloEstado)
            .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
            .filter(
                Recurso.hospital_id == persona.hospital_id,
                Recurso.tipo.in_(["cama", "quirofano"]),
                GemeloEstado.estado.in_(["pendiente_limpieza", "en_limpieza", "en_recuperacion"]),
            )
            .all()
        )
        filas.sort(key=lambda par: (-int((par[1].detalle or {}).get("prioridad") or 0), par[0].codigo))
        for recurso, gemelo in filas:
            delante = recurso.id == cama_limpia
            if gemelo.estado == "pendiente_limpieza" and _en_area(areas_ini, recurso.area_id):
                agregar(0 if delante else 3, "iniciar_limpieza", f"Iniciar limpieza de {recurso.codigo}", recurso.id, gemelo.episodio_id)
            elif gemelo.estado in {"en_limpieza", "en_recuperacion"} and _en_area(areas_ini, recurso.area_id):
                agregar(0 if delante else 3, "iniciar_limpieza", f"Tomar limpieza de {recurso.codigo}", recurso.id, gemelo.episodio_id)
            if gemelo.estado == "en_limpieza" and _en_area(areas_fin, recurso.area_id):
                agregar(0 if delante else 4, "cerrar_limpieza", f"Cerrar limpieza de {recurso.codigo}", recurso.id, gemelo.episodio_id)

    if "avalar_hospitalizacion" in responsabilidades:
        areas = _areas_de(db, persona, "avalar_hospitalizacion")
        episodios = (
            db.query(Episodio)
            .filter_by(hospital_id=persona.hospital_id, estado="en_valoracion")
            .limit(8)
            .all()
        )
        for episodio in episodios:
            if caso is not None and episodio.id == caso.id:
                continue
            if not _en_area(areas, episodio.area_id):
                continue
            agregar(5, "avalar_hospitalizacion", f"Avalar hospitalización de {episodio.alias_paciente}", None, episodio.id)

    if "registrar_tratamiento" in responsabilidades or "registrar_procedimiento" in responsabilidades:
        episodios = (
            db.query(Episodio)
            .filter_by(hospital_id=persona.hospital_id, estado="hospitalizado")
            .order_by(Episodio.abierto_en.desc())
            .limit(12)
            .all()
        )
        if "registrar_tratamiento" in responsabilidades:
            areas = _areas_de(db, persona, "registrar_tratamiento")
            for episodio in episodios:
                if caso is not None and (episodio.id == caso.id or _es_censo(_identificador(db, episodio))):
                    continue
                if not _en_area(areas, episodio.area_id):
                    continue
                agregar(
                    2,
                    "registrar_tratamiento",
                    f"Registrar tratamiento de {episodio.alias_paciente}",
                    episodio.cama_id,
                    episodio.id,
                    {"nombre": f"Registrar tratamiento de {episodio.alias_paciente}", "detalle": ""},
                )
        if "registrar_procedimiento" in responsabilidades:
            areas = _areas_de(db, persona, "registrar_procedimiento")
            for episodio in episodios:
                if caso is not None and (episodio.id == caso.id or _es_censo(_identificador(db, episodio))):
                    continue
                if not _en_area(areas, episodio.area_id):
                    continue
                agregar(
                    2,
                    "registrar_procedimiento",
                    f"Registrar procedimiento de {episodio.alias_paciente}",
                    episodio.cama_id,
                    episodio.id,
                    {"nombre": f"Registrar procedimiento de {episodio.alias_paciente}", "detalle": ""},
                )

    if "registrar_egreso" in responsabilidades and dispositivo.area_id:
        areas = _areas_de(db, persona, "registrar_egreso")
        filas = (
            db.query(Recurso, GemeloEstado)
            .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
            .filter(Recurso.hospital_id == persona.hospital_id, Recurso.tipo == "cama", GemeloEstado.estado == "ocupada")
            .order_by(Recurso.codigo)
            .limit(4)
            .all()
        )
        for recurso, gemelo in filas:
            if caso is not None and recurso.id == caso.cama_id:
                continue
            if not _en_area(areas, recurso.area_id):
                continue
            agregar(7, "registrar_egreso", f"Registrar egreso de {recurso.codigo}", recurso.id, gemelo.episodio_id)
    if "iniciar_mantenimiento" in responsabilidades:
        agregar(8, "iniciar_mantenimiento", "Iniciar mantenimiento")
    if "consultar_cupo" in responsabilidades:
        agregar(9, "consultar_cupo", "Consultar cupo de la sede")

    borradores.sort(key=lambda item: item[0])
    acciones = [item[1] for item in borradores]
    visibles = acciones[:8]
    for indice, accion in enumerate(visibles, start=1):
        accion.numero = indice
    return visibles, max(0, len(acciones) - len(visibles))


def identificar(db, reloj, senal: SenalEstacion) -> SesionEstacion:
    dispositivo = db.get(EstacionDispositivo, senal.dispositivo_id)
    if dispositivo is None or dispositivo.hospital_id != senal.hospital_id:
        raise ErrorOperativo("La estación no está configurada.", "estacion")
    persona = None
    for credencial in db.query(Credencial).filter_by(tipo=senal.tipo):
        if coincide(senal.valor, credencial.huella):
            persona = db.get(Persona, credencial.persona_id)
            break
    if persona is None or persona.hospital_id != senal.hospital_id or not persona.activa or persona.es_sistema:
        raise ErrorOperativo("No se reconoció una credencial vigente.", "identidad")
    if senal.tipo == "rostro" and not persona.consentimiento_rostro:
        raise ErrorOperativo("Esta persona no autorizó el reconocimiento facial.", "identidad")
    acciones, resto = listar_acciones(db, reloj, persona, dispositivo)
    from medihelp.institucion.servicio import posee

    pase, expira = emitir_pase(persona.id, dispositivo.id, reloj.ahora())
    area = db.get(Area, persona.area_id) if persona.area_id else None
    aviso = None
    if dispositivo.area_id and persona.area_id and dispositivo.area_id != persona.area_id:
        aviso = "La estación no es la del área habitual de esta persona."
    return SesionEstacion(
        persona_id=persona.id,
        nombre=persona.nombre,
        cargo=persona.cargo,
        area=area.nombre if area else None,
        dispositivo_id=dispositivo.id,
        dispositivo_nombre=dispositivo.nombre,
        pase=pase,
        pase_expira=expira,
        acciones=acciones,
        acciones_fuera_de_lista=resto,
        aviso_ubicacion=aviso,
        puede_administrar=posee(db, persona.id, "administrar_config", reloj.ahora()),
    )


def resolver_gesto(numero: int | None, total: int) -> int | None:
    if numero is None or total <= 0:
        return None
    if 1 <= numero <= total:
        return numero
    return None
