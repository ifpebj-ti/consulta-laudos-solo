import asyncio
import os

# Isola o banco da suíte de testes para não poluir o laudos.db de execução local
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_laudos.db"

import pytest  # noqa: E402

from src.core.config import settings  # noqa: E402
from src.core.database import Base, async_engine  # noqa: E402
from src.core.init_db import init_db  # noqa: E402
from src.core.limiter import limiter  # noqa: E402
from src.core.lockout import cliente_lockout  # noqa: E402
from src.core.rate_limit_middleware import reset_store_sync  # noqa: E402

TEST_POWERUSER_PASS = "senha-teste-poweruser-123"


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Limpa contadores de rate limit e lockout entre testes para evitar 429 falso-positivo na suíte."""
    limiter.reset()
    cliente_lockout.reset()
    reset_store_sync()
    yield


@pytest.fixture(scope="session", autouse=True)
def initialize_database():
    """Garante recriação limpa do schema e seed das amostras apenas no banco isolado de testes."""
    settings.POWERUSER_PASSWORD = TEST_POWERUSER_PASS
    settings.SEED_MOCK_DATA = True

    async def _reset_db():
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        await init_db()

    asyncio.run(_reset_db())
