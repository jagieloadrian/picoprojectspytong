import asyncio
import json
import os

import stubs
from modules import wifi, wifimanager
from modules.EpidemicModel import Epidemic
from modules.server import respond


class Client:
    def __init__(self, *chunks):
        self.chunks = list(chunks)
        self.sent = b''

    def recv(self, size):
        assert self.chunks, 'recv after the whole request would block'
        return self.chunks.pop(0)

    def sendall(self, data):
        self.sent += data


def should_connect_when_config_has_bssid_or_not():
    for bssid, expected in (('', {}), ('01:02:03:04:05:06', {'bssid': b'\x01\x02\x03\x04\x05\x06'})):
        wifi.loadConfig = lambda: {'ssid': 'net', 'password': 'pw', 'bssid': bssid}
        stubs.WLAN.calls.clear()
        assert wifi.connectWifi()
        assert stubs.WLAN.calls == [(('net', 'pw'), expected)]


def should_keep_crowded_people_when_everyone_moves():
    game = Epidemic()
    game.cells = {(x, y): [0, None, 0] for x in range(12) for y in range(12)}
    game.moveAgent = lambda x, y, t: (x // 4, y // 4)
    game.moveAgents()
    assert len(game.cells) == 144


def should_reconnect_only_when_wifi_is_lost():
    config = {'ssid': 'net', 'password': 'pw'}
    for connected, attempts in ((True, 0), (False, 1)):
        stubs.WLAN.connected = connected
        stubs.WLAN.calls.clear()
        wifi.reconnectIfLost(config)
        assert len(stubs.WLAN.calls) == attempts
    stubs.WLAN.connected = True


def should_start_portal_when_config_is_missing():
    started = []
    wifi.loadConfig = lambda: None
    wifi.startPortal = lambda: started.append(1)
    assert wifi.connectWifi() is False
    assert started == [1]


def should_decode_form_when_values_are_percent_encoded():
    result = wifimanager.parseForm(b'ssid=My+Net&password=a%26b%2B%C5%82%25&manual_ssid=')
    assert result == {'ssid': 'My Net', 'password': 'a&b+ł%', 'manual_ssid': ''}


def should_save_wifi_when_post_arrives_in_parts():
    body = b'ssid=manual&manual_ssid=Home&password=p%21'
    head = b'POST / HTTP/1.1\r\nContent-Length: %d\r\n\r\n' % len(body)
    saved = []
    wifimanager.saveWifi = lambda *args: saved.append(args)
    client = Client(head[:10], head[10:] + body[:5], body[5:])
    assert wifimanager.handleClient(client, '') is True
    assert saved == [('Home', 'p!')]
    assert client.sent.startswith(b'HTTP/1.0 200')


def should_return_complete_page_when_browser_opens_portal():
    page = wifimanager.generateHtml([('<b>"x"', '')])
    client = Client(b'GET / HTTP/1.1\r\nHost: x\r\n\r\n')
    assert wifimanager.handleClient(client, page) is False
    assert b'function toggleManual' in client.sent and b'</html>' in client.sent
    assert b'<b>"x"' not in client.sent


def should_route_requests():
    stats = {'a': 1}
    for line, status in ((b'GET /stats HTTP/1.1', '200'), (b'GET /health HTTP/1.1', '200'), (b'GET / HTTP/1.1', '200'),
                         (b'GET /nope HTTP/1.1', '404'), (b'POST /stats HTTP/1.1', '404'), (b'', '404')):
        assert respond(line, lambda: stats).split(' ')[1] == status, line
    assert json.loads(respond(b'GET /stats?x=1 HTTP/1.1', lambda: stats).split('\r\n\r\n')[1]) == stats


def should_finish_when_client_hangs_up():
    import modules.server as server

    class Reader:
        async def readline(self):
            return b''

    class Writer:
        def write(self, data):
            pass

        def close(self):
            pass

        async def drain(self):
            pass

        async def wait_closed(self):
            pass

    class Server:
        async def wait_closed(self):
            pass

    async def start_server(callback, host, port):
        await callback(Reader(), Writer())
        return Server()

    server.asyncio = stubs.Stub()
    server.asyncio.start_server = start_server
    asyncio.run(server.runServer(None, 'd'))


def should_keep_everyone_and_restore_state():
    game = Epidemic()
    game.restartGame(True)
    people = len(game.cells)
    assert people == game.populationSize
    for _ in range(15):
        game.evolve()
        assert len(game.cells) == people
        assert sum(game.stats[k] for k in ('susceptible', 'exposed', 'infected', 'recovered', 'dead')) == people
    game.saveState()
    loaded = Epidemic()
    loaded.loadState()
    os.remove('game_state.json')
    assert loaded.cells == game.cells and loaded.generation == game.generation


for name, test in list(globals().items()):
    if name.startswith('should_'):
        test()
        print('ok', name)
