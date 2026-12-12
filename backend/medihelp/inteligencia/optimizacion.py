from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CamaCandidata:
    codigo: str
    area_id: str
    tipo_cama: str
    estado: str


def _llamar(objeto, nuevo: str, clasico: str):
    return getattr(objeto, nuevo, None) or getattr(objeto, clasico)


def _elegir_con_solver(ordenadas: list[CamaCandidata], cupo: int) -> list[CamaCandidata] | None:
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return None
    modelo = cp_model.CpModel()
    booleana = _llamar(modelo, "new_bool_var", "NewBoolVar")
    variables = [booleana(cama.codigo) for cama in ordenadas]
    _llamar(modelo, "add", "Add")(sum(variables) == cupo)
    _llamar(modelo, "minimize", "Minimize")(sum(indice * variable for indice, variable in enumerate(variables)))
    solver = cp_model.CpSolver()
    estado = _llamar(solver, "solve", "Solve")(modelo)
    if estado not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None
    valor = _llamar(solver, "value", "Value")
    return [cama for cama, variable in zip(ordenadas, variables) if valor(variable) == 1]


def elegir_cama(candidatas: list[CamaCandidata]) -> CamaCandidata | None:
    if not candidatas:
        return None
    ordenadas = sorted(candidatas, key=lambda cama: cama.codigo)
    elegidas = _elegir_con_solver(ordenadas, 1)
    if not elegidas:
        return ordenadas[0]
    return elegidas[0]


def priorizar_limpiezas(candidatas: list[CamaCandidata], cupo: int) -> list[CamaCandidata]:
    if cupo <= 0 or not candidatas:
        return []
    ordenadas = sorted(candidatas, key=lambda cama: cama.codigo)
    limite = min(cupo, len(ordenadas))
    elegidas = _elegir_con_solver(ordenadas, limite)
    return elegidas if elegidas else ordenadas[:limite]


def ordenar_bloque(duraciones: list[int], limpieza: int) -> dict:
    """Secuencia un quirófano. La limpieza entra entre cirugías. No toca el estado real."""
    if not duraciones:
        return {"orden": [], "makespan": 0, "solver": "vacio"}
    heuristica = {
        "orden": list(range(len(duraciones))),
        "makespan": sum(duraciones) + limpieza * max(len(duraciones) - 1, 0),
        "solver": "heuristica",
    }
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return heuristica
    modelo = cp_model.CpModel()
    n = len(duraciones)
    entero = _llamar(modelo, "new_int_var", "NewIntVar")
    inicio = [entero(0, 10000, f"ini-{i}") for i in range(n)]
    fin = [entero(0, 10000, f"fin-{i}") for i in range(n)]
    agregar = _llamar(modelo, "add", "Add")
    for i, duracion in enumerate(duraciones):
        agregar(fin[i] == inicio[i] + duracion)
    intervalo = _llamar(modelo, "new_interval_var", "NewIntervalVar")
    intervalos = [
        intervalo(inicio[i], duraciones[i] + limpieza, fin[i] + limpieza, f"int-{i}")
        for i in range(n)
    ]
    _llamar(modelo, "add_no_overlap", "AddNoOverlap")(intervalos)
    makespan = entero(0, 10000, "makespan")
    _llamar(modelo, "add_max_equality", "AddMaxEquality")(makespan, fin)
    _llamar(modelo, "minimize", "Minimize")(makespan)
    solver = cp_model.CpSolver()
    estado = _llamar(solver, "solve", "Solve")(modelo)
    if estado not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return heuristica
    valor = _llamar(solver, "value", "Value")
    pares = sorted((valor(inicio[i]), i) for i in range(n))
    return {"orden": [i for _ini, i in pares], "makespan": valor(makespan), "solver": "or-tools"}


def choques(intervalos: list[dict]) -> list[tuple[str, str]]:
    encontrados = []
    for i, uno in enumerate(intervalos):
        for otro in intervalos[i + 1 :]:
            if uno["quirofano"] != otro["quirofano"]:
                continue
            if uno["inicio"] < otro["fin"] and otro["inicio"] < uno["fin"]:
                encontrados.append((uno["id"], otro["id"]))
    return encontrados
