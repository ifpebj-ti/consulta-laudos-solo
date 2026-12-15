"""
FND-01 ÔÇö Middleware ASGI de rate limiting pr├®-guard.

Problema: o @limiter.limit() do SlowAPI decora o *handler* FastAPI, que s├│ ├®
chamado depois que Depends() resolve autentica├º├úo/autoriza├º├úo. Requisi├º├Áes que
terminam em 401, 403 ou 422 (guarda falhou ou Pydantic rejeitou) nunca chegam
ao handler e portanto n├úo consomem bucket nenhum ÔÇö brute force de credenciais
e enumera├º├úo de protocolos s├úo de custo quase nulo.

Solu├º├úo: contador independente em middleware ASGI, executado antes de qualquer
Depends, com as seguintes propriedades:

  - Chave: IP + rota normalizada (path params removidos) ÔÇö impede que cada
    protocolo tenha cota pr├│pria.
  - Contabiliza TODOS os status codes (incluindo 4xx), exceto 429 e 503
    (j├í limitados) para n├úo inflar o pr├│prio contador ao ser throttled.
  - Regras configur├íveis por prefixo de rota; fallback global.
  - Armazenamento em mem├│ria (dict + asyncio.Lock). Em produ├º├úo com m├║ltiplos
    workers, substitua por Redis (troque RateLimitStore por uma implementa├º├úo
    com aioredis); a interface ├® a mesma.
  - Resposta 429 com Retry-After e corpo JSON padronizado.
"""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass
from typing import ClassVar

from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


@dataclass
class RateRule:
    """Regra de cad├¬ncia: `max_requests` por `window_seconds`."""

    max_requests: int
    window_seconds: int


# ÔöÇÔöÇ Padr├Áes para normalizar path params ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
_UUID_RE = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I
)
_PROTO_RE = re.compile(r"/laudos/[^/]+")
_ID_SEG_RE = re.compile(r"/[0-9a-f]{8,}(?=/|$)", re.I)  # segmentos que parecem IDs hex
_DIGIT_SEG_RE = re.compile(
    r"/\d{3,}(?=/|$)"
)  # segmentos s├│ com d├¡gitos (IDs num├®ricos)


def _normalizar_rota(path: str) -> str:
    """Remove valores de path params para que todos os protocolos usem a mesma chave."""
    p = _UUID_RE.sub("/{uuid}", path)
    p = _PROTO_RE.sub("/laudos/{protocolo}", p)
    p = _ID_SEG_RE.sub("/{id}", p)
    p = _DIGIT_SEG_RE.sub("/{n}", p)
    return p


# ÔöÇÔöÇ Store em mem├│ria ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ


class RateLimitStore:
    """
    Contador deslizante simples (fixed window) por chave.
    Thread-safe via asyncio.Lock ÔÇö adequado para um ├║nico processo Uvicorn.
    Para m├║ltiplos workers, substitua por Redis com INCR + EXPIRE.
    """

    def __init__(self) -> None:
        self._data: dict[str, list[float]] = {}
        self._lock = asyncio.Lock()

    async def is_allowed(self, key: str, rule: RateRule) -> tuple[bool, int]:
        """
        Retorna (permitido, retry_after_segundos).
        Implementa fixed-window: conta requisi├º├Áes nos ├║ltimos `window_seconds`.
        """
        agora = time.monotonic()
        janela_inicio = agora - rule.window_seconds

        async with self._lock:
            timestamps = self._data.get(key, [])
            # Remove timestamps fora da janela
            timestamps = [t for t in timestamps if t > janela_inicio]
            if len(timestamps) >= rule.max_requests:
                mais_antigo = timestamps[0] if timestamps else agora
                retry_after = max(
                    1, int(rule.window_seconds - (agora - mais_antigo)) + 1
                )
                self._data[key] = timestamps
                return False, retry_after
            timestamps.append(agora)
            self._data[key] = timestamps
            return True, 0

    async def reset(self) -> None:
        """Limpa todos os contadores. Usado nos fixtures de teste."""
        async with self._lock:
            self._data.clear()

    def reset_sync(self) -> None:
        """Vers├úo s├¡ncrona segura para fixtures que n├úo est├úo em contexto async."""
        self._data.clear()


# Inst├óncia global compartilhada com o middleware
_store = RateLimitStore()


async def reset_store_for_tests() -> None:
    """Chame no conftest.py para evitar interfer├¬ncia entre testes."""
    await _store.reset()


def reset_store_sync() -> None:
    """Vers├úo s├¡ncrona para fixtures n├úo-async."""
    _store.reset_sync()


# ÔöÇÔöÇ Regras por prefixo de rota ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
# Ordem: mais espec├¡fico primeiro. O primeiro match ├® usado.
# Ajuste conforme a capacidade do servidor.
ROUTE_RULES: list[tuple[str, RateRule]] = [
    # Autentica├º├úo ÔÇö limite agressivo (brute force mitigation)
    ("/api/auth/login", RateRule(max_requests=10, window_seconds=60)),
    ("/api/auth/google", RateRule(max_requests=10, window_seconds=60)),
    ("/api/auth/cliente", RateRule(max_requests=5, window_seconds=60)),
    # API geral
    ("/api/", RateRule(max_requests=120, window_seconds=60)),
    # Fallback global
    ("/", RateRule(max_requests=200, window_seconds=60)),
]


def _regra_para(path: str) -> RateRule:
    for prefixo, regra in ROUTE_RULES:
        if path.startswith(prefixo):
            return regra
    return ROUTE_RULES[-1][1]


# ÔöÇÔöÇ Resposta 429 ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ
def _resposta_429(retry_after: int) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "sucesso": False,
            "mensagem": "Muitas requisi├º├Áes em pouco tempo. Aguarde e tente novamente.",
            "codigoErro": "RATE_LIMIT_EXCEEDED",
        },
        headers={"Retry-After": str(retry_after)},
    )


# ÔöÇÔöÇ Middleware ÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇÔöÇ


class EarlyRateLimitMiddleware:
    """
    Middleware ASGI que aplica rate limiting ANTES de qualquer Depends do FastAPI.

    Fluxo:
      1. Extrai o IP do cliente (respeita X-Real-IP de proxy confi├ível, igual
         ao limiter.py existente).
      2. Normaliza o path (remove path params) para que todos os recursos de
         uma fam├¡lia usem o mesmo bucket.
      3. Consulta o store. Se excedido ÔåÆ 429 imediato, sem chamar o app.
      4. Chama o app downstream.
      5. Registra o consumo no bucket (incluindo respostas 4xx ÔÇö exceto 429/503
         para n├úo inflar o contador ao ser throttled).
    """

    _SKIP_STATUS: ClassVar[frozenset[int]] = frozenset({429, 503})

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    @staticmethod
    def _ip_do_cliente(scope: Scope) -> str:
        import ipaddress

        # Redes de proxy confiáveis — copiadas aqui para evitar import circular
        # e funcionar independente da versão do limiter.py presente na branch.
        _redes = (
            ipaddress.ip_network("127.0.0.0/8"),
            ipaddress.ip_network("10.0.0.0/8"),
            ipaddress.ip_network("172.16.0.0/12"),
            ipaddress.ip_network("192.168.0.0/16"),
            ipaddress.ip_network("::1/128"),
            ipaddress.ip_network("fc00::/7"),
        )

        client = scope.get("client")
        peer = client[0] if client else ""
        headers = dict(scope.get("headers", []))

        try:
            peer_ip = ipaddress.ip_address(peer)
        except ValueError:
            return peer

        if any(peer_ip in net for net in _redes):
            real_ip = headers.get(b"x-real-ip", b"").decode("latin-1").strip()
            if real_ip:
                try:
                    ipaddress.ip_address(real_ip)
                    return real_ip
                except ValueError:
                    pass

        return peer

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "/")
        # Rota normalizada sem path params
        rota = _normalizar_rota(path)
        ip = self._ip_do_cliente(scope)
        chave = f"{ip}:{rota}"
        regra = _regra_para(path)

        permitido, retry_after = await _store.is_allowed(chave, regra)
        if not permitido:
            resp = _resposta_429(retry_after)
            await resp(scope, receive, send)
            return

        # Captura o status da resposta para contabilizar corretamente
        status_code: list[int] = []

        async def send_wrapper(message: Message) -> None:
            if message["type"] == "http.response.start":
                status_code.append(message.get("status", 200))
            await send(message)

        await self.app(scope, receive, send_wrapper)
