from machine import Pin, SPI

from modules import gc9a01py

# ESP32-C3 Super Mini wiring (GC9A01 7-pin module, no backlight pin)
SPI_SCK = Pin(4)    # SCL
SPI_MOSI = Pin(3)   # SDA
TFT_CS   = Pin(0, Pin.OUT)
TFT_DC   = Pin(1, Pin.OUT)
TFT_RST  = Pin(10, Pin.OUT)


def getSpi():
    # ESP32-C3: SPI(1) is the only hardware SPI for user code (SPI(0) is the Pico numbering); pins go through the GPIO matrix
    return SPI(1, baudrate = 30_000_000, polarity = 1, phase = 1, sck = SPI_SCK, mosi = SPI_MOSI)

def getDisplay(spi):
    return gc9a01py.GC9A01(spi=spi, cs=TFT_CS, dc=TFT_DC, reset=TFT_RST)