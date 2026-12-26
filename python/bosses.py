"""What makes each boss special. Everything else about them is a normal tank, handled by core.py."""
import json
import math

from . import SETTINGS, core

BOSSES = json.loads((SETTINGS / "bosses.json").read_text(encoding="utf-8"))
BY_NAME = {b["internal_name"]: b for b in BOSSES}
MOTHER_SIZES = (1.0, 1.2, 1.45)          # by hits left, compared with a normal tank


def limit(name, number=1):
    """One of a boss's limits from bosses.json, counted from 1."""
    return BY_NAME[name]["limits"][number - 1]


def kind_for(level):
    """Which boss a level has. It comes from the level's key, so it never changes and saves need not hold it."""
    return BOSSES[int(level.key * 1e6) % len(BOSSES)]["internal_name"]


def prepare(tank, level, rng):
    """Turn a boss tank into one of the four kinds."""
    tank.kind = kind_for(level)
    tank.armour += core.CFG["boss_extra_hits"]
    tank.special = 2 + rng.random()      # seconds until it first does something
    if tank.kind == "mother_tank":
        resize(tank)


def resize(tank):
    """The Mother Tank gets smaller with every hit."""
    scale = MOTHER_SIZES[min(tank.armour, len(MOTHER_SIZES) - 1)]
    tank.size = core.CFG["tank_size"] * core.CFG["tank_scale"] * scale * \
        (1 - core.limit("smaller_tank") / 100) ** tank.ups.get("smaller_tank", 0)
    tank.r = tank.size / 2
    tank.half = min(tank.r, core.TILE / 2 - 2)


def act(combat, tank, dt):
    """The boss's own move. Returns True when it is too busy to drive and shoot as usual."""
    if tank.kind == "ram":
        return ram(combat, tank, dt)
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
        if mine.arming <= 0 and any(core.dist(t, mine) <= limit("minelayer", 4) * core.TILE and not t.away
                                    for t in combat.tanks if t.team != mine.owner.team):
            mine.timer = limit("minelayer", 5)
            combat.events.append(("click", mine.x, mine.y))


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
        for c in [c for c in combat.barrels if core.dist_to(shell, core.centre(c)) <= shell.radius + core.TILE / 2]:
            combat.set_off(c, shell.owner)
        for t in combat.tanks:           # walls are no help, and it can hit other enemies too
            if t is shell.owner or t.away or core.dist(t, shell) > shell.radius + t.r * 0.5:
                continue
            if t.shield:                 # as with bombs, the shield breaks and takes the blast
                covered = combat.covers(t, shell.x, shell.y)
                t.shield = None
                if covered:
                    continue
            combat.damage(t, shell.owner, bomb=True)


# ---- Ram ----
def ram(combat, tank, dt):
    if tank.charge is None:
        tank.special -= dt
        if tank.special > 0 or tank.helpless:
            return False
        targets = [t for t in combat.visible_foes(tank) if core.dist(t, tank) > 1.5 * core.TILE
                   and combat.grid.line_clear((tank.x, tank.y), (t.x, t.y), tank.half)]
        if not targets:
            return False
        target = min(targets, key=lambda t: core.dist(t, tank))
        tank.charge = [math.atan2(target.y - tank.y, target.x - tank.x), limit("ram", 2)]
        tank.shield = None
        combat.events.append(("warn", tank.x, tank.y))
    angle, warning = tank.charge
    tank.heading = tank.aim = angle
    tank.moving, tank.vx, tank.vy = False, 0.0, 0.0
    if warning > 0:                      # standing still with its path shown
        tank.charge[1] -= dt
        return True
    speed = tank.speed * limit("ram", 3)
    cold = combat.chill(tank, tank.team)
    if cold:
        speed *= cold[1]
    x, y = tank.x + math.cos(angle) * speed * dt, tank.y + math.sin(angle) * speed * dt
    if not combat.grid.box_free(x, y, tank.half):
        smash(combat, tank, x, y)
        crash(combat, tank)
        return True
    ahead = next((t for t in combat.tanks if t is not tank and not t.away
                  and core.dist_to(t, (x, y)) < min(core.dist(t, tank), t.half + tank.half)), None)
    if ahead:
        if ahead.team != tank.team:
            if ahead.shield:             # a shield stops it dead
                ahead.shield = None
            else:
                combat.damage(ahead, tank)
        crash(combat, tank)
        return True
    tank.x, tank.y, tank.moving = x, y, True
    tank.vx, tank.vy = math.cos(angle) * speed, math.sin(angle) * speed
    return True


def smash(combat, tank, x, y):
    """Destroy the walls it ran into. The edges of the level always hold."""
    size, half = core.TILE, tank.half
    for cx in range(int((x - half) // size), int((x + half - 1e-6) // size) + 1):
        for cy in range(int((y - half) // size), int((y + half - 1e-6) // size) + 1):
            cell = cx, cy
            if cell in combat.barrels:
                combat.set_off(cell, tank)
            elif cell in combat.grid.walls or cell in combat.grid.temp:
                combat.grid.walls.discard(cell)
                combat.grid.temp.pop(cell, None)
                combat.events.append(("crumble", *core.centre(cell)))


def crash(combat, tank):
    tank.charge, tank.special = None, limit("ram", 4)
    tank.stun, tank.path = limit("ram"), []
    tank.vx = tank.vy = 0.0
    combat.events.append(("slam", tank.x, tank.y))


# ---- Mother Tank ----
def drop_small(combat, tank):
    small = combat.spawn(tank, {})
    small.size *= limit("mother_tank", 2)
    small.r = small.half = small.size / 2


def hit(combat, tank):
    """Called when a boss loses a hit but survives."""
    if tank.kind == "mother_tank":
        resize(tank)
        drop_small(combat, tank)


def fallen(combat, tank):
    if tank.kind == "mother_tank":
        for _ in range(limit("mother_tank")):
            drop_small(combat, tank)
