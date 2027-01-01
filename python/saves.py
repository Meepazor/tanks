"""Autosaves and Past Saves, kept as XML files. No pygame here."""
import os
import random
import xml.etree.ElementTree as ET
from datetime import datetime

from . import GAME, challenges
from .bosses import kind_for
from .core import CFG, Grid, Level
from .enemy_types import BY_NAME as TYPES_BY_NAME, CONFIG as ENEMY_TYPES
from .goals import BY_KIND as GOALS_BY_KIND
from .levelmap import LevelMap
from .modes import MODES
from .upgrades import BY_NAME, CATEGORIES, Offer, Run, in_mode, limit
from .wording import phrase

FOLDER = GAME / "saves"    # runs in progress; lost runs go in saves/past
VERSION = 2                          # before 2, Challenges C to G were B to F
RUN_NUMBERS = {"gold": float, "total_gold": float, "lives": int, "enemy_gold": int, "levels_completed": int,
               "held": int, "extra_lives_bought": int, "free_rerolls": int, "scouted": int,
               "lost_armor": int, "lost_friendlies": int, "hull_lost": float, "deposit_due": float, "discount": float,
               "seconds": float, "tested": int}
NEWER_NUMBERS = ("held", "scouted", "lost_armor", "lost_friendlies", "hull_lost", "deposit_due", "discount", "tested")     # missing from older saves, where they are 0
# upgrades since taken out of the game -> the gold a run in progress gets back for each
RETIRED = {"even_cheaper_re_rolls": 4, "shorter_fuse": 3, "town_destruction": 4}
DAMAGED = (ET.ParseError, LookupError, ValueError, TypeError, AttributeError, ArithmeticError, OSError)


class SaveError(Exception):
    """The file is missing, damaged, or from a newer version of the game."""


class Save:
    """A run in progress and where to pick it up."""

    def __init__(self, name, started, run, level_map, node, lost=None, in_shop=False):
        self.name, self.started = name, started
        self.run, self.map, self.node, self.lost, self.in_shop = run, level_map, node, lost, in_shop


class PastSave:
    """What is remembered about a run that was lost, or finished after beating a final boss."""

    def __init__(self, name, started, levels, gold, tanks, bosses, highest, upgrades, mode="T", finals=(),
                 challenge=challenges.FIRST):
        self.name, self.started, self.levels, self.gold = name, started, levels, gold
        self.tanks, self.bosses, self.highest, self.upgrades = tanks, bosses, highest, upgrades
        self.challenge = challenge
        self.mode, self.finals = mode, finals       # finals: the kinds of final boss beaten. Any makes it a victory


# ---- files ----
def past_folder():
    return FOLDER / "past"


def new_name(started):
    """Named after when the run started, for example '2026-12-25 14-03-22'."""
    base = name = started.strftime("%Y-%m-%d %H-%M-%S")
    n = 2
    while any((folder / f"{name}.xml").exists() for folder in (FOLDER, past_folder())):
        name, n = f"{base} ({n})", n + 1
    return name


def write(folder, name, root):
    """Write a temporary file, then swap it in, so a crash never leaves half a save."""
    folder.mkdir(parents=True, exist_ok=True)
    temporary = folder / f"{name}.tmp"
    ET.indent(root)
    with open(temporary, "wb") as file:
        ET.ElementTree(root).write(file, encoding="utf-8", xml_declaration=True)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, folder / f"{name}.xml")


def read(folder, name, tag):
    root = ET.parse(folder / f"{name}.xml").getroot()
    if root.tag != tag or int(root.get("version")) > VERSION:
        raise ValueError(phrase("problems.save_version"))
    return root


def delete(name, past=False):
    ((past_folder() if past else FOLDER) / f"{name}.xml").unlink(missing_ok=True)


def names(folder):
    return sorted((p.stem for p in folder.glob("*.xml")), reverse=True)     # newest first


def list_saves():
    """(name, Save, or None if the file cannot be read) for each run in progress."""
    found = []
    for name in names(FOLDER):
        if (past_folder() / f"{name}.xml").exists():      # already lost, but not cleared away
            try:
                delete(name)
            except OSError:
                pass
            continue
        found.append((name, attempt(load, name)))
    return found


def list_past():
    return [(name, attempt(load_past, name)) for name in names(past_folder())]


def attempt(reader, name):
    try:
        return reader(name)
    except SaveError:
        return None


# ---- small pieces ----
def cell_text(cell):
    return f"{cell[0]},{cell[1]}"


def cell_from(text):
    x, y = text.split(",")
    return int(x), int(y)


def add_upgrades(parent, upgrades):
    for name, count in upgrades.items():
        ET.SubElement(parent, "upgrade", name=name, count=str(count))


def read_upgrades(parent, known_only=True):
    """Upgrades since removed from upgrades.json are left out."""
    found = {u.get("name"): int(u.get("count")) for u in parent.findall("upgrade")}
    return {n: k for n, k in found.items() if n in BY_NAME or not known_only}


def read_mode(e):
    """Saves from before the Ships mode only say whether the run is in the Planes mode."""
    mode = e.get("mode") or "TP"[e.get("planes") == "1"]
    if mode not in tuple(MODES):
        raise ValueError(phrase("problems.save_mode"))
    return mode


def read_challenge(e, version):
    """Runs from before there were Challenge Levels are on the first."""
    return challenges.known(challenges.current(e.get("challenge", challenges.FIRST), version))


def split_modes(upgrades, mode):
    """(those for this mode, the rest), as "modes" may have been changed since the save was made."""
    kept = {n: k for n, k in upgrades.items() if in_mode(BY_NAME[n], mode)}
    return kept, {n: k for n, k in upgrades.items() if n not in kept}


def enemy_upgrades(e, mode):
    """An enemy's upgrades, without any that have become player-only since the save was made."""
    kept, _ = split_modes(read_upgrades(e), mode)
    return {n: k for n, k in kept.items() if "F" not in BY_NAME[n]["category"]}


def reseed(rng):
    """Restart the generator from a seed that can be saved, so reloading gives the same luck."""
    seed = rng.getrandbits(64)
    rng.seed(seed)
    return str(seed)


# ---- runs in progress ----
def save(s):
    root = ET.Element("save", version=str(VERSION), started=s.started.isoformat(timespec="seconds"),
                      at="shop" if s.in_shop else "map")
    write_run(root, s.run)
    write_map(root, s.map, s.node, s.lost)
    write(FOLDER, s.name, root)


def load(name):
    try:
        root = read(FOLDER, name, "save")
        run = read_run(root.find("run"), int(root.get("version")))
        level_map, node, lost = read_map(root.find("map"), run.mode, run.challenge)
        run.beaten = {n.level.key for n in level_map.nodes if n.beaten}
        return Save(name, datetime.fromisoformat(root.get("started")),
                    run, level_map, node, lost, root.get("at") == "shop")
    except DAMAGED as error:
        raise SaveError(str(error)) from error


def write_run(root, run):
    e = ET.SubElement(root, "run", {k: repr(getattr(run, k)) for k in RUN_NUMBERS},
                      mode=run.mode, challenge=run.challenge, rmb=run.rmb, shift=run.shift or "", element=run.element or "",
                      holding=str(int(run.holding)), seed=reseed(run.rng))
    add_upgrades(e, run.owned)
    add_upgrades(ET.SubElement(e, "started"), run.started)
    for f in run.friendlies:
        ET.SubElement(e, "friendly", armour=str(f["armour"]))
    for i, offer in enumerate(run.offers):
        if offer:
            ET.SubElement(e, "offer", slot=str(i), name=offer.name, sold=str(int(offer.sold)))
    for key, earned in run.earned_achievements.items():
        for name in sorted(earned):
            ET.SubElement(e, "achievement", level=repr(key), name=name)


def read_run(e, version):
    run = Run(0)
    for k, kind in RUN_NUMBERS.items():
        setattr(run, k, kind(e.get(k, "0" if k in NEWER_NUMBERS else "inf" if k == "seconds" else None)))      # inf: not timed
    run.mode, run.challenge = read_mode(e), read_challenge(e, version)
    run.rng = random.Random(int(e.get("seed")))
    run.holding = e.get("holding") == "1"
    run.owned, others = split_modes(read_upgrades(e), run.mode)
    started = e.find("started")        # missing from saves made before Mastery
    if started is not None:
        run.started = read_upgrades(started)
    run.gold += sum(BY_NAME[n]["cost"] * max(0, k - run.started.get(n, 0)) for n, k in others.items())       # paid back
    run.gold += sum(RETIRED.get(n, 0) * k for n, k in read_upgrades(e, known_only=False).items() if n not in BY_NAME)
    run.friendlies = [{"armour": int(f.get("armour"))} for f in e.findall("friendly")][:run.count("friendly") * limit("friendly")]
    run.rmb = e.get("rmb") if e.get("rmb") in run.rmb_options() else "bomb"
    options = run.shift_options()      # saves from before Jump have no "shift"
    run.shift = e.get("shift") if e.get("shift") in options else next(iter(options), None)
    options = run.element_options()
    run.element = e.get("element") if e.get("element") in options else next(iter(options), None)
    for o in e.findall("offer"):
        if o.get("name") in BY_NAME and in_mode(BY_NAME[o.get("name")], run.mode):
            offer = run.offers[int(o.get("slot"))] = Offer(o.get("name"))
            offer.sold = o.get("sold") == "1"
    for a in e.findall("achievement"):
        run.earned_achievements.setdefault(float(a.get("level")), set()).add(a.get("name"))
    return run


def write_map(root, level_map, node, lost):
    e = ET.SubElement(root, "map", current=str(node.uid), seed=reseed(level_map.rng))
    if lost:
        e.set("lost", str(lost.uid))
    for n in level_map.nodes:             # in uid order, which is also the order around each ring
        item = ET.SubElement(e, "node", position=str(n.position), angle=repr(n.angle), beaten=str(int(n.beaten)))
        for uid, category in n.parents:
            ET.SubElement(item, "parent", node=str(uid), category=category)
        if n.level:
            write_level(item, n.level)


def read_map(e, mode, challenge):
    level_map = LevelMap.__new__(LevelMap)
    level_map.mode, level_map.challenge = mode, challenge
    level_map.rng = random.Random(int(e.get("seed")))
    level_map.nodes, level_map.rings = [], []
    for item in e.findall("node"):
        position = int(item.get("position"))
        parents = [(int(p.get("node")), p.get("category")) for p in item.findall("parent")]
        if any(uid < 0 or category not in tuple(CATEGORIES) for uid, category in parents):
            raise ValueError(phrase("problems.save_path"))
        node = level_map.add(position, float(item.get("angle")), parents)
        if position == len(level_map.rings):
            level_map.rings.append([])
        level_map.rings[position].append(node.uid)
        node.beaten = item.get("beaten") == "1"
        if item.find("level") is not None:
            node.level = read_level(item.find("level"), node, mode)
        elif node.beaten:
            raise ValueError(phrase("problems.save_beaten"))
    level_map.start = level_map.nodes[0]
    current = level_map.nodes[int(e.get("current"))]
    lost = level_map.nodes[int(e.get("lost"))] if e.get("lost") else None
    if not current.level or (lost and not lost.level):
        raise ValueError(phrase("problems.save_current"))
    return level_map, current, lost


def write_level(parent, level):
    e = ET.SubElement(parent, "level", key=repr(level.key), width=str(level.grid.w), height=str(level.grid.h),
                      player=cell_text(level.player_cell), walls=" ".join(map(cell_text, sorted(level.grid.walls))))
    if level.final:
        e.set("final", "1")
    if level.goal:
        e.set("goal", level.goal)
    if level.post:
        e.set("post", cell_text(level.post))
    if level.spared:
        e.set("spared", str(level.spared))
    if level.extras:
        e.set("extras", " ".join(map(cell_text, level.extras)))
    for cell, shape, boss, upgrades in level.enemies:
        enemy = ET.SubElement(e, "enemy", cell=cell_text(cell), shape=str(shape), boss=str(int(boss)))
        if shape in level.types:
            enemy.set("type", level.types[shape])
        add_upgrades(enemy, upgrades)


def read_level(e, node, mode="T"):
    level = Level.__new__(Level)          # rebuilt as it was, not generated again
    level.key, level.position, level.categories = float(e.get("key")), node.position, node.categories
    level.grid = Grid(int(e.get("width")), int(e.get("height")))
    level.grid.walls = {cell_from(c) for c in e.get("walls").split()}
    level.player_cell = cell_from(e.get("player"))
    level.final = e.get("final") == "1"      # missing from saves made before there was one
    level.goal = e.get("goal")            # missing when every enemy must be destroyed, and from older saves
    level.spared = int(e.get("spared", "0"))
    if level.goal and level.goal not in GOALS_BY_KIND:
        raise ValueError(phrase("problems.save_goal"))
    if not CFG["level_goals"]:
        level.goal = None
    if level.goal in ("protect", "destroy"):
        level.post = cell_from(e.get("post"))
        if not level.grid.is_open(level.post):
            raise ValueError(phrase("problems.save_goal"))
        level.grid.water.add(level.post)
    level.enemies = [(cell_from(t.get("cell")), int(t.get("shape")), t.get("boss") == "1", enemy_upgrades(t, mode))
                     for t in e.findall("enemy")]
    level.types = {int(t.get("shape")): t.get("type") for t in e.findall("enemy")      # none in older saves
                   if t.get("type") in TYPES_BY_NAME and ENEMY_TYPES["enabled"]}
    level.extras = [cell_from(c) for c in e.get("extras", "").split()]
    tanks = [level.player_cell] + [cell for cell, _, _, _ in level.enemies] + level.extras
    if len(tanks) < 2 or not all(level.grid.is_open(c) for c in tanks):
        raise ValueError(phrase("problems.save_level"))
    return level


# ---- finished runs ----
def retire(s):
    """Turn a lost or finished run into a Past Save. It can no longer be loaded."""
    levels, tanks, bosses, highest = s.map.totals()
    root = ET.Element("past_save", version=str(VERSION), started=s.started.isoformat(timespec="seconds"),
                      levels=str(levels), gold=repr(s.run.total_gold), tanks=str(tanks), bosses=str(bosses),
                      mode=s.run.mode, challenge=s.run.challenge)
    if highest is not None:
        root.set("highest", str(highest))
    finals = dict.fromkeys(kind_for(n.level) for n in s.map.finals_beaten())       # each kind once
    if finals:
        root.set("finals", " ".join(finals))
    add_upgrades(root, s.run.owned)
    write(past_folder(), s.name, root)
    delete(s.name)


def load_past(name):
    try:
        root = read(past_folder(), name, "past_save")
        highest = root.get("highest")
        return PastSave(name, datetime.fromisoformat(root.get("started")), int(root.get("levels")),
                        float(root.get("gold")), int(root.get("tanks")), int(root.get("bosses")),
                        None if highest is None else int(highest), read_upgrades(root, known_only=False), read_mode(root),
                        root.get("finals", "").split(), read_challenge(root, int(root.get("version"))))
    except DAMAGED as error:
        raise SaveError(str(error)) from error
