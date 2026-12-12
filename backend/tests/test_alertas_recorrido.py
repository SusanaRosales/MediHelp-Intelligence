from medihelp.conexion.servicio import incorporar
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.institucion.servicio import configurar_parametro
from medihelp.tiempo import instante
from medihelp.torre.servicio import resumen

from test_recorrido import _qx, recorrido_hasta


def _codigos(db, reloj):
    return [alerta.codigo for alerta in resumen(db, reloj, HOSPITAL_ID).alertas]


def test_cirugia_sin_iniciar_despues_del_margen(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="cirugia_inicio", inicio=(8, 30))
    reloj.fijar(instante(8, 44))
    assert "cirugia_sin_iniciar" not in _codigos(db, reloj)
    reloj.fijar(instante(8, 46))
    alertas = resumen(db, reloj, HOSPITAL_ID).alertas
    alerta = next(a for a in alertas if a.codigo == "cirugia_sin_iniciar")
    assert alerta.severidad == "aviso"
    assert alerta.recurso_id == _qx(db).id
    assert "QX-1" in alerta.texto and "16 min" in alerta.texto


def test_el_margen_es_configurable(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="cirugia_inicio", inicio=(8, 30))
    configurar_parametro(db, reloj, HOSPITAL_ID, "p-dev-ascendra", "margen_inicio_cirugia", 30)
    reloj.fijar(instante(8, 46))
    assert "cirugia_sin_iniciar" not in _codigos(db, reloj)
    reloj.fijar(instante(9, 1))
    assert "cirugia_sin_iniciar" in _codigos(db, reloj)


def test_cirugia_iniciada_tarde_genera_alerta(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="cirugia_fin", inicio=(8, 15))
    reloj.fijar(instante(8, 40))
    alertas = resumen(db, reloj, HOSPITAL_ID).alertas
    tardia = next(a for a in alertas if a.codigo == "cirugia_inicio_tardio")
    assert "20 min" in tardia.texto
    assert "cirugia_sin_iniciar" not in [a.codigo for a in alertas]


def test_cirugia_a_tiempo_no_alerta(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="cirugia_fin", inicio=(8, 30))
    reloj.fijar(instante(8, 40))
    codigos = _codigos(db, reloj)
    assert "cirugia_inicio_tardio" not in codigos
    assert "cirugia_sin_iniciar" not in codigos


def test_alta_medica_sin_salida_fisica(plataforma):
    db, reloj, pub = plataforma
    ep = recorrido_hasta(db, reloj, pub, hasta="boleta_salida")
    reloj.fijar(instante(13, 19))
    assert "alta_sin_salida" not in _codigos(db, reloj)
    reloj.fijar(instante(13, 21))
    assert "alta_sin_salida" in _codigos(db, reloj)
    resultado = incorporar(
        db, reloj, pub, HOSPITAL_ID, "rfid",
        {"clave": "rf-out-tarde", "hora": instante(13, 21).isoformat(), "punto": "salida", "episodio_id": ep},
    )
    assert resultado.resultado == "aplicado"
    reloj.fijar(instante(13, 30))
    assert "alta_sin_salida" not in _codigos(db, reloj)


def test_el_umbral_de_alta_es_configurable(plataforma):
    db, reloj, pub = plataforma
    recorrido_hasta(db, reloj, pub, hasta="boleta_salida")
    configurar_parametro(db, reloj, HOSPITAL_ID, "p-dev-ascendra", "alta_sin_salida", 30)
    reloj.fijar(instante(11, 51))
    assert "alta_sin_salida" in _codigos(db, reloj)


def test_solo_administracion_cambia_los_umbrales(plataforma):
    from medihelp.errores import ErrorOperativo

    db, reloj, _pub = plataforma
    try:
        configurar_parametro(db, reloj, HOSPITAL_ID, "p-ramirez", "alta_sin_salida", 10)
        raise AssertionError("enfermería no cambia umbrales")
    except ErrorOperativo:
        pass
