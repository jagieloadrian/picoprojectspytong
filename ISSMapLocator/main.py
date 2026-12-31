import time

import modules.vga2_16x16 as font
from images.earthfull import getBitmap
from modules.ISSState import ISSState
from modules.drawObjects import draw_map_viewport, drawTexts, lon_to_map_x, draw_iss, update_track, draw_track
from modules.issPositionService import get_iss_position, maybe_fetch_iss, interpolate_position
from modules.screenConfig import getScreenConfig, SCREEN_W
from modules.st7789py import RED
from modules.wifi import connect_wifi

FRAME_MS = 40


def main():
    connected = connect_wifi()
    screen = getScreenConfig()
    track = []
    earth_map = getBitmap()
    state = ISSState()
    lat, lon = get_iss_position()
    if lat is not None:
        state.current_lat = state.target_lat = lat
        state.current_lon = state.target_lon = lon
        state.last_api_time = time.time()

    while True:
        frame_start = time.ticks_ms()
        maybe_fetch_iss(state)
        interpolate_position(state)

        scroll = lon_to_map_x(state.current_lon) - SCREEN_W // 2
        draw_map_viewport(screen, earth_map, scroll)
        drawTexts(screen, state.current_lat, state.current_lon)
        draw_iss(state.current_lat, state.current_lon, screen, scroll)

        update_track(state.current_lat, state.current_lon, track)
        draw_track(track, scroll, screen)

        if not connected:
            screen.text(font=font, text="NOT CONNECTED", x0=10, y0=280, color=RED)

        elapsed = time.ticks_diff(time.ticks_ms(), frame_start)
        if elapsed < FRAME_MS:
            time.sleep_ms(FRAME_MS - elapsed)


if __name__ == "__main__":
    main()
