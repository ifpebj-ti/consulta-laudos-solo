import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.api.routers import analises, auth, laudos, usuarios
from src.core.config import settings
from src.core.init_db import init_db
from src.core.limiter import limiter
from src.core.logging_config import configure_logging

# C3: logs JSON em staging/production, texto legível em dev
configure_logging(json_output=settings.ENVIRONMENT in ("staging", "production"))
logger = logging.getLogger(__name__)

# Limite máximo do corpo HTTP (256 KB) para mitigar exaustão de memória/CPU
MAX_REQUEST_BODY_BYTES = 262_144


class BodySizeLimitMiddleware:
    """Middleware ASGI puro para rejeitar requisições acima de MAX_REQUEST_BODY_BYTES com 413."""

    def __init__(self, app: ASGIApp, max_bytes: int = MAX_REQUEST_BODY_BYTES) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        for nome, valor in scope.get("headers", []):
            if nome.lower() == b"content-length":
                try:
                    tamanho = int(valor.decode("ascii"))
                except (UnicodeDecodeError, ValueError):
                    tamanho = self.max_bytes + 1
                if tamanho < 0 or tamanho > self.max_bytes:
                    await self._enviar_413(send)
                    return
                break

        recebidos = 0
        excedeu = False

        async def receive_limitado() -> Message:
            nonlocal recebidos, excedeu
            mensagem = await receive()
            if mensagem["type"] == "http.request":
                recebidos += len(mensagem.get("body", b""))
                if recebidos > self.max_bytes:
                    excedeu = True
                    raise _PayloadTooLargeError()
            return mensagem

        resposta_iniciada = False

        async def send_rastreado(message: Message) -> None:
            nonlocal resposta_iniciada
            if message["type"] == "http.response.start":
                resposta_iniciada = True
            await send(message)

        try:
            await self.app(scope, receive_limitado, send_rastreado)
        except _PayloadTooLargeError:
            if not resposta_iniciada:
                await self._enviar_413(send)

    @staticmethod
    async def _enviar_413(send: Send) -> None:
        resposta = JSONResponse(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            content={
                "sucesso": False,
                "mensagem": "O conteúdo enviado excede o tamanho máximo permitido.",
                "codigoErro": "PAYLOAD_TOO_LARGE",
            },
        )
        await resposta(
            {"type": "http", "method": "POST", "headers": []}, _noop_receive, send
        )


class _PayloadTooLargeError(Exception):
    pass


async def _noop_receive() -> Message:
    return {"type": "http.request", "body": b"", "more_body": False}


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Falha rápida: sem banco a API não deve subir como saudável e responder 500 em todas as rotas.
    try:
        await init_db()
    except Exception:
        logger.exception("Erro ao inicializar banco de dados; encerrando a aplicação.")
        raise
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=(
        f"{settings.API_PREFIX}/openapi.json"
        if settings.ENVIRONMENT != "production"
        else None
    ),
    docs_url=(
        f"{settings.API_PREFIX}/docs" if settings.ENVIRONMENT != "production" else None
    ),
    redoc_url=None,
    lifespan=lifespan,
)

# Acoplar SlowAPI State e Handler padronizado
app.state.limiter = limiter


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Serializa erros de validação 422 sem repassar valores brutos (como NaN/Infinity)
    que quebrariam json.dumps em Starlette e causariam erro 500.
    Em produção, suprime nomes de campos e regras internas do schema.
    """
    erros_seguros = [
        {
            "loc": [str(parte) for parte in erro.get("loc", ())],
            "msg": str(erro.get("msg", "Valor inválido.")),
            "type": str(erro.get("type", "value_error")),
        }
        for erro in exc.errors()
    ]
    logger.warning("Erro de validação 422 em %s: %s", request.url.path, erros_seguros)
    if settings.ENVIRONMENT.lower() == "production":
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "sucesso": False,
                "mensagem": "Os dados informados são inválidos. Verifique os campos e tente novamente.",
                "codigoErro": "VALIDATION_ERROR",
            },
        )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": erros_seguros},
    )


@app.exception_handler(RateLimitExceeded)
async def rate_limit_exception_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        content={
            "sucesso": False,
            "mensagem": "Muitas requisições em pouco tempo. Aguarde e tente novamente.",
            "codigoErro": "RATE_LIMIT_EXCEEDED",
        },
        headers={"Retry-After": "60"},
    )


# Limite de corpo antes dos middlewares mais externos (CORS e headers de segurança)
app.add_middleware(BodySizeLimitMiddleware, max_bytes=MAX_REQUEST_BODY_BYTES)

# CORS: apenas as origens configuradas (nunca "*" com credenciais)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition", "Retry-After"],
)


# Middleware de Headers de Segurança HTTP (SEC-001)
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if (
        "access-control-allow-credentials" in response.headers
        and "access-control-allow-origin" not in response.headers
    ):
        del response.headers["access-control-allow-credentials"]
    if "Cache-Control" not in response.headers:
        response.headers["Cache-Control"] = "no-store"
    # API pura: nenhum recurso ativo e permitido (a UI interativa /docs fica fora da regra).
    if request.url.path != f"{settings.API_PREFIX}/docs":
        response.headers["Content-Security-Policy"] = (
            "default-src 'none'; frame-ancestors 'none'"
        )
    return response


# VULN-09: Handler global para capturar exceções não tratadas e não vazar traceback
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        f"Exceção não tratada na rota {request.url.path}: {exc!s}", exc_info=True
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "sucesso": False,
            "mensagem": "Ocorreu um erro interno inesperado ao processar sua solicitação.",
            "codigoErro": "INTERNAL_SERVER_ERROR",
        },
    )


# Registro de Rotas sem prefixo /v1 (diretamente /api)
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(usuarios.router, prefix=settings.API_PREFIX)
app.include_router(laudos.router, prefix=settings.API_PREFIX)
app.include_router(analises.router, prefix=settings.API_PREFIX)


@app.get(f"{settings.API_PREFIX}/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
