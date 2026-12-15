from __future__ import annotations

from datetime import datetime


def _texto(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, datetime):
        return valor.strftime("%Y-%m-%d %H:%M")
    return str(valor)


def _escapar(texto: str) -> bytes:
    crudo = _texto(texto).encode("cp1252", "replace")
    return crudo.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _envolver(texto: str, ancho: int = 92) -> list[str]:
    palabras = _texto(texto).split()
    if not palabras:
        return [""]
    lineas: list[str] = []
    actual = palabras[0]
    for palabra in palabras[1:]:
        if len(actual) + 1 + len(palabra) <= ancho:
            actual = f"{actual} {palabra}"
        else:
            lineas.append(actual)
            actual = palabra
    lineas.append(actual)
    return lineas


class _Documento:
    def __init__(self) -> None:
        self.paginas: list[list[tuple[str, int, int]]] = [[]]
        self.y = 760

    def _pagina(self) -> list[tuple[str, int, int]]:
        return self.paginas[-1]

    def salto(self, alto: int = 16) -> None:
        self.y -= alto
        if self.y < 56:
            self.paginas.append([])
            self.y = 760

    def linea(self, texto: str, tamano: int = 11, salto: int | None = None) -> None:
        for parte in _envolver(texto, 88 if tamano <= 11 else 72):
            self._pagina().append((parte, tamano, self.y))
            self.salto(salto or (tamano + 5))

    def titulo(self, texto: str) -> None:
        self.salto(10)
        self.linea(texto, 14, 20)

    def espacio(self) -> None:
        self.salto(8)


def construir_pdf(historia: dict) -> bytes:
    doc = _Documento()
    paciente = historia["paciente"]
    doc.linea("Clinica Medihelp", 16, 22)
    doc.linea("Historia clinica del gemelo digital", 13, 18)
    doc.linea("Datos sinteticos de demostracion. No sustituye el expediente clinico institucional.", 9, 14)
    doc.espacio()
    doc.titulo("Identificacion")
    doc.linea(f"Paciente: {paciente['alias']}")
    doc.linea(f"Identificador: {paciente['identificador']}")
    doc.linea(f"Gemelo: {historia.get('gemelo', {}).get('recurso_id') or 'sin gemelo'}")
    doc.linea(f"Estado actual: {historia.get('gemelo', {}).get('estado') or 'sin estado'}")
    doc.linea(f"Generado: {_texto(historia.get('generado_en'))}")

    doc.titulo("Episodios")
    if not historia["episodios"]:
        doc.linea("Sin episodios registrados.")
    for episodio in historia["episodios"]:
        doc.linea(
            f"{episodio['id']} · {episodio['servicio']} · {episodio['estado']} · "
            f"abierto {_texto(episodio['abierto_en'])}"
            + (f" · cerrado {_texto(episodio['cerrado_en'])}" if episodio.get("cerrado_en") else "")
        )
        if episodio.get("motivo_operativo"):
            doc.linea(f"Motivo operativo: {episodio['motivo_operativo']}")
        if episodio.get("cama"):
            doc.linea(f"Cama: {episodio['cama']}")

    doc.titulo("Tratamientos")
    if not historia["tratamientos"]:
        doc.linea("Sin tratamientos registrados.")
    for fila in historia["tratamientos"]:
        doc.linea(
            f"{_texto(fila['ocurrido_en'])} · {fila['nombre']} · {fila['autor']}"
            + (f" · {fila['detalle']}" if fila.get("detalle") else "")
        )

    doc.titulo("Procedimientos")
    if not historia["procedimientos"]:
        doc.linea("Sin procedimientos registrados.")
    for fila in historia["procedimientos"]:
        doc.linea(
            f"{_texto(fila['ocurrido_en'])} · {fila['nombre']} · {fila['autor']}"
            + (f" · {fila['detalle']}" if fila.get("detalle") else "")
        )

    doc.titulo("Eventos")
    if not historia["eventos"]:
        doc.linea("Sin eventos registrados.")
    for fila in historia["eventos"]:
        rfid = " · confirmado con RFID" if fila.get("rfid_confirmada") else ""
        doc.linea(
            f"{_texto(fila['ocurrido_en'])} · {fila['autor']} · {fila['accion']} · "
            f"{fila.get('resultado') or ''}{rfid}"
        )
        if fila.get("texto"):
            doc.linea(fila["texto"], 10, 14)
        if fila.get("recurso"):
            doc.linea(f"Recurso: {fila['recurso']}", 10, 14)

    doc.titulo("Hitos del recorrido")
    if not historia["hitos"]:
        doc.linea("Sin hitos registrados.")
    for fila in historia["hitos"]:
        doc.linea(f"{_texto(fila['ocurrido_en'])} · {fila['nombre']} · {fila['autor']}")

    objetos: list[bytes] = []

    def agregar(cuerpo: bytes) -> int:
        objetos.append(cuerpo)
        return len(objetos)

    catalogo = agregar(b"<< /Type /Catalog /Pages 2 0 R >>")
    paginas_id = agregar(b"")  # placeholder
    fuente = agregar(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    kids: list[int] = []
    for pagina in doc.paginas:
        comandos = [b"BT"]
        for texto, tamano, y in pagina:
            comandos.append(f"/F1 {tamano} Tf 48 {y} Td (".encode("ascii") + _escapar(texto) + b") Tj")
            comandos.append(b"0 0 Td")
        # The Td above is absolute-like only for the first; use Tm instead.
        comandos = [b"BT"]
        for texto, tamano, y in pagina:
            comandos.append(
                f"/F1 {tamano} Tf 1 0 0 1 48 {y} Tm (".encode("ascii") + _escapar(texto) + b") Tj"
            )
        comandos.append(b"ET")
        flujo = b"\n".join(comandos)
        contenido = agregar(b"<< /Length %d >>\nstream\n" % len(flujo) + flujo + b"\nendstream")
        pagina_id = agregar(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents %d 0 R /Resources << /Font << /F1 %d 0 R >> >> >>"
            % (contenido, fuente)
        )
        kids.append(pagina_id)

    objetos[paginas_id - 1] = (
        b"<< /Type /Pages /Kids ["
        + b" ".join(f"{kid} 0 R".encode("ascii") for kid in kids)
        + b"] /Count %d >>" % len(kids)
    )
    del catalogo

    salida = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for indice, cuerpo in enumerate(objetos, start=1):
        offsets.append(len(salida))
        salida.extend(f"{indice} 0 obj\n".encode("ascii"))
        salida.extend(cuerpo)
        salida.extend(b"\nendobj\n")
    xref = len(salida)
    salida.extend(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    salida.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        salida.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    salida.extend(
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii")
    )
    return bytes(salida)
