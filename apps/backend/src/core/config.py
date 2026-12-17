import os

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Valor conhecido (público no repositório): só é aceito em dev/test.
DEV_JWT_SECRET_KEY = "chave-super-secreta-de-desenvolvimento-local-minimo-32-chars"
AMBIENTES_SEGUROS = {"staging", "production"}
ORIGENS_DEV = (
    "http://localhost",
    "http://localhost:5173",
    "http://localhost:8080",
    "http://127.0.0.1",
    "http://127.0.0.1:5173",
)


class Settings(BaseSettings):
    ENVIRONMENT: str = "dev"  # "dev", "staging", "production"
    API_PREFIX: str = "/api"
    PROJECT_NAME: str = "Consulta Laudos Solo"

    # Segurança JWT
    JWT_SECRET_KEY: str = DEV_JWT_SECRET_KEY
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_ANALISTA_HOURS: int = 8
    # FND-10: token do PowerUser mais curto por ter maior privilégio
    JWT_EXPIRATION_POWERUSER_HOURS: int = 2
    JWT_EXPIRATION_CLIENTE_HOURS: int = 2

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""

    # CORS: origens permitidas (JSON, ex.: ["https://geoforms.tech"]).
    # Vazio em dev usa as origens locais; staging/production exigem valor explícito sem *.
    CORS_ALLOWED_ORIGINS: list[str] = []

    @property
    def cors_origins(self) -> list[str]:
        if self.CORS_ALLOWED_ORIGINS:
            return self.CORS_ALLOWED_ORIGINS
        return list(ORIGENS_DEV)

    # Mock Auth e seed de dados fictícios (seed desabilitado por padrão)
    ENABLE_MOCK_AUTH: bool = True
    SEED_MOCK_DATA: bool = False

    # Armazenamento e PDFs
    STORAGE_DIR: str = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "..", "storage")
    )

    # Banco de Dados (PostgreSQL oficial com fallback SQLite assíncrono para dev/testes)
    DATABASE_URL: str = "sqlite+aiosqlite:///./laudos.db"

    # PowerUser inicial (seed via ambiente)
    POWERUSER_USERNAME: str = "PowerUser"
    POWERUSER_PASSWORD: str = ""
    POWERUSER_EMAIL: str = "poweruser@local"

    # FND-20: allowlist de domínios de e-mail institucionais para provisionamento de ANALISTA.
    # Lista JSON de sufixos (ex.: ["ifpe.edu.br","lab.ifpe.edu.br"]).
    # Vazio em dev = qualquer domínio; staging/production exigem lista explícita.
    ANALISTAS_DOMINIOS_PERMITIDOS: list[str] = []

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_jwt_secret_entropy(cls, v: str) -> str:
        if len(v.strip()) < 32:
            raise ValueError(
                "A chave JWT_SECRET_KEY deve possuir no mínimo 32 caracteres (256 bits) para garantir segurança criptográfica."
            )
        return v

    @model_validator(mode="after")
    def validate_secure_environments(self) -> "Settings":
        """Regras que valem também para valores default (field validators não rodam neles)."""
        if self.ENVIRONMENT.lower() not in AMBIENTES_SEGUROS:
            return self
        if self.ENABLE_MOCK_AUTH:
            raise ValueError(
                "VULN-03 CRITICAL: ENABLE_MOCK_AUTH=True é estritamente proibido em staging/production."
            )
        if self.SEED_MOCK_DATA:
            raise ValueError(
                "SEED_MOCK_DATA=True é estritamente proibido em staging/production."
            )
        if self.JWT_SECRET_KEY == DEV_JWT_SECRET_KEY:
            raise ValueError(
                "JWT_SECRET_KEY padrão de desenvolvimento não pode ser usada em staging/production. Defina um segredo próprio."
            )
        if not self.CORS_ALLOWED_ORIGINS or "*" in self.CORS_ALLOWED_ORIGINS:
            raise ValueError(
                "CORS_ALLOWED_ORIGINS deve listar as origens do frontend (sem *) em staging/production."
            )
        if not self.ANALISTAS_DOMINIOS_PERMITIDOS:
            raise ValueError(
                "ANALISTAS_DOMINIOS_PERMITIDOS deve listar ao menos um domínio institucional em staging/production."
            )
        return self


settings = Settings()
