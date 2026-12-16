"""
FND-10 — Blacklist de tokens revogados (jti).

Tabela append-only: cada linha representa um token invalidado antes do seu exp natural.
O cleanup de tokens expirados pode ser feito offline (cron ou na inicialização).
"""

from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class RevokedToken(Base):
    __tablename__ = "revoked_tokens"

    jti: Mapped[str] = mapped_column(String(36), primary_key=True, index=True)
    revogado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    # Preservamos o exp original para facilitar a limpeza de tokens já vencidos
    exp_original: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revogado_por: Mapped[str | None] = mapped_column(String(255), nullable=True)
