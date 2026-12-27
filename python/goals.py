"""Level goals other than destroying every enemy. The numbers and wording are in goals.json."""
import json
import math
import random

from . import SETTINGS
from .wording import phrase

GOALS = json.loads((SETTINGS / "goals.json").read_text(encoding="utf-8"))      # by category
BY_KIND = {g["kind"]: g for g in GOALS.values()}


def choose(key, categories, chance):
    """The goal of a level, or None to destroy every enemy. It has its own generator, so the level's other luck
    isn't changed."""
    rng = random.Random(f"goal {key!r}")
    options = [GOALS[c]["kind"] for c in categories if c in GOALS and GOALS[c]["enabled"]]
    return rng.choice(options) if rng.random() < chance and options else None


def amount(kind, position):
    """How many seconds, hits or gears it takes. It grows with the level's Position."""
    g = BY_KIND[kind]
    return round(min(g["most"], g["amount"] + g["per_position"] * position)) + g.get("extra_hits", 0) * (kind == "destroy")


def base_hits(position, mode="T"):
    """Ships fire two bullets at once, so their base is stronger."""
    g = BY_KIND["protect"]
    return round((g["hits"] + g["hits_per_position"] * position) * (g["ship_hits"] if mode == "S" else 1)) + g.get("extra_hits", 0)


def words(level, field, mode="T"):
    """A goal's line or description, with its numbers filled in."""
    return BY_KIND[level.goal][field].format(amount=amount(level.goal, level.position),
                                             hits=base_hits(level.position, mode))


def place_post(level, taken, rng):
    """A tile for the base, near the player, or for the command post, near the enemies. None if nothing fits."""
    grid, home = level.grid, level.player_cell
    cells = [(x, y) for x in range(grid.w) for y in range(grid.h) if grid.is_open((x, y))]
    for ease in range(6):                # ask for less each time
        if level.goal == "protect":
            options = [c for c in cells if 2 <= math.dist(c, home) <= 4 + ease
                       and all(math.dist(c, t) >= 5 - ease for t in taken)]
        else:
            options = [c for c in cells if math.dist(c, home) >= 9 - ease and 1.5 <= math.dist(c, taken[0]) <= 4 + ease]
        options = [c for c in options if c != home and c not in taken]
        rng.shuffle(options)
        for c in options:
            grid.water.add(c)            # it blocks tanks but not bullets, so everywhere must still be reachable
            if grid.connected():
                return c
            grid.water.discard(c)
    return None


def spread(cells, count, home, rng):
    """Tiles for the gears: each is the furthest from the others out of a few picked at random."""
    chosen, free = [], [c for c in cells if math.dist(c, home) >= 3] or list(cells)
    while free and len(chosen) < count:
        few = rng.sample(free, min(4, len(free)))
        best = max(few, key=lambda c: min((math.dist(c, o) for o in [home, *chosen])))
        chosen.append(best)
        free.remove(best)
    return chosen


def status(combat):
    """How far the player has got, to show during combat."""
    kind = combat.goal
    left = max(0, math.ceil(combat.goal_amount - combat.time))
    if kind == "protect":
        return phrase("combat.protect", seconds=left, hits=combat.post.hits_left)
    if kind == "survive":
        return phrase("combat.survive", seconds=left)
    if kind == "destroy":
        return phrase("combat.destroy", hits=combat.post.hits_left)
    if kind == "collect":
        return phrase("combat.collect", count=combat.goal_amount - len(combat.gears), total=combat.goal_amount)
    return ""
