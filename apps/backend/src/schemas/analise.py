from datetime import date
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    field_validator,
)

from src.core.validators import normalizar_e_validar_cpf, normalizar_e_validar_protocolo

NumeroEstrito = Annotated[
    StrictInt | StrictFloat, Field(allow_inf_nan=False, ge=-1e6, le=1e6)
]
NumeroNaoNegativo = Annotated[
    StrictInt | StrictFloat, Field(allow_inf_nan=False, ge=0.0, le=1e6)
]
NumeroPositivo = Annotated[
    StrictInt | StrictFloat, Field(allow_inf_nan=False, gt=0.0, le=1e6)
]
NumeroPh = Annotated[
    StrictInt | StrictFloat, Field(allow_inf_nan=False, ge=0.0, le=14.0)
]
NumeroR2 = Annotated[
    StrictInt | StrictFloat, Field(allow_inf_nan=False, ge=0.0, le=1.0)
]
NumeroTfsa = Annotated[
    StrictInt | StrictFloat, Field(allow_inf_nan=False, ge=0.0, le=1000.0)
]
VersaoInt = Annotated[StrictInt, Field(ge=1)]


class PontoCalibracaoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    x: NumeroEstrito
    y: NumeroEstrito


class CalibracaoLinearSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: NumeroEstrito | None = None
    b: NumeroEstrito | None = None
    r2: NumeroR2 | None = None
    pontos: list[PontoCalibracaoSchema] | None = Field(default=None, max_length=50)


class CampoComBrancoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    medido: NumeroNaoNegativo | None = None
    branco: NumeroNaoNegativo | None = 0.0


class CampoComFatorSchema(CampoComBrancoSchema):
    model_config = ConfigDict(extra="forbid")

    fator: NumeroPositivo | None = 1.0


# Schemas para Rascunho (Parcial/Opcional)
class QuimicaRascunhoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ph: NumeroPh | None = None
    fosforoAbsBruta: NumeroNaoNegativo | None = None
    fatorDiluicaoFosforo: NumeroPositivo | None = None
    sodioMgL: NumeroNaoNegativo | None = None
    potassioMgL: NumeroNaoNegativo | None = None
    calcio: CampoComBrancoSchema | None = None
    magnesio: CampoComBrancoSchema | None = None
    aluminio: CampoComBrancoSchema | None = None
    acidezPotencial: CampoComFatorSchema | None = None


class GranulometriaRascunhoSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tfsa: NumeroTfsa | None = None
    areiaBecker: NumeroNaoNegativo | None = None
    areiaBeckerVazio: NumeroNaoNegativo | None = None
    argilaBecker: NumeroNaoNegativo | None = None
    argilaBeckerVazio: NumeroNaoNegativo | None = None
    naohBecker: NumeroNaoNegativo | None = None
    naohBeckerVazio: NumeroNaoNegativo | None = None


class RascunhoAnaliseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    versaoEsperada: VersaoInt
    quimica: QuimicaRascunhoSchema | None = None
    granulometria: GranulometriaRascunhoSchema | None = None
    calibracao: CalibracaoLinearSchema | None = None


# Schemas para Processamento Oficial
class CampoComBrancoObrigatorio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    medido: NumeroNaoNegativo
    branco: NumeroNaoNegativo = 0.0


class CampoComFatorObrigatorio(CampoComBrancoObrigatorio):
    model_config = ConfigDict(extra="forbid")

    fator: NumeroPositivo = 1.0


class QuimicaProcessarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ph: NumeroPh
    fosforoAbsBruta: NumeroNaoNegativo
    fatorDiluicaoFosforo: NumeroPositivo = 10.0
    sodioMgL: NumeroNaoNegativo
    potassioMgL: NumeroNaoNegativo
    calcio: CampoComBrancoObrigatorio
    magnesio: CampoComBrancoObrigatorio
    aluminio: CampoComBrancoObrigatorio
    acidezPotencial: CampoComFatorObrigatorio


class GranulometriaProcessarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tfsa: NumeroTfsa
    areiaBecker: NumeroNaoNegativo
    areiaBeckerVazio: NumeroNaoNegativo
    argilaBecker: NumeroNaoNegativo
    argilaBeckerVazio: NumeroNaoNegativo
    naohBecker: NumeroNaoNegativo
    naohBeckerVazio: NumeroNaoNegativo


class CalibracaoProcessarSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    a: NumeroEstrito
    b: NumeroEstrito
    r2: NumeroR2
    pontos: list[PontoCalibracaoSchema] | None = Field(default=None, max_length=50)


class ProcessarAnaliseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    versaoEsperada: VersaoInt
    quimica: QuimicaProcessarSchema
    granulometria: GranulometriaProcessarSchema
    calibracao: CalibracaoProcessarSchema


# Respostas da API
class AmostraInfoSchema(BaseModel):
    solicitante: str
    propriedade: str
    dataColeta: str | None = None
    cpfCliente: str | None = None
    localizacao: str | None = None
    areaIdentificacao: str | None = None
    areaHectares: str | None = None
    profundidadeColeta: str | None = None
    cultivo: str | None = None
    dataRecebimento: str | None = None
    tipoAnalise: str | None = None
    culturaExistente: str | None = None
    email: str | None = None
    telefone: str | None = None
    responsavelNome: str | None = None
    responsavelCrea: str | None = None


class DadosBancadaSchema(BaseModel):
    quimica: QuimicaRascunhoSchema
    granulometria: GranulometriaRascunhoSchema
    calibracao: CalibracaoLinearSchema | None = None


class ObterAnaliseDataSchema(BaseModel):
    protocolo: str
    status: str
    versao: int
    amostra: AmostraInfoSchema
    dadosBancada: DadosBancadaSchema
    atualizadoEm: str | None = None
    atualizadoPor: str | None = None


class ObterAnaliseResponse(BaseModel):
    sucesso: bool = True
    dados: ObterAnaliseDataSchema


class RascunhoSalvoDataSchema(BaseModel):
    protocolo: str
    status: str
    novaVersao: int
    salvoEm: str


class RascunhoSalvoResponse(BaseModel):
    sucesso: bool = True
    mensagem: str = "Rascunho salvo com sucesso."
    dados: RascunhoSalvoDataSchema


class CalculosOficiaisSchema(BaseModel):
    valoresLiquidos: dict[str, float]
    conversoes: dict[str, float]
    complexoSortivo: dict[str, Any]
    granulometria: dict[str, Any]
    fosforo: dict[str, float]


class ProcessarAnaliseDataSchema(BaseModel):
    protocolo: str
    status: str
    novaVersao: int
    calculosOficiais: CalculosOficiaisSchema
    processadoEm: str
    processadoPor: str | None = None


class ProcessarAnaliseResponse(BaseModel):
    sucesso: bool = True
    mensagem: str = (
        "Dados processados e cálculos consolidados com sucesso. Amostra pronta para homologação."
    )
    dados: ProcessarAnaliseDataSchema


# Schemas para Cadastro de Nova Amostra (Laudo)
class CriarLaudoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    protocolo: str = Field(..., min_length=8, max_length=30)
    cpf_cliente: str = Field(..., min_length=11, max_length=14)
    cliente_nome: str = Field(..., min_length=2, max_length=255)
    propriedade: str = Field(..., min_length=2, max_length=255)
    localizacao: str | None = Field(None, max_length=255)
    areaIdentificacao: str | None = Field(None, max_length=100)
    areaHectares: str | None = Field(None, max_length=50)
    profundidadeColeta: str | None = Field(None, max_length=50)
    cultivo: str | None = Field(None, max_length=100)
    dataRecebimento: date | None = None
    tipoAnalise: Literal["fisica", "quimica", "fisico_quimica"] | None = None
    culturaExistente: str | None = Field(None, max_length=100)
    # Contato opcional do solicitante
    email: str | None = Field(
        None, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )
    telefone: str | None = Field(None, pattern=r"^\d{10,11}$")

    @field_validator("protocolo")
    @classmethod
    def validar_protocolo(cls, v: str) -> str:
        return normalizar_e_validar_protocolo(v)

    @field_validator("cpf_cliente")
    @classmethod
    def validar_cpf(cls, v: str) -> str:
        return normalizar_e_validar_cpf(v)


class CriarLaudoDataSchema(BaseModel):
    protocolo: str
    cliente_nome: str
    propriedade: str
    status: str
    versao: int
    criadoEm: str
    analistaNome: str | None = None
    analistaCrea: str | None = None


class CriarLaudoResponse(BaseModel):
    sucesso: bool = True
    mensagem: str = "Amostra/laudo cadastrado com sucesso."
    dados: CriarLaudoDataSchema


class LaudoResumoItemSchema(BaseModel):
    """
    FND-07: CPF mascarado por padrão em toda listagem.
    FND-22: versao e atualizadoPor removidos do schema público — expostos apenas no detalhe.
    """

    protocolo: str
    # FND-07: nunca retornar CPF integral na listagem
    cpfClienteMascarado: str
    solicitante: str
    propriedade: str
    localizacao: str | None = None
    areaIdentificacao: str | None = None
    areaHectares: str | None = None
    profundidadeColeta: str | None = None
    cultivo: str | None = None
    dataRecebimento: str | None = None
    tipoAnalise: str | None = None
    culturaExistente: str | None = None
    # FND-07: e-mail e telefone omitidos da listagem (acessíveis só no detalhe)
    status: str
    criadoEm: str
    responsavelNome: str | None = None
    responsavelCrea: str | None = None


class ListarLaudosResponse(BaseModel):
    sucesso: bool = True
    dados: list[LaudoResumoItemSchema]


class HomologarLaudoInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    versaoEsperada: VersaoInt


class HomologarLaudoDataSchema(BaseModel):
    protocolo: str
    status: str
    novaVersao: int
    homologadoEm: str
    homologadoPor: str | None = None
    temPdfDisponivel: bool = True
    responsavelNome: str | None = None
    responsavelCrea: str | None = None


class HomologarLaudoResponse(BaseModel):
    sucesso: bool = True
    mensagem: str = "Laudo homologado e liberado para consulta com sucesso."
    dados: HomologarLaudoDataSchema
