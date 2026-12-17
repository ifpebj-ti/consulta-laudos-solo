import html
import math
import re
from datetime import datetime, timezone
from typing import Any, NoReturn

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.orm.exc import StaleDataError

from src.core.validators import sanitizar_texto_livre
from src.models.analise_bancada import AnaliseBancada
from src.models.laudo import Laudo
from src.models.resultado_calculado import ResultadoCalculado
from src.schemas.analise import (
    AmostraInfoSchema,
    CalculosOficiaisSchema,
    CalibracaoLinearSchema,
    CampoComBrancoSchema,
    CampoComFatorSchema,
    CriarLaudoDataSchema,
    CriarLaudoInput,
    CriarLaudoResponse,
    DadosBancadaSchema,
    GranulometriaRascunhoSchema,
    HomologarLaudoDataSchema,
    HomologarLaudoInput,
    HomologarLaudoResponse,
    LaudoResumoItemSchema,
    ListarLaudosResponse,
    ObterAnaliseDataSchema,
    ObterAnaliseResponse,
    PontoCalibracaoSchema,
    ProcessarAnaliseDataSchema,
    ProcessarAnaliseInput,
    ProcessarAnaliseResponse,
    QuimicaRascunhoSchema,
    RascunhoAnaliseInput,
    RascunhoSalvoDataSchema,
    RascunhoSalvoResponse,
)
from src.services.calculos_service import (
    FATOR_DILUICAO_FOSFORO_PADRAO,
    FATOR_NAOH_PADRAO,
    calcular_acidez_potencial,
    calcular_complexo_sortivo,
    calcular_concentracao_fosforo,
    calcular_granulometria,
    calcular_valor_liquido,
    classificar_textura,
    converter_k_para_cmolc,
    converter_na_para_cmolc,
)


def _mascarar_cpf(cpf: str) -> str:
    """Fallback local para mascarar CPF sem importar LaudoAuthService na camada de serviço."""
    if len(cpf) != 11:
        return "***.***.***-**"
    return f"***.{cpf[3:6]}.{cpf[6:9]}-**"


class AnaliseService:
    @staticmethod
    def _raise_conflito_concorrencia(mensagem: str | None = None) -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "sucesso": False,
                "mensagem": mensagem
                or "Conflito de edição: a análise foi atualizada por outro analista ou aba. Recarregue os dados mais recentes.",
                "codigoErro": "CONFLITO_CONCORRENCIA",
            },
            headers={"Retry-After": "1"},
        )

    @staticmethod
    def _is_erro_lock_concorrencia(err: OperationalError) -> bool:
        texto = str(err).lower()
        return (
            "locked" in texto or "deadlock" in texto or "could not serialize" in texto
        )

    @staticmethod
    def _obter_escopo_analista(usuario: dict[str, Any] | None) -> str:
        if not usuario:
            return ""
        escopo = (
            usuario.get("escopoAnalistaId")
            or usuario.get("email")
            or usuario.get("sub")
            or ""
        )
        return str(escopo).strip()

    @staticmethod
    async def _get_laudo_simples(protocolo: str, db: AsyncSession) -> "Laudo | None":
        """Busca leve do laudo (sem selectinload) para verificações de FND-04."""
        from sqlalchemy import func, select

        from src.models.laudo import Laudo as _Laudo

        r = await db.execute(
            select(_Laudo).where(func.upper(_Laudo.protocolo) == protocolo.upper())
        )
        return r.scalar_one_or_none()

    @staticmethod
    def _e_escrita_poweruser_cruzada(laudo: Laudo, usuario: dict[str, Any]) -> bool:
        """Retorna True quando um PowerUser escreve num laudo de outro analista (FND-04)."""
        if usuario.get("role") != "POWER_USER":
            return False
        escopo_pu = AnaliseService._obter_escopo_analista(usuario)
        return bool(
            laudo.analista_id and laudo.analista_id.strip().lower() != escopo_pu.lower()
        )

    @staticmethod
    def _validar_acesso_laudo(laudo: Laudo, usuario: dict[str, Any] | None) -> None:
        if not usuario:
            return
        if usuario.get("role") == "POWER_USER":
            # FND-04: acesso permitido globalmente, mas registramos se for escrita cruzada.
            # O registro em auditoria ocorre no caller (router) após a operação.
            return
        if not laudo.analista_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "sucesso": False,
                    "mensagem": "Você não possui permissão para acessar ou modificar este laudo.",
                },
            )
        escopo = AnaliseService._obter_escopo_analista(usuario)
        if not escopo or laudo.analista_id.strip().lower() != escopo.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "sucesso": False,
                    "mensagem": "Você não possui permissão para acessar ou modificar o laudo de outro analista.",
                },
            )

    @staticmethod
    async def listar_laudos(
        usuario: dict[str, Any], db: AsyncSession, limit: int = 50, offset: int = 0
    ) -> ListarLaudosResponse:
        stmt = select(Laudo)
        if usuario.get("role") != "POWER_USER":
            escopo = AnaliseService._obter_escopo_analista(usuario)
            stmt = stmt.where(func.lower(Laudo.analista_id) == escopo.lower())
        stmt = stmt.order_by(Laudo.criado_em.desc()).offset(offset).limit(limit)
        res = await db.execute(stmt)
        laudos = list(res.scalars().all())

        dados = [
            LaudoResumoItemSchema(
                protocolo=item.protocolo,
                # FND-07: CPF mascarado — integral só no detalhe
                cpfClienteMascarado=_mascarar_cpf(item.cpf_cliente),
                solicitante=item.cliente_nome,
                propriedade=item.propriedade,
                localizacao=item.localizacao,
                areaIdentificacao=item.area_identificacao,
                areaHectares=item.area_hectares,
                profundidadeColeta=item.profundidade_coleta,
                cultivo=item.cultivo,
                dataRecebimento=item.data_recebimento,
                tipoAnalise=item.tipo_analise,
                culturaExistente=item.cultura_existente,
                # FND-07: e-mail e telefone omitidos na listagem
                status=item.status,
                # FND-22: versao e atualizadoPor removidos da listagem
                criadoEm=item.criado_em.isoformat(),
                responsavelNome=item.analista_nome,
                responsavelCrea=item.analista_crea,
            )
            for item in laudos
        ]
        return ListarLaudosResponse(sucesso=True, dados=dados)

    @staticmethod
    async def criar_laudo(
        payload: CriarLaudoInput, usuario: dict, db: AsyncSession
    ) -> CriarLaudoResponse:
        """
        Cadastra uma nova amostra/laudo e inicializa uma bancada limpa associada.
        Aplica sanitização preventiva e validações contra SQLi e conflitos de chave única.
        """
        # Limpar e validar CPF (somente dígitos)
        cpf_limpo = re.sub(r"\D", "", payload.cpf_cliente)
        if len(cpf_limpo) != 11:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "sucesso": False,
                    "mensagem": "O CPF do cliente deve conter exatamente 11 dígitos numéricos.",
                },
            )

        protocolo_sanitizado = payload.protocolo.strip().upper()
        # Verificar duplicidade de protocolo (case-insensitive)
        stmt = select(Laudo).where(func.upper(Laudo.protocolo) == protocolo_sanitizado)
        res = await db.execute(stmt)
        existente = res.scalar_one_or_none()
        if existente:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "sucesso": False,
                    "mensagem": f"O protocolo '{protocolo_sanitizado}' já está cadastrado no sistema.",
                },
            )

        # Sanitização de textos contra HTML/Script injection e spoofing tipográfico
        nome_cliente = html.escape(sanitizar_texto_livre(payload.cliente_nome))
        propriedade = html.escape(sanitizar_texto_livre(payload.propriedade))
        analista_email = usuario.get("email") or usuario.get("sub") or "analista"
        escopo_analista = (
            AnaliseService._obter_escopo_analista(usuario) or analista_email
        )
        responsavel_nome = (
            usuario.get("responsavelNome") or usuario.get("nome") or analista_email
        )
        responsavel_crea = usuario.get("responsavelCrea") or usuario.get("crea")

        novo_laudo = Laudo(
            protocolo=protocolo_sanitizado,
            cpf_cliente=cpf_limpo,
            cliente_nome=nome_cliente,
            propriedade=propriedade,
            localizacao=(
                html.escape(sanitizar_texto_livre(payload.localizacao))
                if payload.localizacao
                else None
            ),
            area_identificacao=(
                html.escape(sanitizar_texto_livre(payload.areaIdentificacao))
                if payload.areaIdentificacao
                else None
            ),
            area_hectares=(
                html.escape(sanitizar_texto_livre(payload.areaHectares))
                if payload.areaHectares
                else None
            ),
            profundidade_coleta=(
                html.escape(sanitizar_texto_livre(payload.profundidadeColeta))
                if payload.profundidadeColeta
                else None
            ),
            cultivo=(
                html.escape(sanitizar_texto_livre(payload.cultivo))
                if payload.cultivo
                else None
            ),
            data_recebimento=(
                payload.dataRecebimento.isoformat() if payload.dataRecebimento else None
            ),
            tipo_analise=payload.tipoAnalise,
            cultura_existente=(
                html.escape(sanitizar_texto_livre(payload.culturaExistente))
                if payload.culturaExistente
                else None
            ),
            email_cliente=payload.email.strip() if payload.email else None,
            telefone_cliente=payload.telefone.strip() if payload.telefone else None,
            analista_id=escopo_analista,
            analista_nome=responsavel_nome,
            analista_crea=responsavel_crea,
            status="EM_ANALISE",
            versao=1,
            atualizado_por=analista_email,
        )
        db.add(novo_laudo)
        await db.flush()

        # Inicializa a bancada vinculada
        nova_bancada = AnaliseBancada(laudo_id=novo_laudo.id)
        db.add(nova_bancada)
        try:
            await db.commit()
        except IntegrityError as err:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "sucesso": False,
                    "mensagem": f"O protocolo '{protocolo_sanitizado}' já está cadastrado no sistema.",
                },
            ) from err
        await db.refresh(novo_laudo)

        return CriarLaudoResponse(
            sucesso=True,
            mensagem="Nova amostra cadastrada com sucesso.",
            dados=CriarLaudoDataSchema(
                protocolo=novo_laudo.protocolo,
                cliente_nome=novo_laudo.cliente_nome,
                propriedade=novo_laudo.propriedade,
                status=novo_laudo.status,
                versao=novo_laudo.versao,
                criadoEm=novo_laudo.criado_em.isoformat(),
                analistaNome=novo_laudo.analista_nome,
                analistaCrea=novo_laudo.analista_crea,
            ),
        )

    @staticmethod
    async def obter_analise(
        protocolo: str,
        db: AsyncSession,
        usuario: dict[str, Any] | None = None,
    ) -> ObterAnaliseResponse:
        """Obtém os dados da bancada laboratorial para o protocolo informado."""
        protocolo_norm = protocolo.strip().upper()
        query = (
            select(Laudo)
            .options(
                selectinload(Laudo.bancada), selectinload(Laudo.resultado_calculado)
            )
            .where(func.upper(Laudo.protocolo) == protocolo_norm)
        )
        result = await db.execute(query)
        laudo = result.scalar_one_or_none()

        if not laudo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "sucesso": False,
                    "mensagem": "Laudo ou amostra não localizada para o protocolo informado.",
                },
            )

        AnaliseService._validar_acesso_laudo(laudo, usuario)

        bancada = laudo.bancada
        if not bancada:
            # Inicializa bancada vazia
            bancada = AnaliseBancada(laudo_id=laudo.id)
            db.add(bancada)
            await db.commit()
            await db.refresh(bancada)

        calib_pontos = None
        if bancada.calib_pontos:
            calib_pontos = [PontoCalibracaoSchema(**p) for p in bancada.calib_pontos]

        dados_bancada = DadosBancadaSchema(
            quimica=QuimicaRascunhoSchema(
                ph=bancada.ph,
                fosforoAbsBruta=bancada.fosforo_abs,
                fatorDiluicaoFosforo=(
                    bancada.fosforo_fator_diluicao
                    if bancada.fosforo_fator_diluicao is not None
                    else FATOR_DILUICAO_FOSFORO_PADRAO
                ),
                sodioMgL=bancada.sodio_mg_l,
                potassioMgL=bancada.potassio_mg_l,
                calcio=CampoComBrancoSchema(
                    medido=bancada.ca_medido, branco=bancada.ca_branco or 0.0
                ),
                magnesio=CampoComBrancoSchema(
                    medido=bancada.mg_medido, branco=bancada.mg_branco or 0.0
                ),
                aluminio=CampoComBrancoSchema(
                    medido=bancada.al_medido, branco=bancada.al_branco or 0.0
                ),
                acidezPotencial=CampoComFatorSchema(
                    medido=bancada.h_al_medido,
                    branco=bancada.h_al_branco or 0.0,
                    fator=(
                        bancada.h_al_fator
                        if bancada.h_al_fator is not None
                        else FATOR_NAOH_PADRAO
                    ),
                ),
            ),
            granulometria=GranulometriaRascunhoSchema(
                tfsa=bancada.tfsa,
                areiaBecker=bancada.areia_becker,
                areiaBeckerVazio=bancada.areia_vazio,
                argilaBecker=bancada.argila_becker,
                argilaBeckerVazio=bancada.argila_vazio,
                naohBecker=bancada.naoh_becker,
                naohBeckerVazio=bancada.naoh_vazio,
            ),
            calibracao=CalibracaoLinearSchema(
                a=bancada.calib_a,
                b=bancada.calib_b,
                r2=bancada.calib_r2,
                pontos=calib_pontos,
            ),
        )

        return ObterAnaliseResponse(
            sucesso=True,
            dados=ObterAnaliseDataSchema(
                protocolo=laudo.protocolo,
                status=laudo.status,
                versao=laudo.versao,
                amostra=AmostraInfoSchema(
                    solicitante=laudo.cliente_nome,
                    propriedade=laudo.propriedade,
                    dataColeta=(
                        laudo.criado_em.strftime("%Y-%m-%d")
                        if laudo.criado_em
                        else None
                    ),
                    cpfCliente=laudo.cpf_cliente,
                    localizacao=laudo.localizacao,
                    areaIdentificacao=laudo.area_identificacao,
                    areaHectares=laudo.area_hectares,
                    profundidadeColeta=laudo.profundidade_coleta,
                    cultivo=laudo.cultivo,
                    dataRecebimento=laudo.data_recebimento,
                    tipoAnalise=laudo.tipo_analise,
                    culturaExistente=laudo.cultura_existente,
                    email=laudo.email_cliente,
                    telefone=laudo.telefone_cliente,
                    responsavelNome=laudo.analista_nome,
                    responsavelCrea=laudo.analista_crea,
                ),
                dadosBancada=dados_bancada,
                atualizadoEm=(
                    laudo.atualizado_em.isoformat() if laudo.atualizado_em else None
                ),
                atualizadoPor=laudo.atualizado_por,
            ),
        )

    @staticmethod
    async def salvar_rascunho(
        protocolo: str,
        payload: RascunhoAnaliseInput,
        usuario: dict[str, Any],
        db: AsyncSession,
    ) -> RascunhoSalvoResponse:
        """Salva incrementalmente os dados parciais de bancada com bloqueio otimista."""
        protocolo_norm = protocolo.strip().upper()
        query = (
            select(Laudo)
            .options(selectinload(Laudo.bancada))
            .where(func.upper(Laudo.protocolo) == protocolo_norm)
        )
        result = await db.execute(query)
        laudo = result.scalar_one_or_none()

        if not laudo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "sucesso": False,
                    "mensagem": "Laudo ou amostra não localizada para o protocolo informado.",
                },
            )

        AnaliseService._validar_acesso_laudo(laudo, usuario)

        if laudo.status == "CONCLUIDO":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "sucesso": False,
                    "mensagem": "Este laudo já foi homologado e não pode mais ser editado.",
                    "codigoErro": "LAUDO_JA_HOMOLOGADO",
                },
            )

        # Bloqueio Concorrente Otimista (409 Conflict)
        if laudo.versao != payload.versaoEsperada:
            AnaliseService._raise_conflito_concorrencia()

        agora = datetime.now(timezone.utc)
        novo_status = (
            "EM_ANALISE"
            if laudo.status in ("PENDENTE", "AGUARDANDO_HOMOLOGACAO")
            else laudo.status
        )
        atualizado_por = usuario.get("email") or usuario.get("sub") or "analista"
        nova_versao = payload.versaoEsperada + 1

        try:
            stmt_update = (
                update(Laudo)
                .where(
                    Laudo.id == laudo.id,
                    Laudo.versao == payload.versaoEsperada,
                    Laudo.status != "CONCLUIDO",
                )
                .values(
                    status=novo_status,
                    versao=nova_versao,
                    atualizado_em=agora,
                    atualizado_por=atualizado_por,
                )
                .execution_options(synchronize_session=False)
            )
            res_update = await db.execute(stmt_update)
            if res_update.rowcount == 0:
                await db.rollback()
                AnaliseService._raise_conflito_concorrencia()

            bancada = laudo.bancada
            if not bancada:
                bancada = AnaliseBancada(laudo_id=laudo.id)
                db.add(bancada)

            # Atualizações Incrementais da Química
            if payload.quimica is not None:
                q = payload.quimica
                if q.ph is not None:
                    bancada.ph = q.ph
                if q.fosforoAbsBruta is not None:
                    bancada.fosforo_abs = q.fosforoAbsBruta
                if q.fatorDiluicaoFosforo is not None:
                    bancada.fosforo_fator_diluicao = q.fatorDiluicaoFosforo
                if q.sodioMgL is not None:
                    bancada.sodio_mg_l = q.sodioMgL
                if q.potassioMgL is not None:
                    bancada.potassio_mg_l = q.potassioMgL
                if q.calcio is not None:
                    if q.calcio.medido is not None:
                        bancada.ca_medido = q.calcio.medido
                    if q.calcio.branco is not None:
                        bancada.ca_branco = q.calcio.branco
                if q.magnesio is not None:
                    if q.magnesio.medido is not None:
                        bancada.mg_medido = q.magnesio.medido
                    if q.magnesio.branco is not None:
                        bancada.mg_branco = q.magnesio.branco
                if q.aluminio is not None:
                    if q.aluminio.medido is not None:
                        bancada.al_medido = q.aluminio.medido
                    if q.aluminio.branco is not None:
                        bancada.al_branco = q.aluminio.branco
                if q.acidezPotencial is not None:
                    if q.acidezPotencial.medido is not None:
                        bancada.h_al_medido = q.acidezPotencial.medido
                    if q.acidezPotencial.branco is not None:
                        bancada.h_al_branco = q.acidezPotencial.branco
                    if q.acidezPotencial.fator is not None:
                        bancada.h_al_fator = q.acidezPotencial.fator

            # Atualizações Incrementais da Granulometria
            if payload.granulometria is not None:
                g = payload.granulometria
                if g.tfsa is not None:
                    bancada.tfsa = g.tfsa
                if g.areiaBecker is not None:
                    bancada.areia_becker = g.areiaBecker
                if g.areiaBeckerVazio is not None:
                    bancada.areia_vazio = g.areiaBeckerVazio
                if g.argilaBecker is not None:
                    bancada.argila_becker = g.argilaBecker
                if g.argilaBeckerVazio is not None:
                    bancada.argila_vazio = g.argilaBeckerVazio
                if g.naohBecker is not None:
                    bancada.naoh_becker = g.naohBecker
                if g.naohBeckerVazio is not None:
                    bancada.naoh_vazio = g.naohBeckerVazio

            # Atualizações da Curva de Calibração
            if payload.calibracao is not None:
                c = payload.calibracao
                if c.a is not None:
                    bancada.calib_a = c.a
                if c.b is not None:
                    bancada.calib_b = c.b
                if c.r2 is not None:
                    bancada.calib_r2 = c.r2
                if c.pontos is not None:
                    bancada.calib_pontos = [p.model_dump() for p in c.pontos]

            bancada.atualizado_em = agora
            await db.commit()
        except (IntegrityError, StaleDataError) as err:
            await db.rollback()
            AnaliseService._raise_conflito_concorrencia()
            raise AssertionError("unreachable") from err
        except OperationalError as err:
            await db.rollback()
            if AnaliseService._is_erro_lock_concorrencia(err):
                AnaliseService._raise_conflito_concorrencia()
            raise

        return RascunhoSalvoResponse(
            sucesso=True,
            mensagem="Rascunho salvo com sucesso.",
            dados=RascunhoSalvoDataSchema(
                protocolo=laudo.protocolo,
                status=novo_status,
                novaVersao=nova_versao,
                salvoEm=agora.isoformat(),
            ),
        )

    @staticmethod
    async def processar_analise(
        protocolo: str,
        payload: ProcessarAnaliseInput,
        usuario: dict[str, Any],
        db: AsyncSession,
    ) -> ProcessarAnaliseResponse:
        """Valida completude, reexecuta cálculos no backend e avança para AGUARDANDO_HOMOLOGACAO."""
        protocolo_norm = protocolo.strip().upper()
        query = (
            select(Laudo)
            .options(
                selectinload(Laudo.bancada), selectinload(Laudo.resultado_calculado)
            )
            .where(func.upper(Laudo.protocolo) == protocolo_norm)
        )
        result = await db.execute(query)
        laudo = result.scalar_one_or_none()

        if not laudo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "sucesso": False,
                    "mensagem": "Laudo ou amostra não localizada para o protocolo informado.",
                },
            )

        AnaliseService._validar_acesso_laudo(laudo, usuario)

        if laudo.status == "CONCLUIDO":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "sucesso": False,
                    "mensagem": "Este laudo já foi homologado e não pode mais ser reprocessado.",
                    "codigoErro": "LAUDO_JA_HOMOLOGADO",
                },
            )

        # Concorrência Otimista
        if laudo.versao != payload.versaoEsperada:
            AnaliseService._raise_conflito_concorrencia()

        # Validação de Domínio e Completude Essencial (400 Bad Request)
        erros: list[str] = []
        if payload.granulometria.tfsa <= 0:
            erros.append(
                "O campo 'granulometria.tfsa' é obrigatório e deve ser maior que zero para processar os cálculos."
            )
        if payload.calibracao.a == 0:
            erros.append(
                "A curva de calibração de fósforo deve ser aplicada antes do processamento com coeficiente angular diferente de zero."
            )
        if payload.quimica.fatorDiluicaoFosforo <= 0:
            erros.append(
                "O campo 'quimica.fatorDiluicaoFosforo' deve ser maior que zero."
            )
        if payload.quimica.acidezPotencial.fator <= 0:
            erros.append(
                "O campo 'quimica.acidezPotencial.fator' (fator NaOH) deve ser maior que zero."
            )

        if erros:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "sucesso": False,
                    "mensagem": "Não é possível processar cálculos com parâmetros essenciais incompletos.",
                    "erros": erros,
                },
            )

        # 1. Cálculos de Líquidos e Cátions
        liq_ca = calcular_valor_liquido(
            payload.quimica.calcio.medido, payload.quimica.calcio.branco
        )
        liq_mg = calcular_valor_liquido(
            payload.quimica.magnesio.medido, payload.quimica.magnesio.branco
        )
        liq_al = calcular_valor_liquido(
            payload.quimica.aluminio.medido, payload.quimica.aluminio.branco
        )
        liq_h_al = calcular_acidez_potencial(
            payload.quimica.acidezPotencial.medido,
            payload.quimica.acidezPotencial.branco,
            payload.quimica.acidezPotencial.fator,
        )

        na_cmolc = converter_na_para_cmolc(payload.quimica.sodioMgL)
        k_cmolc = converter_k_para_cmolc(payload.quimica.potassioMgL)

        # 2. Complexo Sortivo
        sortivo = calcular_complexo_sortivo(
            ca=liq_ca,
            mg=liq_mg,
            al=liq_al,
            h_al=liq_h_al,
            na_cmolc=na_cmolc,
            k_cmolc=k_cmolc,
        )

        # 3. Granulometria e Textura
        granulo = calcular_granulometria(
            tfsa=payload.granulometria.tfsa,
            areia_becker=payload.granulometria.areiaBecker,
            areia_becker_vazio=payload.granulometria.areiaBeckerVazio,
            argila_becker=payload.granulometria.argilaBecker,
            argila_becker_vazio=payload.granulometria.argilaBeckerVazio,
            naoh_becker=payload.granulometria.naohBecker,
            naoh_becker_vazio=payload.granulometria.naohBeckerVazio,
        )

        pct_areia = granulo["pctAreia"]
        pct_silte = granulo["pctSilte"]
        pct_argila = granulo["pctArgila"]
        fracoes_validas = (
            pct_areia is not None
            and pct_silte is not None
            and pct_argila is not None
            and all(
                math.isfinite(f) and 0.0 <= f <= 100.0
                for f in (pct_areia, pct_silte, pct_argila)
            )
            and abs((pct_areia + pct_silte + pct_argila) - 100.0) <= 1.0
        )
        if not fracoes_validas:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "sucesso": False,
                    "mensagem": "As pesagens da granulometria produziram frações fisicamente inválidas (cada fração deve estar entre 0% e 100% e a soma deve ser 100%).",
                    "erros": [
                        "Frações granulométricas fora do intervalo físico permitido (0% a 100%)."
                    ],
                },
            )

        classe_textura = classificar_textura(pct_areia, pct_silte, pct_argila)

        # 4. Fósforo
        fosforo_calc = calcular_concentracao_fosforo(
            leitura_amostra=payload.quimica.fosforoAbsBruta,
            coef={"a": payload.calibracao.a, "b": payload.calibracao.b},
            fator_diluicao=payload.quimica.fatorDiluicaoFosforo,
        )
        fosforo_final = fosforo_calc["fosforo"] if fosforo_calc else 0.0

        valores_finitos = [
            sortivo["somaBases"],
            sortivo["ctcEfetiva"],
            sortivo["ctcPotencial"],
            sortivo["saturacaoBases"],
            sortivo["saturacaoAluminio"],
            granulo["pctAreia"],
            granulo["pctSilte"],
            granulo["pctArgila"],
            fosforo_final,
        ]
        if any(not math.isfinite(v) for v in valores_finitos):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "sucesso": False,
                    "mensagem": "Os parâmetros informados produziram valores numéricos inválidos.",
                },
            )

        agora = datetime.now(timezone.utc)
        atualizado_por = usuario.get("email") or usuario.get("sub") or "analista"
        nova_versao = payload.versaoEsperada + 1

        try:
            stmt_update = (
                update(Laudo)
                .where(
                    Laudo.id == laudo.id,
                    Laudo.versao == payload.versaoEsperada,
                    Laudo.status != "CONCLUIDO",
                )
                .values(
                    status="AGUARDANDO_HOMOLOGACAO",
                    versao=nova_versao,
                    atualizado_em=agora,
                    atualizado_por=atualizado_por,
                )
                .execution_options(synchronize_session=False)
            )
            res_update = await db.execute(stmt_update)
            if res_update.rowcount == 0:
                await db.rollback()
                AnaliseService._raise_conflito_concorrencia()

            # Persistência na Bancada
            bancada = laudo.bancada
            if not bancada:
                bancada = AnaliseBancada(laudo_id=laudo.id)
                db.add(bancada)

            bancada.ph = payload.quimica.ph
            bancada.fosforo_abs = payload.quimica.fosforoAbsBruta
            bancada.fosforo_fator_diluicao = payload.quimica.fatorDiluicaoFosforo
            bancada.sodio_mg_l = payload.quimica.sodioMgL
            bancada.potassio_mg_l = payload.quimica.potassioMgL
            bancada.ca_medido = payload.quimica.calcio.medido
            bancada.ca_branco = payload.quimica.calcio.branco
            bancada.mg_medido = payload.quimica.magnesio.medido
            bancada.mg_branco = payload.quimica.magnesio.branco
            bancada.al_medido = payload.quimica.aluminio.medido
            bancada.al_branco = payload.quimica.aluminio.branco
            bancada.h_al_medido = payload.quimica.acidezPotencial.medido
            bancada.h_al_branco = payload.quimica.acidezPotencial.branco
            bancada.h_al_fator = payload.quimica.acidezPotencial.fator

            bancada.tfsa = payload.granulometria.tfsa
            bancada.areia_becker = payload.granulometria.areiaBecker
            bancada.areia_vazio = payload.granulometria.areiaBeckerVazio
            bancada.argila_becker = payload.granulometria.argilaBecker
            bancada.argila_vazio = payload.granulometria.argilaBeckerVazio
            bancada.naoh_becker = payload.granulometria.naohBecker
            bancada.naoh_vazio = payload.granulometria.naohBeckerVazio

            bancada.calib_a = payload.calibracao.a
            bancada.calib_b = payload.calibracao.b
            bancada.calib_r2 = payload.calibracao.r2
            if payload.calibracao.pontos:
                bancada.calib_pontos = [
                    p.model_dump() for p in payload.calibracao.pontos
                ]

            bancada.atualizado_em = agora

            # Persistência nos Resultados Calculados (upsert defensivo)
            res_calc = laudo.resultado_calculado
            if not res_calc:
                stmt_res = select(ResultadoCalculado).where(
                    ResultadoCalculado.laudo_id == laudo.id
                )
                res_existing = await db.execute(stmt_res)
                res_calc = res_existing.scalar_one_or_none()
            if not res_calc:
                res_calc = ResultadoCalculado(
                    laudo_id=laudo.id,
                    soma_bases=0,
                    ctc_efetiva=0,
                    ctc_potencial=0,
                    saturacao_bases_v=0,
                    saturacao_al_m=0,
                    pct_areia=0,
                    pct_silte=0,
                    pct_argila=0,
                    classe_textural="",
                    fosforo_mg_dm3=0,
                )
                db.add(res_calc)

            res_calc.soma_bases = round(sortivo["somaBases"], 4)
            res_calc.ctc_efetiva = round(sortivo["ctcEfetiva"], 4)
            res_calc.ctc_potencial = round(sortivo["ctcPotencial"], 4)
            res_calc.saturacao_bases_v = round(sortivo["saturacaoBases"], 2)
            res_calc.saturacao_al_m = round(sortivo["saturacaoAluminio"], 2)
            res_calc.relacao_ca_mg = (
                round(sortivo["relacaoCaMg"], 2)
                if sortivo["relacaoCaMg"] is not None
                else None
            )
            res_calc.relacao_ca_k = (
                round(sortivo["relacaoCaK"], 2)
                if sortivo["relacaoCaK"] is not None
                else None
            )
            res_calc.relacao_mg_k = (
                round(sortivo["relacaoMgK"], 2)
                if sortivo["relacaoMgK"] is not None
                else None
            )

            res_calc.pct_areia = round(granulo["pctAreia"], 2)
            res_calc.pct_silte = round(granulo["pctSilte"], 2)
            res_calc.pct_argila = round(granulo["pctArgila"], 2)
            res_calc.classe_textural = classe_textura

            res_calc.fosforo_mg_dm3 = round(fosforo_final, 4)
            res_calc.calculado_em = agora

            await db.commit()
        except (IntegrityError, StaleDataError) as err:
            await db.rollback()
            AnaliseService._raise_conflito_concorrencia()
            raise AssertionError("unreachable") from err
        except OperationalError as err:
            await db.rollback()
            if AnaliseService._is_erro_lock_concorrencia(err):
                AnaliseService._raise_conflito_concorrencia()
            raise

        calculos_oficiais = CalculosOficiaisSchema(
            valoresLiquidos={
                "calcio": round(liq_ca, 2),
                "magnesio": round(liq_mg, 2),
                "aluminio": round(liq_al, 2),
                "acidezPotencial": round(liq_h_al, 2),
            },
            conversoes={
                "sodioCmolc": round(na_cmolc, 4),
                "potassioCmolc": round(k_cmolc, 4),
            },
            complexoSortivo={
                "somaBases": round(sortivo["somaBases"], 4),
                "ctcEfetiva": round(sortivo["ctcEfetiva"], 4),
                "ctcPotencial": round(sortivo["ctcPotencial"], 4),
                "saturacaoBases": round(sortivo["saturacaoBases"], 2),
                "saturacaoAluminio": round(sortivo["saturacaoAluminio"], 2),
                "relacaoCaMg": (
                    round(sortivo["relacaoCaMg"], 2)
                    if sortivo["relacaoCaMg"] is not None
                    else None
                ),
                "relacaoCaK": (
                    round(sortivo["relacaoCaK"], 2)
                    if sortivo["relacaoCaK"] is not None
                    else None
                ),
                "relacaoMgK": (
                    round(sortivo["relacaoMgK"], 2)
                    if sortivo["relacaoMgK"] is not None
                    else None
                ),
                "caSobreT": round(sortivo["caSobreT"], 2),
                "mgSobreT": round(sortivo["mgSobreT"], 2),
                "hAlSobreT": round(sortivo["hAlSobreT"], 2),
            },
            granulometria={
                "pesoAreia": round(granulo["pesoAreia"], 4),
                "pesoSecoNaoh": round(granulo["pesoSecoNaoh"], 4),
                "argila10mlCorrigido": round(granulo["argila10mlCorrigido"], 4),
                "argila1000ml": round(granulo["argila1000ml"], 2),
                "pctAreia": round(granulo["pctAreia"], 1),
                "pctSilte": round(granulo["pctSilte"], 1),
                "pctArgila": round(granulo["pctArgila"], 1),
                "classeTextural": classe_textura,
            },
            fosforo={
                "curva": round(fosforo_calc["curva"], 1) if fosforo_calc else 0.0,
                "concentracaoFinal": round(fosforo_final, 1),
            },
        )

        return ProcessarAnaliseResponse(
            sucesso=True,
            mensagem="Dados processados e cálculos consolidados com sucesso. Amostra pronta para homologação.",
            dados=ProcessarAnaliseDataSchema(
                protocolo=laudo.protocolo,
                status="AGUARDANDO_HOMOLOGACAO",
                novaVersao=nova_versao,
                calculosOficiais=calculos_oficiais,
                processadoEm=agora.isoformat(),
                processadoPor=atualizado_por,
            ),
        )

    @staticmethod
    async def homologar_laudo(
        protocolo: str,
        payload: HomologarLaudoInput,
        usuario: dict[str, Any],
        db: AsyncSession,
    ) -> HomologarLaudoResponse:
        """
        Homologa oficialmente o laudo (exclusivo para Analista Principal e POWER_USER),
        registrando data/hora e responsável técnico e liberando o PDF sob demanda.
        """
        protocolo_norm = protocolo.strip().upper()
        query = (
            select(Laudo)
            .options(
                selectinload(Laudo.bancada), selectinload(Laudo.resultado_calculado)
            )
            .where(func.upper(Laudo.protocolo) == protocolo_norm)
        )
        result = await db.execute(query)
        laudo = result.scalar_one_or_none()

        if not laudo:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "sucesso": False,
                    "mensagem": "Laudo ou amostra não localizada para o protocolo informado.",
                },
            )

        AnaliseService._validar_acesso_laudo(laudo, usuario)

        msg_conflito_homologar = (
            "Conflito de versão: a análise foi alterada em outra aba ou sessão. "
            "Recarregue os dados antes de homologar."
        )
        if laudo.versao != payload.versaoEsperada:
            AnaliseService._raise_conflito_concorrencia(msg_conflito_homologar)

        if laudo.status != "AGUARDANDO_HOMOLOGACAO":
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "sucesso": False,
                    "mensagem": "A análise precisa estar com os cálculos processados (status AGUARDANDO_HOMOLOGACAO) antes de ser homologada.",
                    "codigoErro": "ANALISE_NAO_PROCESSADA",
                },
            )

        # FND-13: bloquear auto-homologacao — analista nao pode assinar o laudo que ele mesmo processou.
        # POWER_USER eh registrado em auditoria (FND-04) mas nao bloqueado.
        analista_email = usuario.get("email") or usuario.get("sub") or "analista"
        if usuario.get("role") != "POWER_USER":
            ultimo_processador = laudo.atualizado_por or ""
            if (
                ultimo_processador
                and ultimo_processador.strip().lower() == analista_email.strip().lower()
            ):
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "sucesso": False,
                        "mensagem": (
                            "Auto-homologacao nao permitida: o analista que processou os calculos "
                            "nao pode assinar o proprio laudo. Solicite a homologacao a outro responsavel."
                        ),
                        "codigoErro": "AUTO_HOMOLOGACAO_BLOQUEADA",
                    },
                )
        agora = datetime.now(timezone.utc)
        responsavel_nome = (
            laudo.analista_nome
            or usuario.get("responsavelNome")
            or usuario.get("nome")
            or analista_email
        )
        responsavel_crea = (
            laudo.analista_crea or usuario.get("responsavelCrea") or usuario.get("crea")
        )
        nova_versao = payload.versaoEsperada + 1

        try:
            stmt_update = (
                update(Laudo)
                .where(
                    Laudo.id == laudo.id,
                    Laudo.versao == payload.versaoEsperada,
                    Laudo.status == "AGUARDANDO_HOMOLOGACAO",
                )
                .values(
                    status="CONCLUIDO",
                    versao=nova_versao,
                    analista_nome=responsavel_nome,
                    analista_crea=responsavel_crea,
                    homologado_em=agora,
                    homologado_por=analista_email,
                    atualizado_em=agora,
                    atualizado_por=analista_email,
                )
                .execution_options(synchronize_session=False)
            )
            res_update = await db.execute(stmt_update)
            if res_update.rowcount == 0:
                await db.rollback()
                AnaliseService._raise_conflito_concorrencia(msg_conflito_homologar)

            await db.commit()
        except (IntegrityError, StaleDataError) as err:
            await db.rollback()
            AnaliseService._raise_conflito_concorrencia(msg_conflito_homologar)
            raise AssertionError("unreachable") from err
        except OperationalError as err:
            await db.rollback()
            if AnaliseService._is_erro_lock_concorrencia(err):
                AnaliseService._raise_conflito_concorrencia(msg_conflito_homologar)
            raise

        return HomologarLaudoResponse(
            sucesso=True,
            mensagem="Laudo homologado e liberado para consulta com sucesso.",
            dados=HomologarLaudoDataSchema(
                protocolo=laudo.protocolo,
                status="CONCLUIDO",
                novaVersao=nova_versao,
                homologadoEm=agora.isoformat(),
                homologadoPor=analista_email,
                temPdfDisponivel=True,
                responsavelNome=responsavel_nome,
                responsavelCrea=responsavel_crea,
            ),
        )
