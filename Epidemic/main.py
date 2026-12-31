import asyncio

from machine import Pin

from modules.EpidemicModel import Epidemic
from modules.config import loadConfig
from modules.devicetype import LED_PIN
from modules.sender import sendPayload
from modules.server import runServer
from modules.wifi import connectWifi, keepConnected, syncTime

SAVE_EVERY_GENERATIONS = 50


async def runGame(game, config, led):
    while True:
        if game.generation % SAVE_EVERY_GENERATIONS == 0:
            game.saveState()

        stats = game.stats
        print(f"Run #{game.runCount} | Gen {game.generation} | Population {game.populationSize} | "
              f"Infected: {stats['infected']} | InfectedPct: {round(stats['infected'] / game.populationSize * 100, 2)}% | "
              f"Susceptible: {stats['susceptible']} | Recovered: {stats['recovered']} | "
              f"Dead: {stats['dead']} | Exposed: {stats['exposed']} | LockdownStatus: {stats['lockdown']}")

        game.evolve()
        sendPayload(game.getPostPayload(config['deviceId']), config, 'epidemic')

        led.on()
        await asyncio.sleep(1)
        led.off()
        await asyncio.sleep(2)


async def run():
    config = loadConfig()
    game = Epidemic()
    game.loadState()
    await asyncio.gather(runServer(game, config['deviceId']),
                         runGame(game, config, Pin(LED_PIN, Pin.OUT)),
                         keepConnected(config))


def main():
    if connectWifi():
        syncTime()
        asyncio.run(run())


if __name__ == "__main__":
    main()
