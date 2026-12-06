import json
import math
import time

import network

from modules import roboto_14 as body_font, roboto_20 as title_font
from modules.config import getSpi, getDisplay
from modules.gc9a01py import color565
from modules.homelab import fetch

SLIDE_S = 4
REFRESH_S = 5 * 60
WIFI_TIMEOUT_S = 15
SWAP_RED_BLUE = False  # ponytail: calibration knob, set True if the panel shows red as blue
TEXT_RADIUS = 100
RING_RADIUS = 113


def rgb(hex_color):
    red, green, blue = hex_color >> 16, hex_color >> 8 & 0xff, hex_color & 0xff
    return color565(blue, green, red) if SWAP_RED_BLUE else color565(red, green, blue)


# Material 3 dark tonal roles: container (background), on-container (text), tone 80 accent, tone 40 tonal
OK = {'bg': rgb(0x0F5223), 'on': rgb(0xB7F1C1), 'accent': rgb(0x8CD89A), 'tonal': rgb(0x226B37)}
ERROR = {'bg': rgb(0x8C1D18), 'on': rgb(0xF9DEDC), 'accent': rgb(0xF2B8B5), 'tonal': rgb(0xB3261E)}
NEUTRAL = {'bg': rgb(0x141218), 'on': rgb(0xE6E0E9), 'accent': rgb(0xD0BCFF), 'tonal': rgb(0x4A4458)}
RING = [(120 + int(RING_RADIUS * math.sin(math.radians(deg))), 120 - int(RING_RADIUS * math.cos(math.radians(deg))))
        for deg in range(0, 360, 2)]

display = getDisplay(getSpi())


def disc(cx, cy, r, color):
    for dy in range(-r, r + 1):
        w = int(math.sqrt(r * r - dy * dy))
        display.hline(cx - w, cy + dy, 2 * w + 1, color)


def stroke(points, r, color):
    """Thick polyline with round caps: discs stamped along each segment."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(steps + 1):
            disc(x0 + (x1 - x0) * i // steps, y0 + (y1 - y0) * i // steps, r, color)


def chord(y, height):
    """Width of a text row from y to y+height that stays inside the progress ring."""
    dy = max(abs(y - 120), abs(y + height - 120))
    return 2 * int(math.sqrt(max(0, TEXT_RADIUS * TEXT_RADIUS - dy * dy)))


def wrap(font, text, widths):
    """Lines broken after '-', ' ', '/', ':' or '.', line i at most widths[i] px; what does not fit is dropped."""
    words, word = [], ''
    for ch in text:
        word += ch
        if ch in '- /:.':
            words.append(word)
            word = ''
    words.append(word)
    lines = ['']
    for word in words:
        if not lines[-1] or display.write_width(font, lines[-1] + word) <= widths[len(lines) - 1]:
            lines[-1] += word
        elif len(lines) < len(widths):
            lines.append(word)
        else:
            break
    for i, line in enumerate(lines):
        while display.write_width(font, line) > widths[i]:
            line = line[:-1]
        lines[i] = line.strip()
    return [line for line in lines if line]


def centered(font, text, y, fg, bg):
    display.write(font, text, 120 - display.write_width(font, text) // 2, y, fg, bg)


def ring(pos, total, c):
    """Material circular progress indicator along the edge: how far the carousel is."""
    lit = len(RING) * pos // total
    for i, (x, y) in enumerate(RING):
        display.fill_rect(x - 2, y - 2, 5, 5, c['accent'] if i < lit else c['tonal'])


def icon(ok, cy, c):
    disc(120, cy, 20, c['accent'])
    if ok:
        stroke([(110, cy), (117, cy + 7), (131, cy - 8)], 2, c['bg'])
    else:
        display.fill_rect(118, cy - 12, 5, 15, c['bg'])
        disc(120, cy + 9, 3, c['bg'])


def chip(text, y, c):
    """Material assist chip: pill in the tonal color with the object kind."""
    h = body_font.HEIGHT + 6
    w = display.write_width(body_font, text) + 24
    r = h // 2
    display.fill_rect(120 - w // 2 + r, y, w - 2 * r, h, c['tonal'])
    disc(120 - w // 2 + r, y + r, r, c['tonal'])
    disc(120 + w // 2 - r, y + r, r, c['tonal'])
    centered(body_font, text, y + 3, c['on'], c['tonal'])


def slide(item, pos, total):
    """One carousel card: status icon, kind chip, name, and on red the error, centered on the round screen."""
    kind, name, error, ok = item
    c = OK if ok else ERROR
    title_h, body_h = title_font.HEIGHT, body_font.HEIGHT
    head = 40 + 8 + body_h + 6 + 8
    names = wrap(title_font, name, [200, 200])
    errors = [] if ok else wrap(body_font, error, [200, 190, 170])
    top = 120 - (head + title_h * len(names) + (4 + body_h * len(errors) if errors else 0)) // 2
    name_y = top + head
    names = wrap(title_font, name, [chord(name_y + title_h * i, title_h) for i in range(2)])
    error_y = name_y + title_h * len(names) + 4
    if errors:
        errors = wrap(body_font, error, [chord(error_y + body_h * i, body_h) for i in range(3)])

    display.fill(c['bg'])
    ring(pos, total, c)
    icon(ok, top + 20, c)
    chip(kind, top + 48, c)
    for i, line in enumerate(names):
        centered(title_font, line, name_y + title_h * i, c['on'], c['bg'])
    for i, line in enumerate(errors):
        centered(body_font, line, error_y + body_h * i, c['on'], c['bg'])


def message(title, text):
    display.fill(NEUTRAL['bg'])
    ring(1, 1, NEUTRAL)
    centered(title_font, title, 120 - title_font.HEIGHT, NEUTRAL['on'], NEUTRAL['bg'])
    centered(body_font, text, 124, NEUTRAL['accent'], NEUTRAL['bg'])


def connect_wifi(env):
    wlan = network.WLAN(network.STA_IF)
    if wlan.isconnected():
        return True
    try:
        wlan.active(True)
        wlan.config(txpower=8)  # same as ISSMapLocator: C3 boards connect more reliably on low TX power
        wlan.disconnect()
        bssid = env.get('bssid')
        wlan.connect(env['ssid'], env['password'],
                     bssid=bytes.fromhex(bssid.replace(':', '')) if bssid else None)
        for _ in range(WIFI_TIMEOUT_S):
            if wlan.isconnected():
                print('WiFi ip/mask/gateway/dns:', wlan.ifconfig())
                return True
            time.sleep(1)
    except OSError as e:
        print('WiFi error:', e)
    return False


def refresh(env):
    if not connect_wifi(env):
        return [('WiFi', env['ssid'], 'Not connected', False)]
    return fetch(env['status'], env.get('connect', ''))  # ponytail: 'connect' only while rpi5-ai is on WiFi


def main():
    try:
        with open('env.json') as f:
            env = json.load(f)
        for key in ('ssid', 'status'):
            if not env[key]:
                raise ValueError(key + ' is empty')
    except (OSError, ValueError, KeyError, TypeError) as e:
        print('env.json error:', e)
        slide(('Config', 'env.json', str(e), False), 1, 1)
        return

    message('Homelab', 'Connecting...')
    items, fetched = [], None
    while True:
        if fetched is None or time.time() - fetched >= REFRESH_S:
            items, fetched = refresh(env), time.time()
        for pos, item in enumerate(items, 1):
            slide(item, pos, len(items))
            time.sleep(SLIDE_S)


if __name__ == '__main__':
    main()
