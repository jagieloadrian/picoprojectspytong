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


def http_get(url):
    """(status, body) of 'GET url' over HTTP/1.0: the server closes the connection after the body."""
    _, host, port, path = parse_url(url)
    s = socket.socket()
    try:
        s.settimeout(TIMEOUT_S)
        s.connect(socket.getaddrinfo(host, port)[0][-1])
        s.write(('GET %s HTTP/1.0\r\nHost: %s\r\n\r\n' % (path, host)).encode())
        status = int(s.readline().split()[1])
        while s.readline() not in (b'\r\n', b''):
            pass
        return status, s.read()
    finally:
        s.close()


def status_items(body):
    """Prometheus answer to 'homelab:status' -> [(kind, name, error, ok)], failures first, then by kind and name."""
    items = []
    for series in json.loads(body)['data']['result']:
        metric = series['metric']
        items.append((metric.get('kind', '?'), metric.get('name', '?'), metric.get('error', ''), series['value'][1] == '1'))
    return sorted(items, key=lambda item: (item[3], item[0], item[1]))


def fetch(url):
    """Carousel items from the homelab:status query; any failure becomes one red item that says why."""
    try:
        status, body = http_get(url)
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
    print('ok')
