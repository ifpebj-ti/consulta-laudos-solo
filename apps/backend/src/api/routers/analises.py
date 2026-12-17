from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.deps import get_current_user, require_role, validar_protocolo_path
from src.core.audit import AuditAcao, registrar_auditoria
from src.core.database import get_db
from src.core.limiter import limiter
from src.schemas.analise import (
    CriarLaudoInput,
    CriarLaudoResponse,
    HomologarLaudoInput,
    HomologarLaudoResponse,
    ListarLaudosResponse,
    ObterAnaliseResponse,
    ProcessarAnaliseInput,
    ProcessarAnaliseResponse,
    RascunhoAnaliseInput,
    RascunhoSalvoResponse,
)
from src.services.analise_service import AnaliseService

router = APIRouter(prefix="/laudos", tags=["Análises Laboratoriais"])


@router.get(
    "",
    response_model=ListarLaudosResponse,
    status_code=status.HTTP_200_OK,
    summary="Listar laudos/amostras pertencentes ao escopo do analista autenticado",
)
@limiter.limit("60/minute")
async def listar_laudos(
    request: Request,
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    user: dict = Depends(require_role(("ANALISTA", "AUXILIAR", "POWER_USER"))),
    db: AsyncSession = Depends(get_db),
):
    """
    Lista os laudos pertencentes ao Analista Principal (ou todos quando POWER_USER).
    """
    resultado = await AnaliseService.listar_laudos(
        usuario=user, db=db, limit=limit, offset=offset
    )
    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LISTAGEM_LAUDOS,
        entidade="laudo",
        user=user,
    )
    return resultado


@router.post(
    "",
    response_model=CriarLaudoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar nova amostra / laudo para análise laboratorial",
)
@limiter.limit("20/minute")
async def criar_laudo(
    request: Request,
    payload: CriarLaudoInput,
    user: dict = Depends(require_role(("ANALISTA", "AUXILIAR", "POWER_USER"))),
    db: AsyncSession = Depends(get_db),
):
    """
    Cadastra uma nova amostra/laudo e inicializa uma bancada limpa associada.
    Exige perfil de acesso ANALISTA, AUXILIAR ou POWER_USER.
    """
    resultado = await AnaliseService.criar_laudo(payload=payload, usuario=user, db=db)
    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LAUDO_CRIADO,
        entidade="laudo",
        entidade_id=payload.protocolo,
        user=user,
    )
    return resultado


@router.get(
    "/{protocolo}/analise",
    response_model=ObterAnaliseResponse,
    status_code=status.HTTP_200_OK,
    summary="Obter dados de bancada da análise laboratorial",
)
@limiter.limit("60/minute")
async def obter_analise(
    request: Request,
    _auth_user: dict = Depends(get_current_user),
    protocolo: str = Depends(validar_protocolo_path),
    user: dict = Depends(require_role(("ANALISTA", "AUXILIAR", "POWER_USER"))),
    db: AsyncSession = Depends(get_db),
):
    """
    Retorna os dados de bancada brutos, metadados da amostra, rascunho e curva de calibração.
    Valida que o laudo pertence ao escopo do analista autenticado (POWER_USER tem acesso global).
    """
    return await AnaliseService.obter_analise(protocolo=protocolo, db=db, usuario=user)


@router.patch(
    "/{protocolo}/analise/rascunho",
    response_model=RascunhoSalvoResponse,
    status_code=status.HTTP_200_OK,
    summary="Salvar rascunho incremental da análise (Auto-Save)",
)
@limiter.limit("60/minute")
async def salvar_rascunho(
    request: Request,
    payload: RascunhoAnaliseInput,
    _auth_user: dict = Depends(get_current_user),
    protocolo: str = Depends(validar_protocolo_path),
    user: dict = Depends(require_role(("ANALISTA", "AUXILIAR", "POWER_USER"))),
    db: AsyncSession = Depends(get_db),
):
    """
    Salva incrementalmente dados parciais de bancada.
    Valida concorrência otimista com base no campo versaoEsperada.
    Exige perfil de acesso ANALISTA, AUXILIAR (do mesmo escopo) ou POWER_USER.
    """
    resultado = await AnaliseService.salvar_rascunho(
        protocolo=protocolo,
        payload=payload,
        usuario=user,
        db=db,
    )
    # FND-04: registrar se PowerUser escreveu no laudo de outro analista
    laudo_atual = await AnaliseService._get_laudo_simples(protocolo, db)
    if laudo_atual and AnaliseService._e_escrita_poweruser_cruzada(laudo_atual, user):
        await registrar_auditoria(
            db=db,
            request=request,
            acao=AuditAcao.LAUDO_ESCRITA_POWERUSER_CRUZADA,
            entidade="laudo",
            entidade_id=protocolo,
            user=user,
            detalhe=f"rascunho salvo em laudo de {laudo_atual.analista_id}",
        )
    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.BANCADA_RASCUNHO_SALVO,
        entidade="laudo",
        entidade_id=protocolo,
        user=user,
    )
    return resultado


@router.post(
    "/{protocolo}/analise/processar",
    response_model=ProcessarAnaliseResponse,
    status_code=status.HTTP_200_OK,
    summary="Salvar e processar cálculos agronômicos oficiais da análise",
)
@limiter.limit("20/minute")
async def processar_analise(
    request: Request,
    payload: ProcessarAnaliseInput,
    _auth_user: dict = Depends(get_current_user),
    protocolo: str = Depends(validar_protocolo_path),
    user: dict = Depends(require_role(("ANALISTA", "AUXILIAR", "POWER_USER"))),
    db: AsyncSession = Depends(get_db),
):
    """
    Valida a completude de bancada, reexecuta cálculos oficiais agronômicos,
    grava os resultados consolidados e avança o status para AGUARDANDO_HOMOLOGACAO.
    Exige perfil de acesso ANALISTA, AUXILIAR (do mesmo escopo) ou POWER_USER.
    """
    resultado = await AnaliseService.processar_analise(
        protocolo=protocolo,
        payload=payload,
        usuario=user,
        db=db,
    )
    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.BANCADA_PROCESSADA,
        entidade="laudo",
        entidade_id=protocolo,
        user=user,
    )
    return resultado


@router.post(
    "/{protocolo}/homologar",
    response_model=HomologarLaudoResponse,
    status_code=status.HTTP_200_OK,
    summary="Homologar e assinar digitalmente o laudo técnico",
)
@limiter.limit("20/minute")
async def homologar_laudo(
    request: Request,
    payload: HomologarLaudoInput,
    _auth_user: dict = Depends(get_current_user),
    protocolo: str = Depends(validar_protocolo_path),
    user: dict = Depends(require_role(("ANALISTA", "POWER_USER"))),
    db: AsyncSession = Depends(get_db),
):
    """
    Homologa o laudo técnico alterando seu status para CONCLUIDO e liberando
    a geração do PDF oficial sob demanda para o cliente.
    Permitido ao Analista Principal (ANALISTA) e ao POWER_USER.
    """
    resultado = await AnaliseService.homologar_laudo(
        protocolo=protocolo,
        payload=payload,
        usuario=user,
        db=db,
    )
    # FND-04: registrar se PowerUser homologou laudo de outro analista
    laudo_hom = await AnaliseService._get_laudo_simples(protocolo, db)
    if laudo_hom and AnaliseService._e_escrita_poweruser_cruzada(laudo_hom, user):
        await registrar_auditoria(
            db=db,
            request=request,
            acao=AuditAcao.LAUDO_ESCRITA_POWERUSER_CRUZADA,
            entidade="laudo",
            entidade_id=protocolo,
            user=user,
            detalhe=f"homologado em laudo de {laudo_hom.analista_id}",
        )
    await registrar_auditoria(
        db=db,
        request=request,
        acao=AuditAcao.LAUDO_HOMOLOGADO,
        entidade="laudo",
        entidade_id=protocolo,
        user=user,
    )
    return resultado
