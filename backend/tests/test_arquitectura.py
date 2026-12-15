"""Evidencia del monolito modular: los módulos solo dependen de capas inferiores.

Un solo proceso y una sola base, pero cada carpeta de `medihelp/` es un módulo con una
responsabilidad. Esta prueba lee los `import` del código y falla si aparece una dependencia
que la arquitectura no permite. El mapa está explicado en docs/arquitectura/monolito-modular.md.
"""

from __future__ import annotations

import ast
from pathlib import Path

PAQUETE = Path(__file__).resolve().parent.parent / "medihelp"

# Capa de cada unidad. Una unidad puede importar unidades de capas MENORES.
# La capa 0 es transversal: sus unidades pueden usarse entre sí.
CAPAS = {
    # 0. Transversal: tiempo, errores, identificadores, persistencia y contratos con nombre.
    "contratos": 0, "errores": 0, "ids": 0, "tiempo": 0, "reloj": 0,
    "credenciales": 0, "publicacion": 0, "db": 0,
    # 1. Configuración de la institución: recursos, personas, responsabilidades, estados.
    "institucion": 1,
    # 2. Núcleo: eventos, gemelos y reglas de paso entre estados.
    "nucleo": 2,
    # 3. Identidad: permiso efectivo de una persona sobre un recurso.
    "identidad": 3,
    # 4. Lectores del evento: reporte vivo y recorrido del paciente.
    "reporte": 4, "recorrido": 4,
    # 5. Aplicación: el ciclo de una solicitud, la administración y la historia del paciente.
    "ciclo": 5, "institucion.admin": 5, "historia": 5,
    # 6. Entradas y cálculo: adaptadores e inteligencia.
    "conexion": 6, "inteligencia": 6,
    # 7. Superficies de lectura y operación.
    "torre": 7, "estacion": 7,
    # 8. Jornada sintética, que usa todo lo anterior por la misma entrada que producción.
    "simulacion": 8,
    # 9. Composición: la API HTTP monta los módulos.
    "api": 9,
}

# La administración de la institución (servicio y semilla) es aplicación, no configuración.
SUBUNIDADES = {
    ("institucion", "servicio"): "institucion.admin",
    ("institucion", "semilla"): "institucion.admin",
}

# Excepciones conocidas: (archivo, unidad importada) -> motivo y salida prevista.
EXCEPCIONES = {
    ("db.py", "*"): "Registra los modelos de cada módulo para crear las tablas. Es composición técnica.",
    ("nucleo/acciones.py", "conexion"): (
        "El censo y el aviso BLE dejan un ConflictoFuente sin mover el gemelo. "
        "Salida: que el adaptador escriba el conflicto antes de llamar al núcleo."
    ),
    ("nucleo/acciones.py", "inteligencia"): (
        "El egreso anota la estancia real junto a las predicciones. "
        "Salida: que inteligencia lea el evento de egreso y complete su seguimiento."
    ),
    ("institucion/semilla.py", "inteligencia"): (
        "La semilla de demostración registra el modelo de estancia en producción. "
        "Salida: sembrar el modelo desde el arranque de inteligencia."
    ),
    ("ciclo.py", "historia"): (
        "Tras aplicar una acción, el ciclo actualiza el gemelo del paciente. "
        "Salida: que historia reaccione al evento aplicado, como el reporte."
    ),
}


def _unidad(partes: tuple[str, ...]) -> str:
    if len(partes) == 1:
        return partes[0].removesuffix(".py")
    clave = (partes[0], partes[1].removesuffix(".py"))
    return SUBUNIDADES.get(clave, partes[0])


def _destino(modulo: str) -> str | None:
    partes = modulo.split(".")
    if partes[0] != "medihelp" or len(partes) < 2:
        return None
    return _unidad(tuple(partes[1:]))


def _dependencias() -> list[tuple[str, str, str]]:
    filas = []
    for archivo in sorted(PAQUETE.rglob("*.py")):
        relativo = archivo.relative_to(PAQUETE)
        origen = _unidad(relativo.parts)
        arbol = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in ast.walk(arbol):
            nombres = []
            if isinstance(nodo, ast.ImportFrom) and nodo.module:
                nombres = [nodo.module]
            elif isinstance(nodo, ast.Import):
                nombres = [alias.name for alias in nodo.names]
            for nombre in nombres:
                destino = _destino(nombre)
                if destino and destino != origen:
                    filas.append((relativo.as_posix(), origen, destino))
    return filas


def _permitida(archivo: str, origen: str, destino: str) -> bool:
    if (archivo, "*") in EXCEPCIONES or (archivo, destino.split(".")[0]) in EXCEPCIONES:
        return True
    capa_origen, capa_destino = CAPAS[origen], CAPAS[destino]
    if capa_origen == 0 and capa_destino == 0:
        return True
    return capa_destino < capa_origen


def test_cada_modulo_tiene_capa():
    unidades = {origen for _a, origen, _d in _dependencias()} | {d for _a, _o, d in _dependencias()}
    sin_capa = sorted(unidades - set(CAPAS))
    assert not sin_capa, f"Módulos sin capa asignada en la arquitectura: {sin_capa}"


def test_las_dependencias_solo_bajan_de_capa():
    violaciones = [
        f"{archivo}: {origen} (capa {CAPAS[origen]}) importa {destino} (capa {CAPAS[destino]})"
        for archivo, origen, destino in _dependencias()
        if not _permitida(archivo, origen, destino)
    ]
    assert not violaciones, "Dependencias que rompen el monolito modular:\n" + "\n".join(violaciones)


def test_las_excepciones_siguen_vigentes():
    """Si una excepción ya no hace falta, hay que quitarla: la lista no puede crecer en silencio."""
    usadas = set()
    for archivo, _origen, destino in _dependencias():
        if (archivo, "*") in EXCEPCIONES:
            usadas.add((archivo, "*"))
        if (archivo, destino.split(".")[0]) in EXCEPCIONES:
            usadas.add((archivo, destino.split(".")[0]))
    assert set(EXCEPCIONES) == usadas, f"Excepciones que ya no se usan: {set(EXCEPCIONES) - usadas}"


def test_el_nucleo_no_depende_de_quien_lo_lee():
    lectores = {"reporte", "recorrido", "torre", "estacion", "simulacion", "api", "ciclo"}
    malas = [
        (archivo, destino)
        for archivo, origen, destino in _dependencias()
        if origen == "nucleo" and destino in lectores
    ]
    assert not malas, f"El núcleo importa módulos que lo leen: {malas}"


def test_cada_modulo_declara_su_responsabilidad():
    for carpeta in sorted(p for p in PAQUETE.iterdir() if p.is_dir() and (p / "__init__.py").exists()):
        documento = ast.get_docstring(ast.parse((carpeta / "__init__.py").read_text(encoding="utf-8")))
        assert documento, f"medihelp/{carpeta.name}/__init__.py no declara su responsabilidad"
        assert "Publica" in documento and "Consume" in documento, (
            f"medihelp/{carpeta.name}/__init__.py debe decir qué publica y qué consume"
        )
