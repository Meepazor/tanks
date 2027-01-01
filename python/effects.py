"""Screen shake, debris, track marks and short pauses. They only change how combat looks; see effects.json."""
import json
import math
import random

from . import SETTINGS, bosses, terrain
from .colours import EFFECTS as COLOURS
from .core import CFG, TILE, cell_of

EFFECTS = json.loads((SETTINGS / "effects.json").read_text(encoding="utf-8"))


class Effects:
    def __init__(self):
        self.blasts = []                 # [x, y, radius, seconds left]
        self.debris = []                 # [x, y, x speed, y speed, size, colour, seconds left, seconds in all]
        self.tracks = []                 # (x, y, direction, distance from the middle to each track)
        self.shake = self.pause = 0.0
        self.driven = {}                 # tank -> where it last left a mark, or for a ship, some foam

    def add(self, name, x, y, combat, colour_of):
        """React to something that happened in combat. `colour_of` gives a tank's colour."""
        colours = COLOURS["debris"]
        radius = {"blast": CFG["bomb_blast_radius"], "shell": bosses.limit("mortar", 4) * TILE,
                  "barrel": terrain.limit("barrels") * TILE, "death": 34, "hit": 10}.get(name)
        if radius:
            self.blasts.append([x, y, radius, 0.3])
        if name == "death":
            tank = next((t for t in reversed(combat.tanks_all) if not t.alive and (t.x, t.y) == (x, y)), None)
            if tank:
                name = "player_death" if tank.player else "boss_death" if tank.kind else "death"
                colours = [colour_of(tank), colour_of(tank), *colours]
        elif name == "crumble":
            colours = [terrain.theme_at(combat.themes, cell_of(x, y), combat.grid.w)["wall"]]
        elif name == "floe":
            colours = [combat.looks["ice"]["colour"], combat.looks["ice"]["edge"]]
        self.shake = max(self.shake, EFFECTS["shake"].get(name, 0))
        self.pause = max(self.pause, EFFECTS["pause"].get(name, 0))
        rules = EFFECTS["debris"]
        for _ in range(rules.get(name, 0)):
            angle, speed = random.random() * math.tau, random.uniform(*rules["speed"])
            seconds = random.uniform(*rules["seconds"])
            self.debris.append([x, y, math.cos(angle) * speed, math.sin(angle) * speed, random.uniform(*rules["size"]),
                                random.choice(colours), seconds, seconds])

    def update(self, dt, combat):
        self.shake = max(0.0, self.shake - EFFECTS["shake"]["most"] / EFFECTS["shake"]["seconds"] * dt)
        for blast in self.blasts:
            blast[3] -= dt
        self.blasts = [b for b in self.blasts if b[3] > 0]
        for d in self.debris:
            d[0] += d[2] * dt
            d[1] += d[3] * dt
            d[2] *= 1 - 3 * dt           # it slows down as it goes
            d[3] *= 1 - 3 * dt
            d[6] -= dt
        self.debris = [d for d in self.debris if d[6] > 0]
        for t in combat.tanks:
            if t.train and t.moving and not t.away:
                self.puff(t)
                continue
            if t.away or t.plane or not t.moving or len(self.tracks) >= EFFECTS["tracks"]["most"]:
                continue
            last = self.driven.get(t)
            if t.ship:
                self.leave_wake(t, last)
                continue
            if last is None or math.dist(last, (t.x, t.y)) >= EFFECTS["tracks"]["gap"]:
                self.driven[t] = t.x, t.y
                self.tracks.append((t.x, t.y, t.heading, t.r * 0.72))

    def puff(self, train):
        """Steam from the funnel."""
        rules, last = EFFECTS["steam"], self.driven.get(train)
        if last is None or math.dist(last, (train.x, train.y)) >= rules["gap"]:
            self.driven[train] = train.x, train.y
            x, y = train.x + math.cos(train.heading) * train.r * 0.8, train.y + math.sin(train.heading) * train.r * 0.8
            self.debris.append([x, y, random.uniform(-12, 12), random.uniform(-30, -14), rules["size"], COLOURS["steam"],
                                rules["seconds"], rules["seconds"]])

    def leave_wake(self, ship, last):
        """Foam that spreads out from the stern and fades."""
        rules = EFFECTS["wake"]
        if last is None or math.dist(last, (ship.x, ship.y)) >= rules["gap"]:
            self.driven[ship] = ship.x, ship.y
            dx, dy = math.cos(ship.heading), math.sin(ship.heading)
            for side in (-1, 1):
                self.debris.append([ship.x - dx * ship.span - dy * side * 4, ship.y - dy * ship.span + dx * side * 4,
                                    -dy * side * 22, dx * side * 22, rules["size"], COLOURS["wake"],
                                    rules["seconds"], rules["seconds"]])

    def offset(self):
        """How far the battlefield is shaken right now, in layout units."""
        amount = min(self.shake, EFFECTS["shake"]["most"])
        return random.uniform(-amount, amount), random.uniform(-amount, amount)
