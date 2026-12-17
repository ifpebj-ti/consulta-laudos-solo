"""
Testes das correções remanescentes da auditoria:
  - FND-10: logout com revogação por jti e validade menor do token POWER_USER.
  - FND-07/22: listagem sem CPF integral, e-mail, telefone, versao e atualizadoPor.
  - FND-13: auto-homologação bloqueada para ANALISTA.
  - FND-20: domínio não institucional recusado na criação de analista.
"""

import pytest
from fastapi.testclient import TestClient

from src.application.main import app
from src.core.security import create_access_token, decode_access_token

TEST_POWERUSER_PASS = "senha-teste-poweruser-123"


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _token_analista(subject: str = "analista.sessao@instituto.edu.br") -> str:
    return create_access_token(
        subject,
        "ANALISTA",
        extra_claims={"nome": "Analista Sessao", "crea": "PE-1/D"},
    )


# ---------------------------------------------------------------------------
# FND-10 — logout revoga o token atual via jti
# ---------------------------------------------------------------------------


def test_logout_revoga_token_atual(client):
    token = _token_analista()
    headers = {"Authorization": f"Bearer {token}"}

    res_me_antes = client.get("/api/auth/me", headers=headers)
    assert res_me_antes.status_code == 200

    res_logout = client.post("/api/auth/logout", headers=headers)
    assert res_logout.status_code == 200
    assert res_logout.json()["sucesso"] is True

    res_me_depois = client.get("/api/auth/me", headers=headers)
    assert res_me_depois.status_code == 401


def test_logout_token_distinto_continua_valido(client):
    token_a = _token_analista("analista.a@instituto.edu.br")
    token_b = _token_analista("analista.b@instituto.edu.br")

    res_logout = client.post(
        "/api/auth/logout", headers={"Authorization": f"Bearer {token_a}"}
    )
    assert res_logout.status_code == 200

    res_me_b = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token_b}"}
    )
    assert res_me_b.status_code == 200


# ---------------------------------------------------------------------------
# FND-10 — validade do token POWER_USER é menor que a do ANALISTA
# ---------------------------------------------------------------------------


def test_token_poweruser_tem_validade_curta():
    token_pu = create_access_token("pu@local", "POWER_USER")
    token_analista = create_access_token("analista@x", "ANALISTA")

    payload_pu = decode_access_token(token_pu)
    payload_analista = decode_access_token(token_analista)

    vida_pu = payload_pu["exp"] - payload_pu["iat"]
    vida_analista = payload_analista["exp"] - payload_analista["iat"]

    # POWER_USER: 2 h; ANALISTA: 8 h. O token mais privilegiado vive menos.
    assert vida_pu <= vida_analista
    assert vida_pu <= 2 * 3600 + 5  # tolerância de 5 s


# ---------------------------------------------------------------------------
# FND-07 / FND-22 — listagem sem PII integral nem campos internos
# ---------------------------------------------------------------------------


def test_listagem_nao_expoe_cpf_email_telefone_versao(client):
    # Qualquer listagem exige autenticação; usamos token de analista
    token = _token_analista()
    res = client.get("/api/laudos", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    corpo = res.text

    # CPF integral (11 dígitos seguidos) não pode aparecer no corpo da listagem
    import re

    cpf_integral = re.compile(r"\b\d{11}\b")
    assert not cpf_integral.search(
        corpo
    ), "Listagem expôs CPF integral ou outro número de 11 dígitos"
    # Campos internos removidos do schema de listagem
    dados = res.json().get("dados", [])
    for item in dados:
        assert "versao" not in item
        assert "atualizadoPor" not in item
        assert "email" not in item
        assert "telefone" not in item
        assert "cpfCliente" not in item  # apenas cpfClienteMascarado


# ---------------------------------------------------------------------------
# FND-13 — auto-homologação bloqueada para ANALISTA que processou
# ---------------------------------------------------------------------------


def test_auto_homologacao_bloqueada_para_analista(client):
    import uuid as _uuid

    token = _token_analista()
    headers = {"Authorization": f"Bearer {token}"}
    protocolo = f"AUTO-{_uuid.uuid4().hex[:8].upper()}"

    criacao = client.post(
        "/api/laudos",
        json={
            "protocolo": protocolo,
            "cpf_cliente": "52998224725",
            "cliente_nome": "Produtor Auto Homo",
            "propriedade": "Sítio Auto",
            "tipoAnalise": "fisico_quimica",
            "dataRecebimento": "2026-12-01",
        },
        headers=headers,
    )
    assert criacao.status_code == 201
    versao = criacao.json()["dados"]["versao"]

    payload_processar = {
        "versaoEsperada": versao,
        "quimica": {
            "ph": 6.5,
            "fosforoAbsBruta": 0.4,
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
        "calibracao": {
            "a": 0.033,
            "b": 0.019,
            "r2": 0.9998,
            "pontos": [
                {"x": 0.0, "y": 0.02},
                {"x": 5.0, "y": 0.18},
                {"x": 10.0, "y": 0.35},
            ],
        },
    }
    proc = client.post(
        f"/api/laudos/{protocolo}/analise/processar",
        json=payload_processar,
        headers=headers,
    )
    assert proc.status_code == 200
    versao_proc = proc.json()["dados"]["novaVersao"]

    # O mesmo analista tenta homologar: deve ser bloqueado com 422
    hom = client.post(
        f"/api/laudos/{protocolo}/homologar",
        json={"versaoEsperada": versao_proc},
        headers=headers,
    )
    assert hom.status_code == 422
    assert hom.json()["detail"]["codigoErro"] == "AUTO_HOMOLOGACAO_BLOQUEADA"


# ---------------------------------------------------------------------------
# FND-20 — domínio não institucional recusado quando allowlist configurada
# ---------------------------------------------------------------------------


def test_criacao_analista_respeita_allowlist_de_dominio(client, monkeypatch):
    from src.core.config import settings

    # Login PowerUser
    res_pu = client.post(
        "/api/auth/login",
        json={"username": "PowerUser", "password": TEST_POWERUSER_PASS},
    )
    assert res_pu.status_code == 200
    token_pu = res_pu.json()["token"]

    # Allowlist ativa com domínio institucional
    monkeypatch.setattr(
        settings, "ANALISTAS_DOMINIOS_PERMITIDOS", ["ifpe.edu.br"], raising=False
    )

    headers_pu = {"Authorization": f"Bearer {token_pu}"}

    # E-mail fora da allowlist deve ser recusado com 422
    res_fora = client.post(
        "/api/usuarios/analistas",
        json={"nome": "Externo", "email": "externo@gmail.com", "crea": "X-1"},
        headers=headers_pu,
    )
    assert res_fora.status_code == 422

    # E-mail dentro da allowlist é aceito com 201
    res_dentro = client.post(
        "/api/usuarios/analistas",
        json={"nome": "Institucional", "email": "novo@ifpe.edu.br", "crea": "X-2"},
        headers=headers_pu,
    )
    assert res_dentro.status_code == 201
