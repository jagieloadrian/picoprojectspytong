import json
import time

import network

WIFI_TIMEOUT_S = 15


def connect_wifi():
    try:
        with open('env.json') as f:
            config = json.load(f)
    except (OSError, ValueError) as e:
        print("Could not read env.json:", e)
        return False

    wlan = network.WLAN(network.STA_IF)
    reset_interfaces(wlan)
    wlan.config(txpower=8, reconnects=3)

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
    print("Could not connect with WiFi, check ssid, password and bssid")
    return False


def reset_interfaces(wlan):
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
