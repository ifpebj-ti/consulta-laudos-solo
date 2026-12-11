from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field, field_validator

from src.core.validators import normalizar_e_validar_cpf, normalizar_e_validar_protocolo

NumeroFinito = Annotated[float, Field(allow_inf_nan=False, ge=-1e6, le=1e6)]


class PontoCalibracaoSchema(BaseModel):
    x: NumeroFinito
    y: NumeroFinito


class CalibracaoLinearSchema(BaseModel):
    a: NumeroFinito | None = None
    b: NumeroFinito | None = None
    r2: NumeroFinito | None = None
    pontos: list[PontoCalibracaoSchema] | None = Field(default=None, max_length=50)


class CampoComBrancoSchema(BaseModel):
    medido: NumeroFinito | None = None
    branco: NumeroFinito | None = 0.0


class CampoComFatorSchema(CampoComBrancoSchema):
    fator: NumeroFinito | None = 1.0


# Schemas para Rascunho (Parcial/Opcional)
class QuimicaRascunhoSchema(BaseModel):
    ph: NumeroFinito | None = None
    fosforoAbsBruta: NumeroFinito | None = None
    fatorDiluicaoFosforo: NumeroFinito | None = None
    sodioMgL: NumeroFinito | None = None
    potassioMgL: NumeroFinito | None = None
    calcio: CampoComBrancoSchema | None = None
    magnesio: CampoComBrancoSchema | None = None
    aluminio: CampoComBrancoSchema | None = None
    acidezPotencial: CampoComFatorSchema | None = None


class GranulometriaRascunhoSchema(BaseModel):
    tfsa: NumeroFinito | None = None
    areiaBecker: NumeroFinito | None = None
    areiaBeckerVazio: NumeroFinito | None = None
    argilaBecker: NumeroFinito | None = None
    argilaBeckerVazio: NumeroFinito | None = None
    naohBecker: NumeroFinito | None = None
    naohBeckerVazio: NumeroFinito | None = None


class RascunhoAnaliseInput(BaseModel):
    versaoEsperada: int
    quimica: QuimicaRascunhoSchema | None = None
    granulometria: GranulometriaRascunhoSchema | None = None
    calibracao: CalibracaoLinearSchema | None = None


# Schemas para Processamento Oficial
class CampoComBrancoObrigatorio(BaseModel):
    medido: NumeroFinito
    branco: NumeroFinito = 0.0


class CampoComFatorObrigatorio(CampoComBrancoObrigatorio):
    fator: NumeroFinito = 1.0


class QuimicaProcessarSchema(BaseModel):
    ph: NumeroFinito
    fosforoAbsBruta: NumeroFinito
    fatorDiluicaoFosforo: NumeroFinito = 10.0
    sodioMgL: NumeroFinito
    potassioMgL: NumeroFinito
    calcio: CampoComBrancoObrigatorio
    magnesio: CampoComBrancoObrigatorio
    aluminio: CampoComBrancoObrigatorio
    acidezPotencial: CampoComFatorObrigatorio


class GranulometriaProcessarSchema(BaseModel):
    tfsa: NumeroFinito
    areiaBecker: NumeroFinito
    areiaBeckerVazio: NumeroFinito
    argilaBecker: NumeroFinito
    argilaBeckerVazio: NumeroFinito
    naohBecker: NumeroFinito
    naohBeckerVazio: NumeroFinito


class CalibracaoProcessarSchema(BaseModel):
    a: NumeroFinito
    b: NumeroFinito
    r2: NumeroFinito
    pontos: list[PontoCalibracaoSchema] | None = Field(default=None, max_length=50)


class ProcessarAnaliseInput(BaseModel):
    versaoEsperada: int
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
    protocolo: str
    cpfCliente: str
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
    email: str | None = None
    telefone: str | None = None
    status: str
    versao: int
    criadoEm: str
    responsavelNome: str | None = None
    responsavelCrea: str | None = None


class ListarLaudosResponse(BaseModel):
    sucesso: bool = True
    dados: list[LaudoResumoItemSchema]


class HomologarLaudoInput(BaseModel):
    versaoEsperada: int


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
