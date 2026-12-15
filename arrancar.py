"""Abre el motor y la página de Medihelp, cada uno en su terminal.

Si el puerto 8000 o el 3000 ya tiene dueño, lo cierra antes de abrirlos de nuevo.
"""

import json
import os
import subprocess
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
NUEVA_CONSOLA = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
PUERTOS = (8000, 3000)
TITULOS = ("Medihelp · motor", "Medihelp · web")
ESTADOS_ESCUCHA = {"LISTENING", "ESCUCHANDO"}


def abrir(titulo: str, carpeta: Path, comando: str) -> None:
    linea = (
        f"$Host.UI.RawUI.WindowTitle = '{titulo}'; "
        f"Set-Location -LiteralPath '{carpeta}'; "
        f"{comando}"
    )
    subprocess.Popen(
        ["powershell", "-NoExit", "-Command", linea],
        creationflags=NUEVA_CONSOLA,
    )


def powershell(script: str) -> str:
    resultado = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; " + script,
        ],
        capture_output=True,
        check=False,
    )
    crudo = resultado.stdout
    if crudo.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in crudo[:80]:
        return crudo.decode("utf-16", errors="replace")
    return crudo.decode("utf-8", errors="replace")


def leer_json(texto: str) -> list:
    texto = texto.strip().lstrip("\ufeff")
    comienzos = [texto.find("{"), texto.find("[")]
    validos = [i for i in comienzos if i >= 0]
    if not validos:
        return []
    try:
        datos = json.loads(texto[min(validos) :])
    except json.JSONDecodeError:
        return []
    if isinstance(datos, dict):
        return [datos]
    if isinstance(datos, list):
        return datos
    return []


def puerto_de(direccion: str) -> int | None:
    if direccion.startswith("["):
        corte = direccion.rfind("]:")
        texto = direccion[corte + 2 :] if corte != -1 else ""
    elif ":" in direccion:
        texto = direccion.rsplit(":", 1)[1]
    else:
        return None
    try:
        return int(texto)
    except ValueError:
        return None


def pids_escuchando(puerto: int) -> set[int]:
    resultado = subprocess.run(
        ["netstat", "-ano", "-p", "tcp"],
        capture_output=True,
        check=False,
    )
    pids: set[int] = set()
    for linea in resultado.stdout.decode("utf-8", errors="replace").splitlines():
        partes = linea.split()
        if len(partes) < 5 or partes[0].upper() != "TCP":
            continue
        if partes[3].upper() not in ESTADOS_ESCUCHA:
            continue
        if puerto_de(partes[1]) != puerto or not partes[4].isdigit():
            continue
        pid = int(partes[4])
        if pid > 4:
            pids.add(pid)
    return pids


def indice_procesos() -> dict[int, dict]:
    texto = powershell(
        "Get-CimInstance Win32_Process | "
        "Where-Object { $_.Name -match '^(node|cmd|python|pythonw|powershell|pwsh)\\.exe$' } | "
        "Select-Object ProcessId, ParentProcessId, Name, CommandLine | "
        "ConvertTo-Json -Compress"
    )
    indice: dict[int, dict] = {}
    for proceso in leer_json(texto):
        try:
            indice[int(proceso["ProcessId"])] = proceso
        except (KeyError, TypeError, ValueError):
            continue
    return indice


def titulos_de_ventana() -> dict[int, str]:
    texto = powershell(
        "Get-Process | Where-Object { $_.MainWindowTitle } | "
        "Select-Object Id, MainWindowTitle | ConvertTo-Json -Compress"
    )
    titulos: dict[int, str] = {}
    for ventana in leer_json(texto):
        try:
            titulos[int(ventana["Id"])] = str(ventana.get("MainWindowTitle") or "")
        except (KeyError, TypeError, ValueError):
            continue
    return titulos


def es_del_servicio(proceso: dict) -> bool:
    nombre = str(proceso.get("Name") or "").lower()
    linea = str(proceso.get("CommandLine") or "").lower()
    if nombre in {"node.exe", "cmd.exe"} and ("next" in linea or "npm" in linea):
        return True
    if nombre in {"python.exe", "pythonw.exe"} and (
        "uvicorn" in linea or "medihelp.api.main" in linea
    ):
        return True
    if nombre in {"powershell.exe", "pwsh.exe"} and (
        "uvicorn" in linea or "npm run dev" in linea
    ):
        return True
    return False


def ancestros_propios(mapa: dict[int, dict]) -> set[int]:
    prohibidos = {os.getpid()}
    try:
        actual = os.getppid()
    except OSError:
        return prohibidos
    vistos: set[int] = set()
    while actual > 4 and actual not in vistos:
        vistos.add(actual)
        prohibidos.add(actual)
        proceso = mapa.get(actual)
        if not proceso:
            break
        actual = int(proceso.get("ParentProcessId") or 0)
    return prohibidos


def raiz_del_servicio(
    pid: int, mapa: dict[int, dict], ventanas: dict[int, str]
) -> int:
    elegido = pid
    actual = pid
    vistos: set[int] = set()
    while actual not in vistos:
        vistos.add(actual)
        proceso = mapa.get(actual)
        if not proceso:
            break
        padre = int(proceso.get("ParentProcessId") or 0)
        if padre <= 4 or padre not in mapa:
            break
        if es_del_servicio(mapa[padre]) or ventanas.get(padre) in TITULOS:
            elegido = padre
            actual = padre
            continue
        break
    return elegido


def sin_descendientes(pids: set[int], mapa: dict[int, dict]) -> set[int]:
    def cuelga_de_otro(pid: int) -> bool:
        actual = pid
        vistos: set[int] = set()
        while actual not in vistos:
            vistos.add(actual)
            proceso = mapa.get(actual)
            if not proceso:
                return False
            padre = int(proceso.get("ParentProcessId") or 0)
            if padre in pids:
                return True
            if padre <= 4:
                return False
            actual = padre
        return False

    return {pid for pid in pids if not cuelga_de_otro(pid)}


def esperar_libre(puerto: int, segundos: float = 8.0) -> bool:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if not pids_escuchando(puerto):
            return True
        time.sleep(0.25)
    return False


def liberar_puertos() -> None:
    mapa = indice_procesos()
    ventanas = titulos_de_ventana()
    propios = ancestros_propios(mapa)
    objetivos: set[int] = set()

    for puerto in PUERTOS:
        for pid in pids_escuchando(puerto):
            raiz = raiz_del_servicio(pid, mapa, ventanas)
            if raiz not in propios:
                print(f"Puerto {puerto}: cierro el proceso {raiz}.", flush=True)
                objetivos.add(raiz)

    for pid, titulo in ventanas.items():
        if titulo in TITULOS and pid not in objetivos and pid not in propios and pid > 4:
            print(f"Cierro la ventana '{titulo}' (proceso {pid}).", flush=True)
            objetivos.add(pid)

    objetivos = sin_descendientes(objetivos, mapa)
    if not objetivos:
        return

    for pid in sorted(objetivos):
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/F", "/T"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )

    time.sleep(0.4)
    for puerto in PUERTOS:
        if not esperar_libre(puerto):
            siguen = ", ".join(str(pid) for pid in sorted(pids_escuchando(puerto)))
            print(f"El puerto {puerto} sigue ocupado (proceso {siguen}).", flush=True)


def main() -> None:
    liberar_puertos()
    abrir(
        "Medihelp · motor",
        RAIZ / "backend",
        "Write-Host 'Motor en http://127.0.0.1:8000'; "
        ".\\.venv\\Scripts\\python.exe -m uvicorn medihelp.api.main:app --host 0.0.0.0 --port 8000",
    )
    abrir(
        "Medihelp · web",
        RAIZ / "frontend",
        "Write-Host 'Pagina en http://127.0.0.1:3000'; npm run dev",
    )


if __name__ == "__main__":
    main()
