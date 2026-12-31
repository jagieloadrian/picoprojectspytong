import json
import time


def loadConfig():
    try:
        with open('env.json') as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        print("Could not read env.json:", e)
        return None


def getISO8601Time():
    return "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}".format(*time.localtime()[:6])
