"""
FND-09 ÔÇö Helper centralizado de auditoria.

Uso nos handlers:
    from src.core.audit import registrar_auditoria, AuditAcao

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LOGIN_LOCAL_OK,
        entidade="usuario",
        entidade_id=str(usuario.id),
        user=user,          # dict do JWT (opcional; None para chamadas an├┤nimas)
        payload_para_hash={"username": username},  # nunca senhas; ser├í hasheado
    )

A fun├º├úo nunca lan├ºa exce├º├úo: erros de grava├º├úo s├úo logados e ignorados para
n├úo bloquear o fluxo principal.
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.audit_log import AuditAcao, AuditLog

logger = logging.getLogger(__name__)


def _hash_payload(dados: dict | None) -> str | None:
    """Retorna SHA-256 hex do JSON can├┤nico dos dados, ou None se n├úo houver dados."""
    if not dados:
        return None
    try:
        serializado = json.dumps(dados, sort_keys=True, default=str, ensure_ascii=False)
        return hashlib.sha256(serializado.encode()).hexdigest()
    except Exception:
        return None


def _request_id(request: Request | None) -> str | None:
    if not request:
        return None
    return request.headers.get("x-request-id")


def _ip(request: Request | None) -> str | None:
    if not request:
        return None
    # Redes de proxy confiáveis — inline para evitar import circular.
    import ipaddress

    _redes = (
        ipaddress.ip_network("127.0.0.0/8"),
        ipaddress.ip_network("10.0.0.0/8"),
        ipaddress.ip_network("172.16.0.0/12"),
        ipaddress.ip_network("192.168.0.0/16"),
        ipaddress.ip_network("::1/128"),
        ipaddress.ip_network("fc00::/7"),
    )

    peer = request.client.host if request.client else ""
    try:
        peer_ip = ipaddress.ip_address(peer)
    except ValueError:
        return peer

    if any(peer_ip in net for net in _redes):
        real_ip = (request.headers.get("x-real-ip") or "").strip()
        if real_ip:
            try:
                ipaddress.ip_address(real_ip)
                return real_ip
            except ValueError:
                pass
    return peer


async def registrar_auditoria(
    *,
    db: AsyncSession,
    acao: AuditAcao,
    entidade: str,
    request: Request | None = None,
    user: dict[str, Any] | None = None,
    entidade_id: str | None = None,
    payload_para_hash: dict | None = None,
    detalhe: str | None = None,
) -> None:
    """
    Grava um registro append-only na tabela audit_log.
    Nunca propaga exce├º├úo ÔÇö erros s├úo logados silenciosamente.
    """
    try:
        log = AuditLog(
            ator_id=str(user.get("id") or user.get("sub") or "") if user else None,
            ator_role=user.get("role") if user else None,
            acao=acao,
            entidade=entidade,
            entidade_id=entidade_id,
            payload_hash=_hash_payload(payload_para_hash),
            ip=_ip(request),
            request_id=_request_id(request),
            detalhe=detalhe,
        )
        db.add(log)
        await db.flush()  # insere sem fechar a transa├º├úo do handler
    except Exception:
        logger.exception(
            "Falha ao gravar audit_log (acao=%s entidade=%s)", acao, entidade
        )
