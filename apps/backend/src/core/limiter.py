import ipaddress

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

TRUSTED_PROXY_NETWORKS = (
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
)


def get_client_ip(request: Request) -> str:
    """
    Obtém o IP real do cliente com proteção contra spoofing de cabeçalhos:
    só confia em X-Real-IP quando o peer TCP direto pertence a uma rede interna/loopback (ex.: Nginx local).
    """
    peer = request.client.host if request.client else ""
    try:
        peer_ip = ipaddress.ip_address(peer)
    except ValueError:
        return get_remote_address(request)

    if any(peer_ip in net for net in TRUSTED_PROXY_NETWORKS):
        real_ip = (request.headers.get("x-real-ip") or "").strip()
        if real_ip:
            try:
                ipaddress.ip_address(real_ip)
                return real_ip
            except ValueError:
                pass

    return get_remote_address(request)


# Limiter central baseado no IP real do cliente
limiter = Limiter(key_func=get_client_ip)
