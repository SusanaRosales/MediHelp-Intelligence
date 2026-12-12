from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from medihelp.db import Base


class ConflictoFuente(Base):
    __tablename__ = "conflictos_fuente"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    hospital_id: Mapped[str] = mapped_column(ForeignKey("hospitales.id"))
    conector_tipo: Mapped[str] = mapped_column(String(32))
    recurso_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    estado_local: Mapped[str] = mapped_column(String(64))
    estado_externo: Mapped[str] = mapped_column(String(64))
    ocurrido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resuelto: Mapped[bool] = mapped_column(Boolean, default=False)
    nota: Mapped[str] = mapped_column(String(400), default="")
