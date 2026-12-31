import json
import time

import network

WIFI_TIMEOUT_S = 15
RECONNECT_EVERY_S = 30


def load_config():
    try:
        with open('env.json') as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        print("Could not read env.json:", e)
        return None


class Wifi:
    def __init__(self):
        self.config = load_config()
        self.wlan = network.WLAN(network.STA_IF)
        self.last_attempt = 0

    def connect(self):
        if self.config is None:
            return False
        reset_interfaces(self.wlan)
        self.wlan.config(txpower=8, reconnects=3)
        self._start()
        for _ in range(WIFI_TIMEOUT_S):
            if self.wlan.isconnected():
                print("Connected with WiFi. IP:", self.wlan.ifconfig()[0])
                return True
            print("WLAN status:", self.wlan.status())
            time.sleep(1)
        print("Could not connect with WiFi, check ssid, password and bssid")
        return False

    def check(self):
        if self.config is None:
            return False
        if self.wlan.isconnected():
            return True
        if time.time() - self.last_attempt >= RECONNECT_EVERY_S:
            print("WiFi lost, reconnecting")
            try:
                self.wlan.disconnect()
                self._start()
            except OSError as e:
                print("Could not reconnect:", e)
        return False

    def _start(self):
        self.last_attempt = time.time()
        ssid, password, bssid = self.config['ssid'], self.config['password'], self.config.get('bssid')
        print("Connecting to", bssid or ssid)
        if bssid:
            self.wlan.connect(ssid, password, bssid=bytes.fromhex(bssid.replace(':', '')))
        else:
            self.wlan.connect(ssid, password)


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
