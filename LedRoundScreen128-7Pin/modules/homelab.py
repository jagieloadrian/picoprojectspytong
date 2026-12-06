import socket
import ssl

TIMEOUT_S = 5


def parse_url(url):
    """'http://host:port/path' -> (is_https, host, port, '/path')"""
    proto, _, rest = url.partition('://')
    hostport, slash, path = rest.partition('/')
    host, _, port = hostport.partition(':')
    https = proto == 'https'
    return https, host, int(port) if port else (443 if https else 80), slash + path or '/'


def http_status(url):
    """Status code of 'GET url' (status line only), 0 when unreachable.
    GET not HEAD: Ktor without AutoHeadResponse and the vault-health route accept GET only.
    Raw socket: urequests breaks on relative redirects."""
    https, host, port, path = parse_url(url)
    s = socket.socket()
    try:
        s.settimeout(TIMEOUT_S)
        s.connect(socket.getaddrinfo(host, port)[0][-1])
        if https:
            # ponytail: no cert check, it's a liveness probe and homelab certs are often self-signed
            s = ssl.wrap_socket(s, server_hostname=host)
        s.write(('GET %s HTTP/1.0\r\nHost: %s\r\n\r\n' % (path, host)).encode())
        return int(s.readline().split()[1])
    except Exception:
        return 0
    finally:
        s.close()


def is_up(url):
    # 4xx = app answered (login wall, unknown path); 5xx = reverse proxy alive, app dead
    return 0 < http_status(url) < 500


if __name__ == '__main__':
    assert parse_url('http://vault.home.arpa/v1/sys/health') == (False, 'vault.home.arpa', 80, '/v1/sys/health')
    assert parse_url('http://mon-home-ass.home.arpa:8080/') == (False, 'mon-home-ass.home.arpa', 8080, '/')
    assert parse_url('https://statistics.home.arpa') == (True, 'statistics.home.arpa', 443, '/')
    assert parse_url('https://statistics.home.arpa:8443/api/v2') == (True, 'statistics.home.arpa', 8443, '/api/v2')
    assert http_status('http://127.0.0.1:1') == 0
    print('ok')
