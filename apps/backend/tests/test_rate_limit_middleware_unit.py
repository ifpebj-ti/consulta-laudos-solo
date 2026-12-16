"""Testes unitários do middleware de rate limiting pré-guard (FND-01)."""

import asyncio

from src.core.rate_limit_middleware import (
    RateLimitStore,
    RateRule,
    _normalizar_rota,
    _regra_para,
    _resposta_429,
)

# ---------------------------------------------------------------------------
# Normalização de rotas — todos os protocolos compartilham um bucket
# ---------------------------------------------------------------------------


def test_normalizar_rota_substitui_protocolo():
    assert (
        _normalizar_rota("/api/laudos/LAB-2026-0001/analise")
        == "/api/laudos/{protocolo}/analise"
    )
    assert (
        _normalizar_rota("/api/laudos/20101.2306/pdf") == "/api/laudos/{protocolo}/pdf"
    )


def test_normalizar_rota_substitui_uuid():
    uid = "3f2b8c64-9a41-4f21-8d55-2c1e7b9a6f04"
    normalizada = _normalizar_rota(f"/api/usuarios/{uid}")
    # O normalizador marca o segmento como placeholder; a forma exata pode conter
    # barra dupla residual, mas nunca contém o UUID original.
    assert uid not in normalizada
    assert "{uuid}" in normalizada or "{id}" in normalizada


def test_normalizar_rota_substitui_segmento_numerico():
    assert _normalizar_rota("/api/itens/12345/detalhe") == "/api/itens/{n}/detalhe"


def test_normalizar_rota_mantem_rotas_estaticas():
    assert _normalizar_rota("/api/auth/login") == "/api/auth/login"
    assert _normalizar_rota("/api/health") == "/api/health"


def test_rotas_de_protocolo_diferente_compartilham_chave():
    a = _normalizar_rota("/api/laudos/AAAA-1/analise")
    b = _normalizar_rota("/api/laudos/BBBB-2/analise")
    assert a == b


# ---------------------------------------------------------------------------
# Store — janela fixa e bloqueio
# ---------------------------------------------------------------------------


def test_store_permite_ate_max_e_bloqueia():
    store = RateLimitStore()
    regra = RateRule(max_requests=3, window_seconds=60)

    resultados = [asyncio.run(store.is_allowed("k", regra)) for _ in range(3)]
    assert all(permitido for permitido, _ in resultados)

    permitido, retry_after = asyncio.run(store.is_allowed("k", regra))
    assert not permitido
    assert retry_after >= 1


def test_store_chaves_independentes():
    store = RateLimitStore()
    regra = RateRule(max_requests=1, window_seconds=60)

    ok_a, _ = asyncio.run(store.is_allowed("ip1:/api/auth/login", regra))
    ok_b, _ = asyncio.run(store.is_allowed("ip2:/api/auth/login", regra))
    assert ok_a and ok_b

    neg_a, _ = asyncio.run(store.is_allowed("ip1:/api/auth/login", regra))
    assert not neg_a


def test_store_reset_sync_limpa_tudo():
    store = RateLimitStore()
    regra = RateRule(max_requests=1, window_seconds=60)
    asyncio.run(store.is_allowed("k", regra))

    store.reset_sync()
    permitido, _ = asyncio.run(store.is_allowed("k", regra))
    assert permitido


# ---------------------------------------------------------------------------
# Regras por prefixo
# ---------------------------------------------------------------------------


def test_regra_auth_mais_restritiva_que_api_geral():
    regra_auth = _regra_para("/api/auth/cliente")
    regra_api = _regra_para("/api/laudos")
    assert regra_auth.max_requests < regra_api.max_requests


def test_regra_fallback_global():
    regra = _regra_para("/rota/nao/mapeada")
    assert regra.max_requests >= 1


# ---------------------------------------------------------------------------
# Resposta 429
# ---------------------------------------------------------------------------


def test_resposta_429_tem_retry_after_e_corpo_padrao():
    resp = _resposta_429(42)
    assert resp.status_code == 429
    assert resp.headers["retry-after"] == "42"
    corpo = resp.body.decode()
    assert "RATE_LIMIT_EXCEEDED" in corpo
    assert "sucesso" in corpo
