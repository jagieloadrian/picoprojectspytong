import stubs
from modules.server import respond
from modules.wifi import connectToWifi, reconnectIfLost


class Oled:
    def __init__(self):
        self.texts = []

    def fill(self, color):
        pass

    def show(self):
        pass

    def text(self, text, x, y):
        assert len(text) <= 16
        self.texts.append(text)


def should_show_countdown_when_wifi_is_down():
    import modules.wifi as wifi
    wifi.time = stubs.Stub()
    stubs.WLAN.connected = False
    oled = Oled()
    assert connectToWifi(oled, {'ssid': 'a', 'password': 'b'}) is False
    assert oled.texts[1] == 'Timeout in 15s' and oled.texts[-1] == 'Timeout in 1s'


def should_reconnect_only_when_wifi_is_lost():
    for connected, attempts in ((True, 0), (False, 1)):
        stubs.WLAN.connected = connected
        stubs.WLAN.calls.clear()
        reconnectIfLost({'ssid': 'a', 'password': 'b'})
        assert len(stubs.WLAN.calls) == attempts


def should_return_404_when_path_is_unknown():
    assert respond(b'GET /nope HTTP/1.1', dict).startswith('HTTP/1.0 404')
    assert respond(b'GET /stats HTTP/1.1', dict).startswith('HTTP/1.0 200')


for name, test in list(globals().items()):
    if name.startswith('should_'):
        test()
        print('ok', name)
