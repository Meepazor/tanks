"""How trains move. They run along the middles of the tiles, always moving, with carriages that follow the engine's path.

`rail` on a tank is the path its engine has taken: (x, y, how far it had come). A tunnel or portal adds a point that is
somewhere else but no further along, so carriages come through it one at a time."""
import math

from . import core
from .modes import TRAINS


def carriages_of(tank):
    """How many a train starts with. `Combat.spawn` changes this for extra trains: friendly ones have
    their own number, and the rest are only an engine, as decoys are."""
    return TRAINS["carriages" if tank.player else "boss_carriages" if tank.boss else "enemy_carriages"]


def faster(tank):
    """What losing carriages has multiplied its speed by."""
    return 1 + TRAINS["faster_per_carriage_lost"] / 100 * max(0, math.ceil(tank.full_hull) - math.ceil(tank.hull))


def back_of(way):
    return -way[0], -way[1]


# ---- setting off ----
def couple(combat):
    """Line every train's carriages up behind it at the start, along open floor that nobody else is on."""
    trains = [t for t in combat.tanks if t.train]
    used = {core.cell_of(t.x, t.y) for t in trains}
    for t in trains:
        here = core.cell_of(t.x, t.y)
        path = [here]
        for _ in range(math.ceil((t.full_hull - 1) * TRAINS["carriage_gap"])):
            x, y = path[-1]
            straight = (2 * x - path[-2][0], 2 * y - path[-2][1]) if len(path) > 1 else None
            options = [c for c in combat.grid.neighbours(path[-1]) if c not in used]
            if not options:
                break
            path.append(straight if straight in options else combat.rng.choice(options))
            used.add(path[-1])
        if len(path) > 1:
            t.way = path[0][0] - path[1][0], path[0][1] - path[1][1]
        else:
            options = combat.grid.neighbours(here)
            t.way = (options[0][0] - here[0], options[0][1] - here[1]) if options else (0, -1)
        t.heading = math.atan2(t.way[1], t.way[0])
        t.rail = [(*core.centre(c), i * core.TILE) for i, c in enumerate(reversed(path))]
        t.goal = None
        place(t)


def restart(tank):
    """Forget the path, as after coming up from underground. The carriages pull out from under the engine."""
    tank.rail, tank.goal = [(tank.x, tank.y, 0.0)], None
    place(tank)


# ---- carriages ----
def follow(tank):
    """Add where the engine is now to its path, and bring the carriages along."""
    x, y, along = tank.rail[-1]
    far = math.hypot(tank.x - x, tank.y - y)
    if far > core.TILE / 2:              # it came out of something
        tank.rail.append((tank.x, tank.y, along))
        tank.goal = None
    elif far > 1e-6:
        point = tank.x, tank.y, along + far
        if len(tank.rail) > 1:
            px, py, before = tank.rail[-2]
            straight = abs((x - px) * (tank.y - y) - (y - py) * (tank.x - x)) < 1e-6 \
                and (x - px) * (tank.x - x) + (y - py) * (tank.y - y) > 0
            if straight and along > before:      # one long piece instead of many short ones
                tank.rail.pop()
        tank.rail.append(point)
    needed = tank.rail[-1][2] - (math.ceil(tank.full_hull) + 1) * TRAINS["carriage_gap"] * core.TILE
    while len(tank.rail) > 2 and tank.rail[1][2] < needed:
        tank.rail.pop(0)
    place(tank)


def place(tank):
    """Work out where each carriage is, as (x, y, the way it faces)."""
    rail, tank.cars = tank.rail, []
    i, gap = len(rail) - 1, TRAINS["carriage_gap"] * core.TILE * tank.size / tank.full_size
    for number in range(1, math.ceil(tank.hull)):
        wanted = rail[-1][2] - number * gap
        while i > 0 and rail[i - 1][2] > wanted:
            i -= 1
        if i == 0:
            x, y = rail[0][:2]
            angle = math.atan2(rail[1][1] - y, rail[1][0] - x) if len(rail) > 1 else tank.heading
        else:
            (ax, ay, a), (bx, by, b) = rail[i - 1], rail[i]
            part = (wanted - a) / (b - a) if b - a > 1e-9 else 1
            x, y, angle = ax + (bx - ax) * part, ay + (by - ay) * part, math.atan2(by - ay, bx - ax)
        tank.cars.append((x, y, angle))


def turn_round(combat, tank):
    """Go back the way it came: the engine changes ends with the last carriage."""
    tank.goal, tank.path = None, []
    tank.halted, tank.wait = 0.0, 1.0
    if not tank.cars:
        tank.way = back_of(tank.way)
        tank.heading = math.atan2(tank.way[1], tank.way[0])
        tank.rail = [(tank.x, tank.y, 0.0)]
        return
    x, y, angle = tank.cars[-1]
    total = tank.rail[-1][2]
    gap = TRAINS["carriage_gap"] * core.TILE * tank.size / tank.full_size
    cut = max(tank.rail[0][2], total - len(tank.cars) * gap)
    tank.rail = [(px, py, total - along) for px, py, along in reversed(tank.rail) if along > cut] + [(x, y, total - cut)]
    tank.x, tank.y = x, y
    tank.way = -round(math.cos(angle)), -round(math.sin(angle))
    tank.heading = math.atan2(tank.way[1], tank.way[0])
    place(tank)
    combat.events.append(("click", x, y))


# ---- where it can go ----
def passable(combat, tank, c):
    if tank.under > 0:
        return combat.grid.inside(c)
    if c in combat.grid.thin and c not in combat.grid.temp:        # the player may risk it, and others finish crossing
        return tank.player or core.cell_of(tank.x, tank.y) in combat.grid.melting
    return combat.grid.is_open(c) or tank.player and c in combat.tunnels


def in_the_way(combat, tank, x, y):
    """Another train that the engine would run into at (x, y), if this brings it closer."""
    if tank.under > 0:
        return None
    for other in combat.tanks:
        if other is tank or other.away or other.post:
            continue
        gap = tank.half + other.half
        if abs(other.x - x) > 4 * core.TILE + gap or abs(other.y - y) > 4 * core.TILE + gap:
            continue
        for ox, oy in other.parts():
            near = math.hypot(ox - x, oy - y)
            if near < gap and near < math.hypot(ox - tank.x, oy - tank.y) - 1e-9:
                return other
    return None


def next_cell(tank):
    """The tile its engine will reach next, which is where it can next turn."""
    return tank.goal or core.cell_of(tank.x, tank.y)


def find_goal(combat, tank):
    """Which tile to head for from wherever it is."""
    here = core.cell_of(tank.x, tank.y)
    x, y = core.centre(here)
    ahead = (x - tank.x) * tank.way[0] + (y - tank.y) * tank.way[1]
    beyond = here[0] + tank.way[0], here[1] + tank.way[1]
    return beyond if ahead < -0.01 and passable(combat, tank, beyond) else here


def choose(combat, tank, wanted):
    """The way to leave the tile it has just reached, or None to wait for another train to move."""
    here, back = tank.goal, back_of(tank.way)

    def beyond(way):
        return here[0] + way[0], here[1] + way[1]

    def free(way):
        x, y = core.centre(here)
        return not in_the_way(combat, tank, x + way[0] * core.TILE * 0.5, y + way[1] * core.TILE * 0.5)

    ways = [w for w in core.DIRS if passable(combat, tank, beyond(w))]
    if wanted in ways and wanted == back and not tank.player:
        return back
    if wanted in ways and wanted != back and free(wanted):
        return wanted
    if tank.way in ways and free(tank.way):
        return tank.way
    sides = [w for w in ways if w not in (tank.way, back)]
    if tank.player:                      # towards where you are pointing
        sides.sort(key=lambda w: -(math.cos(tank.aim) * w[0] + math.sin(tank.aim) * w[1]))
    else:
        combat.rng.shuffle(sides)
    clear = next((w for w in sides if free(w)), None)
    if clear:
        return clear
    if tank.way in ways or sides:        # only another train is in the way
        return None
    return back if back in ways or tank.cars else None


def travel(combat, tank, cell):
    """Come out somewhere else, still going the same way, if there is room."""
    if in_the_way_at(combat, tank, cell):
        return False
    tank.x, tank.y = core.centre(cell)
    tank.path = []
    follow(tank)
    tank.goal = cell
    combat.events.append(("jump", tank.x, tank.y))
    return True


def in_the_way_at(combat, tank, cell):
    x, y = core.centre(cell)
    return any(math.hypot(ox - x, oy - y) < tank.half + o.half for o in combat.tanks
               if o is not tank and not o.away for ox, oy in o.parts())


# ---- moving ----
def roll(combat, tank, wanted, dt, pace=1.0):
    """Move the engine along. `wanted(tile)` says which way to turn at a tile, or None for no preference."""
    left = combat.speed_of(tank, pace) * faster(tank) * dt
    was, tank.wait = left, max(0.0, tank.wait - dt)
    tank.vx = tank.vy = 0.0
    tank.moving = False
    for _ in range(6):
        if left <= 1e-9:
            break
        if tank.goal is None:
            tank.goal = find_goal(combat, tank)
        x, y = core.centre(tank.goal)
        dx, dy = x - tank.x, y - tank.y
        if abs(dx) < 0.01 and abs(dy) < 0.01:
            tank.x, tank.y = x, y
            here = tank.goal
            if here in combat.tunnels and not tank.arrived and tank.under <= 0:
                tank.arrived = True
                if travel(combat, tank, combat.tunnels[here]):
                    continue
            way = wanted(here)
            edge = way and not combat.grid.inside((here[0] + way[0], here[1] + way[1]))
            if edge and tank.ups.get("wrap_around") and way != back_of(tank.way):
                far = (here[0] - way[0] * (combat.grid.w - 1), here[1] - way[1] * (combat.grid.h - 1))
                if passable(combat, tank, far) and far not in combat.tunnels and travel(combat, tank, far):
                    tank.way = way
            way = choose(combat, tank, way)
            if way is None:
                blocked(combat, tank, dt)
                break
            if way == back_of(tank.way):
                if tank.wait > 0:
                    break
                turn_round(combat, tank)
                continue
            tank.way, tank.arrived = way, False
            tank.goal = tank.goal[0] + way[0], tank.goal[1] + way[1]
            continue
        if not passable(combat, tank, tank.goal) and core.cell_of(tank.x, tank.y) != tank.goal:       # a new wall
            blocked(combat, tank, dt)
            break
        sideways = abs(dx) >= 0.01 and (tank.way[0] or abs(dy) < 0.01)
        gap = dx if sideways else dy
        go = min(left, abs(gap))
        way = (round(math.copysign(1, gap)), 0) if sideways else (0, round(math.copysign(1, gap)))
        nx, ny = tank.x + way[0] * go, tank.y + way[1] * go
        if in_the_way(combat, tank, nx, ny):
            blocked(combat, tank, dt)
            break
        tank.x, tank.y, tank.way = nx, ny, way
        tank.heading = math.atan2(way[1], way[0])
        tank.halted, tank.moving = 0.0, True
        left -= go
        follow(tank)
    if tank.moving:
        speed = (was - left) / dt
        tank.vx, tank.vy = tank.way[0] * speed, tank.way[1] * speed


def blocked(combat, tank, dt):
    """Held up by another train or a new wall. After a moment it goes back."""
    tank.halted += dt
    if tank.halted > TRAINS["blocked_seconds"] and tank.wait <= 0:
        turn_round(combat, tank)


def drive_player(combat, tank, move, dt):
    """A direction is a request to turn at the next tile. Holding the opposite way brakes."""
    if tank.stun > 0 or combat.time < TRAINS["start_delay"] and not tank.set_off and not any(move):
        tank.moving, tank.vx, tank.vy = False, 0.0, 0.0
        return
    tank.set_off = True
    pushed = [w for w in ((move[0], 0), (0, move[1])) if any(w)]
    turns = [w for w in pushed if w not in (tank.way, back_of(tank.way))]
    if turns:
        tank.turn = turns[0]             # remembered until the next tile, so a tap is enough
    elif tank.way in pushed:
        tank.turn = None

    def wanted(_):
        way, tank.turn = tank.turn, None
        return way or (tank.way if tank.way in pushed else None)

    roll(combat, tank, wanted, dt, TRAINS["brake_speed"] / 100 if back_of(tank.way) in pushed else 1.0)


def follow_path(combat, tank, dt):
    """An enemy's train goes along the path that Combat.steer has chosen."""
    def wanted(here):
        if here not in tank.path:
            tank.path = []
            return None
        del tank.path[:tank.path.index(here) + 1]
        if not tank.path:
            return None
        way = tank.path[0][0] - here[0], tank.path[0][1] - here[1]
        if way not in core.DIRS or not passable(combat, tank, tank.path[0]):
            tank.path = []
            return None
        return way

    roll(combat, tank, wanted, dt)


def in_line(combat, tank, target):
    """Can a Ram charge at it? Only straight along the rails, and not back over its own carriages."""
    for way in core.DIRS:
        if way == back_of(tank.way) and tank.cars:
            continue
        ahead = (target.x - tank.x) * way[0] + (target.y - tank.y) * way[1]
        across = abs((target.x - tank.x) * way[1] - (target.y - tank.y) * way[0])
        x, y = core.centre(core.cell_of(tank.x, tank.y))
        off = abs((tank.x - x) * way[1] - (tank.y - y) * way[0])
        if ahead > 0 and across < core.TILE * 0.5 and off < 3:
            return way
    return None
