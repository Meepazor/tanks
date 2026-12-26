"""What each path adds to its levels, and how they look. Everything here can be changed in terrain.json."""
import json
import math
import random

from . import SETTINGS

TERRAIN = json.loads((SETTINGS / "terrain.json").read_text(encoding="utf-8"))
KINDS = {t["kind"]: t for t in TERRAIN.values() if isinstance(t, dict) and "kind" in t}


def limit(kind, number=1):
    """One of a feature's limits, counted from 1."""
    return KINDS[kind]["limits"][number - 1]


def themes(categories):
    """One look for each category. A merged level has two, one for each half."""
    return [TERRAIN[c]["theme"] for c in categories if c in TERRAIN] or [TERRAIN["basic"]["theme"]]


def features(categories):
    return [TERRAIN[c] for c in categories if c in TERRAIN]


def lay(level):
    """Choose the tiles for a level's features: {kind: set of cells}.

    They come from the level's key, so they are the same every time and saves need not hold them."""
    found = {kind: set() for kind in KINDS}
    chosen = features(level.categories)
    if not chosen:
        return found
    rng = random.Random(f"terrain {level.key!r}")
    grid = level.grid.copy()
    tanks = [level.player_cell] + [enemy[0] for enemy in level.enemies]
    cells = [(x, y) for x in range(grid.w) for y in range(grid.h) if grid.is_open((x, y))]
    used = set(tanks)
    for feature in chosen:
        kind, placed = feature["kind"], set()
        share = min(feature["most_share"], feature["share"] + feature["share_per_position"] * level.position)
        wanted = round(share * len(cells) * (TERRAIN["merged_share"] if len(chosen) > 1 else 1))
        free = [c for c in cells if c not in used and all(math.dist(c, t) > feature["clear"] for t in tanks)]
        for _ in range(200):
            starts = [c for c in free if c not in placed and all(math.dist(c, p) > feature["gap"] for p in placed)]
            if len(placed) >= wanted or not starts:
                break
            patch, size = [], min(rng.randint(*feature["patch"]), wanted - len(placed))
            edge = [rng.choice(starts)]
            while edge and len(patch) < size:
                c = edge.pop(rng.randrange(len(edge)))
                if c in placed or c not in free:
                    continue
                if kind in ("water", "barrels"):     # tanks must still be able to get everywhere
                    grid.water.add(c)
                    if not grid.connected():
                        grid.water.discard(c)
                        free.remove(c)
                        continue
                placed.add(c)
                patch.append(c)
                edge += [(c[0] + x, c[1] + y) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        found[kind] = placed
        used |= placed
    return found


def theme_at(looks, cell, width):
    """The look of one tile. When there are two, each has half of the level."""
    return looks[0] if cell[0] < width / 2 else looks[-1]


def decal_at(theme, cell):
    """A small pattern on some floor tiles: its (x, y) dots on a 16 x 16 tile, always the same for the same tile."""
    rng = random.Random(f"{cell[0]},{cell[1]}")
    if rng.random() >= theme["decal_chance"]:
        return []
    rows = theme["decal"]
    left, top = rng.randint(1, 15 - len(rows[0])), rng.randint(1, 15 - len(rows))
    return [(left + x, top + y) for y, row in enumerate(rows) for x, dot in enumerate(row) if dot == "x"]
