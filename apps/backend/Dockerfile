# ============================================================================
# Stage 1 - Dependencies
# ============================================================================

FROM python:3.12-slim AS builder

WORKDIR /app

COPY requirements.txt .

# Instala setuptools>=84.1 com --prefix=/install ANTES das dependências do projeto,
# para que o COPY leve a versão corrigida ao runtime (evita CVE-2025-47273 / setuptools 70.3.x).
RUN pip install --upgrade "pip>=26.2" && \
    pip install --prefix=/install --no-cache-dir "setuptools>=84.1" "wheel>=0.44" && \
    pip install --prefix=/install --no-cache-dir -r requirements.txt

# ============================================================================
# Stage 2 - Runtime
# ============================================================================

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Aplica correções de segurança do Debian (ex.: libc6/openssl/passwd) publicadas depois da base.
# Alterar esta linha invalida o cache de build (type=gha) que mantinha a camada antiga.
# CVE-2026-150246: passwd/login.defs >= 1:4.17.5 corrige HIGH corrigível apontado pelo Trivy.
RUN apt-get update && \
    apt-get upgrade -y --no-install-recommends && \
    apt-get install -y --no-install-recommends --only-upgrade \
      libc6 libc-bin openssl libssl3t64 passwd login && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# CVEs no pip/setuptools/wheel da base: instala versões corrigidas antes do COPY.
RUN pip install --no-cache-dir --upgrade "pip>=26.2" "setuptools>=84.1" && pip --version

WORKDIR /app

COPY --from=builder /install /usr/local

# O COPY --from=builder pode trazer setuptools/wheel embutidos no builder via --prefix.
# O comando abaixo força a reinstalação sobre qualquer versão anterior detectada pelo Trivy.
RUN pip install --no-cache-dir --force-reinstall "setuptools>=84.1" && \
    python -c "import setuptools; assert tuple(int(x) for x in setuptools.__version__.split('.')[:2]) >= (84,1), setuptools.__version__"

COPY . .

# /app (código) fica somente leitura para o processo; dados graváveis só em /app/data e /app/storage.
# Sem PostgreSQL configurado, o SQLite de fallback é criado em /app/data (volume recomendado).
RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /app/storage /app/data && \
    chown -R appuser:appuser /app/storage /app/data

ENV DATABASE_URL=sqlite+aiosqlite:////app/data/laudos.db

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"

CMD ["uvicorn", "src.application.main:app", "--host", "0.0.0.0", "--port", "8000", "--limit-concurrency", "100", "--timeout-keep-alive", "5", "--backlog", "2048", "--no-server-header"]
