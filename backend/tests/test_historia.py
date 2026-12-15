from medihelp.ciclo import ejecutar
from medihelp.contratos import SolicitudAccion
from medihelp.historia.gemelo import id_recurso_paciente
from medihelp.historia.modelos import Procedimiento, Tratamiento
from medihelp.historia.servicio import ficha_paciente, historia_pdf
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Recurso
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado, Paciente
from medihelp.simulacion.jornada import correr_paciente_nuevo
from medihelp.tiempo import instante
from tests.test_recorrido import _qx, _sol, recorrido_hasta


def test_paciente_nuevo_deja_historia_y_pdf(plataforma):
    db, reloj, pub = plataforma
    resultado = correr_paciente_nuevo(db, reloj, pub)
    paciente = db.get(Paciente, resultado["paciente_id"])
    assert paciente is not None
    assert paciente.alias == "Camila Restrepo"
    tratamientos = db.query(Tratamiento).filter_by(paciente_id=paciente.id).all()
    procedimientos = db.query(Procedimiento).filter_by(paciente_id=paciente.id).all()
    assert {fila.nombre for fila in tratamientos} >= {"Valoración inicial", "Analgesia", "Control de signos"}
    assert any(fila.nombre == "Curación de herida" for fila in procedimientos)
    episodio = db.get(Episodio, resultado["episodio_id"])
    assert episodio is not None
    eventos = db.query(Evento).filter_by(episodio_id=episodio.id).all()
    assert len(eventos) >= 8
    assert any((evento.carga or {}).get("rfid_confirmada") for evento in eventos)
    assert all("rfid-" not in str(evento.carga or {}) for evento in eventos)
    gemelo = db.get(GemeloEstado, id_recurso_paciente(paciente.id))
    assert gemelo is not None
    recurso = db.get(Recurso, gemelo.recurso_id)
    assert recurso is not None and recurso.tipo == "paciente"
    historia = ficha_paciente(db, paciente.id)
    assert historia["tratamientos"]
    assert historia["procedimientos"]
    assert historia["eventos"]
    contenido, nombre = historia_pdf(db, reloj, paciente.id)
    assert contenido.startswith(b"%PDF")
    assert b"Camila Restrepo" in contenido
    assert nombre.endswith(".pdf")
    assert resultado["pdf"].endswith("/historia.pdf")
    assert resultado["gemelo"].endswith(paciente.id)


def test_pdf_responde_application_pdf(tmp_path):
    from fastapi.testclient import TestClient

    from medihelp.api.main import crear_aplicacion

    ruta = tmp_path / "historia.db"
    app = crear_aplicacion(f"sqlite:///{ruta.as_posix()}")
    with TestClient(app) as cliente:
        sesion = cliente.post(
            "/api/estacion/identificar",
            json={"hospital_id": HOSPITAL_ID, "dispositivo_id": "torre-muro", "tipo": "rfid", "valor": "rfid-leon"},
        )
        assert sesion.status_code == 200, sesion.text
        pase = sesion.json()["pase"]
        corrida = cliente.post("/api/simulacion/paciente-nuevo", headers={"X-Pase": pase})
        assert corrida.status_code == 200, corrida.text
        paciente_id = corrida.json()["paciente_id"]
        pdf = cliente.get(f"/api/pacientes/{paciente_id}/historia.pdf")
        assert pdf.status_code == 200
        assert pdf.headers["content-type"].startswith("application/pdf")
        assert pdf.content.startswith(b"%PDF")
        assert b"Camila Restrepo" in pdf.content
        ficha = cliente.get(f"/api/pacientes/{paciente_id}")
        assert ficha.status_code == 200
        cuerpo = ficha.json()
        assert cuerpo["paciente"]["alias"] == "Camila Restrepo"
        assert cuerpo["tratamientos"]
        assert cuerpo["procedimientos"]
        lista = cliente.get("/api/pacientes")
        assert lista.status_code == 200
        assert any(fila["paciente_id"] == paciente_id for fila in lista.json())


def test_accion_con_rfid_se_rechaza_sin_credencial_y_queda_registrada(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="cirugia_inicio")
    recurso = _qx(db)
    reloj.fijar(instante(8, 35))
    sin_rfid = ejecutar(db, reloj, pub, _sol("p-mejia", "iniciar_cirugia", recurso_id=recurso.id))
    assert sin_rfid.resultado == "rechazado"
    assert "RFID" in (sin_rfid.motivo or "")
    con_rfid = ejecutar(
        db, reloj, pub,
        _sol("p-mejia", "iniciar_cirugia", recurso_id=recurso.id, confirmacion_rfid="rfid-mejia"),
    )
    assert con_rfid.resultado == "aplicado", con_rfid.motivo
    evento = db.get(Evento, con_rfid.evento_id)
    assert evento is not None
    carga = evento.carga or {}
    assert carga.get("rfid_confirmada") is True
    assert carga.get("rfid_autor")
    assert "rfid-mejia" not in str(carga)
    from medihelp.reporte.servicio import leer

    tramos = leer(db, evento.episodio_id)
    assert any("RFID" in (tramo.texto or "") for tramo in tramos)


def test_tratamiento_exige_rfid_y_queda_en_la_historia(plataforma):
    db, reloj, pub = plataforma
    resultado = correr_paciente_nuevo(db, reloj, pub)
    episodio = db.get(Episodio, resultado["episodio_id"])
    assert episodio is not None
    # El caso cierra el episodio; se abre de nuevo el registro sobre uno hospitalizado
    # recorriendo otro paciente y registrando el tratamiento mientras está en piso.
    from medihelp.simulacion.jornada import _actuar, _disponibles

    llegada = _actuar(
        db, reloj, pub, "p-rincon", "registrar_llegada", "llegada",
        dispositivo_id="est-admisiones", fuente="estacion",
        datos={"alias": "Luis Mora", "identificador": "PAC-RFID-001", "servicio": "cirugia_general", "motivo_operativo": "cirugia general"},
    )
    registro = _actuar(
        db, reloj, pub, "p-castro", "registrar_paciente", "registro",
        dispositivo_id="est-admisiones", fuente="estacion",
        datos={
            "alias": "Luis Mora",
            "identificador": "PAC-RFID-001",
            "servicio": "cirugia_general",
            "motivo_operativo": "cirugia general",
            "episodio_id": llegada.episodio_id,
        },
    )
    episodio_id = registro.episodio_id or llegada.episodio_id
    _actuar(db, reloj, pub, "p-herrera", "avalar_hospitalizacion", "aval", episodio_id=episodio_id, fuente="estacion", dispositivo_id="est-piso3")
    cama, _gemelo = _disponibles(db, "cirugia")[0]
    _actuar(db, reloj, pub, "p-leon", "asignar_cama", "asignar cama", recurso_id=cama.id, episodio_id=episodio_id)
    _actuar(db, reloj, pub, "p-ramirez", "confirmar_atencion", "llegada a piso", recurso_id=cama.id, fuente="estacion", dispositivo_id="est-piso3")
    sin_rfid = ejecutar(
        db, reloj, pub,
        SolicitudAccion(
            solicitud_id=nuevo_id(),
            hospital_id=HOSPITAL_ID,
            persona_id="p-ramirez",
            accion="registrar_tratamiento",
            dispositivo_id="est-piso3",
            fuente="estacion",
            recurso_id=cama.id,
            episodio_id=episodio_id,
            confirmada=True,
            datos={"nombre": "Control de dolor", "detalle": "Sin credencial."},
        ),
    )
    assert sin_rfid.resultado == "rechazado"
    assert "RFID" in (sin_rfid.motivo or "")
    con_rfid = ejecutar(
        db, reloj, pub,
        SolicitudAccion(
            solicitud_id=nuevo_id(),
            hospital_id=HOSPITAL_ID,
            persona_id="p-ramirez",
            accion="registrar_tratamiento",
            dispositivo_id="est-piso3",
            fuente="estacion",
            recurso_id=cama.id,
            episodio_id=episodio_id,
            confirmada=True,
            confirmacion_rfid="rfid-ramirez",
            datos={"nombre": "Control de dolor", "detalle": "Con credencial."},
        ),
    )
    assert con_rfid.resultado == "aplicado", con_rfid.motivo
    evento = db.get(Evento, con_rfid.evento_id)
    assert (evento.carga or {}).get("rfid_confirmada") is True
    assert db.query(Tratamiento).filter_by(episodio_id=episodio_id, nombre="Control de dolor").count() == 1
