import binascii
import gc
import json
import math
import time

import network
import ntptime

from modules import vga2_16x16 as font
from modules.config import getSpi, getDisplay
from modules.gc9a01py import BLACK, GREEN, RED, WHITE
from modules.homelab import cluster_items, http_status

SLIDE_S = 3
REFRESH_S = 60
WIFI_TIMEOUT_S = 15
REQUIRED = ('ssid', 'api', 'token', 'ca', 'gateway')

display = getDisplay(getSpi())


def show(lines, bg=BLACK):
    """lines: [(text, color)], centered and clipped to the visible circle."""
    display.fill(bg)
    top = 120 - len(lines) * 10
    for i, (text, color) in enumerate(lines):
        y = top + i * 20
        dy = max(abs(y - 120), abs(y - 104))
        text = text[:int(2 * math.sqrt(118 * 118 - dy * dy)) // 16]
        display.text(font, text, 120 - len(text) * 8, y, color, bg)


def wrap(text, width=14, rows=3):
    """Lines of at most width chars, broken after '-' or ' ' where possible."""
    words, word = [], ''
    for ch in text:
        word += ch
        if ch in '- ':
            words.append(word)
            word = ''
    words.append(word)
    lines = []
    for word in words:
        if lines and len(lines[-1]) + len(word) <= width:
            lines[-1] += word
        else:
            lines += [word[i:i + width] for i in range(0, len(word), width)]
    return [line.strip() for line in lines][:rows]


def slide(item, pos, total):
    kind, name, ready, ok = item
    bg, fg = (GREEN, BLACK) if ok else (RED, WHITE)
    lines = [kind, ''] + wrap(name) + [''] + wrap(ready, rows=2) + ['%d/%d' % (pos, total)]
    show([(text, fg) for text in lines], bg)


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
                print('WiFi IP:', wlan.ifconfig()[0])
                return True
            time.sleep(1)
    except OSError as e:
        print('WiFi error:', e)
    return False


def refresh(env):
    """Carousel items, failures first."""
    if not connect_wifi(env):
        return [('WIFI', env['ssid'], 'ERROR', False)]
    if time.localtime()[0] < 2025:
        try:
            ntptime.settime()  # TLS rejects the API certificate while the clock still says 2000
        except Exception as e:
            print('NTP error:', e)
    gc.collect()  # frees the previous refresh's TLS context before a new one is made
    code = http_status(env['gateway'])
    items = [('GATEWAY', 'home-gateway', str(code or 'no answer'), 0 < code < 500)]
    items += cluster_items(env['api'], env['token'], env['ca'])
    return sorted(items, key=lambda item: item[3])


def main():
    try:
        with open('env.json') as f:
            env = json.load(f)
        for key in REQUIRED:
            if not env[key]:
                raise ValueError(key + ' empty')
        env['ca'] = binascii.a2b_base64(env['ca'])
    except (OSError, ValueError, KeyError, TypeError) as e:
        print('env.json error:', e)
        show([('ENV.JSON', WHITE), ('ERROR', WHITE)] + [(t, WHITE) for t in wrap(str(e))], RED)
        return

    show([('WIFI...', WHITE)])
    items, fetched = [], None
    while True:
        if fetched is None or time.time() - fetched >= REFRESH_S:
            items, fetched = refresh(env), time.time()
        for pos, item in enumerate(items, 1):
            slide(item, pos, len(items))
            time.sleep(SLIDE_S)


if __name__ == '__main__':
    main()
