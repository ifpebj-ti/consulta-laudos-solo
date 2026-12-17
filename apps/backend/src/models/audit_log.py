"""
FND-09 ÔÇö Tabela de auditoria append-only.

Registra opera├º├Áes de alto valor: login, cria├º├úo/remo├º├úo de conta, escrita de
bancada, processamento de c├ílculos, homologa├º├úo e leitura de PII em massa.

A tabela ├® append-only por conven├º├úo: nunca h├í UPDATE nem DELETE nela.
Colunas:
  id           ÔÇô UUID gerado pelo banco
  ts           ÔÇô timestamp UTC com timezone
  ator_id      ÔÇô UUID do usu├írio que disparou a a├º├úo (NULL para clientes/an├┤nimos)
  ator_role    ÔÇô role no momento da a├º├úo (POWER_USER, ANALISTA, AUXILIAR, CLIENTE)
  acao         ÔÇô identificador de a├º├úo (ver AuditAcao abaixo)
  entidade     ÔÇô nome da tabela/recurso afetado (ex.: "laudo", "usuario")
  entidade_id  ÔÇô identificador do recurso afetado
  payload_hash ÔÇô SHA-256 hex dos dados relevantes (nunca dados brutos com PII)
  ip           ÔÇô IP do cliente no momento da requisi├º├úo
  request_id   ÔÇô valor de X-Request-ID propagado pelo nginx
  detalhe      ÔÇô texto livre curto e seguro (sem PII, sem segredos)
"""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class AuditAcao(str, enum.Enum):
    # Autentica├º├úo
    LOGIN_LOCAL_OK = "LOGIN_LOCAL_OK"
    LOGIN_LOCAL_FALHOU = "LOGIN_LOCAL_FALHOU"
    LOGIN_GOOGLE_OK = "LOGIN_GOOGLE_OK"
    LOGIN_GOOGLE_FALHOU = "LOGIN_GOOGLE_FALHOU"
    LOGIN_CLIENTE_OK = "LOGIN_CLIENTE_OK"
    LOGIN_CLIENTE_FALHOU = "LOGIN_CLIENTE_FALHOU"

    # Gest├úo de contas
    CONTA_ANALISTA_CRIADA = "CONTA_ANALISTA_CRIADA"
    CONTA_ANALISTA_REMOVIDA = "CONTA_ANALISTA_REMOVIDA"
    # FND-08: soft-delete substitui hard-delete
    CONTA_ANALISTA_DESATIVADA = "CONTA_ANALISTA_DESATIVADA"
    CONTA_AUXILIAR_CRIADA = "CONTA_AUXILIAR_CRIADA"
    CONTA_AUXILIAR_REMOVIDA = "CONTA_AUXILIAR_REMOVIDA"

    # Ciclo do laudo
    LAUDO_CRIADO = "LAUDO_CRIADO"
    BANCADA_RASCUNHO_SALVO = "BANCADA_RASCUNHO_SALVO"
    BANCADA_PROCESSADA = "BANCADA_PROCESSADA"
    LAUDO_HOMOLOGADO = "LAUDO_HOMOLOGADO"
    # FND-04: escrita administrativa cruzada (PowerUser operou laudo de outro analista)
    LAUDO_ESCRITA_POWERUSER_CRUZADA = "LAUDO_ESCRITA_POWERUSER_CRUZADA"
    # FND-13: bloqueio de auto-homologacao registrado
    LAUDO_HOMOLOGACAO_BLOQUEADA_AUTO = "LAUDO_HOMOLOGACAO_BLOQUEADA_AUTO"

    # Acesso a PII em massa
    LISTAGEM_LAUDOS = "LISTAGEM_LAUDOS"
    LISTAGEM_ANALISTAS = "LISTAGEM_ANALISTAS"


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    ts: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )
    ator_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    ator_role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    acao: Mapped[str] = mapped_column(
        Enum(AuditAcao, name="audit_acao"), nullable=False
    )
    entidade: Mapped[str] = mapped_column(String(64), nullable=False)
    entidade_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ip: Mapped[str | None] = mapped_column(String(45), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detalhe: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_audit_log_ator_id", "ator_id"),
        Index("ix_audit_log_acao", "acao"),
        Index("ix_audit_log_entidade_id", "entidade", "entidade_id"),
    )
