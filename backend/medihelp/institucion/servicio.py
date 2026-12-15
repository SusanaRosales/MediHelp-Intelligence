from __future__ import annotations

from datetime import timedelta

from medihelp.contratos import SolicitudAccion
from medihelp.credenciales import huella
from medihelp.errores import ErrorOperativo
from medihelp.identidad.servicio import evaluar
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import (
    Area,
    AsignacionResponsabilidad,
    BitacoraConfig,
    Conector,
    Credencial,
    Delegacion,
    Hospital,
    Persona,
    Recurso,
    Responsabilidad,
)
from medihelp.nucleo.modelos import Evento, GemeloEstado
from medihelp.nucleo.motor import foto_de
from medihelp.recorrido.modelos import ParametroRecorrido


def _bitacora(db, reloj, hospital_id: str, autor: Persona | None, entidad: str, entidad_id: str, anterior, nuevo) -> None:
    db.add(
        BitacoraConfig(
            id=nuevo_id(),
            hospital_id=hospital_id,
            autor_id=autor.id if autor else None,
            autor_nombre=autor.nombre if autor else "Sistema",
            ocurrido_en=reloj.ahora(),
            entidad=entidad,
            entidad_id=entidad_id,
            anterior=anterior,
            nuevo=nuevo,
        )
    )


def posee(db, persona_id: str, accion: str, ahora) -> bool:
    persona = db.get(Persona, persona_id)
    if persona is None:
        return False
    responsabilidad = (
        db.query(Responsabilidad)
        .filter_by(hospital_id=persona.hospital_id, accion=accion, activa=True)
        .one_or_none()
    )
    if responsabilidad is None:
        return False
    filas = (
        db.query(AsignacionResponsabilidad)
        .filter_by(persona_id=persona_id, responsabilidad_id=responsabilidad.id, activa=True)
        .all()
    )
    for fila in filas:
        if fila.vigencia_inicio and ahora < fila.vigencia_inicio:
            continue
        if fila.vigencia_fin and ahora > fila.vigencia_fin:
            continue
        return True
    return False


def exigir_administracion(db, reloj, hospital_id: str, persona_id: str) -> Persona:
    persona = db.get(Persona, persona_id)
    if persona is None or persona.hospital_id != hospital_id:
        raise ErrorOperativo("La persona no pertenece a esta institución.", "permiso")
    permiso = evaluar(
        db, reloj,
        SolicitudAccion(
            solicitud_id=nuevo_id(),
            hospital_id=hospital_id,
            persona_id=persona_id,
            accion="administrar_config",
            confirmada=True,
            fuente="torre",
        ),
    )
    if not permiso.permitido:
        raise ErrorOperativo(permiso.motivo or "Sin permiso de administración.", "permiso")
    return persona


def _persona_humana(db, hospital_id: str, persona_id: str) -> Persona:
    persona = db.get(Persona, persona_id)
    if persona is None or persona.hospital_id != hospital_id or persona.es_sistema:
        raise ErrorOperativo("No se encontró a la persona.")
    return persona


def _credencial_libre(db, tipo: str, valor: str, excepto: str | None = None) -> None:
    marca = huella(valor)
    for credencial in db.query(Credencial).filter_by(tipo=tipo):
        if credencial.huella == marca and credencial.persona_id != excepto:
            raise ErrorOperativo("Esa credencial ya pertenece a otra persona.")


def _recurso_personal(db, persona: Persona) -> Recurso | None:
    return (
        db.query(Recurso)
        .filter_by(hospital_id=persona.hospital_id, persona_id=persona.id, tipo="personal")
        .one_or_none()
    )


def _anotar_estado_personal(db, reloj, actor: Persona, persona: Persona, estado_nuevo: str, tipo: str) -> None:
    recurso = _recurso_personal(db, persona)
    if recurso is None:
        return
    gemelo = db.get(GemeloEstado, recurso.id)
    if gemelo is None or gemelo.estado == estado_nuevo:
        return
    anterior = gemelo.estado
    gemelo.estado = estado_nuevo
    gemelo.version += 1
    gemelo.actualizado_en = reloj.ahora()
    db.add(
        Evento(
            id=nuevo_id(),
            solicitud_id=nuevo_id(),
            hospital_id=persona.hospital_id,
            tipo=tipo,
            ocurrido_en=reloj.ahora(),
            autor_tipo="persona",
            autor_id=actor.id,
            autor_nombre=actor.nombre,
            recurso_id=recurso.id,
            episodio_id=None,
            estado_anterior=anterior,
            estado_nuevo=estado_nuevo,
            fuente="torre",
            resultado="aplicado",
            dispositivo_id="torre-muro",
            carga={"foto": foto_de(gemelo)},
            version_gemelo=gemelo.version,
            motivo=None,
        )
    )


def crear_persona(db, reloj, hospital_id: str, actor_id: str, datos: dict) -> dict:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    nombre = (datos.get("nombre") or "").strip()
    cargo = (datos.get("cargo") or "").strip()
    identificacion = (datos.get("identificacion") or "").strip()
    rfid = (datos.get("rfid") or "").strip()
    if not nombre or not cargo or not identificacion or not rfid:
        raise ErrorOperativo("Hacen falta nombre, cargo, identificación y credencial RFID.")
    repetida = (
        db.query(Persona)
        .filter_by(hospital_id=hospital_id, identificacion=identificacion)
        .one_or_none()
    )
    if repetida is not None:
        raise ErrorOperativo("Ya hay una persona con esa identificación.")
    _credencial_libre(db, "rfid", rfid)
    area_id = datos.get("area_id") or None
    if area_id and db.get(Area, area_id) is None:
        raise ErrorOperativo("El área no existe.")
    persona = Persona(
        id=nuevo_id(),
        hospital_id=hospital_id,
        nombre=nombre,
        cargo=cargo,
        especialidad=(datos.get("especialidad") or "").strip(),
        area_id=area_id,
        turno=datos.get("turno") or "manana",
        identificacion=identificacion,
        activa=True,
        es_sistema=False,
        consentimiento_rostro=bool(datos.get("consentimiento_rostro")),
    )
    db.add(persona)
    db.flush()
    db.add(Credencial(id=nuevo_id(), persona_id=persona.id, tipo="rfid", huella=huella(rfid)))
    clave = (datos.get("clave") or rfid).strip()
    db.add(Credencial(id=nuevo_id(), persona_id=persona.id, tipo="clave", huella=huella(clave)))
    recurso = Recurso(
        id=f"rec-{persona.id}",
        hospital_id=hospital_id,
        tipo="personal",
        codigo=identificacion,
        nombre=nombre,
        area_id=area_id,
        habitacion_id=None,
        tipo_cama=None,
        es_contingencia=False,
        contingencia_abierta=False,
        activa=True,
        persona_id=persona.id,
    )
    db.add(recurso)
    db.flush()
    gemelo = GemeloEstado(
        recurso_id=recurso.id,
        hospital_id=hospital_id,
        estado="disponible",
        version=1,
        episodio_id=None,
        alias_paciente=None,
        responsable_id=None,
        ocupada_desde=None,
        disponible_estimada=None,
        actualizado_en=reloj.ahora(),
        detalle={},
    )
    db.add(gemelo)
    db.flush()
    db.add(
        Evento(
            id=nuevo_id(),
            solicitud_id=f"genesis-{recurso.id}",
            hospital_id=hospital_id,
            tipo="alta_recurso",
            ocurrido_en=reloj.ahora(),
            autor_tipo="persona",
            autor_id=actor.id,
            autor_nombre=actor.nombre,
            recurso_id=recurso.id,
            episodio_id=None,
            estado_anterior=None,
            estado_nuevo="disponible",
            fuente="torre",
            resultado="aplicado",
            dispositivo_id="torre-muro",
            carga={"foto": foto_de(gemelo)},
            version_gemelo=1,
            motivo=None,
        )
    )
    for accion in datos.get("responsabilidades") or []:
        asignar_responsabilidad(db, reloj, hospital_id, actor_id, persona.id, accion, area_id, None)
    _bitacora(db, reloj, hospital_id, actor, "persona", persona.id, None, {
        "nombre": nombre, "cargo": cargo, "identificacion": identificacion, "area_id": area_id,
    })
    db.flush()
    return {"id": persona.id, "nombre": persona.nombre, "rfid": rfid, "recurso_id": recurso.id}


def actualizar_persona(db, reloj, hospital_id: str, actor_id: str, persona_id: str, datos: dict) -> Persona:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    persona = _persona_humana(db, hospital_id, persona_id)
    anterior = {
        "nombre": persona.nombre,
        "cargo": persona.cargo,
        "especialidad": persona.especialidad,
        "area_id": persona.area_id,
        "turno": persona.turno,
        "identificacion": persona.identificacion,
    }
    if datos.get("nombre"):
        persona.nombre = datos["nombre"].strip()
    if datos.get("cargo"):
        persona.cargo = datos["cargo"].strip()
    if "especialidad" in datos:
        persona.especialidad = (datos.get("especialidad") or "").strip()
    if "area_id" in datos:
        area_id = datos.get("area_id") or None
        if area_id and db.get(Area, area_id) is None:
            raise ErrorOperativo("El área no existe.")
        persona.area_id = area_id
    if datos.get("turno"):
        persona.turno = datos["turno"]
    if datos.get("identificacion"):
        nueva = datos["identificacion"].strip()
        otra = db.query(Persona).filter_by(hospital_id=hospital_id, identificacion=nueva).one_or_none()
        if otra is not None and otra.id != persona.id:
            raise ErrorOperativo("Ya hay una persona con esa identificación.")
        persona.identificacion = nueva
    if "consentimiento_rostro" in datos:
        persona.consentimiento_rostro = bool(datos["consentimiento_rostro"])
    rfid = (datos.get("rfid") or "").strip()
    if rfid:
        _credencial_libre(db, "rfid", rfid, persona.id)
        credencial = db.query(Credencial).filter_by(persona_id=persona.id, tipo="rfid").one_or_none()
        if credencial is None:
            db.add(Credencial(id=nuevo_id(), persona_id=persona.id, tipo="rfid", huella=huella(rfid)))
        else:
            credencial.huella = huella(rfid)
    recurso = _recurso_personal(db, persona)
    if recurso is not None:
        recurso.nombre = persona.nombre
        recurso.codigo = persona.nombre
        recurso.area_id = persona.area_id
    _bitacora(db, reloj, hospital_id, actor, "persona", persona.id, anterior, {
        "nombre": persona.nombre,
        "cargo": persona.cargo,
        "especialidad": persona.especialidad,
        "area_id": persona.area_id,
        "turno": persona.turno,
        "identificacion": persona.identificacion,
    })
    db.flush()
    return persona


def asignar_responsabilidad(
    db, reloj, hospital_id: str, actor_id: str, persona_id: str, accion: str,
    area_id: str | None = None, turno: str | None = None,
) -> tuple[AsignacionResponsabilidad, bool]:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    persona = _persona_humana(db, hospital_id, persona_id)
    responsabilidad = (
        db.query(Responsabilidad)
        .filter_by(hospital_id=hospital_id, accion=accion, activa=True)
        .one_or_none()
    )
    if responsabilidad is None:
        raise ErrorOperativo("Esa responsabilidad no está en el catálogo.")
    if area_id and db.get(Area, area_id) is None:
        raise ErrorOperativo("El área no existe.")
    existente = (
        db.query(AsignacionResponsabilidad)
        .filter_by(
            persona_id=persona.id,
            responsabilidad_id=responsabilidad.id,
            area_id=area_id,
            turno=turno,
            activa=True,
        )
        .one_or_none()
    )
    if existente is not None:
        return existente, False
    fila = AsignacionResponsabilidad(
        id=nuevo_id(),
        hospital_id=hospital_id,
        persona_id=persona.id,
        responsabilidad_id=responsabilidad.id,
        area_id=area_id,
        turno=turno,
        tipo_recurso=None,
        vigencia_inicio=None,
        vigencia_fin=None,
        activa=True,
    )
    db.add(fila)
    _bitacora(db, reloj, hospital_id, actor, "asignacion", fila.id, None, {
        "persona_id": persona.id, "accion": accion, "area_id": area_id, "turno": turno,
    })
    db.flush()
    return fila, True


def retirar_asignacion(db, reloj, hospital_id: str, actor_id: str, asignacion_id: str) -> AsignacionResponsabilidad:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    fila = db.get(AsignacionResponsabilidad, asignacion_id)
    if fila is None or fila.hospital_id != hospital_id:
        raise ErrorOperativo("No se encontró la asignación.")
    fila.activa = False
    _bitacora(db, reloj, hospital_id, actor, "asignacion", fila.id, {"activa": True}, {"activa": False})
    db.flush()
    return fila


def desactivar_persona(db, reloj, hospital_id: str, actor_id: str, persona_id: str, activa: bool) -> Persona:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    persona = db.get(Persona, persona_id)
    if persona is None or persona.hospital_id != hospital_id:
        raise ErrorOperativo("No se encontró a la persona.")
    anterior = persona.activa
    persona.activa = activa
    _anotar_estado_personal(db, reloj, actor, persona, "disponible" if activa else "no_disponible", "reactivacion" if activa else "baja_personal")
    _bitacora(db, reloj, hospital_id, actor, "persona", persona.id, {"activa": anterior}, {"activa": activa})
    db.flush()
    return persona


def delegar(
    db, reloj, hospital_id: str, delegante_id: str, delegado_id: str, accion: str,
    horas: int | None, motivo: str, area_id: str | None = None,
) -> Delegacion:
    ahora = reloj.ahora()
    delegante = db.get(Persona, delegante_id)
    delegado = db.get(Persona, delegado_id)
    if delegante is None or delegado is None:
        raise ErrorOperativo("Hay que indicar quién delega y quién recibe.")
    if not posee(db, delegante_id, accion, ahora):
        raise ErrorOperativo("No se puede delegar una responsabilidad que no se tiene.")
    responsabilidad = db.query(Responsabilidad).filter_by(hospital_id=hospital_id, accion=accion).one()
    fila = Delegacion(
        id=nuevo_id(),
        hospital_id=hospital_id,
        delegante_id=delegante_id,
        delegado_id=delegado_id,
        responsabilidad_id=responsabilidad.id,
        area_id=area_id,
        tipo_recurso=None,
        inicio=ahora,
        vencimiento=ahora + timedelta(hours=horas) if horas else None,
        motivo=motivo,
        estado="vigente",
    )
    db.add(fila)
    _bitacora(
        db, reloj, hospital_id, delegante, "delegacion", fila.id, None,
        {"delegado_id": delegado_id, "accion": accion, "motivo": motivo},
    )
    db.flush()
    return fila


def revocar(db, reloj, hospital_id: str, actor_id: str, delegacion_id: str) -> Delegacion:
    actor = db.get(Persona, actor_id)
    fila = db.get(Delegacion, delegacion_id)
    if fila is None or fila.hospital_id != hospital_id:
        raise ErrorOperativo("No se encontró la delegación.")
    if actor_id not in {fila.delegante_id} and not posee(db, actor_id, "administrar_config", reloj.ahora()):
        raise ErrorOperativo("Solo quien delegó, o administración, puede revocar.")
    fila.estado = "revocada"
    _bitacora(db, reloj, hospital_id, actor, "delegacion", fila.id, {"estado": "vigente"}, {"estado": "revocada"})
    db.flush()
    return fila


def actualizar_meta(db, reloj, hospital_id: str, actor_id: str, valores: dict) -> Hospital:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    hospital = db.get(Hospital, hospital_id)
    anterior = {
        "meta_ocupacion": hospital.meta_ocupacion,
        "banda_baja": hospital.banda_baja,
        "banda_alta": hospital.banda_alta,
        "aviso_saturacion": hospital.aviso_saturacion,
    }
    for campo in anterior:
        if campo in valores and valores[campo] is not None:
            setattr(hospital, campo, float(valores[campo]))
    _bitacora(db, reloj, hospital_id, actor, "meta", hospital.id, anterior, {
        "meta_ocupacion": hospital.meta_ocupacion,
        "banda_baja": hospital.banda_baja,
        "banda_alta": hospital.banda_alta,
        "aviso_saturacion": hospital.aviso_saturacion,
    })
    db.flush()
    return hospital


def cambiar_conector(db, reloj, hospital_id: str, actor_id: str, tipo: str, estado: str) -> Conector:
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    conector = db.query(Conector).filter_by(hospital_id=hospital_id, tipo=tipo).one_or_none()
    if conector is None:
        raise ErrorOperativo("No se encontró el conector.")
    anterior = conector.estado
    conector.estado = estado
    if estado == "detenido":
        conector.ultimo_error = None
    _bitacora(db, reloj, hospital_id, actor, "conector", conector.id, {"estado": anterior}, {"estado": estado})
    db.flush()
    return conector


def configurar_accion(
    db, reloj, hospital_id: str, actor_id: str, accion: str,
    critica: bool | None = None, exige_rfid: bool | None = None,
) -> Responsabilidad:
    """Criticidad y confirmación RFID por acción. RFID es opcional: la institución lo enciende o lo apaga."""
    actor = exigir_administracion(db, reloj, hospital_id, actor_id)
    fila = db.query(Responsabilidad).filter_by(hospital_id=hospital_id, accion=accion).one_or_none()
    if fila is None:
        raise ErrorOperativo("Esa acción no está configurada en la institución.")
    anterior = {"critica": fila.critica, "exige_rfid": fila.exige_rfid}
    if critica is not None:
        fila.critica = bool(critica)
    if exige_rfid is not None:
        fila.exige_rfid = bool(exige_rfid)
    _bitacora(db, reloj, hospital_id, actor, "accion", fila.id, anterior, {"critica": fila.critica, "exige_rfid": fila.exige_rfid})
    db.flush()
    return fila


def configurar_parametro(db, reloj, hospital_id: str, actor_id: str, codigo: str, minutos: int) -> ParametroRecorrido:
    """Umbral del recorrido (margen de inicio de cirugía, alta sin salida). Queda en la bitácora."""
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


ADMINISTRADORES = (
    ("p-dev-ascendra", "dev-Ascendra", "CC-DEV-ASC", "dev-Ascendra"),
    ("p-dev-paez", "dev-Paez", "CC-DEV-PAE", "dev-Paez"),
    ("p-dev-rosales", "dev-Rosales", "CC-DEV-ROS", "dev-Rosales"),
)


def asegurar_administradores(db, reloj) -> None:
    """Deja el alta, la baja y la gestión en dev-Ascendra, dev-Paez y dev-Rosales."""
    from medihelp.institucion.semilla import HOSPITAL_ID

    if db.get(Hospital, HOSPITAL_ID) is None:
        return
    admin = db.query(Responsabilidad).filter_by(hospital_id=HOSPITAL_ID, accion="administrar_config").one_or_none()
    simulacion = db.query(Responsabilidad).filter_by(hospital_id=HOSPITAL_ID, accion="operar_simulacion").one_or_none()
    if admin is None:
        return
    for fila in db.query(AsignacionResponsabilidad).filter_by(persona_id="p-ruiz", responsabilidad_id=admin.id, activa=True):
        fila.activa = False
    for persona_id, nombre, identificacion, rfid in ADMINISTRADORES:
        persona = db.get(Persona, persona_id)
        if persona is None:
            persona = Persona(
                id=persona_id,
                hospital_id=HOSPITAL_ID,
                nombre=nombre,
                cargo="Administración de personal",
                especialidad="plataforma",
                area_id=None,
                turno="manana",
                identificacion=identificacion,
                activa=True,
                es_sistema=False,
                consentimiento_rostro=False,
            )
            db.add(persona)
            db.flush()
            db.add(Credencial(id=nuevo_id(), persona_id=persona.id, tipo="rfid", huella=huella(rfid)))
            db.add(Credencial(id=nuevo_id(), persona_id=persona.id, tipo="clave", huella=huella(rfid)))
            recurso = Recurso(
                id=f"rec-{persona.id}",
                hospital_id=HOSPITAL_ID,
                tipo="personal",
                codigo=identificacion,
                nombre=nombre,
                area_id=None,
                habitacion_id=None,
                tipo_cama=None,
                es_contingencia=False,
                contingencia_abierta=False,
                activa=True,
                persona_id=persona.id,
            )
            db.add(recurso)
            db.flush()
            gemelo = GemeloEstado(
                recurso_id=recurso.id,
                hospital_id=HOSPITAL_ID,
                estado="disponible",
                version=1,
                episodio_id=None,
                alias_paciente=None,
                responsable_id=None,
                ocupada_desde=None,
                disponible_estimada=None,
                actualizado_en=reloj.ahora(),
                detalle={},
            )
            db.add(gemelo)
            db.flush()
            db.add(
                Evento(
                    id=nuevo_id(),
                    solicitud_id=f"genesis-{recurso.id}",
                    hospital_id=HOSPITAL_ID,
                    tipo="alta_recurso",
                    ocurrido_en=reloj.ahora(),
                    autor_tipo="persona",
                    autor_id=persona.id,
                    autor_nombre=nombre,
                    recurso_id=recurso.id,
                    episodio_id=None,
                    estado_anterior=None,
                    estado_nuevo="disponible",
                    fuente="torre",
                    resultado="aplicado",
                    dispositivo_id="torre-muro",
                    carga={"foto": foto_de(gemelo)},
                    version_gemelo=1,
                    motivo=None,
                )
            )
        for responsabilidad in (admin, simulacion):
            if responsabilidad is None:
                continue
            vigente = (
                db.query(AsignacionResponsabilidad)
                .filter_by(persona_id=persona_id, responsabilidad_id=responsabilidad.id, activa=True)
                .first()
            )
            if vigente is None:
                db.add(
                    AsignacionResponsabilidad(
                        id=nuevo_id(),
                        hospital_id=HOSPITAL_ID,
                        persona_id=persona_id,
                        responsabilidad_id=responsabilidad.id,
                        area_id=None,
                        turno=None,
                        tipo_recurso=None,
                        vigencia_inicio=None,
                        vigencia_fin=None,
                        activa=True,
                    )
                )
    db.flush()


def panorama(db, hospital_id: str) -> dict:
    hospital = db.get(Hospital, hospital_id)
    areas = [
        {"id": area.id, "codigo": area.codigo, "nombre": area.nombre, "piso": area.piso}
        for area in db.query(Area).filter_by(hospital_id=hospital_id).order_by(Area.piso, Area.nombre)
        if area.codigo != "contingencia"
    ]
    nombres_area = {area["id"]: area["nombre"] for area in areas}
    ocultas = {"ingreso_origen", "incorporar_censo", "equipo_visto", "indicar_alta"}
    catalogo = [
        {"id": fila.id, "codigo": fila.codigo, "accion": fila.accion, "descripcion": fila.descripcion}
        for fila in db.query(Responsabilidad).filter_by(hospital_id=hospital_id, activa=True).order_by(Responsabilidad.descripcion)
        if fila.accion not in ocultas
    ]
    nombres_resp = {fila.id: fila.accion for fila in db.query(Responsabilidad).filter_by(hospital_id=hospital_id)}
    descripciones = {fila.id: fila.descripcion for fila in db.query(Responsabilidad).filter_by(hospital_id=hospital_id)}
    personas = []
    for persona in db.query(Persona).filter_by(hospital_id=hospital_id, es_sistema=False).order_by(Persona.nombre):
        asignaciones = db.query(AsignacionResponsabilidad).filter_by(persona_id=persona.id, activa=True).all()
        personas.append({
            "id": persona.id,
            "nombre": persona.nombre,
            "cargo": persona.cargo,
            "especialidad": persona.especialidad,
            "activa": persona.activa,
            "turno": persona.turno,
            "identificacion": persona.identificacion,
            "area_id": persona.area_id,
            "area": nombres_area.get(persona.area_id or ""),
            "consentimiento_rostro": persona.consentimiento_rostro,
            "responsabilidades": [
                {
                    "id": fila.id,
                    "accion": nombres_resp.get(fila.responsabilidad_id),
                    "descripcion": descripciones.get(fila.responsabilidad_id),
                    "area_id": fila.area_id,
                    "area": nombres_area.get(fila.area_id or ""),
                    "turno": fila.turno,
                }
                for fila in asignaciones
            ],
        })
    nombres = {persona.id: persona.nombre for persona in db.query(Persona).filter_by(hospital_id=hospital_id)}
    delegaciones = [
        {
            "id": fila.id,
            "delegante": nombres.get(fila.delegante_id),
            "delegado_id": fila.delegado_id,
            "delegado": nombres.get(fila.delegado_id),
            "accion": nombres_resp.get(fila.responsabilidad_id),
            "motivo": fila.motivo,
            "vencimiento": fila.vencimiento,
            "estado": fila.estado,
        }
        for fila in db.query(Delegacion).filter_by(hospital_id=hospital_id, estado="vigente").order_by(Delegacion.inicio.desc())
    ]
    conectores = [
        {
            "tipo": conector.tipo,
            "estado": conector.estado,
            "ultimo_hecho_en": conector.ultimo_hecho_en,
            "ultimo_error": conector.ultimo_error,
        }
        for conector in db.query(Conector).filter_by(hospital_id=hospital_id).order_by(Conector.tipo)
    ]
    bitacora = [
        {
            "hora": fila.ocurrido_en,
            "autor": fila.autor_nombre,
            "entidad": fila.entidad,
            "anterior": fila.anterior,
            "nuevo": fila.nuevo,
        }
        for fila in (
            db.query(BitacoraConfig)
            .filter_by(hospital_id=hospital_id)
            .order_by(BitacoraConfig.ocurrido_en.desc())
            .limit(20)
        )
    ]
    return {
        "hospital": hospital.nombre,
        "es_simulacion": hospital.es_simulacion,
        "meta_ocupacion": hospital.meta_ocupacion,
        "banda_baja": hospital.banda_baja,
        "banda_alta": hospital.banda_alta,
        "aviso_saturacion": hospital.aviso_saturacion,
        "piso_holgura": hospital.piso_holgura,
        "areas": areas,
        "catalogo": catalogo,
        "acciones_criticas": [
            {"accion": fila.accion, "critica": fila.critica, "exige_rfid": fila.exige_rfid}
            for fila in db.query(Responsabilidad).filter_by(hospital_id=hospital_id, activa=True).order_by(Responsabilidad.accion)
            if fila.critica or fila.exige_rfid
        ],
        "parametros_recorrido": [
            {"codigo": fila.codigo, "descripcion": fila.descripcion, "minutos": fila.minutos}
            for fila in db.query(ParametroRecorrido).filter_by(hospital_id=hospital_id).order_by(ParametroRecorrido.codigo)
        ],
        "personas": personas,
        "delegaciones": delegaciones,
        "conectores": conectores,
        "bitacora": bitacora,
    }
