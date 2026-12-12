from __future__ import annotations

from dataclasses import dataclass

from medihelp.nucleo.reglas import BASE_ESTANCIA_HORAS

SERVICIOS = ["cirugia_general", "medicina_interna", "urgencias", "uci", "ginecologia", "pediatria", "aislamiento"]


@dataclass(frozen=True)
class ContextoEstancia:
    servicio: str
    horas_transcurridas: float
    cirugia_cerrada: bool
    prolonga: bool
    avalada: bool


def estimar_heuristica(ctx: ContextoEstancia) -> tuple[float, float, str]:
    base = float(BASE_ESTANCIA_HORAS.get(ctx.servicio, 48.0))
    if ctx.prolonga:
        base += 12.0
    if ctx.cirugia_cerrada and ctx.horas_transcurridas >= 10 and not ctx.prolonga and ctx.servicio == "cirugia_general":
        return 22.0, 0.64, "postoperatorio"
    confianza = 0.58 if ctx.servicio == "cirugia_general" else 0.52
    return base, confianza, "base"


def probabilidad_hospitalizacion(ctx: ContextoEstancia) -> float:
    if ctx.avalada:
        return 0.92
    if ctx.servicio in {"uci", "cirugia_general"}:
        return 0.86
    if ctx.servicio == "urgencias":
        return 0.34
    return 0.70


_sklearn = None


def _entrenar_sklearn():
    import numpy as np
    from sklearn.ensemble import GradientBoostingRegressor

    rng = np.random.default_rng(7)
    filas = []
    objetivos = []
    for _ in range(240):
        servicio = int(rng.integers(0, len(SERVICIOS)))
        elapsed = float(rng.uniform(0, 30))
        cerrada = int(rng.integers(0, 2))
        ctx = ContextoEstancia(SERVICIOS[servicio], elapsed, bool(cerrada), False, False)
        horas, _confianza, _regla = estimar_heuristica(ctx)
        filas.append([servicio, elapsed, cerrada])
        objetivos.append(horas)
    modelo = GradientBoostingRegressor(random_state=7, max_depth=2, n_estimators=40)
    modelo.fit(np.array(filas), np.array(objetivos))
    return modelo


def estimar_sklearn(ctx: ContextoEstancia) -> tuple[float, float, str]:
    global _sklearn
    if _sklearn is None:
        _sklearn = _entrenar_sklearn()
    indice = SERVICIOS.index(ctx.servicio) if ctx.servicio in SERVICIOS else 0
    import numpy as np

    horas = float(_sklearn.predict(np.array([[indice, ctx.horas_transcurridas, int(ctx.cirugia_cerrada)]]))[0])
    if ctx.prolonga:
        horas += 12.0
    return max(4.0, round(horas, 1)), 0.5, "sklearn"


def sklearn_disponible() -> bool:
    try:
        import sklearn  # noqa: F401
    except ImportError:
        return False
    return True


ESTIMADORES = {
    "estancia-heuristica-v001": estimar_heuristica,
    "estancia-heuristica-v002": estimar_heuristica,
}


def estimador_de(version: str):
    if version == "estancia-sklearn-v001" and sklearn_disponible():
        return estimar_sklearn
    return ESTIMADORES.get(version, estimar_heuristica)
