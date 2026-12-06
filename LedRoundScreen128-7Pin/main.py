import json
import math
import time

import network

from modules import vga2_16x16 as font
from modules.config import getSpi, getDisplay
from modules.gc9a01py import BLACK, GREEN, RED, WHITE
from modules.homelab import is_up

CHECK_EVERY_S = 30
WIFI_TIMEOUT_S = 15
MAX_ROWS = 8  # ponytail: header + 8 rows of 16px fill the round screen, extra services are skipped

display = getDisplay(getSpi())


def show(lines):
    """lines: [(text, color)], centered and clipped to the visible circle."""
    display.fill(BLACK)
    top = 120 - len(lines) * 10
    for i, (text, color) in enumerate(lines):
        y = top + i * 20
        dy = max(abs(y - 120), abs(y - 104))
        text = text[:int(2 * math.sqrt(118 * 118 - dy * dy)) // 16]
        display.text(font, text, 120 - len(text) * 8, y, color, BLACK)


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


def main():
    try:
        with open('env.json') as f:
            env = json.load(f)
        services = [(s['name'], s['url']) for s in env['services']][:MAX_ROWS]
    except (OSError, ValueError, KeyError, TypeError) as e:
        print('env.json error:', e)
        show([('ENV.JSON', RED), ('ERROR', RED)])
        return

    show([('WIFI...', WHITE)])
    while True:
        if connect_wifi(env):
            states = [(name, is_up(url)) for name, url in services]
            up = sum(ok for _, ok in states)
            all_up = up == len(states)
            show([('%s %d/%d' % ('OK' if all_up else 'ERR', up, len(states)), GREEN if all_up else RED)]
                 + [(name, GREEN if ok else RED) for name, ok in states])
        else:
            show([('WIFI', RED), ('ERROR', RED)])
        time.sleep(CHECK_EVERY_S)


if __name__ == '__main__':
    main()
