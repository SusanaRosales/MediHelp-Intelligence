from medihelp.errores import ErrorOperativo
from medihelp.institucion.semilla import HOSPITAL_ID
from medihelp.nucleo.modelos import Episodio, GemeloEstado
from medihelp.nucleo.motor import rehacer_foto
from medihelp.recorrido.modelos import HitoCatalogo, HitoEpisodio
from medihelp.recorrido.servicio import recorrido
from medihelp.simulacion.jornada import correr_jornada, correr_recorridos
from medihelp.tiempo import instante
from medihelp.torre.servicio import resumen


def _tiempos(db, episodios):
    return [[t["minutos"] for t in recorrido(db, ep)["tramos"]] for ep in episodios]


def test_cada_episodio_simulado_completa_el_recorrido(plataforma):
    db, reloj, pub = plataforma
    resultado = correr_recorridos(db, reloj, pub, pacientes=12, semilla=7)
    assert len(resultado["episodios"]) == 12
    total_hitos = db.query(HitoCatalogo).filter_by(hospital_id=HOSPITAL_ID, activo=True).count()
    for ep in resultado["episodios"]:
        vista = recorrido(db, ep)
        assert vista["pendientes"] == [], ep
        assert len(vista["hitos"]) == total_hitos
        assert all(tramo["minutos"] > 0 for tramo in vista["tramos"]), vista["tramos"]
        assert db.get(Episodio, ep).estado == "cerrado"
    assert resultado["hospitalizados"] >= 1


def test_la_simulacion_trae_retrasos_y_esperas_de_facturacion(plataforma):
    db, reloj, pub = plataforma
    resultado = correr_recorridos(db, reloj, pub, pacientes=12, semilla=7)
    assert resultado["cirugias_tardias"] >= 1
    assert resultado["esperas_facturacion_largas"] >= 1
    retrasos = [recorrido(db, ep)["retraso_inicio_cirugia_min"] for ep in resultado["episodios"]]
    assert max(retrasos) > 15
    facturacion = [
        next(t["minutos"] for t in recorrido(db, ep)["tramos"] if t["hasta"] == "facturacion")
        for ep in resultado["episodios"]
    ]
    assert max(facturacion) > 60


def test_hay_hitos_automaticos_y_manuales(plataforma):
    db, reloj, pub = plataforma
    resultado = correr_recorridos(db, reloj, pub, pacientes=3, semilla=7)
    hitos = db.query(HitoEpisodio).filter(HitoEpisodio.episodio_id.in_(resultado["episodios"])).all()
    automaticos = {h.hito_codigo for h in hitos if h.automatico}
    assert {"porteria", "preparacion", "recuperacion", "salida"} <= automaticos
    assert any(not h.automatico for h in hitos)


def test_las_alertas_aparecen_mientras_corre(plataforma):
    db, reloj, pub = plataforma
    # La jornada se detiene a media mañana: una cirugía tarde o sin iniciar tiene que verse en la torre.
    correr_recorridos(db, reloj, pub, pacientes=12, semilla=7, hasta=instante(11, 0))
    codigos = {alerta.codigo for alerta in resumen(db, reloj, HOSPITAL_ID).alertas}
    assert codigos & {"cirugia_sin_iniciar", "cirugia_inicio_tardio"}


def test_la_misma_semilla_da_los_mismos_tiempos(plataforma):
    db, reloj, pub = plataforma
    primero = correr_recorridos(db, reloj, pub, pacientes=6, semilla=11, dia=0)
    segundo = correr_recorridos(db, reloj, pub, pacientes=6, semilla=11, dia=2)
    assert _tiempos(db, primero["episodios"]) == _tiempos(db, segundo["episodios"])


def test_los_gemelos_se_rehacen_igual_desde_los_eventos(plataforma):
    db, reloj, pub = plataforma
    correr_recorridos(db, reloj, pub, pacientes=12, semilla=7)
    antes = {g.recurso_id: g.estado for g in db.query(GemeloEstado).filter_by(hospital_id=HOSPITAL_ID)}
    rehacer_foto(db, HOSPITAL_ID)
    despues = {g.recurso_id: g.estado for g in db.query(GemeloEstado).filter_by(hospital_id=HOSPITAL_ID)}
    assert antes == despues


def test_corre_despues_de_la_jornada_documentada(plataforma):
    db, reloj, pub = plataforma
    correr_jornada(db, reloj, pub)
    try:
        correr_recorridos(db, reloj, pub, pacientes=3, semilla=7, dia=0)
        raise AssertionError("el reloj ya pasó ese día")
    except ErrorOperativo:
        pass
    resultado = correr_recorridos(db, reloj, pub, pacientes=6, semilla=7, dia=2)
    assert all(not recorrido(db, ep)["pendientes"] for ep in resultado["episodios"])
