"""
C3 — Configuração de logging estruturado em JSON.

Requisito: registrar eventos com request_id, ip e role para correlação
e detecção de incidentes (LGPD / FND-09 / RELEASES.md §C3).

Uso: chamar `configure_logging()` uma vez na inicialização da aplicação
(lifespan ou gunicorn hooks).

Em desenvolvimento o formato é o padrão do uvicorn (legível).
Em staging/production os logs saem em JSON uma linha por evento.
"""

import logging
import sys
from typing import Any


def configure_logging(json_output: bool = False) -> None:
    """Configura handlers. json_output=True ativa o formato JSON estruturado."""
    root = logging.getLogger()
    root.setLevel(logging.INFO)

    # Remove handlers herdados para não duplicar
    root.handlers.clear()

    if json_output:
        try:
            from pythonjsonlogger.jsonlogger import JsonFormatter  # type: ignore[import]
        except ImportError:
            # Fallback seguro: usa formato texto sem quebrar a aplicação
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(
                logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s")
            )
            root.addHandler(handler)
            return

        fmt = JsonFormatter(
            fmt="%(asctime)s %(name)s %(levelname)s %(message)s %(request_id)s %(ip)s %(role)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
            rename_fields={"asctime": "ts", "name": "logger", "levelname": "level"},
        )
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(fmt)
        root.addHandler(handler)
    else:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter("%(asctime)s  %(name)-30s  %(levelname)-8s  %(message)s")
        )
        root.addHandler(handler)

    # Silenciar loggers ruidosos de bibliotecas
    for noisy in ("sqlalchemy.engine", "uvicorn.access", "httpx"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


class RequestContextFilter(logging.Filter):
    """
    Injeta request_id, ip e role nos registros de log dentro do contexto de uma requisição.
    Use via middleware ASGI ou contextvars para propagar os valores.
    """

    _extras: dict[str, Any] = {}

    @classmethod
    def set(cls, **kwargs: Any) -> None:
        cls._extras = kwargs

    @classmethod
    def clear(cls) -> None:
        cls._extras = {}

    def filter(self, record: logging.LogRecord) -> bool:
        for k, v in self._extras.items():
            setattr(record, k, v)
        for k in ("request_id", "ip", "role"):
            if not hasattr(record, k):
                setattr(record, k, "")
        return True
