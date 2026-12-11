import re

PROTOCOLO_REGEX = re.compile(r"^[A-Z0-9.-]{8,30}$")


def validar_digitos_cpf(cpf: str) -> bool:
    """Valida os dígitos verificadores do CPF (módulo 11)."""
    if len(cpf) != 11 or cpf == cpf[0] * 11:
        return False

    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    digito1 = (soma * 10 % 11) % 10
    if digito1 != int(cpf[9]):
        return False

    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    digito2 = (soma * 10 % 11) % 10
    return digito2 == int(cpf[10])


def normalizar_e_validar_cpf(valor: str) -> str:
    """Remove caracteres não numéricos e valida módulo 11 do CPF."""
    digitos = re.sub(r"\D", "", valor)
    if not validar_digitos_cpf(digitos):
        raise ValueError("CPF inválido.")
    return digitos


def normalizar_e_validar_protocolo(valor: str) -> str:
    """Normaliza e valida o formato estrito do protocolo (8 a 30 caracteres)."""
    protocolo = valor.strip().upper()
    if (
        ".." in protocolo
        or "/" in protocolo
        or "\\" in protocolo
        or not PROTOCOLO_REGEX.fullmatch(protocolo)
    ):
        raise ValueError("Protocolo com caracteres inválidos.")
    return protocolo
