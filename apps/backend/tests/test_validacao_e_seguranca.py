import pytest
from fastapi.testclient import TestClient

from src.application.main import app
from src.core.security import create_access_token


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def token_analista() -> str:
    return create_access_token(
        "analista.dev@instituto.edu.br",
        "ANALISTA",
        extra_claims={"nome": "Analista Validacao"},
    )


@pytest.fixture
def token_cliente() -> str:
    return create_access_token(
        "cliente:LAB-2026-0142",
        "CLIENTE",
        extra_claims={"protocolo": "LAB-2026-0142"},
    )


def test_criar_laudo_rejeita_cpf_sem_checksum_valido(client, token_analista):
    res = client.post(
        "/api/laudos",
        json={
            "protocolo": "LAB-CPF-CHECK-01",
            "cpf_cliente": "12345678900",
            "cliente_nome": "Produtor Teste",
            "propriedade": "Sitio Teste",
        },
        headers={"Authorization": f"Bearer {token_analista}"},
    )
    assert res.status_code == 422


@pytest.mark.parametrize("protocolo_invalido", ["ABC", "LAB_2026_01", "AB/CD1234"])
def test_criar_laudo_rejeita_protocolo_incompativel_com_consulta(
    client, token_analista, protocolo_invalido
):
    res = client.post(
        "/api/laudos",
        json={
            "protocolo": protocolo_invalido,
            "cpf_cliente": "52998224725",
            "cliente_nome": "Produtor Teste",
            "propriedade": "Sitio Teste",
        },
        headers={"Authorization": f"Bearer {token_analista}"},
    )
    assert res.status_code == 422


@pytest.mark.parametrize(
    "path",
    [
        "/api/laudos/PROTO;BAD/pdf",
        "/api/laudos/AB/pdf",
        "/api/laudos/PROTO;BAD/analise",
    ],
)
def test_validacao_protocolo_antes_do_guard_para_cliente(client, token_cliente, path):
    res = client.get(path, headers={"Authorization": f"Bearer {token_cliente}"})
    assert res.status_code == 400
    assert res.json()["detail"]["mensagem"] == "Protocolo com caracteres inválidos."


def test_rota_analise_rejeita_protocolo_curto_com_400(client, token_analista):
    res = client.get(
        "/api/laudos/AB/analise",
        headers={"Authorization": f"Bearer {token_analista}"},
    )
    assert res.status_code == 400
    assert res.json()["detail"]["mensagem"] == "Protocolo com caracteres inválidos."


@pytest.mark.parametrize(
    "payload",
    [
        {"versaoEsperada": 1, "quimica": {"ph": True}},
        {"versaoEsperada": 1, "quimica": {"ph": "5.4"}},
        {"versaoEsperada": True, "quimica": {"ph": 5.4}},
        {"versaoEsperada": 1, "campoInexistente": 1},
        {"versaoEsperada": 1, "quimica": {"ph": -1}},
        {"versaoEsperada": 1, "quimica": {"ph": 15}},
        {"versaoEsperada": 1, "quimica": {"calcio": {"medido": 1.0, "branco": -0.5}}},
        {"versaoEsperada": 1, "calibracao": {"r2": 1.5}},
        {"versaoEsperada": 1, "granulometria": {"tfsa": 5000}},
    ],
)
def test_rascunho_rejeita_tipos_frouxos_extras_e_limites_agronomicos(
    client, token_analista, payload
):
    res = client.patch(
        "/api/laudos/LAB-2026-0142/analise/rascunho",
        json=payload,
        headers={"Authorization": f"Bearer {token_analista}"},
    )
    assert res.status_code == 422


def _payload_processar_base(versao: int) -> dict:
    return {
        "versaoEsperada": versao,
        "quimica": {
            "ph": 5.4,
            "fosforoAbsBruta": 0.612,
            "fatorDiluicaoFosforo": 10.0,
            "sodioMgL": 12.0,
            "potassioMgL": 45.0,
            "calcio": {"medido": 2.1, "branco": 0.0},
            "magnesio": {"medido": 0.85, "branco": 0.0},
            "aluminio": {"medido": 0.3, "branco": 0.0},
            "acidezPotencial": {"medido": 3.2, "branco": 0.0, "fator": 1.0},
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
        "calibracao": {"a": 0.033, "b": 0.019, "r2": 0.9998},
    }


def test_processar_rejeita_tipos_frouxos_e_extras(client, token_analista):
    headers = {"Authorization": f"Bearer {token_analista}"}
    base = _payload_processar_base(1)

    payload_bool = {**base, "quimica": {**base["quimica"], "ph": True}}
    assert (
        client.post(
            "/api/laudos/LAB-2026-0142/analise/processar",
            json=payload_bool,
            headers=headers,
        ).status_code
        == 422
    )

    payload_extra = {**base, "campoInexistente": 1}
    assert (
        client.post(
            "/api/laudos/LAB-2026-0142/analise/processar",
            json=payload_extra,
            headers=headers,
        ).status_code
        == 422
    )


def test_processar_recusa_granulometria_fisicamente_impossivel_antes_de_persistir(
    client, token_analista
):
    protocolo = "LAB-GRAN-INVALIDA-01"
    headers = {"Authorization": f"Bearer {token_analista}"}
    criacao = client.post(
        "/api/laudos",
        json={
            "protocolo": protocolo,
            "cpf_cliente": "52998224725",
            "cliente_nome": "Produtor Granulometria",
            "propriedade": "Sitio Granulo",
        },
        headers=headers,
    )
    assert criacao.status_code == 201
    versao = criacao.json()["dados"]["versao"]

    # Caso 1: areiaBecker < areiaBeckerVazio gera fração negativa
    payload_neg = _payload_processar_base(versao)
    payload_neg["granulometria"]["areiaBecker"] = 2.0
    payload_neg["granulometria"]["areiaBeckerVazio"] = 4.5
    res_neg = client.post(
        f"/api/laudos/{protocolo}/analise/processar",
        json=payload_neg,
        headers=headers,
    )
    assert res_neg.status_code == 400
    assert "erros" in res_neg.json()["detail"]

    # Caso 2: soma de areia + argila > 100% (silte negativo)
    payload_excesso = _payload_processar_base(versao)
    payload_excesso["granulometria"]["areiaBecker"] = 25.0
    payload_excesso["granulometria"]["areiaBeckerVazio"] = 4.0
    res_exc = client.post(
        f"/api/laudos/{protocolo}/analise/processar",
        json=payload_excesso,
        headers=headers,
    )
    assert res_exc.status_code == 400

    # Versão e status não foram alterados no banco
    atual = client.get(f"/api/laudos/{protocolo}/analise", headers=headers)
    assert atual.status_code == 200
    assert atual.json()["dados"]["versao"] == versao
    assert atual.json()["dados"]["status"] == "EM_ANALISE"


def test_lockout_consulta_publica_no_servidor(client):
    # 3 falhas consecutivas com protocolos distintos a partir do mesmo IP
    for i in range(3):
        res_falha = client.post(
            "/api/auth/cliente",
            json={"protocolo": f"INEXISTENTE-00{i}", "cpf": "52998224725"},
        )
        assert res_falha.status_code == 401

    # 4a tentativa (mesmo com dados válidos) deve ser bloqueada pelo lockout no servidor
    res_bloqueio = client.post(
        "/api/auth/cliente",
        json={"protocolo": "20101.2306", "cpf": "52998224725"},
    )
    assert res_bloqueio.status_code == 429
    assert res_bloqueio.json()["detail"]["codigoErro"] == "CONSULTA_BLOQUEADA"
    assert int(res_bloqueio.headers["Retry-After"]) > 0


def test_lockout_consulta_publica_limpa_apos_sucesso(client):
    # 2 falhas -> 1 sucesso -> 2 falhas não dispara bloqueio
    for i in range(2):
        assert (
            client.post(
                "/api/auth/cliente",
                json={"protocolo": f"INEXISTENTE-10{i}", "cpf": "52998224725"},
            ).status_code
            == 401
        )

    res_ok = client.post(
        "/api/auth/cliente",
        json={"protocolo": "20101.2306", "cpf": "52998224725"},
    )
    assert res_ok.status_code == 200

    for i in range(2):
        assert (
            client.post(
                "/api/auth/cliente",
                json={"protocolo": f"INEXISTENTE-20{i}", "cpf": "52998224725"},
            ).status_code
            == 401
        )


def test_higiene_health_headers_e_cors_acac(client):
    res = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}
    assert "ambiente" not in res.json()
    assert "x-xss-protection" not in {k.lower() for k in res.headers}
    assert "access-control-allow-origin" not in {k.lower() for k in res.headers}
    assert "access-control-allow-credentials" not in {k.lower() for k in res.headers}

    res_ok = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert res_ok.status_code == 200
    assert res_ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert res_ok.headers.get("access-control-allow-credentials") == "true"


def test_422_generico_em_producao(client, token_analista, monkeypatch):
    from src.core.config import settings

    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    res = client.patch(
        "/api/laudos/LAB-2026-0142/analise/rascunho",
        json={"versaoEsperada": 1, "quimica": {"ph": 99}},
        headers={"Authorization": f"Bearer {token_analista}"},
    )
    assert res.status_code == 422
    body = res.json()
    assert body["codigoErro"] == "VALIDATION_ERROR"
    assert "detail" not in body
    assert "quimica" not in str(body)


def test_sanitizacao_texto_livre_e_pdf_sem_spoofing(client, token_analista):
    from datetime import datetime, timezone

    from src.core.validators import sanitizar_texto_livre
    from src.models.laudo import Laudo
    from src.services.pdf_service import PdfService, _pdf_escape

    assert sanitizar_texto_livre("João\u202e\n  da\tSilva\x00") == "João da Silva"
    assert _pdf_escape("Fazenda &amp; \u202eSol\n") == "Fazenda &amp; Sol"

    res = client.post(
        "/api/laudos",
        json={
            "protocolo": "LAB-SANIT-2026",
            "cpf_cliente": "52998224725",
            "cliente_nome": "Maria\u202e\n  Silva",
            "propriedade": "Fazenda\tBoa\u200bVista",
        },
        headers={"Authorization": f"Bearer {token_analista}"},
    )
    assert res.status_code == 201
    assert res.json()["dados"]["cliente_nome"] == "Maria Silva"
    assert res.json()["dados"]["propriedade"] == "Fazenda Boa Vista"

    laudo_fake = Laudo(
        protocolo="LAB-SANIT-2026",
        cpf_cliente="52998224725",
        cliente_nome="Maria\u202e Silva",
        propriedade="Fazenda Boa Vista",
        analista_nome="Dra. Carla",
        analista_crea="CREA-PE 123456-D",
        status="CONCLUIDO",
        versao=2,
        homologado_em=datetime.now(timezone.utc),
    )
    pdf_bytes = PdfService.gerar_pdf(laudo_fake, None, None)
    assert pdf_bytes.startswith(b"%PDF-")
