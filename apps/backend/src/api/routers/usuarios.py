import html
import uuid

from fastapi import APIRouter, Body, Depends, HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import require_role
from src.core.audit import AuditAcao, registrar_auditoria
from src.core.database import get_db
from src.core.limiter import limiter
from src.models.usuario import Usuario
from src.schemas.auth import (
    AnalistaPrincipalItemResponse,
    AuxiliarItemResponse,
    CriarAnalistaRequest,
    CriarAuxiliarRequest,
    ListarAnalistasResponse,
    ListarAuxiliaresResponse,
)

router = APIRouter(prefix="/usuarios", tags=["Gestão de Usuários"])


async def _obter_analista_principal_logado(user: dict, db: AsyncSession) -> Usuario:
    email = (user.get("email") or user.get("sub") or "").strip().lower()
    stmt = select(Usuario).where(
        func.lower(Usuario.email) == email,
        Usuario.role == "ANALISTA",
        Usuario.ativo.is_(True),
    )
    res = await db.execute(stmt)
    analista = res.scalar_one_or_none()
    if not analista:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "sucesso": False,
                "mensagem": "Conta de Analista Principal não localizada no banco de dados.",
            },
        )
    return analista


@router.get(
    "/analistas",
    response_model=ListarAnalistasResponse,
    summary="Listar Analistas Principais cadastrados (Exclusivo PowerUser)",
)
@limiter.limit("30/minute")
async def listar_analistas_principais(
    request: Request,
    user: dict = Depends(require_role("POWER_USER")),
    db: AsyncSession = Depends(get_db),
):
    stmt_analistas = (
        select(Usuario)
        .where(Usuario.role == "ANALISTA", Usuario.ativo.is_(True))
        .order_by(Usuario.criado_em.desc())
        .limit(500)
    )
    res_analistas = await db.execute(stmt_analistas)
    analistas = list(res_analistas.scalars().all())

    stmt_auxiliares = (
        select(Usuario)
        .where(Usuario.role == "AUXILIAR", Usuario.ativo.is_(True))
        .order_by(Usuario.criado_em.asc())
        .limit(500)
    )
    res_auxiliares = await db.execute(stmt_auxiliares)
    auxiliares = list(res_auxiliares.scalars().all())

    aux_por_principal: dict[uuid.UUID, list[AuxiliarItemResponse]] = {}
    for aux in auxiliares:
        if aux.analista_principal_id:
            aux_por_principal.setdefault(aux.analista_principal_id, []).append(
                AuxiliarItemResponse(
                    id=str(aux.id),
                    nome=aux.nome,
                    email=aux.email or "",
                    criadoEm=aux.criado_em.isoformat(),
                )
            )

    dados = [
        AnalistaPrincipalItemResponse(
            id=str(a.id),
            nome=a.nome,
            email=a.email or "",
            crea=a.crea or "",
            criadoEm=a.criado_em.isoformat(),
            auxiliares=aux_por_principal.get(a.id, []),
        )
        for a in analistas
    ]
    return ListarAnalistasResponse(sucesso=True, dados=dados)


@router.post(
    "/analistas",
    response_model=AnalistaPrincipalItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar novo Analista Principal com Nome, Gmail e CREA (Exclusivo PowerUser)",
)
@limiter.limit("15/minute")
async def criar_analista_principal(
    request: Request,
    payload: CriarAnalistaRequest,
    user: dict = Depends(require_role("POWER_USER")),
    db: AsyncSession = Depends(get_db),
):
    email_limpo = payload.email.strip().lower()
    nome_limpo = html.escape(payload.nome.strip())
    crea_limpo = html.escape(payload.crea.strip())

    # FND-20: validar domínio institucional se configurado
    from src.core.config import settings as _s

    dominios = _s.ANALISTAS_DOMINIOS_PERMITIDOS
    if dominios:
        sufixo_ok = any(email_limpo.endswith(f"@{d.lower()}") for d in dominios)
        if not sufixo_ok:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "sucesso": False,
                    # Mensagem genérica para não revelar a lista (FND-20 oráculo)
                    "mensagem": "O e-mail informado não é elegível para este perfil.",
                },
            )

    stmt_dup = select(Usuario).where(func.lower(Usuario.email) == email_limpo)
    res_dup = await db.execute(stmt_dup)
    if res_dup.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "sucesso": False,
                # FND-20: mensagem genérica para não revelar existência de conta
                "mensagem": "Não foi possível concluir a operação. Verifique os dados informados.",
            },
        )

    novo = Usuario(
        email=email_limpo,
        nome=nome_limpo,
        crea=crea_limpo,
        role="ANALISTA",
        provedor="GOOGLE",
        ativo=True,
    )
    db.add(novo)
    try:
        await db.commit()
    except IntegrityError as err:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "sucesso": False,
                "mensagem": f"O e-mail '{email_limpo}' já está cadastrado no sistema.",
            },
        ) from err
    await db.refresh(novo)

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.CONTA_ANALISTA_CRIADA,
        entidade="usuario",
        entidade_id=str(novo.id),
        user=user,
        payload_para_hash={"email": email_limpo},
    )

    return AnalistaPrincipalItemResponse(
        id=str(novo.id),
        nome=novo.nome,
        email=novo.email or "",
        crea=novo.crea or "",
        criadoEm=novo.criado_em.isoformat(),
        auxiliares=[],
    )


@router.patch(
    "/analistas/{analista_id}/desativar",
    status_code=status.HTTP_200_OK,
    summary="Desativar Analista Principal (soft-delete com motivo, Exclusivo PowerUser)",
)
@limiter.limit("15/minute")
async def desativar_analista_principal(
    request: Request,
    analista_id: str,
    motivo: str = Body(..., min_length=5, max_length=500, embed=True),
    user: dict = Depends(require_role("POWER_USER")),
    db: AsyncSession = Depends(get_db),
):
    """
    FND-08: Soft-delete — seta ativo=False com motivo obrigatório registrado em auditoria.
    Hard delete nunca é exposto por API.
    """
    try:
        uid = uuid.UUID(analista_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"sucesso": False, "mensagem": "ID de analista inválido."},
        ) from e

    stmt = select(Usuario).where(Usuario.id == uid, Usuario.role == "ANALISTA")
    res = await db.execute(stmt)
    analista = res.scalar_one_or_none()
    if not analista:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"sucesso": False, "mensagem": "Analista Principal não encontrado."},
        )
    if not analista.ativo:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"sucesso": False, "mensagem": "Analista já está inativo."},
        )

    analista.ativo = False
    # Desativa auxiliares vinculados em cascata
    res_aux = await db.execute(
        select(Usuario).where(
            Usuario.analista_principal_id == analista.id,
            Usuario.ativo.is_(True),
        )
    )
    auxiliares_afetados = list(res_aux.scalars().all())
    for aux in auxiliares_afetados:
        aux.ativo = False

    await db.commit()

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.CONTA_ANALISTA_DESATIVADA,
        entidade="usuario",
        entidade_id=str(analista.id),
        user=user,
        payload_para_hash={"email": analista.email, "motivo": motivo[:100]},
        detalhe=html.escape(motivo[:200]),
    )

    return {
        "sucesso": True,
        "mensagem": "Analista Principal desativado com sucesso.",
        "auxiliaresDesativados": len(auxiliares_afetados),
    }


@router.get(
    "/auxiliares",
    response_model=ListarAuxiliaresResponse,
    summary="Listar contas Auxiliares vinculadas ao Analista Principal logado",
)
@limiter.limit("30/minute")
async def listar_auxiliares(
    request: Request,
    user: dict = Depends(require_role("ANALISTA")),
    db: AsyncSession = Depends(get_db),
):
    principal = await _obter_analista_principal_logado(user, db)
    stmt = (
        select(Usuario)
        .where(
            Usuario.role == "AUXILIAR",
            Usuario.analista_principal_id == principal.id,
            Usuario.ativo.is_(True),
        )
        .order_by(Usuario.criado_em.desc())
        .limit(500)
    )
    res = await db.execute(stmt)
    auxiliares = list(res.scalars().all())

    return ListarAuxiliaresResponse(
        sucesso=True,
        dados=[
            AuxiliarItemResponse(
                id=str(aux.id),
                nome=aux.nome,
                email=aux.email or "",
                criadoEm=aux.criado_em.isoformat(),
            )
            for aux in auxiliares
        ],
    )


@router.post(
    "/auxiliares",
    response_model=AuxiliarItemResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar conta Auxiliar vinculada ao Analista Principal logado",
)
@limiter.limit("15/minute")
async def criar_auxiliar(
    request: Request,
    payload: CriarAuxiliarRequest,
    user: dict = Depends(require_role("ANALISTA")),
    db: AsyncSession = Depends(get_db),
):
    principal = await _obter_analista_principal_logado(user, db)
    email_limpo = payload.email.strip().lower()
    nome_limpo = html.escape(payload.nome.strip())

    stmt_dup = select(Usuario).where(func.lower(Usuario.email) == email_limpo)
    res_dup = await db.execute(stmt_dup)
    if res_dup.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "sucesso": False,
                "mensagem": f"O e-mail '{email_limpo}' já está cadastrado no sistema.",
            },
        )

    novo_aux = Usuario(
        email=email_limpo,
        nome=nome_limpo,
        role="AUXILIAR",
        provedor="GOOGLE",
        analista_principal_id=principal.id,
        ativo=True,
    )
    db.add(novo_aux)
    try:
        await db.commit()
    except IntegrityError as err:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "sucesso": False,
                "mensagem": f"O e-mail '{email_limpo}' já está cadastrado no sistema.",
            },
        ) from err
    await db.refresh(novo_aux)

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.CONTA_AUXILIAR_CRIADA,
        entidade="usuario",
        entidade_id=str(novo_aux.id),
        user=user,
        payload_para_hash={
            "email": email_limpo,
            "analista_principal_id": str(principal.id),
        },
    )

    return AuxiliarItemResponse(
        id=str(novo_aux.id),
        nome=novo_aux.nome,
        email=novo_aux.email or "",
        criadoEm=novo_aux.criado_em.isoformat(),
    )


@router.patch(
    "/auxiliares/{auxiliar_id}/desativar",
    status_code=status.HTTP_200_OK,
    summary="Desativar conta Auxiliar vinculada ao Analista Principal logado (soft-delete)",
)
@limiter.limit("15/minute")
async def desativar_auxiliar(
    request: Request,
    auxiliar_id: str,
    motivo: str = Body(..., min_length=5, max_length=500, embed=True),
    user: dict = Depends(require_role("ANALISTA")),
    db: AsyncSession = Depends(get_db),
):
    """
    FND-08: Soft-delete — seta ativo=False com motivo obrigatório registrado em auditoria.
    """
    principal = await _obter_analista_principal_logado(user, db)
    try:
        uid = uuid.UUID(auxiliar_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"sucesso": False, "mensagem": "ID de auxiliar inválido."},
        ) from e

    stmt = select(Usuario).where(
        Usuario.id == uid,
        Usuario.role == "AUXILIAR",
        Usuario.analista_principal_id == principal.id,
    )
    res = await db.execute(stmt)
    auxiliar = res.scalar_one_or_none()
    if not auxiliar:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "sucesso": False,
                "mensagem": "Conta auxiliar não encontrada ou não vinculada a este analista.",
            },
        )
    if not auxiliar.ativo:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"sucesso": False, "mensagem": "Auxiliar já está inativo."},
        )

    auxiliar.ativo = False
    await db.commit()

    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.CONTA_AUXILIAR_REMOVIDA,
        entidade="usuario",
        entidade_id=str(auxiliar.id),
        user=user,
        payload_para_hash={"email": auxiliar.email, "motivo": motivo[:100]},
        detalhe=html.escape(motivo[:200]),
    )

    return {"sucesso": True, "mensagem": "Conta auxiliar desativada com sucesso."}
