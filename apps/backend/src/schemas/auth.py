from pydantic import BaseModel, Field, field_validator

from src.core.validators import (
    normalizar_e_validar_cpf,
    normalizar_e_validar_protocolo,
)
from src.core.validators import (
    validar_digitos_cpf as validar_digitos_cpf,
)


class LoginGoogleRequest(BaseModel):
    idToken: str = Field(
        ...,
        min_length=10,
        max_length=4096,
        description="Token JWT retornado pelo Google Identity Services",
    )


class LoginLocalRequest(BaseModel):
    username: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Nome de usuário local",
    )
    password: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Senha do usuário local",
    )


class UsuarioAnalistaResponse(BaseModel):
    id: str | None = None
    nome: str
    email: str
    role: str = "ANALISTA"
    crea: str | None = None
    escopoAnalistaId: str | None = None
    responsavelNome: str | None = None
    responsavelCrea: str | None = None


class LoginGoogleResponse(BaseModel):
    sucesso: bool = True
    token: str
    tipoToken: str = "Bearer"
    usuario: UsuarioAnalistaResponse


class LoginClienteRequest(BaseModel):
    protocolo: str = Field(
        ...,
        min_length=8,
        max_length=30,
        description="Número identificador do protocolo",
    )
    cpf: str = Field(
        ...,
        min_length=11,
        max_length=32,
        description="CPF do cliente (apenas números ou pontuado)",
    )

    @field_validator("protocolo")
    @classmethod
    def validate_protocolo_format(cls, v: str) -> str:
        return normalizar_e_validar_protocolo(v)

    @field_validator("cpf")
    @classmethod
    def validate_cpf_format(cls, v: str) -> str:
        return normalizar_e_validar_cpf(v)


class UsuarioMeResponse(BaseModel):
    sub: str
    role: str
    nome: str | None = None
    email: str | None = None
    crea: str | None = None
    escopoAnalistaId: str | None = None
    responsavelNome: str | None = None
    responsavelCrea: str | None = None
    protocolo: str | None = None


class CriarAnalistaRequest(BaseModel):
    nome: str = Field(..., min_length=2, max_length=255)
    email: str = Field(..., max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    crea: str = Field(..., min_length=2, max_length=100)


class CriarAuxiliarRequest(BaseModel):
    nome: str = Field(..., min_length=2, max_length=255)
    email: str = Field(..., max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class AuxiliarItemResponse(BaseModel):
    id: str
    nome: str
    email: str
    criadoEm: str


class AnalistaPrincipalItemResponse(BaseModel):
    id: str
    nome: str
    email: str
    crea: str
    criadoEm: str
    auxiliares: list[AuxiliarItemResponse] = []


class ListarAnalistasResponse(BaseModel):
    sucesso: bool = True
    dados: list[AnalistaPrincipalItemResponse]


class ListarAuxiliaresResponse(BaseModel):
    sucesso: bool = True
    dados: list[AuxiliarItemResponse]
