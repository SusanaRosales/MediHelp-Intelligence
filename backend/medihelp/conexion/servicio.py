from __future__ import annotations

from datetime import datetime

from medihelp.contratos import HechoExterno, SolicitudAccion
from medihelp.ciclo import ejecutar
from medihelp.errores import ErrorOperativo
from medihelp.institucion.modelos import Conector
from medihelp.nucleo.reglas import ACCIONES

CANALES = {
    "as400": "p-as400",
    "db2": "p-db2",
    "ble": "p-ble",
    "hl7": "p-as400",
    "archivo": "p-as400",
    "rfid": "p-rfid",
}

# Puntos de control del recorrido con lector RFID: punto -> acción de hito.
PUNTOS_RFID = {
    "porteria": "registrar_llegada",
    "preparacion": "ingresar_preparacion",
    "quirofano_entrada": "ingresar_quirofano",
    "quirofano_salida": "salir_quirofano",
    "recuperacion": "ingresar_recuperacion",
    "traslado": "iniciar_traslado",
    "salida": "registrar_salida",
}


def _hora(valor, ahora: datetime) -> datetime:
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, str):
        return datetime.fromisoformat(valor)
    return ahora


class AdaptadorAS400:
    tipo = "as400"

    def traducir(self, crudo: dict, hospital_id: str, ahora: datetime) -> HechoExterno:
        mapa = {
            "ingreso": "ingreso_origen",
            "egreso": "registrar_egreso",
            "alta_indicada": "indicar_alta",
            "cirugia": "programar_cirugia",
        }
        movimiento = crudo.get("movimiento")
        if movimiento not in mapa:
            raise ErrorOperativo("Ese movimiento no está documentado para el canal AS/400.", "conector")
        return HechoExterno(
            clave_idempotencia=crudo["clave"],
            hospital_id=hospital_id,
            origen=self.tipo,
            hora_origen=_hora(crudo.get("hora"), ahora),
            tipo=mapa[movimiento],
            identificadores=crudo.get("identificadores") or {},
            carga=crudo.get("carga") or {},
        )


class AdaptadorDB2:
    tipo = "db2"

    def traducir(self, crudo: dict, hospital_id: str, ahora: datetime) -> HechoExterno:
        if "camas" not in crudo:
            raise ErrorOperativo("La lectura DB2 necesita la lista de camas ya extraída.", "conector")
        return HechoExterno(
            clave_idempotencia=crudo["clave"],
            hospital_id=hospital_id,
            origen=self.tipo,
            hora_origen=_hora(crudo.get("hora"), ahora),
            tipo="incorporar_censo",
            carga={"camas": crudo["camas"]},
        )


class AdaptadorBLE:
    tipo = "ble"

    def traducir(self, crudo: dict, hospital_id: str, ahora: datetime) -> HechoExterno:
        return HechoExterno(
            clave_idempotencia=crudo["clave"],
            hospital_id=hospital_id,
            origen=self.tipo,
            hora_origen=_hora(crudo.get("hora"), ahora),
            tipo="equipo_visto",
            carga={"equipo_codigo": crudo.get("equipo"), "area_codigo": crudo.get("area")},
        )


class AdaptadorRFID:
    """Lectura de un punto de control del recorrido. Sin `punto`, espera un registro documentado."""

    tipo = "rfid"

    def traducir(self, crudo: dict, hospital_id: str, ahora: datetime) -> HechoExterno:
        punto = crudo.get("punto")
        if punto is None:
            return AdaptadorDocumentado(self.tipo).traducir(crudo, hospital_id, ahora)
        if punto not in PUNTOS_RFID:
            raise ErrorOperativo(f"El punto RFID {punto} no está configurado.", "conector")
        carga = dict(crudo.get("carga") or {})
        for clave in ("episodio_id", "confianza"):
            if crudo.get(clave) is not None:
                carga[clave] = crudo[clave]
        return HechoExterno(
            clave_idempotencia=crudo["clave"],
            hospital_id=hospital_id,
            origen=self.tipo,
            hora_origen=_hora(crudo.get("hora"), ahora),
            tipo=PUNTOS_RFID[punto],
            carga=carga,
        )


class AdaptadorDocumentado:
    """Orbital, BMI y el resto esperan el canal real. No inventan una API."""

    def __init__(self, tipo: str):
        self.tipo = tipo

    def traducir(self, crudo: dict, hospital_id: str, ahora: datetime) -> HechoExterno:
        tipo = crudo.get("tipo")
        if tipo not in ACCIONES:
            raise ErrorOperativo(
                f"El canal {self.tipo} no está documentado para este registro.",
                "conector",
            )
        return HechoExterno(
            clave_idempotencia=crudo["clave"],
            hospital_id=hospital_id,
            origen=self.tipo,
            hora_origen=_hora(crudo.get("hora"), ahora),
            tipo=tipo,
            identificadores=crudo.get("identificadores") or {},
            carga=crudo.get("carga") or {},
        )


ADAPTADORES = {
    "as400": AdaptadorAS400(),
    "db2": AdaptadorDB2(),
    "ble": AdaptadorBLE(),
    "hl7": AdaptadorDocumentado("hl7"),
    "archivo": AdaptadorDocumentado("archivo"),
    "orbital": AdaptadorDocumentado("orbital"),
    "bmi": AdaptadorDocumentado("bmi"),
    "rfid": AdaptadorRFID(),
}


def incorporar(db, reloj, publicador, hospital_id: str, origen: str, crudo: dict):
    if origen not in ADAPTADORES:
        raise ErrorOperativo("No hay adaptador para ese origen.", "conector")
    conector = db.query(Conector).filter_by(hospital_id=hospital_id, tipo=origen).one_or_none()
    if conector is None:
        raise ErrorOperativo("El conector no está configurado.", "conector")
    if conector.estado == "detenido":
        conector.ultimo_error = "El conector está detenido."
        db.flush()
        raise ErrorOperativo("El conector está detenido.", "conector")
    persona_id = CANALES.get(origen)
    if persona_id is None:
        conector.ultimo_error = "El adaptador no tiene un actor de sistema."
        db.flush()
        raise ErrorOperativo("Ese canal todavía no tiene un actor de sistema.", "conector")
    hecho = ADAPTADORES[origen].traducir(crudo, hospital_id, reloj.ahora())
    solicitud = SolicitudAccion(
        solicitud_id=hecho.clave_idempotencia,
        hospital_id=hospital_id,
        persona_id=persona_id,
        accion=hecho.tipo,
        fuente="adaptador",
        confirmada=True,
        datos={**hecho.carga, "hora_origen": hecho.hora_origen.isoformat(), "canal": hecho.origen},
        episodio_id=hecho.carga.get("episodio_id"),
    )
    resultado = ejecutar(db, reloj, publicador, solicitud)
    if resultado.resultado in {"aplicado", "repetido"}:
        conector.ultimo_hecho_en = hecho.hora_origen
        conector.ultimo_error = None
    else:
        conector.ultimo_error = resultado.motivo
    db.flush()
    return resultado
