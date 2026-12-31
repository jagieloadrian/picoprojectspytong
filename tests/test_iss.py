import stubs

now = [100]
stubs.install('time', time=lambda: now[0], sleep=lambda s: None)
requests = stubs.install('requests')

from images.earthfull import getBitmap, WIDTH
from modules import drawObjects
from modules.ISSState import ISSState
from modules.issPositionService import interpolate_position, maybe_fetch_iss
from modules.wifi import connect_wifi


class Screen:
    def __init__(self):
        self.pixels = []

    def blit_buffer(self, buffer, x, y, w, h):
        self.frame = bytes(buffer)

    def pixel(self, x, y, color):
        self.pixels.append((x, y))


def should_wrap_map_when_viewport_crosses_edge():
    earth = getBitmap()
    for scroll in (-120, 0, 300, WIDTH - 1, WIDTH + 5):
        screen = Screen()
        drawObjects.draw_map_viewport(screen, earth, scroll)
        for row, col in ((0, 0), (0, 239), (100, 119), (319, 120), (319, 239)):
            src = (row * WIDTH + (scroll + col) % WIDTH) * 2
            dst = (row * 240 + col) * 2
            assert screen.frame[dst:dst + 2] == earth[src:src + 2], (scroll, row, col)


def should_skip_track_points_outside_screen():
    screen = Screen()
    drawObjects.draw_track([(0, 0), (0, 170)], drawObjects.lon_to_map_x(0) - 120, screen)
    assert screen.pixels == [(120, 179)]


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


def should_not_connect_when_config_is_missing():
    import builtins

    def missing(*args):
        raise OSError(2)

    original, builtins.open = builtins.open, missing
    try:
        assert connect_wifi() is False
    finally:
        builtins.open = original


for name, test in list(globals().items()):
    if name.startswith('should_'):
        test()
        print('ok', name)
