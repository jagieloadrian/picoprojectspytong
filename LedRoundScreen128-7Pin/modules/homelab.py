import json
import socket

TIMEOUT_S = 10


def parse_url(url):
    """'http://host:port/path?query' -> (is_https, host, port, '/path?query')"""
    proto, _, rest = url.partition('://')
    hostport, slash, path = rest.partition('/')
    host, _, port = hostport.partition(':')
    https = proto == 'https'
    return https, host, int(port) if port else (443 if https else 80), slash + path or '/'


def read_response(s):
    """(status, body) from a stream with readline() and read(); a chunked body is decoded."""
    status = int(s.readline().split()[1])
    chunked = False
    while True:
        line = s.readline().lower()
        if line in (b'\r\n', b''):
            break
        chunked = chunked or (line.startswith(b'transfer-encoding:') and b'chunked' in line)
    if not chunked:
        return status, s.read()
    body = b''
    while True:
        size = int(s.readline().split(b';')[0].strip().decode(), 16)
        if not size:
            return status, body
        while size:
            part = s.read(size)
            if not part:
                raise OSError('Connection closed inside a chunk')
            body += part
            size -= len(part)
        s.readline()


def http_get(url, connect=''):
    """(status, body) of 'GET url' over HTTP/1.1 with 'Connection: close', so the body ends with the connection.
    connect: optional 'host:port' dialled instead of the URL's host (like curl --connect-to); the Host header stays."""
    _, host, port, path = parse_url(url)
    _, dial_host, dial_port, _ = parse_url('http://' + (connect or '%s:%d' % (host, port)))
    s = socket.socket()
    step = 'DNS ' + dial_host
    try:
        s.settimeout(TIMEOUT_S)
        addr = socket.getaddrinfo(dial_host, dial_port)[0][-1]
        step = 'connect %s:%d' % addr
        print('HTTP', step)
        s.connect(addr)
        step = 'read %s:%d' % addr
        s.write(('GET %s HTTP/1.1\r\nHost: %s\r\nConnection: close\r\n\r\n' % (path, host)).encode())
        status, body = read_response(s)
        print('HTTP', status, len(body), 'bytes')
        return status, body
    except OSError as e:
        print('HTTP', step, 'failed:', e)
        raise OSError('%s: %s' % (step, e))
    finally:
        s.close()


def status_items(body):
    """Prometheus answer to 'homelab:status' -> [(kind, name, error, ok)], failures first, then by kind and name."""
    items = []
    for series in json.loads(body)['data']['result']:
        metric = series['metric']
        items.append((metric.get('kind', '?'), metric.get('name', '?'), metric.get('error', ''), series['value'][1] == '1'))
    return sorted(items, key=lambda item: (item[3], item[0], item[1]))


def fetch(url, connect=''):
    """Carousel items from the homelab:status query; any failure becomes one red item that says why."""
    try:
        status, body = http_get(url, connect)
        if status != 200:
            raise OSError('HTTP %d' % status)
        return status_items(body) or [('Prometheus', 'homelab:status', 'No data yet', False)]
    except Exception as e:
        return [('Prometheus', parse_url(url)[1], str(e) or type(e).__name__, False)]


if __name__ == '__main__':
    assert parse_url('http://prometheus.home.arpa/api/v1/query?query=homelab%3Astatus') == \
        (False, 'prometheus.home.arpa', 80, '/api/v1/query?query=homelab%3Astatus')
    assert parse_url('http://10.0.0.1:9090') == (False, '10.0.0.1', 9090, '/')
    answer = json.dumps({'status': 'success', 'data': {'resultType': 'vector', 'result': [
        {'metric': {'kind': 'Kustomization', 'namespace': 'flux-system', 'name': 'apps'}, 'value': [1, '1']},
        {'metric': {'kind': 'SecretStore', 'namespace': 'apps', 'name': 'vault', 'error': 'Vault is sealed'}, 'value': [1, '0']},
        {'metric': {'kind': 'Deployment', 'namespace': 'apps', 'name': 'mon-home-ass', 'error': 'ImagePullBackOff'}, 'value': [1, '0']},
    ]}})
    assert status_items(answer) == [('Deployment', 'mon-home-ass', 'ImagePullBackOff', False),
                                    ('SecretStore', 'vault', 'Vault is sealed', False),
                                    ('Kustomization', 'apps', '', True)]
    assert fetch('http://127.0.0.1:1/')[0][3] is False
    assert fetch('http://127.0.0.1:1/')[0][2].startswith('connect 127.0.0.1:1: ')
    assert fetch('http://nosuch.invalid/', '127.0.0.1:1')[0][1:3] == ('nosuch.invalid', fetch('http://127.0.0.1:1/')[0][2])
    from io import BytesIO
    assert read_response(BytesIO(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n'
                                 b'5\r\nhello\r\n6;ext=1\r\n world\r\n0\r\n\r\n')) == (200, b'hello world')
    assert read_response(BytesIO(b'HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nok')) == (200, b'ok')
    assert read_response(BytesIO(b'HTTP/1.1 426 Upgrade Required\r\ncontent-length: 16\r\n\r\nUpgrade Required'))[0] == 426
    try:
        read_response(BytesIO(b'HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n9\r\nshort'))
        raise AssertionError('truncated chunk accepted')
    except OSError:
        pass
    print('ok')
