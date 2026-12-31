import asyncio

from machine import Pin, I2C

from modules.ahtx0 import AHT10
from modules.config import loadConfig
from modules.displayFuncs import displayScroll
from modules.sender import sendStats
from modules.server import runServer
from modules.ssd1306 import SSD1306_I2C
from modules.wifi import connectToWifi, keepConnected, syncTime

OLED_WIDTH = 128
OLED_HEIGHT = 32
SEND_EVERY_S = 30


def getAht10Config():
    return AHT10(I2C(1, sda=Pin(2), scl=Pin(3), freq=100000))


def getOledConfig():
    return SSD1306_I2C(OLED_WIDTH, OLED_HEIGHT, I2C(0, sda=Pin(0), scl=Pin(1), freq=400000))


async def sendStatsPeriodically(aht):
    while True:
        sendStats(aht)
        await asyncio.sleep(SEND_EVERY_S)


async def run(oled, aht, config):
    await asyncio.gather(displayScroll(oled, aht, delay=0.03),
                         sendStatsPeriodically(aht),
                         runServer(aht, config['deviceId']),
                         keepConnected(config))


def main():
    oled = getOledConfig()
    aht = getAht10Config()
    config = loadConfig()
    if config and connectToWifi(oled, config):
        syncTime()
        asyncio.run(run(oled, aht, config))
    else:
        lines = ["Could not connect with wifi... check configuration"]
        asyncio.run(displayScroll(oled, None, lines=lines, delay=0.02))


if __name__ == "__main__":
    main()
