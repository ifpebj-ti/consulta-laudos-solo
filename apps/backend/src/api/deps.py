import asyncio
import uuid
from collections.abc import Callable
from typing import Any

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database import get_db
from src.core.security import ExpiredTokenError, InvalidTokenError, decode_access_token
from src.core.validators import normalizar_e_validar_protocolo
from src.models.revoked_token import RevokedToken
from src.models.usuario import Usuario

# Extração de Bearer token HTTP
security_bearer = HTTPBearer(auto_error=True)

# Semáforo de concorrência para download de PDF (VULN-06, dimensionado para EC2 Free Tier)
pdf_download_semaphore = asyncio.Semaphore(4)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Security(security_bearer),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """
    Decodifica o token JWT garantindo integridade, expiração e estado ativo do usuário no banco.
    """
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except ExpiredTokenError as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "sucesso": False,
                "mensagem": "Sessão expirada. Efetue login novamente.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        ) from err
    except InvalidTokenError as err:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"sucesso": False, "mensagem": "Token de autenticação inválido."},
            headers={"WWW-Authenticate": "Bearer"},
        ) from err

    role = payload.get("role")
    user_id_raw = payload.get("id")

    # FND-10: verificar blacklist de JTI (tokens revogados por logout)
    jti = payload.get("jti")
    if jti:
        revogado = await db.execute(select(RevokedToken).where(RevokedToken.jti == jti))
        if revogado.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "sucesso": False,
                    "mensagem": "Sessão encerrada. Efetue login novamente.",
                },
                headers={"WWW-Authenticate": "Bearer"},
            )

    if role in ("POWER_USER", "ANALISTA", "AUXILIAR") and user_id_raw:
        try:
            uid = uuid.UUID(str(user_id_raw))
        except ValueError as err:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "sucesso": False,
                    "mensagem": "Token de autenticação inválido.",
                },
                headers={"WWW-Authenticate": "Bearer"},
            ) from err

        res = await db.execute(
            select(Usuario).where(Usuario.id == uid, Usuario.ativo.is_(True))
        )
        usuario = res.scalar_one_or_none()
        if not usuario:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "sucesso": False,
                    "mensagem": "Sessão revogada ou conta inativa.",
                },
                headers={"WWW-Authenticate": "Bearer"},
            )

        if usuario.role == "AUXILIAR":
            if not usuario.analista_principal_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "sucesso": False,
                        "mensagem": "Sessão revogada ou conta auxiliar sem vínculo ativo.",
                    },
                    headers={"WWW-Authenticate": "Bearer"},
                )
            res_principal = await db.execute(
                select(Usuario.id).where(
                    Usuario.id == usuario.analista_principal_id,
                    Usuario.ativo.is_(True),
                )
            )
            if not res_principal.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail={
                        "sucesso": False,
                        "mensagem": "O Analista Principal vinculado não está mais ativo.",
                    },
                    headers={"WWW-Authenticate": "Bearer"},
                )

    return payload


def require_role(allowed_role: str | tuple[str, ...]) -> Callable:
    """
    Garante que o usuário autenticado tenha a role exigida (ou uma das roles exigidas).
    """
    allowed_set = {allowed_role} if isinstance(allowed_role, str) else set(allowed_role)

    def role_checker(
        user: dict[str, Any] = Depends(get_current_user),
    ) -> dict[str, Any]:
        if user.get("role") not in allowed_set:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "sucesso": False,
                    "mensagem": f"Acesso negado para o perfil '{user.get('role')}'.",
                },
            )
        return user

    return role_checker


def validar_protocolo_path(protocolo: str) -> str:
    """Valida e normaliza o protocolo recebido na URL antes dos guards de autorização."""
    try:
        return normalizar_e_validar_protocolo(protocolo)
    except ValueError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "sucesso": False,
                "mensagem": "Protocolo com caracteres inválidos.",
            },
        ) from err


def authorize_laudo_access(
    user: dict[str, Any] = Depends(get_current_user),
    protocolo: str = Depends(validar_protocolo_path),
) -> dict[str, Any]:
    """
    Valida autorização de acesso ao laudo:
    - POWER_USER: Acesso global administrativo/auditoria a todos os laudos.
    - ANALISTA / AUXILIAR: Acesso aos laudos do seu escopo.
    - CLIENTE: Acesso restrito apenas ao protocolo correspondente ao token (BOLA / IDOR mitigation).
    """
    role = user.get("role")
    protocolo_normalizado = protocolo.strip().upper()

    if role in ("ANALISTA", "AUXILIAR", "POWER_USER"):
        return user

    if role == "CLIENTE":
        user_protocolo = user.get("protocolo", "").strip().upper()
        if user_protocolo != protocolo_normalizado:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "sucesso": False,
                    "mensagem": "Você não possui permissão para acessar este laudo.",
                },
            )
        return user

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail={"sucesso": False, "mensagem": "Perfil de acesso não reconhecido."},
    )
