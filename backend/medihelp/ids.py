from __future__ import annotations

import uuid


def nuevo_id() -> str:
    return uuid.uuid4().hex
