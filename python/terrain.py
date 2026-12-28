"""What each path adds to its levels, and how they look. Everything here can be changed in terrain.json."""
import json
import math
import random

from . import SETTINGS

TERRAIN = json.loads((SETTINGS / "terrain.json").read_text(encoding="utf-8"))
KINDS = {t["kind"]: t for t in TERRAIN.values() if isinstance(t, dict) and "kind" in t}
SKY = {t["planes"]["kind"]: t["planes"] for t in KINDS.values() if "planes" in t}     # only in the Planes mode
SEA = {t["ships"]["kind"]: t["ships"] for t in KINDS.values()}                        # what each becomes in Ships


def limit(kind, number=1):
    """One of a feature's limits, counted from 1."""
    return (KINDS.get(kind) or SKY.get(kind) or SEA[kind])["limits"][number - 1]


def in_mode(feature, mode):
    """A feature as it is in a mode: the Ships mode has its own version of each."""
    return feature | feature["ships"] if mode == "S" else feature


def looks(mode):
    """kind -> the feature that says how those tiles look."""
    return {kind: in_mode(feature, mode) for kind, feature in KINDS.items()}


def themes(categories, mode="T"):
    """One look for each category. A merged level has two, one for each half. The sea is the same on every path."""
    chosen = [TERRAIN[c] for c in categories if c in TERRAIN] or [TERRAIN["basic"]]
    return [t["theme"] | (TERRAIN["ships_sea"] if mode == "S" else {}) for t in chosen]


def features(categories):
    return [TERRAIN[c] for c in categories if c in TERRAIN]


def amount(feature, level):
    """The share of the open floor it should cover. Levels with two features have less of each."""
    share = min(feature["most_share"], feature["share"] + feature["share_per_position"] * level.position)
    return share * (TERRAIN["merged_share"] if len(features(level.categories)) > 1 else 1)


def lay_sky(level, found):
    """The Planes mode's own features: {"wind": {cell: the way it blows}, "clouds": set of cells}."""
    sky = {"wind": {}, "clouds": set()}
    grid = level.grid
    cells = [(x, y) for x in range(grid.w) for y in range(grid.h) if grid.is_open((x, y))]
    tanks = [level.player_cell] + [enemy[0] for enemy in level.enemies] + ([level.post] if level.post else [])
    for feature in features(level.categories):
        feature = feature.get("planes")
        rng = random.Random(f"sky {level.key!r}")
        if feature and feature["kind"] == "wind":        # straight lanes, from one side to the other
            axis, width = rng.randrange(2), feature["lane_width"]        # 0 for columns, 1 for rows
            length = (grid.w, grid.h)[axis]
            starts = [s for s in range(length - width + 1) if not s <= level.player_cell[axis] < s + width]
            for _ in range(max(1, round(amount(feature, level) * length / width))):
                if not starts:
                    break
                start, push = rng.choice(starts), rng.choice((1, -1))
                starts = [s for s in starts if abs(s - start) >= width + feature["gap"]]
                sky["wind"].update({c: (push, 0) if axis else (0, push) for c in cells if start <= c[axis] < start + width})
        elif feature:
            used = set(tanks).union(*found.values())
            sky["clouds"] = patches(rng, feature, cells, used, tanks, round(amount(feature, level) * len(cells)))
    return sky


def patches(rng, feature, cells, used, tanks, wanted, fits=lambda c: True):
    """Grow patches of joined tiles until there are enough. `fits` can turn a tile down."""
    placed = set()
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
            if not fits(c):
                free.remove(c)
                continue
            placed.add(c)
            patch.append(c)
            edge += [(c[0] + x, c[1] + y) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]
    return placed


def lay(level, ships=False):
    """Choose the tiles for a level's features: {kind: set of cells}.

    They come from the level's key, so they are the same every time and saves need not hold them.
    In the Ships mode, whirlpools also count as walls when checking that everywhere can be reached."""
    found = {kind: set() for kind in KINDS}
    chosen = features(level.categories)
    if not chosen:
        return found
    rng = random.Random(f"terrain {level.key!r}")
    grid = level.grid.copy()
    tanks = [level.player_cell] + [enemy[0] for enemy in level.enemies] + ([level.post] if level.post else [])
    cells = [(x, y) for x in range(grid.w) for y in range(grid.h) if grid.is_open((x, y))]
    used = set(tanks)

    def still_joined(c):                 # tanks must still be able to get everywhere
        grid.water.add(c)
        if grid.connected():
            return True
        grid.water.discard(c)
        return False

    for feature in chosen:
        solid = feature["kind"] in ("water", "barrels") or ships and feature["kind"] == "launchers"
        wanted = round(amount(feature, level) * len(cells))
        placed = patches(rng, feature, cells, used, tanks, wanted, *([still_joined] if solid else []))
        found[feature["kind"]] = placed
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
