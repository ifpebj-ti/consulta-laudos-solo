"""
Testes de API do soft-delete de contas (FND-08) e do fluxo de gestão de usuários.
"""

import uuid

import pytest
from fastapi.testclient import TestClient

from src.application.main import app
from src.core.security import create_access_token

TEST_POWERUSER_PASS = "senha-teste-poweruser-123"


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def _login_poweruser(client):
    res = client.post(
        "/api/auth/login",
        json={"username": "PowerUser", "password": TEST_POWERUSER_PASS},
    )
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['token']}"}


def _criar_analista(client, headers_pu, sufixo="sd"):
    email = f"analista.{sufixo}.{uuid.uuid4().hex[:6]}@gmail.com"
    res = client.post(
        "/api/usuarios/analistas",
        json={"nome": "Analista SoftDelete", "email": email, "crea": "PE-SD/D"},
        headers=headers_pu,
    )
    assert res.status_code == 201
    return res.json()["id"], email


# ---------------------------------------------------------------------------
# FND-08 — PATCH desativar é soft-delete; DELETE não existe mais
# ---------------------------------------------------------------------------


def test_patch_desativar_analista_marca_inativo(client):
    headers_pu = _login_poweruser(client)
    analista_id, email = _criar_analista(client, headers_pu)

    res = client.patch(
        f"/api/usuarios/analistas/{analista_id}/desativar",
        json={"motivo": "Desativação de teste do fluxo de soft-delete"},
        headers=headers_pu,
    )
    assert res.status_code == 200
    assert res.json()["sucesso"] is True

    # A conta desativada não aparece na listagem de ativos
    res_lista = client.get("/api/usuarios/analistas", headers=headers_pu)
    assert res_lista.status_code == 200
    emails = [a["email"] for a in res_lista.json()["dados"]]
    assert email not in emails  # desativado não aparece na listagem de ativos


def test_patch_desativar_duas_vezes_retorna_409(client):
    headers_pu = _login_poweruser(client)
    analista_id, _ = _criar_analista(client, headers_pu, sufixo="dup")

    res1 = client.patch(
        f"/api/usuarios/analistas/{analista_id}/desativar",
        json={"motivo": "primeira desativação"},
        headers=headers_pu,
    )
    assert res1.status_code == 200

    res2 = client.patch(
        f"/api/usuarios/analistas/{analista_id}/desativar",
        json={"motivo": "segunda desativação"},
        headers=headers_pu,
    )
    assert res2.status_code == 409


def test_patch_desativar_sem_motivo_retorna_422(client):
    headers_pu = _login_poweruser(client)
    analista_id, _ = _criar_analista(client, headers_pu, sufixo="sm")

    res = client.patch(
        f"/api/usuarios/analistas/{analista_id}/desativar",
        json={},
        headers=headers_pu,
    )
    assert res.status_code == 422


def test_patch_desativar_id_invalido_retorna_400(client):
    headers_pu = _login_poweruser(client)
    res = client.patch(
        "/api/usuarios/analistas/nao-e-uuid/desativar",
        json={"motivo": "qualquer motivo válido aqui"},
        headers=headers_pu,
    )
    assert res.status_code == 400


def test_patch_desativar_inexistente_retorna_404(client):
    headers_pu = _login_poweruser(client)
    uid = str(uuid.uuid4())
    res = client.patch(
        f"/api/usuarios/analistas/{uid}/desativar",
        json={"motivo": "alvo inexistente"},
        headers=headers_pu,
    )
    assert res.status_code == 404


def test_delete_analista_nao_existe_mais(client):
    headers_pu = _login_poweruser(client)
    analista_id, _ = _criar_analista(client, headers_pu, sufixo="del")

    res = client.delete(
        f"/api/usuarios/analistas/{analista_id}",
        headers=headers_pu,
    )
    # Hard delete removido: a rota não existe mais (404) ou o método não é permitido (405).
    assert res.status_code in (404, 405)


def test_patch_desativar_analista_exige_poweruser(client):
    token_analista = create_access_token(
        "analista.comum@gmail.com",
        "ANALISTA",
        extra_claims={"nome": "Analista Comum", "crea": "PE-C/D"},
    )
    headers_analista = {"Authorization": f"Bearer {token_analista}"}

    res = client.patch(
        f"/api/usuarios/analistas/{uuid.uuid4()}/desativar",
        json={"motivo": "tentativa sem privilégio"},
        headers=headers_analista,
    )
    assert res.status_code in (401, 403)


# ---------------------------------------------------------------------------
# FND-04 — auditoria de escrita cruzada não bloqueia PowerUser
# ---------------------------------------------------------------------------


def test_poweruser_continua_podendo_operar_laudo_do_escopo(client):
    """
    A decisão do proprietário foi NÃO bloquear a escrita cruzada do PowerUser.
    Este teste documenta que o endpoint não nega o acesso (a auditoria é feita no router).
    """
    token_pu = create_access_token(
        "poweruser@local", "POWER_USER", extra_claims={"nome": "PowerUser"}
    )
    res = client.get(
        "/api/laudos",
        headers={"Authorization": f"Bearer {token_pu}"},
    )
    # O PowerUser pode listar todos os laudos (leitura global)
    assert res.status_code == 200
