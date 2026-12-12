from __future__ import annotations

import hashlib
import hmac
import os
from datetime import datetime, timedelta

from medihelp.errores import ErrorOperativo

PREFIJO = b"medihelp-sintetico-v1:"


def huella(valor: str) -> str:
    return hashlib.sha256(PREFIJO + valor.encode("utf-8")).hexdigest()


def coincide(valor: str, huella_guardada: str) -> bool:
    return hmac.compare_digest(huella(valor), huella_guardada)


def _secreto() -> bytes:
    return os.environ.get("MEDIHELP_SECRETO", "medihelp-desarrollo-sintetico").encode("utf-8")


def emitir_pase(persona_id: str, dispositivo_id: str, ahora: datetime, horas: int = 12) -> tuple[str, datetime]:
    expira = ahora + timedelta(hours=horas)
    cuerpo = f"{persona_id}|{dispositivo_id}|{expira.isoformat()}"
    firma = hmac.new(_secreto(), cuerpo.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{cuerpo}|{firma}", expira


def leer_pase(pase: str, ahora: datetime) -> tuple[str, str]:
    partes = (pase or "").split("|")
    if len(partes) != 4:
        raise ErrorOperativo("La sesión no es válida.", "sesion")
    persona_id, dispositivo_id, expira_txt, firma = partes
    cuerpo = f"{persona_id}|{dispositivo_id}|{expira_txt}"
    esperada = hmac.new(_secreto(), cuerpo.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(esperada, firma):
        raise ErrorOperativo("La sesión no es válida.", "sesion")
    expira = datetime.fromisoformat(expira_txt)
    if ahora > expira:
        raise ErrorOperativo("La sesión venció. Hay que identificarse de nuevo.", "sesion")
    return persona_id, dispositivo_id
