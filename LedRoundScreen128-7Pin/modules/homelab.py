import json
import socket
import ssl

TIMEOUT_S = 10
TABLE = 'application/json;as=Table;v=v1;g=meta.k8s.io'
KINDS = (
    ('FLUX', '/apis/kustomize.toolkit.fluxcd.io/v1/kustomizations'),
    ('HELM', '/apis/helm.toolkit.fluxcd.io/v2/helmreleases'),
    ('SECRETS', '/apis/external-secrets.io/v1/secretstores'),
    ('DEPLOY', '/apis/apps/v1/deployments'),
    ('STS', '/apis/apps/v1/statefulsets'),
    ('DS', '/apis/apps/v1/daemonsets'),
)


def parse_url(url):
    """'http://host:port/path' -> (is_https, host, port, '/path')"""
    proto, _, rest = url.partition('://')
    hostport, slash, path = rest.partition('/')
    host, _, port = hostport.partition(':')
    https = proto == 'https'
    return https, host, int(port) if port else (443 if https else 80), slash + path or '/'


def http_status(url):
    """Status code of 'GET url' (status line only), 0 when unreachable."""
    _, host, port, path = parse_url(url)
    s = socket.socket()
    try:
        s.settimeout(TIMEOUT_S)
        s.connect(socket.getaddrinfo(host, port)[0][-1])
        s.write(('GET %s HTTP/1.0\r\nHost: %s\r\n\r\n' % (path, host)).encode())
        return int(s.readline().split()[1])
    except Exception:
        return 0
    finally:
        s.close()


def k8s_get(api, token, ctx, path):
    """GET path from the Kubernetes API as a server-side Table (only the columns, a few KB)."""
    _, host, port, _ = parse_url(api)
    s = socket.socket()
    try:
        s.settimeout(TIMEOUT_S)
        s.connect(socket.getaddrinfo(host, port)[0][-1])
        # ponytail: the k3s serving cert always carries DNS SAN 'kubernetes'; avoids relying on mbedtls IP-SAN checks
        s = ctx.wrap_socket(s, server_hostname='kubernetes')
        s.write(('GET %s?includeObject=None HTTP/1.0\r\nHost: %s\r\nAuthorization: Bearer %s\r\nAccept: %s\r\n\r\n'
                 % (path, host, token, TABLE)).encode())
        status = int(s.readline().split()[1])
        while s.readline() not in (b'\r\n', b''):
            pass
        body = s.read()
    finally:
        s.close()
    if status != 200:
        raise OSError('HTTP %d' % status)
    return json.loads(body)


def table_items(kind, table):
    """Kubernetes Table -> [(kind, name, ready, ok)]. Ready is 'n/m' (Deployment, StatefulSet),
    a count next to Desired (DaemonSet) or True/False/Unknown (Flux, External Secrets)."""
    cols = [c['name'] for c in table['columnDefinitions']]
    items = []
    for row in table['rows'] or ():
        cell = dict(zip(cols, row['cells']))
        ready = 'Unknown' if cell['Ready'] is None else str(cell['Ready'])
        if 'Desired' in cell:
            ready = '%s/%s' % (ready, cell['Desired'])
        have, _, want = ready.partition('/')
        # ponytail: Unknown = reconciling right now, counts as OK; a stuck reconcile turns False on timeout
        items.append((kind, cell['Name'], ready, have == want if want else ready != 'False'))
    return items


def cluster_items(api, token, ca_der):
    """All KINDS as [(kind, name, ready, ok)]; a failed request becomes one red item with the error."""
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_verify_locations(cadata=ca_der)
    items = []
    for kind, path in KINDS:
        try:
            items += table_items(kind, k8s_get(api, token, ctx, path))
        except Exception as e:
            items.append((kind, 'k8s API', str(e), False))
    return items


if __name__ == '__main__':
    assert parse_url('http://anything.home.arpa/') == (False, 'anything.home.arpa', 80, '/')
    assert parse_url('https://10.0.0.1:6443') == (True, '10.0.0.1', 6443, '/')
    assert http_status('http://127.0.0.1:1') == 0
    cols = lambda *names: [{'name': n} for n in names]
    deploy = {'columnDefinitions': cols('Name', 'Ready', 'Up-to-date', 'Available', 'Age'),
              'rows': [{'cells': ['coredns', '1/1', 1, 1, '3d']}, {'cells': ['nats', '0/1', 1, 0, '3d']}]}
    assert table_items('DEPLOY', deploy) == [('DEPLOY', 'coredns', '1/1', True), ('DEPLOY', 'nats', '0/1', False)]
    ds = {'columnDefinitions': cols('Name', 'Desired', 'Current', 'Ready', 'Up-to-date', 'Available'),
          'rows': [{'cells': ['ztunnel', 2, 2, 1, 2, 1]}]}
    assert table_items('DS', ds) == [('DS', 'ztunnel', '1/2', False)]
    flux = {'columnDefinitions': cols('Name', 'Age', 'Ready', 'Status'),
            'rows': [{'cells': ['apps', '1d', 'True', 'ok']}, {'cells': ['infra', '1d', 'False', 'x']},
                     {'cells': ['nats', '1d', 'Unknown', 'Reconciliation in progress']}]}
    assert [i[3] for i in table_items('FLUX', flux)] == [True, False, True]
    assert table_items('STS', {'columnDefinitions': cols('Name', 'Ready'), 'rows': None}) == []
    assert table_items('HELM', {'columnDefinitions': cols('Name', 'Ready'), 'rows': [{'cells': ['vault', None]}]}) == [('HELM', 'vault', 'Unknown', True)]
    print('ok')
