import time

import network
import ntptime

from modules.config import loadConfig
from modules.devicetype import IS_ESP32
from modules.wifimanager import startPortal

WIFI_TIMEOUT_S = 15


def connectWifi():
    config = loadConfig()
    if config and config.get('ssid') and connectWlan(config):
        return True
    print("Could not connect with WiFi, starting configuration portal")
    startPortal()
    return False


def connectWlan(config):
    wlan = network.WLAN(network.STA_IF)
    if IS_ESP32:
        resetInterfaces(wlan)
        wlan.config(txpower=8, reconnects=3)
    else:
        wlan.active(True)

    bssid = config.get('bssid')
    print("Connecting to", bssid or config['ssid'])
    if bssid:
        wlan.connect(config['ssid'], config['password'], bssid=bytes.fromhex(bssid.replace(':', '')))
    else:
        wlan.connect(config['ssid'], config['password'])

    for _ in range(WIFI_TIMEOUT_S):
        if wlan.isconnected():
            print("Connected with WiFi. IP:", wlan.ifconfig()[0])
            return True
        print("WLAN status:", wlan.status())
        time.sleep(1)
    return False


def resetInterfaces(wlan):
    print("Resetting interfaces...")
    ap = network.WLAN(network.AP_IF)

    if wlan.active():
        wlan.disconnect()
        wlan.active(False)
        time.sleep(1.5)
    if ap.active():
        ap.active(False)
        time.sleep(0.5)

    wlan.active(True)
    time.sleep(1)


def syncTime():
    try:
        ntptime.settime()
        print("Synchronized time:", time.localtime())
    except Exception as e:
        print("Error during synchronizing time:", e)
