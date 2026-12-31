import time

import modules.vga2_16x16 as font
from images.earthfull import getBitmap
from modules.ISSState import ISSState
from modules.drawObjects import draw_map_viewport, drawTexts, lon_to_map_x, draw_iss, update_track
from modules.issPositionService import maybe_fetch_iss, interpolate_position
from modules.screenConfig import getScreenConfig, SCREEN_W
from modules.st7789py import RED
from modules.wifi import Wifi

FRAME_MS = 40


def main():
    wifi = Wifi()
    wifi.connect()
    screen = getScreenConfig()
    track = []
    earth_map = getBitmap()
    state = ISSState()

    while True:
        frame_start = time.ticks_ms()
        connected = wifi.check()
        if connected:
            maybe_fetch_iss(state)
        interpolate_position(state)
        if state.located:
            update_track(state.current_lat, state.current_lon, track)

        scroll = lon_to_map_x(state.current_lon) - SCREEN_W // 2
        draw_map_viewport(screen, earth_map, scroll, track)
        drawTexts(screen, state.current_lat, state.current_lon)
        draw_iss(state.current_lat, state.current_lon, screen, scroll)

        if not connected:
            screen.text(font=font, text="NOT CONNECTED", x0=10, y0=280, color=RED)

        elapsed = time.ticks_diff(time.ticks_ms(), frame_start)
        if elapsed < FRAME_MS:
            time.sleep_ms(FRAME_MS - elapsed)


if __name__ == "__main__":
    main()
