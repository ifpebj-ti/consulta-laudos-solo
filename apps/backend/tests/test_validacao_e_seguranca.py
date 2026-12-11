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
