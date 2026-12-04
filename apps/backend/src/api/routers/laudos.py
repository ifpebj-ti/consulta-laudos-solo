import asyncio
import os
import re

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.deps import authorize_laudo_access, pdf_download_semaphore
from src.core.config import settings
from src.core.database import get_db
from src.core.limiter import limiter
from src.models.laudo import Laudo
from src.schemas.laudo import SituacaoLaudoResponse
from src.services.analise_service import AnaliseService
from src.services.laudo_service import LaudoAuthService
from src.services.pdf_service import PdfService

router = APIRouter(prefix="/laudos", tags=["Laudos"])

# Regex para validação estrita do formato de protocolo (apenas alfanuméricos, ponto, sublinhado e hífen)
PROTOCOLO_REGEX = re.compile(r"^[A-Z0-9._-]{3,32}$")


def _validar_formato_protocolo(protocolo: str) -> str:
    clean_protocolo = protocolo.strip().upper()
    if (
        not PROTOCOLO_REGEX.fullmatch(clean_protocolo)
        or ".." in clean_protocolo
        or "/" in clean_protocolo
        or "\\" in clean_protocolo
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "sucesso": False,
                "mensagem": "Protocolo com caracteres inválidos.",
            },
        )
    return clean_protocolo


@router.get("/{protocolo}", response_model=SituacaoLaudoResponse)
@limiter.limit("30/minute")
async def consultar_situacao_laudo(
    request: Request,
    protocolo: str,
    user: dict = Depends(authorize_laudo_access),
    db: AsyncSession = Depends(get_db),
):
    """
    Retorna a situação atualizada do laudo para acompanhamento pelo cliente, analista ou administrador.
    """
    clean_protocolo = _validar_formato_protocolo(protocolo)
    stmt = (
        select(Laudo)
        .options(selectinload(Laudo.bancada), selectinload(Laudo.resultado_calculado))
        .where(func.upper(Laudo.protocolo) == clean_protocolo)
    )
    res = await db.execute(stmt)
    laudo = res.scalar_one_or_none()
    if not laudo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "sucesso": False,
                "mensagem": "Laudo não encontrado para o protocolo informado.",
            },
        )
    if user.get("role") in ("ANALISTA", "AUXILIAR"):
        AnaliseService._validar_acesso_laudo(laudo, user)

    detalhe = LaudoAuthService.construir_detalhe_laudo(laudo)
    return SituacaoLaudoResponse(sucesso=True, laudo=detalhe)


@router.get("/{protocolo}/pdf")
@limiter.limit("10/minute")
async def baixar_pdf_laudo(
    request: Request,
    protocolo: str,
    user: dict = Depends(authorize_laudo_access),
    db: AsyncSession = Depends(get_db),
):
    """
    Geração sob demanda e download do arquivo PDF oficial do laudo.
    Proteções aplicadas (SEC-001):
    - RBAC / BOLA: Cliente só pode baixar o PDF do seu próprio protocolo; Analista/Auxiliar apenas da sua equipe.
    - Path Traversal (CodeQL py/path-injection): Validação por regex estrita,
      extração com os.path.basename e contenção canônica com os.path.realpath/startswith.
    - DoS: Semáforo assíncrono com timeout + geração em threadpool para não bloquear o event loop.
    - Rate Limit: 10 downloads/minuto por IP.
    """
    clean_protocolo = _validar_formato_protocolo(protocolo)

    # 1. Consulta o laudo no banco de dados para geração do PDF sob demanda
    stmt = (
        select(Laudo)
        .options(selectinload(Laudo.bancada), selectinload(Laudo.resultado_calculado))
        .where(func.upper(Laudo.protocolo) == clean_protocolo)
    )
    res = await db.execute(stmt)
    laudo = res.scalar_one_or_none()

    if laudo and user.get("role") in ("ANALISTA", "AUXILIAR"):
        AnaliseService._validar_acesso_laudo(laudo, user)

    if laudo and laudo.status == "CONCLUIDO":
        try:
            await asyncio.wait_for(pdf_download_semaphore.acquire(), timeout=15.0)
        except asyncio.TimeoutError as err:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "sucesso": False,
                    "mensagem": "Servidor ocupado gerando laudos. Tente novamente em instantes.",
                },
                headers={"Retry-After": "10"},
            ) from err
        try:
            pdf_bytes = await asyncio.to_thread(
                PdfService.gerar_pdf,
                laudo,
                laudo.bancada,
                laudo.resultado_calculado,
            )
        finally:
            pdf_download_semaphore.release()

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="laudo-{clean_protocolo}.pdf"',
                "Cache-Control": "private, no-store",
            },
        )

    # 2. Fallback para arquivo estático no STORAGE_DIR (compatibilidade legada / testes)
    safe_filename = os.path.basename(f"{clean_protocolo}.pdf")
    base_storage = os.path.realpath(settings.STORAGE_DIR)
    target_path = os.path.realpath(os.path.join(base_storage, safe_filename))

    if target_path.startswith(base_storage + os.sep) and os.path.isfile(target_path):
        try:
            await asyncio.wait_for(pdf_download_semaphore.acquire(), timeout=15.0)
        except asyncio.TimeoutError as err:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "sucesso": False,
                    "mensagem": "Servidor ocupado gerando laudos. Tente novamente em instantes.",
                },
                headers={"Retry-After": "10"},
            ) from err
        try:
            return FileResponse(
                path=target_path,
                media_type="application/pdf",
                filename=f"laudo-{clean_protocolo}.pdf",
            )
        finally:
            pdf_download_semaphore.release()

    # 3. Se o laudo existe no banco mas ainda não foi homologado, retorna 409 Conflict
    if laudo:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "sucesso": False,
                "mensagem": "O PDF deste laudo ainda não está disponível (aguardando homologação).",
                "codigoErro": "PDF_NAO_GERADO",
            },
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "sucesso": False,
            "mensagem": "Arquivo PDF do laudo não encontrado.",
        },
    )
