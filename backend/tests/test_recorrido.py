from medihelp.ciclo import ejecutar
from medihelp.conexion.servicio import incorporar
from medihelp.contratos import SolicitudAccion
from medihelp.ids import nuevo_id
from medihelp.institucion.modelos import Recurso, Responsabilidad
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.institucion.servicio import configurar_accion
from medihelp.nucleo.modelos import Episodio, Evento, GemeloEstado
from medihelp.recorrido.modelos import HitoCatalogo, HitoEpisodio
from medihelp.recorrido.servicio import asegurar_recorrido, recorrido
from medihelp.reporte.servicio import leer
from medihelp.tiempo import instante


def _sol(persona, accion, **extra):
    return SolicitudAccion(
        solicitud_id=extra.pop("solicitud_id", nuevo_id()),
        hospital_id=HOSPITAL_ID,
        persona_id=persona,
        accion=accion,
        fuente=extra.pop("fuente", "estacion"),
        dispositivo_id=extra.pop("dispositivo_id", "est-bloque"),
        confirmada=extra.pop("confirmada", True),
        **extra,
    )


def _hacer(db, reloj, pub, hora, persona, accion, **extra):
    reloj.fijar(hora)
    resultado = ejecutar(db, reloj, pub, _sol(persona, accion, **extra))
    assert resultado.resultado == "aplicado", (accion, resultado.motivo)
    return resultado


def _rfid(db, reloj, pub, hora, punto, clave, **crudo):
    reloj.fijar(hora)
    resultado = incorporar(
        db, reloj, pub, HOSPITAL_ID, "rfid",
        {"clave": clave, "hora": hora.isoformat(), "punto": punto, **crudo},
    )
    assert resultado.resultado == "aplicado", (punto, resultado.motivo)
    return resultado


def _qx(db, codigo="QX-1"):
    return db.query(Recurso).filter_by(hospital_id=HOSPITAL_ID, codigo=codigo).one()


def recorrido_hasta(db, reloj, pub, hasta="salida", identificador="PAC-LARA", quirofano="QX-1", inicio=(8, 30)):
    """Recorrido ambulatorio completo de un paciente sintético. Devuelve el episodio."""
    llegada = _rfid(
        db, reloj, pub, instante(7, 0), "porteria", f"rf-in-{identificador}",
        carga={"alias": "P. Lara", "identificador": identificador, "servicio": "cirugia_general"},
    )
    ep = llegada.episodio_id
    pasos = [
        ("admision", instante(7, 12), "p-castro", "registrar_paciente", dict(
            dispositivo_id="est-admisiones",
            datos={"alias": "P. Lara", "identificador": identificador, "servicio": "cirugia_general"},
        )),
        ("programar", instante(7, 20), "p-leon", "programar_cirugia", dict(
            fuente="torre", dispositivo_id="torre-muro",
            datos={"quirofano_codigo": quirofano, "cirujano_id": "p-mejia", "episodio_id": ep,
                   "inicio": instante(*inicio).isoformat(), "duracion_minutos": 60},
        )),
        ("preparacion", instante(7, 40), "p-lozano", "ingresar_preparacion", dict(episodio_id=ep)),
        ("quirofano_entrada", instante(8, 20), "p-lozano", "ingresar_quirofano", dict(recurso_id=_qx(db, quirofano).id)),
        ("cirugia_inicio", instante(8, 35), "p-mejia", "iniciar_cirugia", dict(recurso_id=_qx(db, quirofano).id, confirmacion_rfid="rfid-mejia")),
        ("cirugia_fin", instante(9, 30), "p-mejia", "cerrar_cirugia", dict(recurso_id=_qx(db, quirofano).id)),
        ("quirofano_salida", instante(9, 40), "p-lozano", "salir_quirofano", dict(recurso_id=_qx(db, quirofano).id, episodio_id=ep)),
        ("recuperacion", instante(9, 45), "p-lozano", "ingresar_recuperacion", dict(episodio_id=ep)),
        ("salida_recuperacion", instante(11, 0), "p-lozano", "salir_recuperacion", dict(episodio_id=ep, datos={"destino": "ambulatorio"})),
        ("alta_medica", instante(11, 20), "p-mejia", "registrar_alta_medica", dict(episodio_id=ep)),
        ("boleta_salida", instante(11, 40), "p-rios", "emitir_boleta_salida", dict(episodio_id=ep)),
        ("facturacion", instante(12, 30), "p-rios", "verificar_facturacion", dict(episodio_id=ep)),
        ("egreso_enfermeria", instante(12, 45), "p-lozano", "egreso_enfermeria", dict(episodio_id=ep)),
        ("traslado", instante(13, 0), "p-quintero", "iniciar_traslado", dict(episodio_id=ep)),
    ]
    for nombre, hora, persona, accion, extra in pasos:
        if nombre == hasta:
            return ep
        _hacer(db, reloj, pub, hora, persona, accion, **extra)
    if hasta == "salida":
        _rfid(db, reloj, pub, instante(13, 10), "salida", f"rf-out-{identificador}", episodio_id=ep)
    return ep


def test_el_recorrido_completo_mide_cada_tramo(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub)
    vista = recorrido(db, ep)
    codigos = [hito["codigo"] for hito in vista["hitos"]]
    esperados = [fila.codigo for fila in db.query(HitoCatalogo).filter_by(hospital_id=HOSPITAL_ID).order_by(HitoCatalogo.orden)]
    assert codigos == esperados
    assert vista["pendientes"] == []
    minutos = {(t["desde"], t["hasta"]): t["minutos"] for t in vista["tramos"]}
    assert minutos[("porteria", "admision")] == 12
    assert minutos[("cirugia_inicio", "cirugia_fin")] == 55
    assert minutos[("alta_medica", "boleta_salida")] == 20
    assert minutos[("boleta_salida", "facturacion")] == 50
    assert vista["total_minutos"] == 370
    assert vista["retraso_inicio_cirugia_min"] == 5
    assert db.get(Episodio, ep).estado == "cerrado"


def test_porteria_y_admision_son_el_mismo_episodio(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub, hasta="programar")
    assert db.query(Episodio).filter_by(alias_paciente="P. Lara").count() == 1
    episodio = db.get(Episodio, ep)
    assert episodio.estado == "en_valoracion"
    assert episodio.servicio == "cirugia_general"


def test_cada_hito_es_un_evento_con_su_fuente(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub, hasta="programar")
    porteria = db.query(HitoEpisodio).filter_by(episodio_id=ep, hito_codigo="porteria").one()
    admision = db.query(HitoEpisodio).filter_by(episodio_id=ep, hito_codigo="admision").one()
    assert porteria.automatico is True
    assert porteria.canal == "rfid"
    assert porteria.fuente == "adaptador"
    assert porteria.confianza == 0.95
    assert db.get(Evento, porteria.evento_id).tipo == "registrar_llegada"
    assert admision.automatico is False
    assert admision.canal == "manual"
    assert admision.confianza == 1.0
    assert db.get(Evento, admision.evento_id).tipo == "registrar_paciente"


def test_la_entrada_al_quirofano_mueve_el_gemelo(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="cirugia_inicio")
    gemelo = db.get(GemeloEstado, _qx(db).id)
    assert gemelo.estado == "en_preparacion"
    recurso = _qx(db)
    _hacer(db, reloj, pub, instante(8, 35), "p-mejia", "iniciar_cirugia", recurso_id=recurso.id, confirmacion_rfid="rfid-mejia")
    assert db.get(GemeloEstado, recurso.id).estado == "en_cirugia"


def test_el_reporte_dice_cuanto_tardo_cada_hito(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub, hasta="programar")
    textos = [tramo.texto for tramo in leer(db, ep)]
    assert any("12 min desde Portería" in texto for texto in textos)


def test_un_hito_faltante_queda_pendiente(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub, hasta="alta_medica")
    vista = recorrido(db, ep)
    assert "alta_medica" in vista["pendientes"]
    assert "salida" in vista["pendientes"]
    assert vista["tramos"][-1]["hasta"] == "salida_recuperacion"


def test_hito_repetido_o_sobre_episodio_cerrado_se_rechaza(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub, hasta="quirofano_entrada")
    repetido = ejecutar(db, reloj, pub, _sol("p-lozano", "ingresar_preparacion", episodio_id=ep))
    assert repetido.resultado == "rechazado"
    assert "ya está registrado" in repetido.motivo
    db.get(Episodio, ep).estado = "cerrado"
    db.flush()
    cerrado = ejecutar(db, reloj, pub, _sol("p-lozano", "ingresar_recuperacion", episodio_id=ep))
    assert cerrado.resultado == "rechazado"
    assert db.query(HitoEpisodio).filter_by(episodio_id=ep, hito_codigo="recuperacion").count() == 0


def test_rfid_es_opcional_y_se_puede_volver_a_exigir(plataforma):
    db, reloj, pub = plataforma
    criticas = db.query(Responsabilidad).filter_by(hospital_id=HOSPITAL_ID, critica=True).all()
    assert criticas
    assert any(fila.accion == "iniciar_cirugia" and fila.exige_rfid for fila in criticas)
    recorrido_hasta(db, reloj, pub, hasta="cirugia_inicio")
    recurso = _qx(db)
    reloj.fijar(instante(8, 35))
    sin_confirmar = ejecutar(db, reloj, pub, _sol("p-mejia", "iniciar_cirugia", recurso_id=recurso.id, confirmada=False))
    assert sin_confirmar.resultado == "rechazado"
    assert "RFID" in (sin_confirmar.motivo or "") or "confirmación" in (sin_confirmar.motivo or "")

    configurar_accion(db, reloj, HOSPITAL_ID, "p-dev-ascendra", "iniciar_cirugia", exige_rfid=True)
    sin_rfid = ejecutar(db, reloj, pub, _sol("p-mejia", "iniciar_cirugia", recurso_id=recurso.id))
    assert sin_rfid.resultado == "rechazado"
    assert "RFID" in sin_rfid.motivo
    con_rfid = ejecutar(
        db, reloj, pub, _sol("p-mejia", "iniciar_cirugia", recurso_id=recurso.id, confirmacion_rfid="rfid-mejia"),
    )
    assert con_rfid.resultado == "aplicado"


def test_asegurar_el_recorrido_es_idempotente(plataforma):
    db, reloj, _pub = plataforma
    antes = (db.query(HitoCatalogo).count(), db.query(Responsabilidad).count())
    asegurar_recorrido(db, HOSPITAL_ID, reloj.ahora())
    asegurar_recorrido(db, HOSPITAL_ID, reloj.ahora())
    assert (db.query(HitoCatalogo).count(), db.query(Responsabilidad).count()) == antes
