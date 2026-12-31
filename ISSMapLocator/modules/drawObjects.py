import images.death_star as issBitmap
import images.earthfull as earth
import modules.vga2_16x16 as font
from modules.screenConfig import SCREEN_W, SCREEN_H
from modules.st7789py import WHITE

TRACK_LENGTH = 1000

framebuffer = bytearray(SCREEN_W * SCREEN_H * 2)


def draw_map_viewport(screen, earth_map, scroll, track):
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

    for map_x, map_y in track:
        x = (map_x - scroll) % earth.WIDTH
        if x < SCREEN_W and map_y < SCREEN_H:
            index = (map_y * SCREEN_W + x) * 2
            framebuffer[index] = 0xF8
            framebuffer[index + 1] = 0

    screen.blit_buffer(framebuffer, 0, 0, SCREEN_W, SCREEN_H)


def draw_iss(lat, lon, screen, scroll):
    x, y = (lon_to_map_x(lon) - scroll) % earth.WIDTH, lat_to_map_y(lat)
    if x < SCREEN_W and y < SCREEN_H:
        screen.bitmap(issBitmap, x - issBitmap.WIDTH // 2, y - issBitmap.HEIGHT // 2)


def drawTexts(screen, lat, lon):
    screen.text(font=font, text="ISS Tracker", x0=10, y0=10, color=WHITE)
    screen.text(font=font, text="Lat: {:.2f}".format(lat), x0=10, y0=40, color=WHITE)
    screen.text(font=font, text="Lon: {:.2f}".format(lon), x0=10, y0=60, color=WHITE)


def update_track(lat, lon, track):
    point = (lon_to_map_x(lon), lat_to_map_y(lat))
    if track and track[-1] == point:
        return
    track.append(point)
    if len(track) > TRACK_LENGTH:
        track.pop(0)


def lon_to_map_x(lon):
    return int((lon + 180) * earth.WIDTH / 360)


def lat_to_map_y(lat):
    return int((90 - lat) * earth.HEIGHT / 180)
