import sys

IS_ESP32 = sys.platform == 'esp32'
LED_PIN = 8 if IS_ESP32 else "LED"
AP_TITLE = 'ESP32C3Epidemic-Setup' if IS_ESP32 else 'PicoEpidemic-Setup'
DEVICE_NAME = 'ESP32-C3' if IS_ESP32 else 'Pico 2W'
