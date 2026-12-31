import images.death_star as issBitmap
import images.earthfull as earth
import modules.vga2_16x16 as font
from modules.screenConfig import SCREEN_W, SCREEN_H
from modules.st7789py import RED, WHITE

TRACK_LENGTH = 240

framebuffer = bytearray(SCREEN_W * SCREEN_H * 2)


def draw_map_viewport(screen, earth_map, scroll):
    source = memoryview(earth_map)
    row_bytes = SCREEN_W * 2
    start = scroll % earth.WIDTH
    before_wrap = min(SCREEN_W, earth.WIDTH - start) * 2

    for row in range(SCREEN_H):
        map_row = row * earth.WIDTH * 2
        src = map_row + start * 2
        dst = row * row_bytes
        framebuffer[dst:dst + before_wrap] = source[src:src + before_wrap]
        framebuffer[dst + before_wrap:dst + row_bytes] = source[map_row:map_row + row_bytes - before_wrap]

    screen.blit_buffer(framebuffer, 0, 0, SCREEN_W, SCREEN_H)


def to_screen(lat, lon, scroll):
    return (lon_to_map_x(lon) - scroll) % earth.WIDTH, lat_to_map_y(lat)


def draw_iss(lat, lon, screen, scroll):
    x, y = to_screen(lat, lon, scroll)
    if x < SCREEN_W and 0 <= y < SCREEN_H:
        screen.bitmap(issBitmap, x - issBitmap.WIDTH // 2, y - issBitmap.HEIGHT // 2)


def drawTexts(screen, lat, lon):
    screen.text(font=font, text="ISS Tracker", x0=10, y0=10, color=WHITE)
    screen.text(font=font, text="Lat: {:.2f}".format(lat), x0=10, y0=40, color=WHITE)
    screen.text(font=font, text="Lon: {:.2f}".format(lon), x0=10, y0=60, color=WHITE)


def update_track(lat, lon, track):
    track.append((lat, lon))
    if len(track) > TRACK_LENGTH:
        track.pop(0)


def draw_track(track, scroll, screen):
    for lat, lon in track:
        x, y = to_screen(lat, lon, scroll)
        if x < SCREEN_W and 0 <= y < SCREEN_H:
            screen.pixel(x, y, RED)


def lon_to_map_x(lon):
    return int((lon + 180) * earth.WIDTH / 360)


def lat_to_map_y(lat):
    return int((90 - lat) * earth.HEIGHT / 180)
