import stubs

now = [100]
stubs.install('time', time=lambda: now[0], sleep=lambda s: None)
requests = stubs.install('requests')

from images.earthfull import getBitmap, WIDTH
from modules import drawObjects
from modules.ISSState import ISSState
from modules.issPositionService import interpolate_position, maybe_fetch_iss
from modules.wifi import Wifi


class Screen:
    def blit_buffer(self, buffer, x, y, w, h):
        self.frame = bytes(buffer)


def should_wrap_map_when_viewport_crosses_edge():
    earth = getBitmap()
    for scroll in (-120, 0, 300, WIDTH - 1, WIDTH + 5):
        screen = Screen()
        drawObjects.draw_map_viewport(screen, earth, scroll, [])
        for row, col in ((0, 0), (0, 239), (100, 119), (319, 120), (319, 239)):
            src = (row * WIDTH + (scroll + col) % WIDTH) * 2
            dst = (row * 240 + col) * 2
            assert screen.frame[dst:dst + 2] == earth[src:src + 2], (scroll, row, col)


def should_skip_track_points_outside_screen():
    earth = getBitmap()
    clean, tracked = Screen(), Screen()
    scroll = drawObjects.lon_to_map_x(0) - 120
    drawObjects.draw_map_viewport(clean, earth, scroll, [])
    drawObjects.draw_map_viewport(tracked, earth, scroll, [(358, 179), (700, 179), (358, 330)])
    index = (179 * 240 + 120) * 2
    assert tracked.frame == clean.frame[:index] + b'\xf8\x00' + clean.frame[index + 2:]


def should_add_track_point_only_when_map_pixel_changes():
    track = []
    for lon in (0, 0.01, 0.02, 1):
        drawObjects.update_track(0, lon, track)
    assert track == [(358, 179), (360, 179)]
    for i in range(3000):
        drawObjects.update_track(0, i % 360 - 180, track)
    assert len(track) == drawObjects.TRACK_LENGTH


def should_take_short_way_when_iss_crosses_date_line():
    state = ISSState()
    state.current_lon, state.target_lon, state.last_api_time = 179.0, -179.0, now[0] - 2.5
    interpolate_position(state)
    assert abs(abs(state.current_lon) - 180) < 0.001


def should_wait_before_retry_when_api_fails():
    calls = []

    def get(url, timeout):
        calls.append(url)
        raise OSError('timeout')

    requests.get = get
    state = ISSState()
    maybe_fetch_iss(state)
    maybe_fetch_iss(state)
    assert len(calls) == 1
    assert state.located is False


def should_jump_to_position_when_it_is_the_first_one():
    class Response:
        def json(self):
            return {'iss_position': {'latitude': '10.5', 'longitude': '-20'}}

        def close(self):
            pass

    requests.get = lambda url, timeout: Response()
    state = ISSState()
    maybe_fetch_iss(state)
    assert (state.current_lat, state.current_lon, state.located) == (10.5, -20.0, True)


def should_not_connect_when_config_is_missing():
    import builtins

    def missing(*args):
        raise OSError(2)

    original, builtins.open = builtins.open, missing
    try:
        wifi = Wifi()
        assert wifi.connect() is False and wifi.check() is False
    finally:
        builtins.open = original


def should_retry_wifi_every_30_seconds_when_it_is_lost():
    wifi = Wifi()
    wifi.config = {'ssid': 'a', 'password': 'b'}
    wifi.last_attempt = now[0]
    stubs.WLAN.calls.clear()
    stubs.WLAN.connected = False
    assert wifi.check() is False and len(stubs.WLAN.calls) == 0
    now[0] += 30
    wifi.check()
    wifi.check()
    assert len(stubs.WLAN.calls) == 1
    stubs.WLAN.connected = True
    assert wifi.check() is True


for name, test in list(globals().items()):
    if name.startswith('should_'):
        test()
        print('ok', name)
