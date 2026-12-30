"""What makes each boss special. Everything else about them is a normal tank, handled by core.py."""
import json
import math
import re

from . import SETTINGS, core, layouts, trains
from .upgrades import BY_NAME as UPGRADES, in_mode
from .wording import phrase

BOSSES = json.loads((SETTINGS / "bosses.json").read_text(encoding="utf-8"))
BY_NAME = {b["internal_name"]: b for b in BOSSES}
FINALS = json.loads((SETTINGS / "finals.json").read_text(encoding="utf-8"))        # the final boss, one for each kind
FINAL_LIMITS = {"minelayer": 2, "mortar": 2, "ram": 1, "mother_tank": 2}           # how many each needs
MOTHER_SIZES = (1.0, 1.2, 1.45)          # by hits left, compared with a normal tank


def limit(name, number=1):
    """One of a boss's limits from bosses.json, counted from 1."""
    return BY_NAME[name]["limits"][number - 1]


def check():
    """Say what is wrong with finals.json or arenas.txt at once, rather than at the end of a long run."""
    file = "settings/finals.json"
    for kind, needed in FINAL_LIMITS.items():
        final = FINALS["bosses"].get(kind)
        if not final or len(final["limits"]) < needed:
            raise ValueError(phrase("problems.upgrade_limits", file=file, name=kind, needed=needed))
        for name in final["upgrades"]:
            if name not in UPGRADES:
                raise ValueError(phrase("problems.final_upgrade", file=file, name=kind, upgrade=name))
        if kind not in layouts.ARENAS:
            raise ValueError(phrase("problems.no_arena", file=layouts.ARENAS_FILE, name=kind))


check()


def final_limit(kind, number=1):
    return FINALS["bosses"][kind]["limits"][number - 1]


def final_upgrades(kind, mode):
    """The final boss's own upgrades, leaving out any that aren't for this mode."""
    return {name: count for name, count in FINALS["bosses"][kind]["upgrades"].items() if in_mode(UPGRADES[name], mode)}


def arena(level):
    return layouts.ARENAS[kind_for(level)]


def name_of(kind, final=False):
    return (FINALS["bosses"] if final else BY_NAME)[kind]["name"]


def effect(kind):
    """What a final boss does on top of its usual attack."""
    final = FINALS["bosses"][kind]
    return re.sub(r"{(\d+)}", lambda m: f"{final['limits'][int(m[1]) - 1]:g}", final["effect"])


def kind_for(level):
    """Which boss a level has. It comes from the level's key, so it never changes and saves need not hold it."""
    return BOSSES[int(level.key * 1e6) % len(BOSSES)]["internal_name"]


def prepare(tank, level, rng):
    """Turn a boss tank into one of the four kinds."""
    tank.kind, tank.final = kind_for(level), level.final
    tank.calls = final_limit("mother_tank")
    tank.armour += core.CFG["boss_extra_hits"]
    tank.special = 2 + rng.random()      # seconds until it first does something
    if tank.kind == "mother_tank":
        resize(tank)


def resize(tank):
    """The Mother Tank gets smaller with every hit."""
    scale = MOTHER_SIZES[min(tank.armour, len(MOTHER_SIZES) - 1)]
    tank.set_size(core.CFG["tank_size"] * core.CFG["tank_scale"] * scale *
                  (1 - core.limit("smaller_tank") / 100) ** tank.ups.get("smaller_tank", 0))


def act(combat, tank, dt):
    """The boss's own move. Returns True when it is too busy to drive and shoot as usual."""
    if tank.kind == "ram":
        return ram(combat, tank, dt)
    if tank.kind == "mother_tank" and tank.final and not tank.helpless:
        call_small(combat, tank, dt)
    tank.special -= dt
    if tank.special > 0 or tank.helpless:
        return False
    if tank.kind == "minelayer":
        lay_mine(combat, tank)
    elif tank.kind == "mortar":
        fire_mortar(combat, tank)
    return False


# ---- Minelayer ----
def lay_mine(combat, tank):
    mines = [b for b in combat.bombs if b.owner is tank and b.arming is not None]
    if len(mines) >= limit("minelayer", 2) or any(core.dist(tank, b) < core.TILE for b in mines):
        return                           # it tries again as soon as it has moved or one has gone off
    mine = core.Bomb(tank, tank.x, tank.y)
    mine.arming, mine.timer = limit("minelayer", 3), math.inf
    combat.bombs.append(mine)
    combat.events.append(("place", tank.x, tank.y))
    tank.special = limit("minelayer")


def watch_mines(combat, dt):
    """Set off any mine that is ready and has one of the player's tanks near it."""
    for mine in combat.bombs:
        if mine.arming is None or mine.timer < math.inf:
            continue
        mine.arming -= dt
        if mine.owner.final and mine.arming <= 0:
            creep(combat, mine, dt)
        if mine.arming <= 0 and any(core.dist(t, mine) <= limit("minelayer", 4) * core.TILE and not t.away
                                    for t in combat.tanks if t.team != mine.owner.team):
            mine.timer = limit("minelayer", 5)
            combat.events.append(("click", mine.x, mine.y))


def creep(combat, mine, dt):
    """The final Minelayer's mines crawl towards the nearest target."""
    near = [t for t in combat.tanks if t.team != mine.owner.team and not t.away
            and core.dist(t, mine) <= final_limit("minelayer", 2) * core.TILE]
    if near:
        t = min(near, key=lambda t: core.dist(t, mine))
        step = final_limit("minelayer") * dt / (core.dist(t, mine) or 1)
        x, y = mine.x + (t.x - mine.x) * step, mine.y + (t.y - mine.y) * step
        if not combat.grid.solid_at(x, mine.y):
            mine.x = x
        if not combat.grid.solid_at(mine.x, y):
            mine.y = y


# ---- Mortar ----
class Shell:
    def __init__(self, owner, x, y):
        self.owner, self.x, self.y, self.start = owner, x, y, (owner.x, owner.y)
        self.flight = self.left = limit("mortar", 3)
        self.radius = limit("mortar", 4) * core.TILE

    @property
    def part(self):
        """0 as it is fired, 1 as it lands."""
        return 1 - max(0, self.left) / self.flight


def fire_mortar(combat, tank):
    foes = combat.visible_foes(tank)
    if not foes:
        return
    target = min(foes, key=lambda t: core.dist(tank, t))
    spread = limit("mortar", 5) * core.TILE
    width, height = combat.grid.w * core.TILE, combat.grid.h * core.TILE
    for i in range(limit("mortar")):     # the first is right on target, and the rest are around it
        angle, away = combat.rng.random() * math.tau, spread * combat.rng.uniform(0.6, 1) if i else 0
        combat.shells.append(Shell(tank, max(0, min(width, target.x + math.cos(angle) * away)),
                                   max(0, min(height, target.y + math.sin(angle) * away))))
    combat.events.append(("launch", tank.x, tank.y))
    tank.special = limit("mortar", 2)


def update_shells(combat, dt):
    for shell in combat.shells:
        shell.left -= dt
    landed = [s for s in combat.shells if s.left <= 0]
    combat.shells = [s for s in combat.shells if s.left > 0]
    for shell in landed:
        combat.events.append(("shell", shell.x, shell.y))
        if shell.owner.final:
            reach = shell.radius * final_limit("mortar", 2)
            combat.fires.append([shell.x, shell.y, reach, final_limit("mortar"), shell.owner])
        for c in [c for c in combat.barrels if core.dist_to(shell, core.centre(c)) <= shell.radius + core.TILE / 2]:
            combat.set_off(c, shell.owner)
        for t in combat.tanks:           # walls are no help, and it can hit other enemies too
            if t is shell.owner or t.away or t.gap_to(shell.x, shell.y) > shell.radius + t.girth * 0.5:
                continue
            if t.shield:                 # as with bombs, the shield breaks and takes the blast
                covered = combat.covers(t, shell.x, shell.y)
                t.shield = None
                if covered:
                    continue
            combat.damage(t, shell.owner, bomb=True, cause="shell")


def update_fires(combat, dt):
    """The fire left by the final Mortar. It hurts the other side, but gives them a moment to get out."""
    for fire in combat.fires:
        fire[3] -= dt
        for t in combat.tanks:
            if t.team != fire[4].team and not t.away and t.protect <= 0 and t.gap_to(fire[0], fire[1]) <= fire[2]:
                if t.shield:
                    t.shield = None
                else:
                    combat.damage(t, fire[4], bomb=True, cause="fire")
                t.protect = max(t.protect, 1.0)
    combat.fires = [fire for fire in combat.fires if fire[3] > 0]


# ---- Ram ----
def ram(combat, tank, dt):
    if tank.charge is None:
        tank.special -= dt
        if tank.special > 0 or tank.helpless:
            return False
        targets = [t for t in combat.visible_foes(tank) if core.dist(t, tank) > 1.5 * core.TILE
                   and combat.grid.line_clear((tank.x, tank.y), (t.x, t.y), tank.girth if tank.ship else tank.half)
                   and (not tank.train or trains.in_line(combat, tank, t))]
        if not targets:
            return False
        target = min(targets, key=lambda t: core.dist(t, tank))
        tank.charge = [math.atan2(target.y - tank.y, target.x - tank.x), limit("ram", 2)]
        if tank.train:
            tank.way = trains.in_line(combat, tank, target)
            x, y = core.centre(core.cell_of(tank.x, tank.y))        # exactly on the rails
            tank.x, tank.y = (tank.x, y) if tank.way[0] else (x, tank.y)
            tank.charge[0] = math.atan2(tank.way[1], tank.way[0])
        tank.shield = None
        combat.events.append(("warn", tank.x, tank.y))
    angle, warning = tank.charge
    tank.heading = tank.aim = angle
    tank.moving, tank.vx, tank.vy = False, 0.0, 0.0
    combat.make_space(tank)
    tank.goal = None                     # a train works out where it is again afterwards
    if warning > 0:                      # standing still with its path shown
        tank.charge[1] -= dt
        return True
    speed = tank.speed * limit("ram", 3)
    cold = combat.chill(tank, tank.team)
    if cold:
        speed *= cold[1]
    x, y = tank.x + math.cos(angle) * speed * dt, tank.y + math.sin(angle) * speed * dt
    if not combat.fits(tank, x, y):
        smash(combat, tank, x, y)
        crash(combat, tank)
        return True
    ahead = next((t for t in combat.tanks if t is not tank and not t.away
                  and (t.gap_to(x, y) < min(t.gap_to(tank.x, tank.y), t.half + tank.half) if t.train else
                       core.dist_to(t, (x, y)) < min(core.dist(t, tank), t.half + tank.half))), None)
    if ahead:
        if ahead.team != tank.team:
            if ahead.shield:             # a shield stops it dead
                ahead.shield = None
            else:
                combat.damage(ahead, tank, cause="charge")
        crash(combat, tank)
        return True
    tank.x, tank.y, tank.moving = x, y, True
    tank.vx, tank.vy = math.cos(angle) * speed, math.sin(angle) * speed
    return True


def smash(combat, tank, x, y):
    """Destroy the walls it ran into. The edges of the level always hold."""
    for cell in combat.grid.cells_under(x, y, *tank.box()):
        if cell in combat.barrels:
            combat.set_off(cell, tank)
        elif cell in combat.grid.ice:
            del combat.grid.ice[cell]
            combat.events.append(("floe", *core.centre(cell)))
        elif cell in combat.grid.walls or cell in combat.grid.temp:
            combat.grid.walls.discard(cell)
            combat.grid.temp.pop(cell, None)
            combat.events.append(("crumble", *core.centre(cell)))


def crash(combat, tank):
    if tank.final:                       # a ring of bullets, which don't count towards its limit
        count = final_limit("ram")
        for i in range(count):
            angle = math.tau * i / count
            b = core.Bullet(tank, tank.x + math.cos(angle) * tank.r, tank.y + math.sin(angle) * tank.r, angle)
            b.shard = b.counted = True
            combat.bullets.append(b)
    tank.charge, tank.special = None, limit("ram", 4)
    tank.stun, tank.path = limit("ram"), []
    tank.vx = tank.vy = 0.0
    combat.events.append(("slam", tank.x, tank.y))


# ---- Mother Tank ----
def drop_small(combat, tank):
    small = combat.spawn(tank, {})
    small.set_size(small.size * limit("mother_tank", 2))


def call_small(combat, tank, dt):
    """The final Mother Tank calls for help, up to a number of small tanks at once."""
    tank.calls -= dt
    if tank.calls <= 0 and sum(t.extra and not t.starter and t.team == tank.team for t in combat.tanks) < final_limit("mother_tank", 2):
        drop_small(combat, tank)
        combat.events.append(("warn", tank.x, tank.y))
        tank.calls = final_limit("mother_tank")


def hit(combat, tank):
    """Called when a boss loses a hit but survives."""
    if tank.kind == "mother_tank":
        resize(tank)
        drop_small(combat, tank)


def fallen(combat, tank):
    if tank.kind == "mother_tank":
        for _ in range(limit("mother_tank")):
            drop_small(combat, tank)
