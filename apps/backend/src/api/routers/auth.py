import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_current_user
from src.core.audit import AuditAcao, registrar_auditoria
from src.core.database import get_db
from src.core.limiter import get_client_ip, limiter
from src.core.lockout import cliente_lockout
from src.core.security import (
    create_access_token,
    get_password_hash,
    verify_password,
)
from src.models.revoked_token import RevokedToken
from src.models.usuario import Usuario
from src.schemas.auth import (
    LoginClienteRequest,
    LoginGoogleRequest,
    LoginGoogleResponse,
    LoginLocalRequest,
    UsuarioAnalistaResponse,
    UsuarioMeResponse,
)
from src.schemas.laudo import LoginClienteResponse
from src.services.google_auth_service import GoogleAuthError, GoogleAuthService
from src.services.laudo_service import LaudoAuthService

router = APIRouter(prefix="/auth", tags=["Autenticação"])

# Hash dummy pré-computado para mitigar timing attack quando usuário não existe
DUMMY_PASSWORD_HASH = get_password_hash("dummy-timing-mitigation-secret")


@router.post("/login", response_model=LoginGoogleResponse)
@limiter.limit("10/minute")
async def login_local(
    request: Request,
    payload: LoginLocalRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Autenticação local via usuário e senha no banco de dados (ex.: PowerUser).
    Rate limit de 10 req/min por IP.
    """
    identificador = payload.username.strip()

    stmt = select(Usuario).where(
        (Usuario.username == identificador)
        | (func.lower(Usuario.email) == identificador.lower())
    )
    res = await db.execute(stmt)
    usuario = res.scalar_one_or_none()

    if not usuario or not usuario.ativo or not usuario.senha_hash:
        await asyncio.to_thread(verify_password, payload.password, DUMMY_PASSWORD_HASH)
        await registrar_auditoria(
            db=db,
            request=request,
            acao=AuditAcao.LOGIN_LOCAL_FALHOU,
            entidade="usuario",
            detalhe="usuario nao encontrado ou inativo",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"sucesso": False, "mensagem": "Usuário ou senha inválidos."},
        )

    senha_valida = await asyncio.to_thread(
        verify_password, payload.password, usuario.senha_hash
    )
    if not senha_valida:
        await registrar_auditoria(
            db=db,
            request=request,
            acao=AuditAcao.LOGIN_LOCAL_FALHOU,
            entidade="usuario",
            entidade_id=str(usuario.id),
            detalhe="senha incorreta",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"sucesso": False, "mensagem": "Usuário ou senha inválidos."},
        )

    sub = usuario.username or usuario.email or str(usuario.id)
    email_claim = usuario.email or usuario.username or sub
    escopo_id = email_claim

    token = create_access_token(
        subject=sub,
        role=usuario.role,
        extra_claims={
            "id": str(usuario.id),
            "nome": usuario.nome,
            "email": email_claim,
            "crea": usuario.crea,
            "escopoAnalistaId": escopo_id,
            "responsavelNome": usuario.nome,
            "responsavelCrea": usuario.crea,
        },
    )

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LOGIN_LOCAL_OK,
        entidade="usuario",
        entidade_id=str(usuario.id),
    )

    return LoginGoogleResponse(
        sucesso=True,
        token=token,
        tipoToken="Bearer",
        usuario=UsuarioAnalistaResponse(
            id=str(usuario.id),
            nome=usuario.nome,
            email=email_claim,
            role=usuario.role,
            crea=usuario.crea,
            escopoAnalistaId=escopo_id,
            responsavelNome=usuario.nome,
            responsavelCrea=usuario.crea,
        ),
    )


@router.post("/google", response_model=LoginGoogleResponse)
@limiter.limit("10/minute")
async def login_analista_google(
    request: Request,
    payload: LoginGoogleRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Autenticação de Analista Principal ou Auxiliar via Google OAuth ID Token.
    Valida a conta diretamente na tabela `usuarios` do banco de dados.
    Rate limit de 10 req/min por IP.
    """
    try:
        dados_google = await asyncio.to_thread(
            GoogleAuthService.verify_token, payload.idToken
        )
    except GoogleAuthError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"sucesso": False, "mensagem": str(e)},
        ) from e

    email = (dados_google.get("email") or "").strip().lower()
    stmt = select(Usuario).where(
        func.lower(Usuario.email) == email,
        Usuario.ativo.is_(True),
    )
    res = await db.execute(stmt)
    usuario = res.scalar_one_or_none()

    if not usuario:
        await registrar_auditoria(
            db=db,
            request=request,
            acao=AuditAcao.LOGIN_GOOGLE_FALHOU,
            entidade="usuario",
            detalhe=f"email nao autorizado: {email}",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "sucesso": False,
                "mensagem": "Conta Google não autorizada. Solicite o cadastro ao administrador ou ao Analista Principal.",
            },
        )

    escopo_id = usuario.email or str(usuario.id)
    responsavel_nome = usuario.nome
    responsavel_crea = usuario.crea

    if usuario.role == "AUXILIAR":
        if not usuario.analista_principal_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "sucesso": False,
                    "mensagem": "Conta auxiliar sem vínculo com um Analista Principal ativo.",
                },
            )
        stmt_principal = select(Usuario).where(
            Usuario.id == usuario.analista_principal_id,
            Usuario.ativo.is_(True),
        )
        res_principal = await db.execute(stmt_principal)
        principal = res_principal.scalar_one_or_none()
        if not principal:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={
                    "sucesso": False,
                    "mensagem": "O Analista Principal vinculado a esta conta auxiliar não está ativo.",
                },
            )
        escopo_id = principal.email or str(principal.id)
        responsavel_nome = principal.nome
        responsavel_crea = principal.crea

    token = create_access_token(
        subject=usuario.email or str(usuario.id),
        role=usuario.role,
        extra_claims={
            "id": str(usuario.id),
            "nome": usuario.nome,
            "email": usuario.email,
            "crea": usuario.crea,
            "escopoAnalistaId": escopo_id,
            "responsavelNome": responsavel_nome,
            "responsavelCrea": responsavel_crea,
        },
    )

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LOGIN_GOOGLE_OK,
        entidade="usuario",
        entidade_id=str(usuario.id),
    )

    return LoginGoogleResponse(
        sucesso=True,
        token=token,
        tipoToken="Bearer",
        usuario=UsuarioAnalistaResponse(
            id=str(usuario.id),
            nome=usuario.nome,
            email=usuario.email or email,
            role=usuario.role,
            crea=usuario.crea,
            escopoAnalistaId=escopo_id,
            responsavelNome=responsavel_nome,
            responsavelCrea=responsavel_crea,
        ),
    )


@router.post("/cliente", response_model=LoginClienteResponse)
@limiter.limit("5/minute")
async def login_cliente_laudo(
    request: Request,
    payload: LoginClienteRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Autenticação do Cliente via Protocolo + CPF no banco de dados.
    Rate limit de 5 req/min por IP e lockout progressivo após 3 falhas.
    Retorna os dados do laudo e o JWT para acompanhamento e download do PDF.
    """
    client_ip = get_client_ip(request)
    espera = cliente_lockout.segundos_bloqueio(client_ip, payload.protocolo)
    if espera > 0:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "sucesso": False,
                "mensagem": f"Muitas tentativas inválidas. Aguarde {espera} segundos antes de tentar novamente.",
                "codigoErro": "CONSULTA_BLOQUEADA",
            },
            headers={"Retry-After": str(espera)},
        )

    detalhe_laudo = await LaudoAuthService.autenticar_cliente_db(
        payload.protocolo, payload.cpf, db
    )

    if not detalhe_laudo:
        cliente_lockout.registrar_falha(client_ip, payload.protocolo)
        await registrar_auditoria(
            db=db,
            request=request,
            acao=AuditAcao.LOGIN_CLIENTE_FALHOU,
            entidade="laudo",
            payload_para_hash={"protocolo": payload.protocolo},
        )
        # VULN-02: Resposta unificada neutra para impedir enumeração e timing attack
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "sucesso": False,
                "mensagem": "Dados de consulta inválidos ou laudo indisponível.",
            },
        )

    cliente_lockout.limpar(client_ip, payload.protocolo)

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LOGIN_CLIENTE_OK,
        entidade="laudo",
        entidade_id=detalhe_laudo.protocolo,
    )

    # Emite token restrito ao laudo sem expor CPF cru no subject do JWT
    token = create_access_token(
        subject=f"cliente:{detalhe_laudo.protocolo}",
        role="CLIENTE",
        extra_claims={"protocolo": detalhe_laudo.protocolo},
    )

    return LoginClienteResponse(
        sucesso=True,
        token=token,
        tipoToken="Bearer",
        laudo=detalhe_laudo,
    )


@router.get("/me", response_model=UsuarioMeResponse)
@limiter.limit("60/minute")
async def checar_sessao_atual(
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """
    Retorna informações da sessão ativa decodificadas do JWT.
    """
    return UsuarioMeResponse(
        sub=current_user.get("sub"),
        role=current_user.get("role"),
        nome=current_user.get("nome"),
        email=current_user.get("email"),
        crea=current_user.get("crea"),
        escopoAnalistaId=current_user.get("escopoAnalistaId"),
        responsavelNome=current_user.get("responsavelNome"),
        responsavelCrea=current_user.get("responsavelCrea"),
        protocolo=current_user.get("protocolo"),
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
@limiter.limit("30/minute")
async def logout(
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    FND-10: Revoga o token atual inserindo o jti na blacklist.
    Subsequentes chamadas com o mesmo token receberão 401.
    """
    jti = current_user.get("jti")
    exp_ts = current_user.get("exp")
    if not jti:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "sucesso": False,
                "mensagem": "Token sem jti — não pode ser revogado individualmente.",
            },
        )

    revogado = RevokedToken(
        jti=jti,
        revogado_em=datetime.now(timezone.utc),
        exp_original=(
            datetime.fromtimestamp(exp_ts, tz=timezone.utc) if exp_ts else None
        ),
        revogado_por=current_user.get("email") or current_user.get("sub"),
    )
    db.add(revogado)
    await db.commit()

    return {"sucesso": True, "mensagem": "Sessão encerrada com sucesso."}
