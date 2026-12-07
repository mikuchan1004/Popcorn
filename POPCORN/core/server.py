"""Server startup and LAN addresses."""
from providers import omdb_key
import ipaddress
import os
import socket
from core import config as config_module



def server_settings():
    host = os.getenv('POPCORN_HOST', '').strip() or '0.0.0.0'
    try:
        host = str(ipaddress.IPv4Address(host))
        port = int(os.getenv('POPCORN_PORT', '').strip() or '8000')
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise SystemExit('Invalid POPCORN_HOST or POPCORN_PORT in .env (IPv4; port 1-65535).') from None
    return host, port


def lan_addresses():
    candidates = []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            # Route lookup only; no datagram is sent.
            sock.connect(('192.0.2.1', 9))
            candidates.append(sock.getsockname()[0])
    except OSError:
        pass
    try:
        candidates.extend(x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET, socket.SOCK_STREAM))
    except OSError:
        pass
    return list(dict.fromkeys(a for a in candidates if not (ipaddress.IPv4Address(a).is_loopback or ipaddress.IPv4Address(a).is_link_local or a == '0.0.0.0')))


def http_url(host, port):
    return f'http://{host}{":" + str(port) if port != 80 else ""}/'


def run(app):
    import uvicorn
    host, port = server_settings()
    print(f'POPCORN {app.version} | {config_module.ROOT}', flush=True)
    print(f'.env: {"found" if config_module.ENV_FILE.is_file() else "NOT FOUND"}', flush=True)
    if not config_module.ENV_FILE.is_file():
        print('Copy .env.example to .env and set your keys. Do not share them.', flush=True)
    if (config_module.ROOT / '.env.txt').is_file():
        print('WARNING: .env.txt detected; the file must be named .env.', flush=True)
    print('KMRD: reading the six local CSV files (read only); initial loading may take a moment.', flush=True)
    print(f'TMDB: {"configured" if any(config_module.credentials()) else "not configured"} | OMDb: {"configured" if omdb_key() else "not configured"}', flush=True)
    local = http_url('127.0.0.1' if host == '0.0.0.0' else host, port)
    print(f'This PC: {local}', flush=True)
    print(f'UI test: {local}test', flush=True)
    print(f'API check: {local}api/providers/check', flush=True)
    if not ipaddress.IPv4Address(host).is_loopback:
        addresses = lan_addresses() if host == '0.0.0.0' else [host]
        for address in addresses:
            print(f'Other PCs (LAN): {http_url(address, port)}', flush=True)
        if not addresses:
            print(f'Other PCs: run ipconfig; use the active adapter IPv4 and port {port}.', flush=True)
        print('Trusted LAN only. Check active Ethernet/Wi-Fi IPv4 via ipconfig. Do not expose this prototype to the public Internet.', flush=True)
    else:
        print('Local-only mode: other PCs cannot connect.', flush=True)
    uvicorn.run(app, host=host, port=port)
