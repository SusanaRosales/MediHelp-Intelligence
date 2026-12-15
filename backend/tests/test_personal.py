from medihelp.ciclo import ejecutar
from medihelp.contratos import SenalEstacion, SolicitudAccion
from medihelp.errores import ErrorOperativo
from medihelp.estacion.servicio import identificar
from medihelp.ids import nuevo_id
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.institucion.servicio import asignar_responsabilidad, crear_persona, desactivar_persona, retirar_asignacion
from medihelp.nucleo.modelos import GemeloEstado


def test_el_personal_se_da_de_alta_y_de_baja(plataforma):
    db, reloj, _pub = plataforma
    try:
        crear_persona(db, reloj, HOSPITAL_ID, "p-ramirez", {
            "nombre": "N. Solís", "cargo": "Enfermería", "identificacion": "CC-9001", "rfid": "rfid-solis",
        })
        raise AssertionError("enfermería no administra personal")
    except ErrorOperativo:
        pass
    creada = crear_persona(db, reloj, HOSPITAL_ID, "p-dev-ascendra", {
        "nombre": "N. Solís",
        "cargo": "Enfermería",
        "especialidad": "piso",
        "identificacion": "CC-9001",
        "rfid": "rfid-solis",
        "area_id": "area-medicina",
        "turno": "tarde",
        "responsabilidades": ["confirmar_atencion"],
    })
    gemelo = db.get(GemeloEstado, creada["recurso_id"])
    assert gemelo is not None and gemelo.estado == "disponible"
    sesion = identificar(db, reloj, SenalEstacion(
        hospital_id=HOSPITAL_ID, dispositivo_id="est-aseo-med", tipo="rfid", valor="rfid-solis",
    ))
    assert sesion.nombre == "N. Solís"
    assert sesion.persona_id == creada["id"]
    desactivar_persona(db, reloj, HOSPITAL_ID, "p-dev-ascendra", creada["id"], False)
    assert db.get(GemeloEstado, creada["recurso_id"]).estado == "no_disponible"
    try:
        identificar(db, reloj, SenalEstacion(
            hospital_id=HOSPITAL_ID, dispositivo_id="est-aseo-med", tipo="rfid", valor="rfid-solis",
        ))
        raise AssertionError("una persona de baja no entra")
    except ErrorOperativo:
        pass


def test_la_estacion_no_ofrece_el_alta_de_paciente(plataforma):
    db, reloj, _pub = plataforma
    sesion = identificar(db, reloj, SenalEstacion(
        hospital_id=HOSPITAL_ID, dispositivo_id="est-admisiones", tipo="rfid", valor="rfid-castro",
    ))
    assert sesion.nombre == "L. Castro"
    assert all(accion.accion != "registrar_paciente" for accion in sesion.acciones)
    assert any(accion.accion == "consultar_cupo" for accion in sesion.acciones)


def test_se_puede_quitar_una_responsabilidad(plataforma):
    db, reloj, _pub = plataforma
    from medihelp.institucion.servicio import panorama

    creada = crear_persona(db, reloj, HOSPITAL_ID, "p-dev-ascendra", {
        "nombre": "L. Pardo",
        "cargo": "Limpieza",
        "identificacion": "CC-9002",
        "rfid": "rfid-pardo",
        "area_id": "area-bloque",
        "responsabilidades": ["iniciar_limpieza"],
    })
    vista = panorama(db, HOSPITAL_ID)
    persona = next(fila for fila in vista["personas"] if fila["id"] == creada["id"])
    assert persona["responsabilidades"][0]["accion"] == "iniciar_limpieza"
    retirar_asignacion(db, reloj, HOSPITAL_ID, "p-dev-ascendra", persona["responsabilidades"][0]["id"])
    vista = panorama(db, HOSPITAL_ID)
    persona = next(fila for fila in vista["personas"] if fila["id"] == creada["id"])
    assert persona["responsabilidades"] == []


def _senal(dispositivo: str, valor: str) -> SenalEstacion:
    return SenalEstacion(hospital_id=HOSPITAL_ID, dispositivo_id=dispositivo, tipo="rfid", valor=valor)


def _fila(sesion, accion: str):
    return next(fila for fila in sesion.acciones if fila.accion == accion)


def _aplicar(db, reloj, pub, persona_id: str, dispositivo: str, fila):
    resultado = ejecutar(db, reloj, pub, SolicitudAccion(
        solicitud_id=nuevo_id(),
        hospital_id=HOSPITAL_ID,
        persona_id=persona_id,
        accion=fila.accion,
        fuente="estacion",
        dispositivo_id=dispositivo,
        recurso_id=fila.recurso_id,
        episodio_id=fila.episodio_id,
        confirmada=True,
        datos=dict(fila.datos),
    ))
    assert resultado.resultado == "aplicado", (fila.accion, resultado.motivo)
    return resultado


def test_asignar_responsabilidad_exige_administracion_y_no_duplica(plataforma):
    db, reloj, _pub = plataforma
    try:
        asignar_responsabilidad(db, reloj, HOSPITAL_ID, "p-perez", "p-perez", "consultar_cupo")
        raise AssertionError("un médico no asigna responsabilidades")
    except ErrorOperativo:
        pass
    fila, creada = asignar_responsabilidad(db, reloj, HOSPITAL_ID, "p-dev-ascendra", "p-perez", "consultar_cupo")
    assert creada is True and fila.activa
    otra, de_nuevo = asignar_responsabilidad(db, reloj, HOSPITAL_ID, "p-dev-ascendra", "p-perez", "consultar_cupo")
    assert de_nuevo is False and otra.id == fila.id
    admin = identificar(db, reloj, _senal("torre-muro", "dev-Ascendra"))
    medico = identificar(db, reloj, _senal("est-bloque", "rfid-perez"))
    assert admin.puede_administrar is True
    assert medico.puede_administrar is False


def test_la_estacion_recorre_el_caso_sin_formulario(plataforma):
    db, reloj, pub = plataforma
    rincon = identificar(db, reloj, _senal("est-admisiones", "rfid-rincon"))
    llegada = _fila(rincon, "registrar_llegada")
    assert "Elena Vargas" in llegada.titulo
    assert llegada.datos["alias"] == "Elena Vargas"
    assert llegada.datos["identificador"] == "PAC-DEMO-001"
    assert llegada.datos["servicio"] == "cirugia_general"
    castro = identificar(db, reloj, _senal("est-admisiones", "rfid-castro"))
    assert all(accion.accion != "registrar_paciente" for accion in castro.acciones)

    _aplicar(db, reloj, pub, rincon.persona_id, "est-admisiones", llegada)
    castro = identificar(db, reloj, _senal("est-admisiones", "rfid-castro"))
    registro = _fila(castro, "registrar_paciente")
    assert registro.datos["identificador"] == "PAC-DEMO-001"
    _aplicar(db, reloj, pub, castro.persona_id, "est-admisiones", registro)

    herrera = identificar(db, reloj, _senal("est-piso3", "rfid-herrera"))
    _aplicar(db, reloj, pub, herrera.persona_id, "est-piso3", _fila(herrera, "avalar_hospitalizacion"))
    leon = identificar(db, reloj, _senal("est-piso3", "rfid-leon"))
    reserva = _fila(leon, "asignar_cama")
    assert "Elena Vargas" in reserva.titulo
    _aplicar(db, reloj, pub, leon.persona_id, "est-piso3", reserva)
    ramirez = identificar(db, reloj, _senal("est-piso3", "rfid-ramirez"))
    _aplicar(db, reloj, pub, ramirez.persona_id, "est-piso3", _fila(ramirez, "confirmar_atencion"))

    ramirez = identificar(db, reloj, _senal("est-piso3", "rfid-ramirez"))
    titulos = [accion.titulo for accion in ramirez.acciones]
    assert "Valoración inicial de Elena Vargas" in titulos
    assert "Analgesia de Elena Vargas" in titulos
    assert "Control de signos de Elena Vargas" in titulos
    assert all("Paciente sintético" not in titulo for titulo in titulos)
    assert len(ramirez.acciones) <= 8
    tratamiento = _fila(ramirez, "registrar_tratamiento")
    assert tratamiento.datos["nombre"] == "Valoración inicial"
    castro = identificar(db, reloj, _senal("est-admisiones", "rfid-castro"))
    egresos = [accion for accion in castro.acciones if accion.accion == "registrar_egreso"]
    assert egresos[0].recurso_id == reserva.recurso_id
    assert "Elena Vargas" in egresos[0].titulo
