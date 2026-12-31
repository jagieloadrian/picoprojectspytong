import json
import os
from random import randint, random, uniform

from modules.HumanStates import HumanStates, HumanType
from modules.config import getISO8601Time

NEIGHBORS = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
FALLBACK_MOVES = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))
STATE_NAMES = ("susceptible", "exposed", "infected", "recovered", "dead")


class Epidemic:
    def __init__(self):
        self.cells = {}
        self.populationSize = 150

        self.generation = 0
        self.runCount = 1

        self.baseInfectionProb = 0.6
        self.infectionProb = self.baseInfectionProb
        self.incubationMin = 2
        self.incubationMax = 5
        self.infectionMin = 3
        self.infectionMax = 6

        self.lockdownActive = False
        self.lockdownThreshold = 25.0
        self.lockdownMultiplier = 0.4
        self.mobilityMultiplier = 1.0

        self.lastSaveTimestamp = None

        self.stats = {}

    def evolve(self):
        self.moveAgents()
        self.cells = self.nextStates(self.findNewExposed())
        self.generation += 1

        self.updateStats()
        self.handleLockdown()

        if self.stats["infected"] == 0 and self.generation > 15:
            print("Epidemic ended – restarting…")
            self.restartGame()

    def moveAgents(self):
        moved = {pos: cell for pos, cell in self.cells.items() if cell[0] == HumanStates.D}
        for (x, y), cell in self.cells.items():
            if cell[0] == HumanStates.D:
                continue
            target = self.moveAgent(x, y, cell[2])
            if target in moved:
                for dx, dy in FALLBACK_MOVES:
                    target = (x + dx, y + dy)
                    if target not in moved:
                        break
                while target in moved:
                    target = (target[0] + 1, target[1])
            moved[target] = cell
        self.cells = moved

    def findNewExposed(self):
        infectedNeighbors = {}
        for (x, y), cell in self.cells.items():
            if cell[0] == HumanStates.I:
                for dx, dy in NEIGHBORS:
                    pos = (x + dx, y + dy)
                    if pos in self.cells:
                        infectedNeighbors[pos] = infectedNeighbors.get(pos, 0) + 1

        exposed = set()
        for pos, count in infectedNeighbors.items():
            state, _, t = self.cells[pos]
            if state == HumanStates.S:
                infectMul = HumanType.TYPE_PROFILE[t]["infectMul"]
                if random() < 1 - (1 - self.infectionProb * infectMul) ** count:
                    exposed.add(pos)
        return exposed

    def nextStates(self, newExposed):
        updated = {}
        for pos, (state, ttl, t) in self.cells.items():
            if state == HumanStates.E:
                if ttl <= 1:
                    updated[pos] = [HumanStates.I, randint(self.infectionMin, self.infectionMax), t]
                else:
                    updated[pos] = [HumanStates.E, ttl - 1, t]
            elif state == HumanStates.I:
                if random() < HumanType.TYPE_PROFILE[t]["mortality"]:
                    updated[pos] = [HumanStates.D, None, t]
                elif ttl <= 1:
                    updated[pos] = [HumanStates.R, None, t]
                else:
                    updated[pos] = [HumanStates.I, ttl - 1, t]
            else:
                updated[pos] = [state, ttl, t]

        for pos in newExposed:
            updated[pos] = [HumanStates.E, randint(self.incubationMin, self.incubationMax), self.cells[pos][2]]
        return updated

    def moveAgent(self, x, y, t):
        mobility = HumanType.TYPE_PROFILE[t]["mobility"] * self.mobilityMultiplier
        if random() > mobility:
            return x, y
        return x + randint(-1, 1), y + randint(-1, 1)

    def handleLockdown(self):
        infectedPct = round(self.stats['infected']/self.populationSize * 100,2)

        if not self.lockdownActive and infectedPct >= self.lockdownThreshold:
            self.lockdownActive = True
            self.infectionProb = self.baseInfectionProb * self.lockdownMultiplier
            self.mobilityMultiplier = 0.3
            print("🔒 LOCKDOWN ON")

        elif self.lockdownActive and infectedPct < self.lockdownThreshold * 0.5:
                self.lockdownActive = False
                self.infectionProb = self.baseInfectionProb
                self.mobilityMultiplier = 1.0
                print("🔓 LOCKDOWN OFF")

    def restartGame(self, isFirst=False):
        self.populationSize = randint(100, 300)
        seed = max(1, int(self.populationSize * uniform(0.2, 0.5)))

        grid = int((self.populationSize ** 0.5) * 1.4)
        offset = grid // 2

        self.cells = {}
        for i in range(self.populationSize):
            pos = (randint(-offset, offset), randint(-offset, offset))
            while pos in self.cells:
                pos = (randint(-offset, offset), randint(-offset, offset))
            t = randint(0,2)
            if i < seed:
                self.cells[pos] = [HumanStates.I, randint(self.infectionMin, self.infectionMax), t]
            else:
                self.cells[pos] = [HumanStates.S, None, t]

        self.generation = 0
        self.lockdownActive = False
        self.infectionProb = self.baseInfectionProb
        self.mobilityMultiplier = 1.0
        self.lastSaveTimestamp = None
        if not isFirst:
            self.runCount += 1
        self.updateStats()
        self.handleLockdown()

        print(f"--- NEW EPIDEMIC #{self.runCount} ---")
        print(f"Population = {self.populationSize} | infected = {seed}")
        print(f"Infection probability = {round(self.infectionProb * 100, 2)}%")
        print("-----------------------------------")

    def updateStats(self):
        byType = {t: {name: 0 for name in STATE_NAMES} for t in HumanType.TYPE_PROFILE}
        for state, _, t in self.cells.values():
            byType[t][STATE_NAMES[state]] += 1

        self.stats = {name: sum(counts[name] for counts in byType.values()) for name in STATE_NAMES}
        self.stats.update({
            "lockdown": self.lockdownActive,
            "mobilityMul": self.mobilityMultiplier,

            "byType": byType,
            "population": self.populationSize,
        })

    def getState(self):
        return {
            "version": 1,
            "meta": {
                "generation": self.generation,
                "runCount": self.runCount,
                "populationSize": self.populationSize,
                "lastSaveTimestamp": self.lastSaveTimestamp
            },
            "params": {
                "baseInfectionProb": self.baseInfectionProb,
                "lockdownActive": self.lockdownActive,
                "mobilityMultiplier": self.mobilityMultiplier,
                "lockdownMultiplier": self.lockdownMultiplier
            },
            "cells": [
                (x, y, s, ttl, t)
                for (x, y), (s, ttl, t) in self.cells.items()
            ]
        }

    def saveState(self):
        try:
            self.lastSaveTimestamp = getISO8601Time()
            with open("game_state.json", "w") as f:
                json.dump(self.getState(), f)
            print("Saved.")
        except Exception as e:
            print("Save error:", e)

    def loadState(self):
        try:
            if "game_state.json" in os.listdir():
                with open("game_state.json") as f:
                    data = json.load(f)
                if data["version"] != 1:
                    raise ValueError("State version mismatch")

                self.generation = data["meta"]["generation"]
                self.runCount = data["meta"]["runCount"]
                self.populationSize = data["meta"]["populationSize"]
                self.lastSaveTimestamp = data["meta"]["lastSaveTimestamp"]

                self.baseInfectionProb = data["params"]["baseInfectionProb"]
                self.lockdownActive = data["params"]["lockdownActive"]
                self.mobilityMultiplier = data["params"]["mobilityMultiplier"]
                self.lockdownMultiplier = data["params"]["lockdownMultiplier"]

                self.infectionProb = self.baseInfectionProb * (self.lockdownMultiplier if self.lockdownActive else 1.0)

                self.cells = {}
                for x, y, s, ttl, t in data["cells"]:
                    self.cells[(x, y)] = [s, ttl, t]
                self.populationSize = len(self.cells)

                self.updateStats()

                print("✔ State restored")
                print("Loaded.")
            else:
                self.restartGame(True)
        except Exception as e:
            print("❌ Invalid state file:", e)
            self.restartGame(True)

    def getPostPayload(self, deviceId):
        return {
            "meta": {
                "deviceId": deviceId,
                "runId": self.runCount,
                "generation": self.generation,
                "timestamp": getISO8601Time()
            },
            "state": self.stats,
        }
