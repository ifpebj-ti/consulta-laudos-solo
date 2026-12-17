import asyncio
import uuid

import httpx
import pytest
from httpx import ASGITransport

from src.application.main import app
from src.core.security import create_access_token


@pytest.fixture
def token_analista() -> str:
    return create_access_token(
        "analista.dev@instituto.edu.br",
        "ANALISTA",
        extra_claims={
            "nome": "Analista Concorrencia",
            "crea": "PE-99999/D",
        },
    )


def _payload_novo_laudo(protocolo: str) -> dict:
    return {
        "protocolo": protocolo,
        "cpf_cliente": "52998224725",
        "cliente_nome": "Produtor Concorrencia",
        "propriedade": "Sitio Teste",
        "localizacao": "Belo Jardim - PE",
        "tipoAnalise": "fisico_quimica",
    }


def _payload_processar(versao_esperada: int) -> dict:
    return {
        "versaoEsperada": versao_esperada,
        "quimica": {
            "ph": 5.4,
            "fosforoAbsBruta": 0.612,
            "sodioMgL": 12.0,
            "potassioMgL": 45.0,
            "calcio": {"medido": 2.1, "branco": 0.0},
            "magnesio": {"medido": 0.85, "branco": 0.0},
            "aluminio": {"medido": 0.3, "branco": 0.0},
            "acidezPotencial": {"medido": 3.2, "branco": 0.0},
        },
        "granulometria": {
            "tfsa": 20.0,
            "areiaBecker": 15.9312,
            "areiaBeckerVazio": 4.492,
            "argilaBecker": 4.5824,
            "argilaBeckerVazio": 4.4899,
            "naohBecker": 4.479,
            "naohBeckerVazio": 4.4711,
        },
        "calibracao": {
            "a": 0.033,
            "b": 0.019,
            "r2": 0.9998,
            "pontos": [
                {"x": 0.0, "y": 0.02},
                {"x": 5.0, "y": 0.18},
                {"x": 10.0, "y": 0.35},
                {"x": 15.0, "y": 0.52},
                {"x": 20.0, "y": 0.68},
            ],
        },
    }


def test_concorrencia_salvar_rascunho(token_analista: str) -> None:
    protocolo = f"CONC-RASC-{uuid.uuid4().hex[:8].upper()}"
    headers = {"Authorization": f"Bearer {token_analista}"}

    async def _run() -> None:
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            criacao = await client.post(
                "/api/laudos", json=_payload_novo_laudo(protocolo), headers=headers
            )
            assert criacao.status_code == 201
            versao_inicial = criacao.json()["dados"]["versao"]

            valores_ph = [5.1, 5.2, 5.3, 5.4, 5.5]
            respostas = await asyncio.gather(
                *[
                    client.patch(
                        f"/api/laudos/{protocolo}/analise/rascunho",
                        json={
                            "versaoEsperada": versao_inicial,
                            "quimica": {"ph": ph},
                        },
                        headers=headers,
                    )
                    for ph in valores_ph
                ]
            )

            assert all(r.status_code != 500 for r in respostas)
            sucessos = [
                (ph, r)
                for ph, r in zip(valores_ph, respostas, strict=True)
                if r.status_code == 200
            ]
            conflitos = [r for r in respostas if r.status_code == 409]

            assert len(sucessos) == 1
            assert len(conflitos) == 4
            for r in conflitos:
                assert r.json()["detail"]["codigoErro"] == "CONFLITO_CONCORRENCIA"
                assert "Retry-After" in r.headers

            ph_vencedor = sucessos[0][0]
            atual = await client.get(
                f"/api/laudos/{protocolo}/analise", headers=headers
            )
            assert atual.status_code == 200
            dados = atual.json()["dados"]
            assert dados["versao"] == versao_inicial + 1
            assert dados["dadosBancada"]["quimica"]["ph"] == pytest.approx(ph_vencedor)

    asyncio.run(_run())


def test_concorrencia_processar_analise(token_analista: str) -> None:
    protocolo = f"CONC-PROC-{uuid.uuid4().hex[:8].upper()}"
    headers = {"Authorization": f"Bearer {token_analista}"}

    async def _run() -> None:
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            criacao = await client.post(
                "/api/laudos", json=_payload_novo_laudo(protocolo), headers=headers
            )
            assert criacao.status_code == 201
            versao_inicial = criacao.json()["dados"]["versao"]

            respostas = await asyncio.gather(
                *[
                    client.post(
                        f"/api/laudos/{protocolo}/analise/processar",
                        json=_payload_processar(versao_inicial),
                        headers=headers,
                    )
                    for _ in range(5)
                ]
            )

            assert all(r.status_code != 500 for r in respostas)
            sucessos = [r for r in respostas if r.status_code == 200]
            conflitos = [r for r in respostas if r.status_code == 409]

            assert len(sucessos) == 1
            assert len(conflitos) == 4
            for r in conflitos:
                assert r.json()["detail"]["codigoErro"] == "CONFLITO_CONCORRENCIA"

    asyncio.run(_run())


def test_concorrencia_homologar_laudo(token_analista: str) -> None:
    """
    FND-13 (auto-homologação bloqueada): o analista que processou não pode homologar.
    Usamos um token de POWER_USER para a homologação, que não está sujeito a esse bloqueio.
    """
    protocolo = f"CONC-HOMO-{uuid.uuid4().hex[:8].upper()}"
    headers_analista = {"Authorization": f"Bearer {token_analista}"}
    # Token de outro perfil (POWER_USER) para homologar — FND-13 não bloqueia PU
    token_pu = create_access_token(
        "poweruser@local",
        "POWER_USER",
        extra_claims={"nome": "PowerUser Concorrencia"},
    )
    headers_pu = {"Authorization": f"Bearer {token_pu}"}

    async def _run() -> None:
        transport = ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            criacao = await client.post(
                "/api/laudos",
                json=_payload_novo_laudo(protocolo),
                headers=headers_analista,
            )
            assert criacao.status_code == 201
            versao_inicial = criacao.json()["dados"]["versao"]

            proc = await client.post(
                f"/api/laudos/{protocolo}/analise/processar",
                json=_payload_processar(versao_inicial),
                headers=headers_analista,
            )
            assert proc.status_code == 200
            versao_proc = proc.json()["dados"]["novaVersao"]

            respostas = await asyncio.gather(
                *[
                    client.post(
                        f"/api/laudos/{protocolo}/homologar",
                        json={"versaoEsperada": versao_proc},
                        headers=headers_pu,
                    )
                    for _ in range(3)
                ]
            )

            assert all(r.status_code != 500 for r in respostas)
            sucessos = [r for r in respostas if r.status_code == 200]
            conflitos = [r for r in respostas if r.status_code == 409]

            assert len(sucessos) == 1
            assert len(conflitos) == 2
            for r in conflitos:
                assert r.json()["detail"]["codigoErro"] == "CONFLITO_CONCORRENCIA"

    asyncio.run(_run())
