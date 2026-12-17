import math
import threading
import time
from dataclasses import dataclass

FALHAS_SEM_ESPERA = 3
ESPERA_INICIAL_S = 5
ESPERA_MAXIMA_S = 300
JANELA_EXPIRACAO_S = 900


@dataclass
class _RegistroLockout:
    falhas: int = 0
    bloqueado_ate: float = 0.0
    atualizado_em: float = 0.0


class ClienteLockoutManager:
    """Controle de bloqueio temporário por IP e par (IP, protocolo) na consulta pública."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._registros: dict[str, _RegistroLockout] = {}

    @staticmethod
    def _chave_ip(ip: str) -> str:
        return f"ip:{ip}"

    @staticmethod
    def _chave_par(ip: str, protocolo: str) -> str:
        return f"par:{ip}:{protocolo.strip().upper()}"

    @staticmethod
    def _espera_apos_falhas(falhas: int) -> int:
        if falhas < FALHAS_SEM_ESPERA:
            return 0
        return min(
            ESPERA_INICIAL_S * (2 ** (falhas - FALHAS_SEM_ESPERA)),
            ESPERA_MAXIMA_S,
        )

    def _limpar_expirados(self, agora: float) -> None:
        expiradas = [
            chave
            for chave, reg in self._registros.items()
            if agora - reg.atualizado_em > JANELA_EXPIRACAO_S
            and reg.bloqueado_ate <= agora
        ]
        for chave in expiradas:
            self._registros.pop(chave, None)

    def segundos_bloqueio(self, ip: str, protocolo: str) -> int:
        agora = time.monotonic()
        with self._lock:
            self._limpar_expirados(agora)
            restante = 0.0
            for chave in (self._chave_ip(ip), self._chave_par(ip, protocolo)):
                reg = self._registros.get(chave)
                if reg and reg.bloqueado_ate > agora:
                    restante = max(restante, reg.bloqueado_ate - agora)
            return math.ceil(restante) if restante > 0 else 0

    def registrar_falha(self, ip: str, protocolo: str) -> int:
        agora = time.monotonic()
        with self._lock:
            self._limpar_expirados(agora)
            maior_espera = 0
            for chave in (self._chave_ip(ip), self._chave_par(ip, protocolo)):
                reg = self._registros.get(chave)
                if reg is None or (
                    agora - reg.atualizado_em > JANELA_EXPIRACAO_S
                    and reg.bloqueado_ate <= agora
                ):
                    reg = _RegistroLockout()
                    self._registros[chave] = reg
                reg.falhas += 1
                reg.atualizado_em = agora
                espera = self._espera_apos_falhas(reg.falhas)
                if espera > 0:
                    reg.bloqueado_ate = max(reg.bloqueado_ate, agora + espera)
                    maior_espera = max(maior_espera, espera)
            return maior_espera

    def limpar(self, ip: str, protocolo: str) -> None:
        with self._lock:
            self._registros.pop(self._chave_ip(ip), None)
            self._registros.pop(self._chave_par(ip, protocolo), None)

    def reset(self) -> None:
        with self._lock:
            self._registros.clear()


cliente_lockout = ClienteLockoutManager()
