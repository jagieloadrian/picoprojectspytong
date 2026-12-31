import asyncio
import time

import network
import ntptime

WIFI_TIMEOUT_S = 15
RECONNECT_EVERY_S = 30


def connectToWifi(oled, config):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    print("Connecting to wifi")
    wlan.connect(config['ssid'], config['password'])
    for left in range(WIFI_TIMEOUT_S, 0, -1):
        if wlan.isconnected():
            print("Connected with WiFi. IP:", wlan.ifconfig()[0])
            return True
        oled.fill(0)
        oled.text("WiFi...", 0, 0)
        oled.text(f"Timeout in {left}s", 0, 12)
        oled.show()
        time.sleep(1)
    print("Could not connect with WiFi")
    return False


def reconnectIfLost(config):
    wlan = network.WLAN(network.STA_IF)
    if wlan.isconnected():
        return
    print("WiFi lost, reconnecting")
    try:
        wlan.disconnect()
        wlan.connect(config['ssid'], config['password'])
    except OSError as e:
        print("Could not reconnect:", e)


async def keepConnected(config):
    while True:
        await asyncio.sleep(RECONNECT_EVERY_S)
        reconnectIfLost(config)


def syncTime():
    try:
        ntptime.settime()
        print("Synchronized time:", time.localtime())
    except Exception as e:
        print("Error during synchronizing time:", e)
