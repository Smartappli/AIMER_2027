"""Transport policy shared by clients that send private workspace text to Ollama."""

import ipaddress
import socket

import httpx
from django.conf import settings

LOCAL_NETWORKS = tuple(
    map(
        ipaddress.ip_network,
        ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "::1/128", "fc00::/7"),
    )
)


def local_endpoint(endpoint):
    url = httpx.URL(endpoint)
    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or url.userinfo
        or url.query
        or url.fragment
        or url.path != "/"
        or "%" in url.host
    ):
        raise ValueError("Invalid local Ollama origin")
    networks = LOCAL_NETWORKS
    if settings.WORKSPACE_OLLAMA_NETWORKS:
        networks = tuple(
            ipaddress.ip_network(n.strip()) for n in settings.WORKSPACE_OLLAMA_NETWORKS.split(",")
        )
        if not all(
            any(
                n.network_address in base and n.broadcast_address in base for base in LOCAL_NETWORKS
            )
            for n in networks
        ):
            raise ValueError("Ollama networks must be private or loopback")
    try:
        rows = socket.getaddrinfo(
            url.host, url.port or (443 if url.scheme == "https" else 80), type=socket.SOCK_STREAM
        )
    except OSError as exc:
        raise ValueError("Cannot resolve local Ollama origin") from exc
    addresses = []
    for row in rows:
        address = ipaddress.ip_address(row[4][0])
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        if not any(address in network for network in networks):
            raise ValueError("Ollama address outside permitted networks")
        addresses.append(address)
    if not addresses:
        raise ValueError("Ollama origin has no usable address")
    return url.copy_with(host=str(addresses[0])), url.netloc.decode("ascii"), url.host


def require_local_model(tags, model):
    tags.raise_for_status()
    if model.casefold().removesuffix(":latest").endswith("cloud") or not any(
        item["name"] == model
        and item.get("size", 0) > 0
        and not (item.get("remote_model") or item.get("remote_host"))
        for item in tags.json()["models"]
    ):
        raise ValueError("The configured model must be installed locally")
