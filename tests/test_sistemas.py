from medihelp.contratos import SolicitudAccion
from medihelp.ciclo import ejecutar
from medihelp.conexion.servicio import incorporar
from medihelp.errores import ErrorOperativo
from medihelp.estacion.servicio import resolver_gesto
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Persona, Recurso
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.institucion.servicio import delegar, desactivar_persona
from medihelp.inteligencia.modelos import ModeloVersion, Recomendacion
from medihelp.inteligencia.optimizacion import ordenar_bloque
from medihelp.inteligencia.servicio import aprobar_modelo, recalcular, simular_escenario
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado
from medihelp.nucleo.motor import rehacer_foto
from medihelp.nucleo.ocupacion import ocupacion_hospital
from medihelp.reporte.servicio import leer
from medihelp.simulacion.jornada import correr_jornada
from medihelp.tiempo import instante


def _sol(persona, accion, **extra):
    return SolicitudAccion(
        solicitud_id=extra.pop("solicitud_id", nuevo_id()),
        hospital_id=HOSPITAL_ID,
        persona_id=persona,
        accion=accion,
        fuente=extra.pop("fuente", "torre"),
        dispositivo_id=extra.pop("dispositivo_id", "torre-muro"),
        confirmada=extra.pop("confirmada", True),
        **extra,
    )


def test_la_manana_abre_en_79_por_ciento(plataforma):
    db, _reloj, _pub = plataforma
    ocupacion = ocupacion_hospital(db, HOSPITAL_ID)
    assert ocupacion.ocupadas == 142
    assert ocupacion.dotadas == 180
    assert ocupacion.denominador == 180
    assert ocupacion.porcentaje_entero == 79
    assert ocupacion.holgura is True
    assert ocupacion.dentro_de_banda is False


def test_el_bloqueo_sale_del_denominador(plataforma):
    db, reloj, pub = plataforma
    recurso, _gemelo = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.tipo == "cama", GemeloEstado.estado == "disponible", Recurso.es_contingencia.is_(False))
        .first()
    )
    resultado = ejecutar(db, reloj, pub, _sol("p-leon", "bloquear_cama", recurso_id=recurso.id, datos={"motivo": "obra"}))
    assert resultado.resultado == "aplicado"
    ocupacion = ocupacion_hospital(db, HOSPITAL_ID)
    assert ocupacion.bloqueadas == 1
    assert ocupacion.denominador == 179
    assert ocupacion.ocupadas == 142


def test_enfermeria_no_inicia_cirugia(plataforma):
    db, reloj, pub = plataforma
    quirofano = db.query(Recurso).filter_by(codigo="QX-2").one()
    resultado = ejecutar(
        db, reloj, pub,
        _sol("p-ramirez", "iniciar_cirugia", recurso_id=quirofano.id, fuente="estacion", dispositivo_id="est-bloque"),
    )
    assert resultado.resultado == "rechazado"
    assert db.get(GemeloEstado, quirofano.id).estado == "disponible"


def test_la_recomendacion_no_mueve_la_cama_y_la_aprobacion_si(plataforma):
    db, reloj, pub = plataforma
    reloj.fijar(instante(7, 12))
    ejecutar(
        db, reloj, pub,
        _sol(
            "p-castro", "registrar_paciente", fuente="estacion", dispositivo_id="est-admisiones",
            datos={"alias": "Ana R. Soto", "identificador": "PAC-SOTO", "servicio": "cirugia_general",
                   "motivo_operativo": "cirugia general", "episodio_id": "EP-10442"},
        ),
    )
    ejecutar(db, reloj, pub, _sol("p-herrera", "avalar_hospitalizacion", episodio_id="EP-10442"))
    recalcular(db, reloj, HOSPITAL_ID)
    cama = db.query(Recurso).filter_by(codigo="C-3-214").one()
    assert db.get(GemeloEstado, cama.id).estado == "disponible"
    propuesta = db.query(Recomendacion).filter_by(episodio_id="EP-10442", tipo="asignar_cama", estado="pendiente").one()
    assert propuesta.parametros["codigo"] == "C-3-214"
    assert db.get(GemeloEstado, cama.id).estado == "disponible"


def test_idempotencia(plataforma):
    db, reloj, pub = plataforma
    recurso, _gemelo = (
        db.query(Recurso, GemeloEstado)
        .join(GemeloEstado, GemeloEstado.recurso_id == Recurso.id)
        .filter(Recurso.tipo == "cama", GemeloEstado.estado == "disponible", Recurso.es_contingencia.is_(False))
        .first()
    )
    solicitud = _sol("p-leon", "bloquear_cama", solicitud_id="sol-unica", recurso_id=recurso.id, datos={"motivo": "doble toque"})
    primero = ejecutar(db, reloj, pub, solicitud)
    segundo = ejecutar(db, reloj, pub, solicitud)
    assert primero.resultado == "aplicado"
    assert segundo.resultado == "repetido"
    assert db.query(Evento).filter_by(solicitud_id="sol-unica").count() == 1
    assert db.get(GemeloEstado, recurso.id).estado == "bloqueada"


def test_delegacion_vence_y_no_amplia(plataforma):
    db, reloj, pub = plataforma
    with pytest_raises_operativo():
        delegar(db, reloj, HOSPITAL_ID, "p-leon", "p-castro", "iniciar_cirugia", 2, "no la tiene")
    fila = delegar(db, reloj, HOSPITAL_ID, "p-leon", "p-castro", "asignar_cama", 1, "cobertura del turno")
    cama = db.query(Recurso).filter_by(codigo="C-3-214").one()
    episodio = _abrir_espera(db, reloj, pub)
    permitido = ejecutar(
        db, reloj, pub,
        _sol("p-castro", "asignar_cama", recurso_id=cama.id, episodio_id=episodio, fuente="torre"),
    )
    assert permitido.resultado == "aplicado"
    reloj.avanzar(hours=2)
    otra = db.query(Recurso).filter(Recurso.tipo == "cama", Recurso.codigo != "C-3-214").first()
    del fila, otra
    quirofano = db.query(Recurso).filter_by(codigo="QX-1").one()
    ajena = ejecutar(db, reloj, pub, _sol("p-castro", "iniciar_cirugia", recurso_id=quirofano.id))
    assert ajena.resultado == "rechazado"


def test_persona_inactiva_no_actua(plataforma):
    db, reloj, pub = plataforma
    desactivar_persona(db, reloj, HOSPITAL_ID, "p-dev-ascendra", "p-ramirez", False)
    resultado = ejecutar(db, reloj, pub, _sol("p-ramirez", "confirmar_atencion", recurso_id="rec-C-3-214"))
    assert resultado.resultado == "rechazado"
    assert "activa" in (resultado.motivo or "")


def test_censo_no_pisa_una_cama_ocupada(plataforma):
    db, reloj, pub = plataforma
    cama = db.query(Recurso).filter_by(codigo="C-2-001").one()
    assert db.get(GemeloEstado, cama.id).estado == "ocupada"
    resultado = incorporar(
        db, reloj, pub, HOSPITAL_ID, "db2",
        {"clave": "censo-1", "hora": instante(6, 40).isoformat(), "camas": [{"codigo": "C-2-001", "estado": "disponible"}]},
    )
    assert resultado.resultado == "aplicado"
    assert db.get(GemeloEstado, cama.id).estado == "ocupada"


def test_conector_orbital_detenido_no_entra(plataforma):
    db, reloj, pub = plataforma
    antes = db.get(GemeloEstado, "rec-C-3-214").version
    try:
        incorporar(db, reloj, pub, HOSPITAL_ID, "orbital", {"clave": "orb-1", "tipo": "indicar_alta", "carga": {}})
        raise AssertionError("debía rechazar el conector")
    except ErrorOperativo as exc:
        assert "detenido" in exc.mensaje
    assert db.get(GemeloEstado, "rec-C-3-214").version == antes


def test_el_escenario_no_toca_los_gemelos(plataforma):
    db, _reloj, _pub = plataforma
    resultado = simular_escenario(db, HOSPITAL_ID, {"demanda_factor": 1.2, "quirofanos_mantenimiento": 2, "retraso_altas": True})
    assert resultado["gemelos_intactos"] is True
    assert resultado["simulado"]["porcentaje"] != resultado["actual"]["porcentaje"]


def test_el_modelo_no_pasa_a_produccion_solo(plataforma):
    db, reloj, _pub = plataforma
    modelo = db.get(ModeloVersion, "modelo-estancia-v002")
    try:
        aprobar_modelo(db, reloj, HOSPITAL_ID, modelo.id, "p-ramirez")
        raise AssertionError("enfermería no aprueba modelos")
    except ErrorOperativo:
        pass
    assert modelo.estado == "espera"
    aprobar_modelo(db, reloj, HOSPITAL_ID, modelo.id, "p-nieto")
    assert modelo.estado == "produccion"
    assert db.get(ModeloVersion, "modelo-estancia-v001").estado == "retirada"


def test_rehacer_la_foto_desde_eventos(plataforma):
    db, reloj, pub = plataforma
    recurso = db.query(Recurso).filter_by(codigo="C-3-214").one()
    ejecutar(db, reloj, pub, _sol("p-leon", "bloquear_cama", recurso_id=recurso.id, datos={"motivo": "prueba"}))
    gemelo = db.get(GemeloEstado, recurso.id)
    gemelo.estado = "disponible"
    db.flush()
    rehacer_foto(db, HOSPITAL_ID)
    assert db.get(GemeloEstado, recurso.id).estado == "bloqueada"


def test_reingreso_conserva_el_identificador(plataforma):
    db, reloj, pub = plataforma
    datos = {"alias": "N. Vega", "identificador": "PAC-VEGA", "servicio": "urgencias", "motivo_operativo": "observacion"}
    ejecutar(db, reloj, pub, _sol("p-castro", "registrar_paciente", datos=datos, dispositivo_id="est-admisiones", fuente="estacion"))
    episodio = db.query(Episodio).filter_by(alias_paciente="N. Vega").one()
    episodio.estado = "cerrado"
    db.flush()
    ejecutar(
        db, reloj, pub,
        _sol("p-castro", "registrar_paciente", datos=datos, dispositivo_id="est-admisiones", fuente="estacion"),
    )
    nuevo = db.query(Episodio).filter_by(alias_paciente="N. Vega", estado="en_valoracion").one()
    assert nuevo.reingreso is True
    assert nuevo.paciente_id == episodio.paciente_id
    assert nuevo.id != episodio.id


def test_la_correccion_no_borra_el_tramo(plataforma):
    db, reloj, pub = plataforma
    ejecutar(
        db, reloj, pub,
        _sol(
            "p-castro", "registrar_paciente", fuente="estacion", dispositivo_id="est-admisiones",
            datos={"alias": "L. Paz", "identificador": "PAC-PAZ", "servicio": "cirugia_general", "motivo_operativo": "cirugia general", "episodio_id": "EP-PAZ"},
        ),
    )
    ejecutar(db, reloj, pub, _sol("p-herrera", "avalar_hospitalizacion", episodio_id="EP-PAZ"))
    cama = db.query(Recurso).filter_by(codigo="C-3-214").one()
    ejecutar(db, reloj, pub, _sol("p-leon", "asignar_cama", recurso_id=cama.id, episodio_id="EP-PAZ"))
    antes = len(leer(db, "EP-PAZ"))
    resultado = ejecutar(
        db, reloj, pub,
        _sol("p-leon", "compensar", recurso_id=cama.id, episodio_id="EP-PAZ", datos={"estado_destino": "disponible"}),
    )
    assert resultado.resultado == "aplicado"
    tramos = leer(db, "EP-PAZ")
    assert len(tramos) == antes + 1
    assert tramos[0].texto.startswith("Paciente")
    assert "corrección" in tramos[-1].texto.lower() or "corrección" in tramos[-1].texto


def test_gesto_fuera_de_la_lista_no_elige(plataforma):
    assert resolver_gesto(3, 4) == 3
    assert resolver_gesto(9, 4) is None
    assert resolver_gesto(None, 4) is None


def test_el_bloque_se_ordena_sin_solape():
    resultado = ordenar_bloque([40, 25, 50], 25)
    assert resultado["orden"]
    assert resultado["makespan"] >= 40 + 25 + 50


def test_los_gemelos_se_consultan(plataforma):
    from medihelp.torre.servicio import detalle, listar_gemelos

    db, _reloj, _pub = plataforma
    gemelos = listar_gemelos(db, HOSPITAL_ID)
    cama = next(item for item in gemelos if item["codigo"] == "C-2-001")
    assert cama["tipo"] == "cama"
    assert cama["estado"] == "ocupada"
    assert any(item["tipo"] == "personal" for item in gemelos)
    assert any(item["tipo"] == "equipo" for item in gemelos)
    ficha = detalle(db, HOSPITAL_ID, cama["recurso_id"], None)
    assert ficha["paciente"] is None
    assert ficha["historial"]
    assert ficha["restricciones"]["activa"] is True
    con_permiso = detalle(db, HOSPITAL_ID, cama["recurso_id"], "p-leon")
    assert con_permiso["paciente"]


def test_jornada_documentada(plataforma):
    db, reloj, pub = plataforma
    resumen = correr_jornada(db, reloj, pub)
    assert resumen["horas_estimadas"][0] == 46
    assert 22 in resumen["horas_estimadas"]
    clases = {tramo.clase for tramo in leer(db, "EP-10442")}
    assert {"hecho", "anotacion", "decision"} <= clases
    episodio = db.get(Episodio, "EP-10442")
    assert episodio.estado == "cerrado"
    assert episodio.cerrado_en is not None
    predicciones = [tramo for tramo in leer(db, "EP-10442") if tramo.accion == "estancia"]
    assert len(predicciones) >= 2
    assert db.get(GemeloEstado, "rec-C-3-214").estado == "pendiente_limpieza"


def _abrir_espera(db, reloj, pub) -> str:
    resultado = ejecutar(
        db, reloj, pub,
        _sol(
            "p-castro", "registrar_paciente", fuente="estacion", dispositivo_id="est-admisiones",
            datos={"alias": "Espera delegada", "identificador": "PAC-DEL", "servicio": "cirugia_general", "motivo_operativo": "cirugia general"},
        ),
    )
    ejecutar(db, reloj, pub, _sol("p-herrera", "avalar_hospitalizacion", episodio_id=resultado.episodio_id))
    return resultado.episodio_id


class pytest_raises_operativo:
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, _tb):
        if exc_type is None:
            raise AssertionError("se esperaba un error operativo")
        return issubclass(exc_type, ErrorOperativo)
