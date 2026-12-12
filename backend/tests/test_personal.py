from medihelp.contratos import SenalEstacion
from medihelp.errores import ErrorOperativo
from medihelp.estacion.servicio import identificar
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.institucion.servicio import crear_persona, desactivar_persona, retirar_asignacion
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
