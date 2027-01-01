"""Levels and combat simulation. No pygame here, so it can be tested alone."""
import copy
import json
import math
import random
from collections import deque

from . import SETTINGS, bosses, challenges, enemy_types, goals, layouts, terrain, trains
from .modes import CRAFT, PLANES, SHIPS
from .upgrades import ACHIEVEMENT_BY_NAME, ELEMENTS, limit, roll_enemy_upgrades

CFG = json.loads((SETTINGS / "settings.json").read_text())
TILE = CFG["tank_size"] * 1.2          # wall tile size
OIL_RADIUS = 14
FROST_CELL = TILE / 2                  # frost is kept on a grid twice as fine as the walls
PORTAL_RADIUS = TILE * 0.4
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def level_tiles(position):
    scale = 1 + (position // 3) * 0.1
    w, h = CFG["start_level_tiles"]
    return round(w * scale), round(h * scale)


def enemy_count(position):
    return position // 3 + 1


def is_final(position):
    """Does a new level at this Position have the final boss?"""
    return bosses.FINALS["enabled"] and position == bosses.FINALS["position"]


def has_boss(position):
    return position > 0 and position % 4 == 0 or is_final(position)


def arena_tiles(position):
    """The size of the final boss's arena: this much more floor than a normal level at the same Position."""
    scale = math.sqrt(1 + bosses.FINALS["bigger_percent"] / 100)
    w, h = level_tiles(position)
    return round(w * scale), round(h * scale)


def centre(cell):
    return (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE


def cell_of(x, y):
    return int(x // TILE), int(y // TILE)


def angle_diff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


def dist_to(a, point):
    return math.hypot(a.x - point[0], a.y - point[1])


BANK_ANGLES, BANK_ANGLES_PER_STEP = 72, 4         # directions tried for a bank shot, and how many at a time


class Grid:
    def __init__(self, w, h):
        self.w, self.h, self.walls = w, h, set()
        self.temp = {}                 # cell -> True if only bombs can destroy it
        self.water = set()             # stops tanks but not bullets
        self.ice = {}                  # floes, for ships: cell -> [pushes so far, when the next one counts]
        self.pools = set()             # whirlpools and tunnels, which no enemy steers into on purpose
        self.melting = set()           # frozen water, which will be water again
        self.thin = set()              # the part of it that is about to melt, which tanks stay off
        self.behind = None             # a tile that searches leave out: the one behind the train that is choosing

    def copy(self):
        g = Grid(self.w, self.h)
        g.walls, g.water = set(self.walls), set(self.water)
        return g

    def inside(self, c):
        return 0 <= c[0] < self.w and 0 <= c[1] < self.h

    def is_open(self, c):
        return (self.inside(c) and c not in self.walls and c not in self.temp and c not in self.water
                and c not in self.pools and c not in self.thin)

    def neighbours(self, c):
        return [n for n in ((c[0] + dx, c[1] + dy) for dx, dy in DIRS) if self.is_open(n)]

    def search(self, start, goal_test):
        """Breadth-first search. Returns the path to the first matching cell."""
        came, queue = {start: None}, deque([start])
        while queue:
            cur = queue.popleft()
            if goal_test(cur):
                path = []
                while cur is not None:
                    path.append(cur)
                    cur = came[cur]
                return path[::-1]
            for n in self.neighbours(cur):
                if n not in came and n != self.behind:
                    came[n] = cur
                    queue.append(n)
        return []

    def connected(self):
        opened = [(x, y) for x in range(self.w) for y in range(self.h) if self.is_open((x, y))]
        seen, stack = {opened[0]}, [opened[0]]
        while stack:
            for n in self.neighbours(stack.pop()):
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        return len(seen) == len(opened)

    def pieces(self):
        """How many separate areas the level is split into, not counting walls that bullets can break."""
        left = {(x, y) for x in range(self.w) for y in range(self.h)
                if (x, y) not in self.walls and (x, y) not in self.water and (x, y) not in self.melting
                and (x, y) not in self.pools and not self.temp.get((x, y))}
        count = 0
        while left:
            count += 1
            stack = [left.pop()]
            while stack:
                x, y = stack.pop()
                for n in ((x + dx, y + dy) for dx, dy in DIRS):
                    if n in left:
                        left.remove(n)
                        stack.append(n)
        return count

    def solid_at(self, x, y, ghost=False):
        c = cell_of(x, y)
        return not self.inside(c) or not ghost and (c in self.walls or c in self.temp)

    def box_free(self, x, y, half, tall=None, over=()):
        """Is there nothing solid in a box? `half` is half its width, and half its height unless `tall` is given.
        `over` is water that doesn't count, for a tank being pulled across it."""
        tall = half if tall is None else tall
        if x - half < 0 or y - tall < 0 or x + half > self.w * TILE or y + tall > self.h * TILE:
            return False
        return not any(c in self.walls or c in self.temp or c in self.water and c not in over or c in self.ice
                       for c in self.cells_under(x, y, half, tall))

    def cells_under(self, x, y, half, tall):
        return [(cx, cy) for cx in range(int((x - half) // TILE), int((x + half - 1e-6) // TILE) + 1)
                for cy in range(int((y - tall) // TILE), int((y + tall - 1e-6) // TILE) + 1)]

    def line_clear(self, a, b, radius=0, ghost=False):
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy)
        if d == 0:
            return True
        ox, oy = -dy / d * radius, dx / d * radius
        steps = int(d / 8) + 1
        walls, temp, w, h, t = self.walls, self.temp, self.w, self.h, TILE
        sx, sy = dx / steps, dy / steps
        x, y = a[0], a[1]
        sides = ((ox, oy), (-ox, -oy)) if radius else ((0, 0),)
        for _ in range(steps + 1):
            for px, py in sides:
                cx, cy = int((x + px) // t), int((y + py) // t)
                if not (0 <= cx < w and 0 <= cy < h):
                    return False
                if not ghost and ((cx, cy) in walls or (cx, cy) in temp):
                    return False
            x, y = x + sx, y + sy
        return True

    def trace(self, x, y, angle, bounces, ghost=False, step=6, length=1400, pads=(), links=None):
        """Predicted bullet path as (x, y, bounces so far) points, using any Bounce Pads and portals given."""
        vx, vy = math.cos(angle) * step, math.sin(angle) * step
        used, points = 0, []
        springs, hops, gate = 0, 0, None
        for _ in range(int(length / step)):
            hit, sprung = False, False
            if self.solid_at(x + vx, y, ghost):
                sprung = cell_of(x + vx, y) in pads
                vx, hit = -vx, True
            if self.solid_at(x, y + vy, ghost):
                sprung = sprung or cell_of(x, y + vy) in pads
                vy, hit = -vy, True
            if hit and sprung and springs < limit("bounce_pads", 3):
                springs += 1
            elif hit:
                used += 1
                if used > bounces:
                    break
            x, y = x + vx, y + vy
            points.append((x, y, used))
            if links and hops < limit("portals", 3):
                if gate and math.dist(gate, (x, y)) > PORTAL_RADIUS * 1.5:
                    gate = None
                for a, b in links.items():
                    if a != gate and math.dist(a, (x, y)) <= PORTAL_RADIUS:
                        x, y, gate, hops = x + b[0] - a[0], y + b[1] - a[1], b, hops + 1
                        break
        return points


def wall_stop_chance(position):
    """Positions 3, 5, 7 and so on get more walls."""
    return 0.05 if position >= 3 and position % 2 else 0.15


def place_wall(grid, rng):
    """Add a random wall, unless it would cut off part of the level."""
    free = [(x, y) for x in range(grid.w) for y in range(grid.h) if (x, y) not in grid.walls]
    wall = rng.choice(free)
    grid.walls.add(wall)
    if grid.connected():
        return True
    grid.walls.remove(wall)
    return False


def generate_walls(grid, n, stop, rng):
    """The wall algorithm from section 3.1 of the GDD. `stop` is the chance to stop after each extra wall."""
    while True:                       # step 1: at least n walls
        if not place_wall(grid, rng):
            return
        if len(grid.walls) >= n:
            break
    if rng.random() < stop:           # step 2
        return
    while place_wall(grid, rng):      # step 3
        if rng.random() < stop:
            return


class Level:
    goal = None                       # a kind from goals.json, or None to destroy every enemy
    post = None                       # the tile of the base or command post
    spared = 0                        # enemies still standing when it was first beaten
    final = False                     # does it have the final boss, in its own arena?
    extras = ()                       # tiles of the extra basic enemies that some challenges add
    types = {}                        # shape index -> special type from enemies.json. The rest are basic

    def __init__(self, position, budget=0, categories="", seed=None, mode="T", challenge=challenges.FIRST):
        rng = random.Random(seed)
        self.key = rng.random()
        self.position = position
        self.categories = categories
        self.final = is_final(position)
        if CFG["level_goals"] and not has_boss(position):
            self.goal = goals.choose(self.key, categories, CFG["level_goal_chance"])
        self.enemies, shared = [], None            # (cell, shape index, is boss, upgrades)
        count = enemy_count(position) + (CFG["level_goal_extra_enemies"] if self.goal else 0)
        every = enemy_types.CONFIG["enabled"] and self.final
        if every:                                  # room for the boss and one of each special type
            count = max(count, 1 + len(enemy_types.TYPES))
        more = challenges.rule(challenge, "more_enemies")
        count += more[0] if more else 0
        fewer = challenges.rule(challenge, "extra_enemies")
        self.extras = [None] * max(0, count - fewer[0]) if fewer else []        # their places are chosen by lay_out
        cells = self.lay_out(rng, count)           # first, as it can take the goal away
        self.types = enemy_types.choose(self.key, position, count, every, challenge)
        for i, cell in enumerate(cells):
            boss = has_boss(position) and i == 0
            if boss and self.final:
                ups = bosses.final_upgrades(bosses.kind_for(self), mode)
            elif shared is not None and not boss:
                ups = dict(shared)
            else:
                kinds = set() if boss else set(self.types.values()) if CFG["enemies_share_upgrades"] else {self.types.get(i)}
                ups = roll_enemy_upgrades(budget * (1.5 if boss else 1), self.categories, rng, mode, kinds) if position else {}
                if CFG["enemies_share_upgrades"] and not boss:
                    shared = ups
            self.enemies.append((cell, i, boss, ups))

    def new_walls(self, rng):
        """The same enemies in a new layout."""
        self.enemies = [(cell, *enemy[1:]) for cell, enemy in zip(self.lay_out(rng, len(self.enemies)), self.enemies)]

    def lay_out(self, rng, count):
        """Make the walls and choose where the player and any extra enemies start. Returns a tile for each enemy."""
        position = self.position
        self.grid = Grid(*(arena_tiles if self.final else level_tiles)(position))
        layout = None
        if self.final:
            layouts.build(bosses.arena(self), self.grid, rng, flip=False)
        elif CFG["layout_chance"] and rng.random() < CFG["layout_chance"]:
            layout = layouts.pick(position, self.categories, CFG["layout_path_favour"], rng)
        if self.final:
            pass                         # only the walls that are drawn
        elif layout:
            layouts.build(layout, self.grid, rng)
            for _ in range(rng.randint(*CFG["layout_extra_walls"]) * (2 if wall_stop_chance(position) < 0.15 else 1)):
                place_wall(self.grid, rng)
        else:
            generate_walls(self.grid, enemy_count(position) - 1, wall_stop_chance(position), rng)
        cells = [(x, y) for x in range(self.grid.w) for y in range(self.grid.h)
                 if self.grid.is_open((x, y))]
        self.player_cell = min(cells, key=lambda c: (c[0] - 1) ** 2 + (c[1] - self.grid.h + 2) ** 2)
        taken = []
        if self.final:                   # where the arena says, or the nearest floor to it
            drawn = bosses.arena(self)
            for x, y in drawn.tiles("B"):
                spot = (x + 0.5) * self.grid.w / drawn.width - 0.5, (y + 0.5) * self.grid.h / drawn.height - 0.5
                taken = [min(cells, key=lambda c: math.dist(c, spot))]
        while len(taken) < count:
            taken.append(self.free_tile(cells, taken, rng))
        if self.goal in ("protect", "destroy"):
            self.post = goals.place_post(self, taken, rng)
            if not self.post:
                self.goal = None
        cells, used = [c for c in cells if self.grid.is_open(c)], list(taken)       # the base takes up a tile
        for _ in self.extras:
            used.append(self.free_tile(cells, used, rng))
        self.extras = used[len(taken):]
        return taken

    def free_tile(self, cells, taken, rng):
        """Somewhere for an enemy to start: away from the player and the others if there is room."""
        for gap, spread in ((8, 3), (6, 2), (4, 1), (0, 1)):
            options = [c for c in cells if c != self.player_cell
                       and math.dist(c, self.player_cell) >= gap
                       and all(math.dist(c, t) >= spread for t in taken)]
            if options:
                break
        return rng.choice(options)


class Tank:
    def __init__(self, x, y, ups=None, team=1, player=False, shape=0, boss=False, armour=None, mode="T"):
        self.x, self.y = x, y
        self.ups, self.team, self.player, self.shape, self.boss = dict(ups or {}), team, player, shape, boss
        n = self.ups.get

        self.plane, self.ship = mode == "P", mode == "S"
        self.train = mode == "R"
        self.player, self.boss = player, boss
        craft = CRAFT.get(mode, {"speed": 100, "bullet_speed": 100, "enemy_turn_degrees": 0})
        self.turn_rate = math.radians(craft["enemy_turn_degrees"])     # how fast enemies turn, or 0 for at once

        def total(name):
            """What every copy of an upgrade adds up to."""
            return n(name, 0) * limit(name, 1, mode)

        def percent(name, sign=1, number=1):
            """The same for a percentage, as something to multiply by. Percentages compound."""
            return (1 + sign * limit(name, number) / 100) ** n(name, 0)

        self.set_size(CFG["tank_size"] * CFG["tank_scale"] * (1.2 if boss else 1) * percent("smaller_tank", -1))
        self.full_size = self.size
        # for trains: see trains.py
        self.rail, self.cars = [(x, y, 0.0)], []     # the engine's path, and each carriage as (x, y, the way it faces)
        self.way, self.goal = (0, -1), None          # the way it is going, and the tile it will reach next
        self.turn = None                # the way the player has asked to turn
        self.halted = self.wait = 0.0   # how long it has been held up, and until it can turn round again
        self.arrived = self.set_off = False          # just out of a tunnel; has the player's train started?
        self.speed = CFG["tank_speed"] * percent("faster_tank") * craft["speed"] / 100
        self.bullet_speed = CFG["bullet_speed"] * percent("faster_shots") * craft["bullet_speed"] / 100
        self.reload = percent("quick_reload", -1)
        self.max_bullets = craft.get("max_bullets", CFG["max_bullets"]) + total("more_bullets") + total("bullet_hell")
        self.rubber = bool(n("rubber_bullets", 0))
        self.ghost = bool(n("ghost_bullets", 0))
        self.element = next((e for name, e in ELEMENTS.items() if n(name, 0)), None)
        self.arc = limit("lightning_bullet", 2) * TILE * percent("longer_arcs")
        self.bounces = total("bouncy_bullets") + total("rubber_bullets")
        self.max_bombs = (total("bombertank") or 1) + total("more_bombs")
        self.blast = CFG["bomb_blast_radius"] * percent("bigger_bombs", 1, 2)
        self.bomb_size = CFG["bomb_radius"] * percent("bigger_bombs")
        self.fuse = max(1.0, CFG["bomb_fuse"] - total("short_fuse"))
        self.walls_left = 1 + total("tank_engineering") if n("temporary_wall", 0) else 0
        self.big_left = limit("big_bullet", 1, mode) + total("many_grand_bullets") if n("big_bullet", 0) else 0
        self.afterimage_ready = bool(n("afterimage", 0))     # only used without a Shift ability
        self.decoys_left = 1 + total("extra_decoys") if n("decoy", 0) else 0
        self.portals_left = 2 * limit("portals") if n("portals", 0) else 0
        self.pushes_left = 1 + total("extra_fuel") if n("bulldozer", 0) else 0
        self.tunnels_left = 1 + total("extra_shovels") if n("tunnel", 0) else 0
        self.quakes_left = 1 if n("earthquake", 0) else 0
        self.flames_left = 1 if n("flamethrower", 0) else 0
        self.flame = 0.0                # seconds its Flamethrower still burns for
        self.scorched = {}              # tank -> when the flames can next hurt it
        self.frost_armour = 0           # from Frost Armor, and only for this level
        self.hardened = False           # whether it has had its Frost Armor this level
        self.rewinds_left = 1 if n("rewind", 0) else 0
        self.trail = deque()            # where it has been lately, for Rewind: (time, x, y)
        self.wall_push = 0.0            # how long it has pushed against a wall
        self.under = 0.0                # seconds left underground
        self.gate = None                # the portal it just came out of
        self.drift_time = self.slip_time = 0.0
        self.turn_from = None           # for Drift: the way it was going before it began to turn
        self.steady = self.still = 0.0
        self.last_heading = None
        self.throw = CFG["bomb_place_distance"] * percent("long_throw")
        self.rmb = self.shift = None
        self.maker = None               # the tank that placed it, for a decoy
        self.final = False              # is it the final boss?
        self.kind = None                # which boss it is, from bosses.json
        self.gust = (0.0, 0.0)          # how fast the wind is pushing it
        self.shown = 0.0                # seconds a cloud can't hide it for, after shooting
        self.cover = 0.0                # how hidden it looks, from 0 to 1
        self.special = 0.0              # seconds until a boss's or a Support's next move
        self.type = None                # which special type of enemy it is, from enemies.json
        self.turret_turn = 1.0          # how fast an enemy's gun turns, compared with normal
        self.sight = None               # for a Sniper: seconds until it fires, while its line shows
        self.ward = None                # the Support whose shield it has, which stops one hit
        self.charge = None              # for the Ram: [direction, seconds of warning left]
        self.asleep = False             # stands still and never shoots, for the tutorial
        self.post = False               # not a tank at all, but the base or command post of a level's goal
        self.quest = None               # the base, for an enemy that goes after it
        self.guard = None               # the command post, for an enemy that stays near it
        self.decoy = False              # a fake tank, which only stands there
        self.extra = False              # created by an upgrade or a challenge, so it has its own colour
        self.starter = False            # an extra tank that a challenge puts in the level from the start
        self.armour = total("tank_armor") if armour is None else armour
        self.hull = self.full_hull = float(SHIPS["hits"]) if self.ship else \
            1.0 + trains.carriages_of(self) if self.train else 1.0      # hits it takes, without armour
        self.spin = 0.0                 # seconds left in a whirlpool
        self.fling = None               # the point a whirlpool is throwing it to
        self.gunner = 0                 # which of an enemy ship's guns it is aiming with
        self.alive = True
        # shields
        self.shield_kind = "full" if n("full_shield", 0) else "front" if n("front_shield", 0) else None
        self.shield_ready = self.shield_kind is not None
        self.shield = None              # "front", "full" or "bubble" while raised
        self.shield_time = 0.0
        if n("tank_bubble", 0):
            self.shield, self.shield_time = "bubble", limit("tank_bubble")
        self.dash_ready = bool(n("dash", 0))
        self.dash_time = self.momentum_time = 0.0
        self.jumps_left = 1 + total("extra_springs") if n("jump", 0) else 0
        self.flight = None              # while jumping: (start, landing point, seconds so far, seconds in all)
        self.launch_at = 0.0            # when it can next use a jump pad
        self.slide = (0.0, 0.0)         # the player's own momentum on ice, where 1 is full speed
        self.grapple_ready = bool(n("grapple", 0))
        self.hook = None                # the point a grapple is pulling towards
        self.edge_push = 0.0            # how long it has pushed against the level's edge
        self.stun = 0.0
        self.oil_at = (x, y)            # where it last left oil
        self.boost = 1.0                # from Power Up
        self.power_ready = bool(n("power_up", 0))
        self.protect = 0.0
        self.heading = self.aim = -math.pi / 2
        self.vx = self.vy = 0.0
        self.moving = False
        self.cooldown = 0.0
        # AI state
        self.shoot_style = self.move_style = None
        self.path, self.patrol = [], []
        self.wander = self.stuck = self.repath = self.think_bank = 0.0
        self.anchor = x, y              # where it was when it last got anywhere, to notice being stuck
        self.bank_angle = self.seen = None
        self.bank_search = None         # (offset, next direction) while looking for a bank shot
        self.breach = None              # a temporary wall tile to shoot when nothing else can be hit
        self.look = 0.0
        self.bumped, self.avoid = None, 0.0

    def set_size(self, size):
        """Tanks and planes are treated as round. Ships are long and thin, and turn with their heading."""
        self.size, self.r = size, size / 2
        self.span = self.r * (SHIPS["length"] / 100 if self.ship else 1)     # from the middle to the bow
        self.girth = self.r * (SHIPS["width"] / 100 if self.ship else 1)     # from the middle to the side
        self.half = min(self.span, TILE / 2 - 2)        # so a big tank still fits down a corridor

    def box(self):
        """Half the width and height of the space it takes up when moving."""
        if not self.ship:
            return self.half, self.half
        x, y = abs(math.cos(self.heading)), abs(math.sin(self.heading))
        return min(self.half, x * self.half + y * self.girth), min(self.half, y * self.half + x * self.girth)

    def reach(self, angle):
        """How far it extends in a direction, for keeping apart from others."""
        if not self.ship:
            return self.half
        turn = angle - self.heading
        return abs(math.cos(turn)) * self.half + abs(math.sin(turn)) * self.girth

    def gap_to(self, x, y):
        """The distance from its middle, or for a ship or train from the nearest point along its length."""
        if self.cars:
            return min(math.hypot(x - px, y - py) for px, py in self.parts())
        if self.ship:
            dx, dy = math.cos(self.heading), math.sin(self.heading)
            keel = self.span - self.girth
            along = max(-keel, min(keel, (x - self.x) * dx + (y - self.y) * dy))
            return math.hypot(x - self.x - dx * along, y - self.y - dy * along)
        return math.hypot(x - self.x, y - self.y)

    def parts(self):
        """The points it is made of: its middle, and each of a train's carriages."""
        return [(self.x, self.y), *((x, y) for x, y, _ in self.cars)]

    def nearest_part(self, x, y):
        return min(self.parts(), key=lambda p: math.hypot(p[0] - x, p[1] - y)) if self.cars else (self.x, self.y)

    @property
    def layered(self):
        """Does it take several hits even without armour?"""
        return self.ship or self.train

    @property
    def craft(self):
        return "train" if self.train else "ship" if self.ship else "plane" if self.plane else "tank"

    @property
    def hits_left(self):
        return self.armour + self.frost_armour + math.ceil(self.hull)

    @property
    def rmb_now(self):
        """What its alternate shot does. Flamethrower replaces bombs until it has burnt out."""
        flames = self.rmb == "bomb" and self.element == "fire" and (self.flames_left or self.flame > 0)
        return "flame" if flames else self.rmb

    @property
    def warded(self):
        """Shielded by a Support that is still there."""
        return self.ward is not None and self.ward.alive

    @property
    def swept(self):
        """Caught in a whirlpool, or being thrown out of one."""
        return self.spin > 0 or self.fling is not None

    @property
    def helpless(self):
        """In the air, underground, stunned or in a whirlpool, so it cannot act."""
        return self.away or self.stun > 0 or self.swept

    @property
    def away(self):
        """In the air or underground, so nothing on the ground can touch it."""
        return self.flight is not None or self.under > 0

    @property
    def height(self):
        """0 on the ground, 1 at the top of a jump."""
        return math.sin(math.pi * min(1, self.flight[2] / self.flight[3])) if self.flight else 0.0


class Bullet:
    def __init__(self, owner, x, y, angle, big=False):
        self.owner, self.x, self.y, self.big = owner, x, y, big
        speed = owner.bullet_speed * owner.boost * (limit("big_bullet", 2) / 100 if big else 1)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.r = CFG["bullet_radius"] * (limit("big_bullet", 3) / 100 if big else 1)
        self.bounces = (limit("bouncy_big_bullets") if owner.ups.get("bouncy_big_bullets") else 0) if big else owner.bounces
        self.rubber = owner.rubber and not big
        self.ghost = owner.ghost and not big
        n = owner.ups.get
        self.element = owner.element if not big or n("elemental_shells") else None
        self.smash = limit("wrecking_ball") if big and n("wrecking_ball") else 0      # walls it can still destroy
        self.shard = False             # from Shrapnel, so not one of its owner's limited bullets
        self.salvaged = False          # each Big Bullet can only be won back once
        self.hit = set()               # tanks it has already hit and gone through, or burst on
        self.pierce = self.strikes = 0  # armour a Fire Bullet can go through, bullets a Lightning Bullet can destroy
        if self.element == "fire":
            self.pierce = limit("fire_bullet") + n("melting_point", 0) * limit("melting_point")
        elif self.element == "lightning":
            self.strikes = limit("lightning_bullet") + n("forked_lightning", 0) * limit("forked_lightning")
        self.counted = False           # as a hit, so going through armour is not two hits
        self.frost_at = None           # where it last left frost
        self.gate = None               # the portal it just came out of
        self.hops = self.springs = 0   # portals and Bounce Pads used
        self.near = set()              # tanks it is about to pass closely, for Slipstream
        self.closest = {}              # for Fiery Aura: tank -> how close it has come
        self.singed = set()            # tanks it has hurt, by hitting them or with Fiery Aura
        self.given = None              # the tank that got Frost Armor from it
        self.origin = (owner.x, owner.y)
        self.twins = [self]            # every bullet fired with it, which count as one shot
        self.bounced = False
        self.age = 0.0
        self.alive = True

    @property
    def limited(self):
        """Does it count towards how many bullets its owner can have?"""
        return not (self.big or self.shard or self.rubber and self.bounced)


class Bomb:
    def __init__(self, owner, x, y):
        self.owner, self.x, self.y = owner, x, y
        self.timer, self.blast, self.r = owner.fuse, owner.blast, owner.bomb_size
        self.arming = None             # for a mine: seconds until it is ready
        self.barrel = False            # an explosive barrel going off
        self.careful = False           # an Explosive Decoy, which only hurts the other side


class Slide:
    """A wall being pushed by a Bulldozer. It holds its tile as an unbreakable temporary wall on the way."""

    def __init__(self, cell, way, kind, pad, owner):
        self.cell, self.way, self.owner = cell, way, owner
        self.kind, self.pad = kind, pad        # "wall", or what the temporary wall was; whose Bounce Pad it is
        self.part = 0.0                        # how far it is towards the next tile

    @property
    def place(self):
        """Its column and row, with fractions while it moves."""
        return self.cell[0] + self.way[0] * self.part, self.cell[1] + self.way[1] * self.part


class Combat:
    """One attempt at a level. `events` collects things to play sounds or effects for."""

    def __init__(self, level, run, seed=None):
        self.level, self.run = level, run
        self.mode = run.mode                     # everyone is in the same kind of craft
        self.planes, self.ships = self.mode == "P", self.mode == "S"
        self.trains = self.mode == "R"
        self.grid = level.grid.copy()
        self.terrain = terrain.lay(level, self.mode)        # kind -> tiles
        self.themes, self.looks = terrain.themes(level.categories, self.mode), terrain.looks(self.mode)
        self.sky = terrain.lay_sky(level, self.terrain) if self.planes else {"wind": {}, "clouds": set()}
        # what tanks and planes are affected by; self.terrain is everything there is to draw
        ignored = PLANES["ignores"] if self.planes else ("ice",) if self.ships else ()
        self.felt = {kind: set() if kind in ignored else set(cells) for kind, cells in self.terrain.items()}
        self.frozen = {}               # Freezing Temperatures: tile -> seconds until it melts
        self.thawed = set()            # water that was frozen and has melted
        self.grid.water = self.felt["water"] | level.grid.water         # a base or command post blocks tanks too
        if self.ships:
            self.grid.ice = {c: [0, 0.0] for c in self.terrain["ice"]}
            self.grid.pools = set(self.terrain["launchers"])
        self.tunnels = {}                                   # in the Trains mode: each -> its other end
        if self.trains:
            self.tunnels = terrain.link_tunnels(level, self.terrain["launchers"])
            self.grid.pools, self.felt["launchers"] = set(self.tunnels), set()
        self.barrels = set(self.terrain["barrels"])
        self.barrel_kind = "sea_mines" if self.ships else "fuel_wagons" if self.trains else "barrels"
        self.grid.temp.update(dict.fromkeys(self.barrels, False))     # they stop things as a temporary wall does
        self.rng = random.Random(seed)
        self.bullets, self.bombs, self.events, self.scraps = [], [], [], []
        self.oil = []                  # [x, y, team that left it, seconds left]
        self.frost = {}                # (column, row, team that left it) -> [seconds left, speed, slows reloading]
        self.zaps = []                 # lightning to draw: [start, end, unused, seconds left]
        self.waves = []                # rings to draw: [x, y, radius, seconds left]
        self.slides = []               # walls being pushed
        self.fires = []                # left by the final Mortar: [x, y, radius, seconds left, who it belongs to]
        self.shells = []               # from a Mortar, on their way down
        self.portals = []              # every portal in order; each pair is linked
        self.links = {}                # portal -> the one it leads to
        self.pads = {}                 # wall tile -> team whose bullets bounce off it for free
        self.pointer = None            # where the player is pointing
        self.wish = (0, 0)             # the way the player is trying to move
        self.controls = "slip"         # how the player's plane is flown: see steer_plane
        self.side = 0                  # Side-slip: -1 to slide left, 1 for right
        self.killer = None             # (who destroyed the player or the base, with what)
        self.time = 0.0
        self.routes = 3                 # how many enemies may still choose somewhere to go this step
        self.start_gold = run.gold
        self.stats = {"lmb": 0, "rmb": 0, "wasd": False, "shots": 0, "hits": 0, "deflected": 0,
                      "bank": False, "friendly": False, "close": False, "long": False, "bombed": False, "scraps": 0.0, "bounty": 0}
        px, py = centre(level.player_cell)
        self.player = self.make_tank(px, py, run.owned, team=0, player=True)
        if self.player.layered:
            self.player.hull = max(0.5, self.player.full_hull - run.hull_lost)
        self.player.rmb, self.player.shift = run.rmb, run.shift
        self.player.element = run.element or self.player.element
        self.tanks_all = [self.player]
        self.enemies, self.originals = [], []
        for cell, shape, boss, ups in level.enemies:
            t = self.make_tank(*centre(cell), ups, shape=shape, boss=boss)
            if boss:
                bosses.prepare(t, level, self.rng)
            self.setup_ai(t, self.rng.choice(("direct", "lead", "middle")),
                          self.rng.choice(("chase", "random", "patrol")))
            if shape in level.types and not boss:
                enemy_types.prepare(t, level.types[shape])
            alt = [n for n, k in (("wall", "temporary_wall"), ("big", "big_bullet")) if ups.get(k)]
            if ups.get("bombertank"):
                t.rmb = self.rng.choice(alt) if alt else "bomb"
            self.enemies.append(t)
            self.originals.append(t)
            self.tanks_all.append(t)
            for _ in range(ups.get("friendly", 0) * limit("friendly")):
                self.spawn(t, {"friend": True, "better": ups.get("better_friendlies")})
        self.starters = [self.spawn(self.originals[-1], {}, cell=cell) for cell in level.extras]
        for t in self.starters:
            t.starter = True
        self.friend_links = []
        for record in run.friendlies:
            t = self.spawn(self.player, {"friend": True, "better": run.count("better_friendlies")}, record["armour"])
            self.friend_links.append((t, record))
        if self.trains:
            trains.couple(self)
        self.set_goal(level)
        self.marked = None             # the Bounty target, until the first enemy falls
        if run.count("bounty") and level.key not in run.beaten:
            self.marked = self.rng.choice(self.originals)
        pick = random.Random(level.key)          # the same walls in the preview and in every attempt
        for t in self.tanks_all:
            if t.ups.get("bounce_pads"):
                plain = sorted(self.grid.walls - set(self.pads))
                for c in pick.sample(plain, min(len(plain), limit("bounce_pads"))):
                    self.pads[c] = t.team

    def set_goal(self, level):
        """Place whatever the level's goal needs. Without one, every enemy must be destroyed."""
        self.goal, self.post, self.gears = level.goal, None, []
        self.goal_amount = goals.amount(self.goal, level.position) if self.goal else 0
        if self.goal == "collect":
            cells = [(x, y) for x in range(self.grid.w) for y in range(self.grid.h) if self.grid.is_open((x, y))
                     and (x, y) not in self.grid.ice and (x, y) not in self.felt["launchers"]]
            pick = random.Random(f"gears {level.key!r}")         # the same places in every attempt
            self.gears = [centre(c) for c in goals.spread(cells, self.goal_amount, level.player_cell, pick)]
            self.goal_amount = len(self.gears)
        elif level.post:
            ours = self.goal == "protect"
            self.post = Tank(*centre(level.post), team=0 if ours else 1)
            self.post.post = self.post.asleep = True
            self.post.set_size(TILE * 0.9)
            self.post.hull = self.post.full_hull = float(
                goals.base_hits(level.position, self.mode) if ours else self.goal_amount)
            self.tanks_all.append(self.post)
            for t in enemy_types.volunteers(self.originals, self.goal):
                t.path, t.patrol = [], []
                if ours:
                    t.quest, t.move_style = self.post, "chase"
                else:
                    t.guard, t.move_style = self.post, "random"
        for t in self.originals:
            if t.move_style == "patrol" and (self.goal == "survive" or self.goal == "protect" and not self.watch_base(t)):
                t.path, t.patrol, t.move_style = [], [], self.rng.choice(("chase", "random"))

    def watch_base(self, t):
        """Give it a patrol that ends where it can see the base. It always reaches the ends, but may cut corners between
        them. Returns whether there was one."""
        here = cell_of(t.x, t.y)
        cells = [(x, y) for x in range(self.grid.w) for y in range(self.grid.h)
                 if self.grid.is_open((x, y)) and (x, y) != here]
        self.rng.shuffle(cells)
        cells.sort(key=lambda c: math.dist(c, here) < 4)         # short patrols only if there is nothing else
        for goal in cells:
            if self.grid.line_clear(centre(goal), (self.post.x, self.post.y), CFG["bullet_radius"]):
                route = self.grid.search(here, lambda c: c == goal)
                if route:
                    t.patrol, t.path = route, list(route)
                    return True
        return False

    def make_tank(self, *details, **more):
        return Tank(*details, mode=self.mode, **more)

    def setup_ai(self, t, shoot, move):
        t.shoot_style, t.move_style = shoot, move
        t.cooldown = CFG["enemy_start_delay"] + self.rng.random()
        t.aim = t.heading = math.atan2(self.player.y - t.y, self.player.x - t.x) + self.rng.uniform(-1.5, 1.5)
        if move == "patrol":
            here = cell_of(t.x, t.y)
            options = [(x, y) for x in range(self.grid.w) for y in range(self.grid.h)
                       if self.grid.is_open((x, y)) and math.dist((x, y), here) >= 4]
            if options:
                goal = self.rng.choice(options)
                t.patrol = self.grid.search(here, lambda c: c == goal)
                t.path = list(t.patrol)

    def spawn(self, parent, extra, armour=0, cell=None):
        """A basic tank created by Friendly or Splitting, next to its parent, or by a challenge, at `cell`."""
        used = {cell_of(*part) for t in self.tanks_all if t.alive for part in t.parts()}
        here = cell or cell_of(parent.x, parent.y)
        path = self.grid.search(here, lambda c: c not in used and (c == cell or c not in self.grid.ice))
        x, y = centre(path[-1]) if path else (parent.x, parent.y)
        ups = {"faster_shots": 1, "faster_tank": 1} if extra.get("better") else {}
        if extra.get("better") and parent.team == 1:
            armour = limit("tank_armor")
        t = self.make_tank(x, y, ups, team=parent.team, shape=parent.shape, armour=armour)
        t.extra = True
        if t.train:
            t.hull = t.full_hull = 1.0 + (trains.TRAINS["friendly_carriages"] if extra.get("friend") else 0)
        self.setup_ai(t, "random_target", "random")
        t.protect = 0.6
        self.tanks_all.append(t)
        if t.team == 1:
            self.enemies.append(t)
        return t

    @property
    def tanks(self):
        return [t for t in self.tanks_all if t.alive]

    def foes(self, tank):
        return [t for t in self.tanks if t.team != tank.team and t.under <= 0]

    def visible_foes(self, tank):
        return [t for t in self.foes(tank) if not self.hidden(t)]

    def hidden(self, tank):
        """In a cloud, with nobody from the other side near enough to see it."""
        return (cell_of(tank.x, tank.y) in self.sky["clouds"] and tank.shown <= 0 and not tank.flight
                and all(dist(t, tank) > terrain.limit("clouds") * TILE for t in self.foes(tank) if not t.post))

    @property
    def result(self):
        if not self.player.alive or self.goal == "protect" and not self.post.alive:
            return "lost"
        if self.goal == "destroy":
            done = not self.post.alive
        elif self.goal == "collect":
            done = not self.gears
        else:
            done = self.goal and self.time >= self.goal_amount or not any(e.alive for e in self.enemies)
        return "won" if done else None

    def achievements(self):
        s = self.stats
        quick, more = ACHIEVEMENT_BY_NAME.get("speedrun", {}).get("limits", (0, 0))
        checks = {
            "sniper": s["lmb"] and s["shots"] and s["hits"] >= s["shots"],
            "main_fire_only": s["lmb"] and not s["rmb"],
            "alternate_fire_only": s["rmb"] and not s["lmb"],
            "passive": not s["lmb"] and not s["rmb"],
            "broken_down": not s["wasd"],
            "speedrun": self.time < quick + more * self.level.position,
            "bank_shot_artist": s["bank"],
            "deflector": s["deflected"] >= 3,
            "friendly_enemy_fire": s["friendly"],
            "demolition_expert": s["bombed"],
            "very_close_quarters": s["close"],
            "long_range": s["long"],
        }
        return [name for name, ok in checks.items() if ok]

    # ---- actions ----
    def muzzle(self, tank, extra=8):
        reach = tank.r + extra
        return tank.x + math.cos(tank.aim) * reach, tank.y + math.sin(tank.aim) * reach

    def guns(self, tank):
        """Where its shots come from: the middle, or a ship's back and front guns."""
        if not tank.ship:
            return [(tank.x, tank.y)]
        along = min(tank.r * 0.9, TILE / 2 - 4)
        dx, dy = math.cos(tank.heading) * along, math.sin(tank.heading) * along
        return [(tank.x - dx, tank.y - dy), (tank.x + dx, tank.y + dy)]

    def gun_point(self, tank):
        """Where an enemy aims from. A ship lines up one gun at a time, as its two shots could pass either side."""
        return self.guns(tank)[tank.gunner]

    def loaded(self, tank):
        """Could it shoot normal bullets now, from every gun?"""
        return tank.cooldown <= 0 and sum(
            b.owner is tank and b.limited for b in self.bullets) <= tank.max_bullets - len(self.guns(tank))

    def fire(self, tank, big=False):
        """Shoot every gun at once. Ships have two, and need enough bullets left for both."""
        if not tank.alive or tank.helpless or tank.cooldown > 0:
            return False
        guns = self.guns(tank)
        if big:
            if tank.big_left < len(guns):
                return False
        elif not self.loaded(tank):
            return False
        base = CFG["player_fire_delay"] if tank.player else self.rng.uniform(*CFG["enemy_fire_delay"])
        tank.cooldown = base * tank.reload
        if tank.shield != "bubble":
            tank.shield = None           # shooting drops the shields raised with Space
        tank.shown = terrain.limit("clouds", 2)
        if big:
            tank.big_left -= len(guns)
        faster = 1 + limit("drift", 2) / 100 if tank.drift_time > 0 else 1
        tank.drift_time = 0.0
        if tank.player:
            self.stats["shots"] += 1
        reach, volley = (tank.girth if tank.ship else tank.r) + 8, []
        for gx, gy in guns:
            x, y = gx + math.cos(tank.aim) * reach, gy + math.sin(tank.aim) * reach
            b = Bullet(tank, x, y, tank.aim, big)
            b.vx, b.vy = b.vx * faster, b.vy * faster
            if not self.grid.line_clear((gx, gy), (x, y), ghost=b.ghost):
                if not b.bounces and not b.smash:        # barrel is against a wall
                    self.hit_wall(b, cell_of(x, y))
                    self.events.append(("hit", gx, gy))
                    continue
                b.x, b.y = gx, gy        # start inside the barrel so it can bounce or break through
            volley.append(b)
        self.events.append(("shoot", *self.muzzle(tank)))
        for b in volley:
            b.twins = volley
        self.bullets += volley
        if tank.ship and not tank.player:
            tank.gunner = self.rng.randrange(2)
        return True

    def drop_bomb(self, tank):
        if not tank.alive or tank.helpless:
            return False
        placed = [b for b in self.bombs if b.owner is tank and b.arming is None and not b.barrel]
        if len(placed) >= tank.max_bombs:
            if tank.ups.get("remote_detonator"):
                placed[0].timer = 0
                return True
            return False
        tx, ty = self.muzzle(tank, tank.throw)
        x, y = tank.x, tank.y
        steps = int(math.dist((x, y), (tx, ty)) / 4) + 1
        for i in range(1, steps + 1):    # stop just short of any wall in the way
            nx, ny = tank.x + (tx - tank.x) * i / steps, tank.y + (ty - tank.y) * i / steps
            if self.grid.solid_at(nx, ny):
                break
            x, y = nx, ny
        self.bombs.append(Bomb(tank, x, y))
        self.events.append(("place", x, y))
        return True

    def cells_ahead(self, tank):
        """Every tile the tank's aim passes through, in order, up to the edge of the level."""
        (x, y), dx, dy = cell_of(tank.x, tank.y), math.cos(tank.aim), math.sin(tank.aim)
        sx, sy = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
        # how far along the aim the next tile boundary is, sideways and up or down
        to_x = ((x + (sx > 0)) * TILE - tank.x) / dx if abs(dx) > 1e-9 else math.inf
        to_y = ((y + (sy > 0)) * TILE - tank.y) / dy if abs(dy) > 1e-9 else math.inf
        while True:
            if to_x < to_y:
                x, to_x = x + sx, to_x + TILE / abs(dx)
            else:
                y, to_y = y + sy, to_y + TILE / abs(dy)
            if not self.grid.inside((x, y)):
                return
            yield x, y

    def wall_line(self, tank):
        """Tiles for a temporary wall: from the tank to the first wall, tank, bomb or edge, up to the limit."""
        def touches(c, x, y, half):
            left, top = c[0] * TILE, c[1] * TILE
            return left - half - 1 < x < left + TILE + half + 1 and top - half - 1 < y < top + TILE + half + 1

        others = [(x, y, t.half) for t, x, y in self.footprints() if t is not tank and t.under <= 0]
        others += [(b.x, b.y, b.r) for b in self.bombs]
        line = []
        for c in self.cells_ahead(tank):
            if not self.grid.is_open(c) or c in self.grid.ice or centre(c) in self.portals or any(touches(c, *o) for o in others):
                break
            if not touches(c, tank.x, tank.y, tank.half):     # start clear of the tank itself
                line.append(c)
                if len(line) >= limit("temporary_wall"):
                    break
        return line

    def cut_off(self, line):
        """Would a wall that bullets cannot break leave an enemy the player can never reach?"""
        grid = self.grid.copy()
        grid.temp = {c: True for c, city in self.grid.temp.items() if city} | dict.fromkeys(line, True)
        at = {t: cell_of(x, y) for t, x, y in self.footprints()}
        seen, stack = {at[self.player]}, [at[self.player]]
        while stack:
            for n in grid.neighbours(stack.pop()):
                if n not in seen:
                    seen.add(n)
                    stack.append(n)
        if any(cell_of(*gear) not in seen for gear in self.gears):
            return True
        if self.goal == "destroy" and not seen & set(grid.neighbours(self.level.post)):
            return True
        return any(e.alive and at[e] not in seen for e in self.enemies)

    def footprints(self):
        """Every tank with the ground it takes up. For a jumping tank, that is where it will land."""
        found = [(t, x, y) for t in self.tanks for x, y, _ in t.cars]
        return found + [(t, *(t.flight[1] if t.flight else (t.x, t.y))) for t in self.tanks]

    def build_wall(self, tank):
        if not tank.alive or tank.helpless or tank.walls_left <= 0:
            return False
        line, city = self.wall_line(tank), bool(tank.ups.get("city_builder"))
        while city and line and self.cut_off(line):
            line.pop()                   # leave a gap at the far end
        if not line:
            return False
        for c in line:
            self.grid.temp[c] = city
        tank.walls_left -= 1
        tank.shield = None
        self.events.append(("place", *centre(line[0])))
        return True

    def place_decoy(self, tank):
        if not tank.alive or tank.helpless or tank.decoys_left <= 0:
            return False
        fake = self.make_tank(tank.x, tank.y, team=tank.team)
        for part in (1, 1.5, 0.5):       # one tile ahead if there is room
            spot = centre(cell_of(*self.muzzle(tank, TILE * part)))
            if self.has_room(fake, *spot):
                break
        else:
            return False
        tank.decoys_left -= 1
        self.make_decoy(tank, *spot)
        return True

    def make_decoy(self, tank, x, y):
        armour = tank.ups.get("tough_decoy", 0) * limit("tough_decoy")
        fake = self.make_tank(x, y, team=tank.team, armour=armour)
        fake.set_size(tank.size)         # it looks just like its maker
        if fake.train:
            fake.hull = fake.full_hull = 1.0
        fake.speed *= limit("wandering_decoy") / 100
        fake.max_bullets = limit("armed_decoy", 1, self.mode)
        self.setup_ai(fake, "direct", "random")
        fake.decoy, fake.maker, fake.aim, fake.heading = True, tank, tank.aim, tank.heading
        self.tanks_all.append(fake)
        self.events.append(("place", x, y))

    # ---- portals ----
    def place_portal(self, tank):
        """On the tile being pointed at, or as near to it as walls and the range allow."""
        if not tank.alive or tank.helpless or tank.portals_left <= 0:
            return False
        wanted = math.dist(self.pointer, (tank.x, tank.y)) if tank.player and self.pointer else math.inf
        spot = None
        for i, c in enumerate(self.cells_ahead(tank)):
            far = dist_to(tank, centre(c)) > wanted + TILE / 2
            if i >= limit("portals", 2) or not self.grid.is_open(c) or c in self.grid.ice or (spot and far):
                break
            if centre(c) not in self.portals:
                spot = centre(c)
        if not spot:
            return False
        tank.portals_left -= 1
        self.portals.append(spot)
        if len(self.portals) % 2 == 0:
            a, b = self.portals[-2:]
            self.links[a], self.links[b] = b, a
            for t in self.tanks:         # anything already standing on one stays there
                t.gate = next((p for p in (a, b) if dist_to(t, p) <= PORTAL_RADIUS), t.gate)
        self.events.append(("place", *spot))
        return True

    def portal_at(self, thing):
        """The portal a tank or bullet has just entered, or None. It must leave one before using it again."""
        if thing.gate and dist_to(thing, thing.gate) > PORTAL_RADIUS * 1.5:
            thing.gate = None
        return next((p for p in self.links if p != thing.gate and dist_to(thing, p) <= PORTAL_RADIUS), None)

    def use_portals(self):
        for t in self.tanks:
            here = None if t.away else self.portal_at(t)
            if here and self.has_room(t, *self.links[here]):
                t.x, t.y = t.gate = t.oil_at = self.links[here]
                if t.train:
                    trains.follow(t)     # its carriages come through after it
                t.path, t.hook = [], None
                self.events.append(("jump", t.x, t.y))
        for b in self.bullets:
            here = self.portal_at(b) if b.hops < limit("portals", 3) else None
            if here:                     # out of the other one, still going the same way
                there = self.links[here]
                b.x, b.y = b.x + there[0] - here[0], b.y + there[1] - here[1]
                b.gate, b.hops = there, b.hops + 1

    def sight(self, gun=0):
        """The path the player's next bullet would take, for the Laser Sight."""
        p = self.player
        pads = {c for c, team in self.pads.items() if team == p.team}
        return self.grid.trace(*self.guns(p)[gun], p.aim, p.bounces, p.ghost, pads=pads, links=self.links)

    # ---- pushing walls ----
    def push(self, tank, dx, dy, dt):
        """Bulldozer: driving straight into a wall for a moment pushes it."""
        way = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
        steered = tank.plane and tank.player     # rarely exactly straight, so within 30 degrees will do
        if steered:
            way = round(dx / math.hypot(dx, dy)), round(dy / math.hypot(dx, dy))
        c = cell_of(tank.x + way[0] * (tank.half + 4), tank.y + way[1] * (tank.half + 4))
        if tank.pushes_left <= 0 or (tank.moving and not steered) or 0 not in way or not self.can_push(c, way):
            tank.wall_push = 0.0
            return
        tank.wall_push += dt
        if tank.wall_push >= limit("bulldozer", 2):
            self.shove(tank, c, way)

    def can_push(self, c, way):
        return ((c in self.grid.walls or c in self.grid.temp) and c not in self.barrels and all(s.cell != c for s in self.slides)
                and self.can_slide_to((c[0] + way[0], c[1] + way[1])))

    def can_slide_to(self, c):
        (x, y), reach = centre(c), TILE / 2
        return (self.grid.is_open(c) and (x, y) not in self.portals
                and not any(abs(b.x - x) < reach + b.r and abs(b.y - y) < reach + b.r for b in self.bombs))

    def shove(self, tank, c, way):
        tank.pushes_left -= 1
        tank.wall_push = 0.0
        kind = "wall" if c in self.grid.walls else self.grid.temp[c]
        self.slides.append(Slide(c, way, kind, self.pads.pop(c, None), tank))
        self.grid.walls.discard(c)
        self.grid.temp[c] = True
        self.events.append(("slam", *centre(c)))

    def update_slides(self, dt):
        def touching(place, x, y, half):
            wx, wy = centre(place)
            return max(abs(x - wx), abs(y - wy)) < TILE / 2 + half - 1e-6

        for s in list(self.slides):
            if s.cell not in self.grid.temp:          # blown up on the way
                self.slides.remove(s)
                continue
            goal = s.cell[0] + s.way[0], s.cell[1] + s.way[1]
            if not self.can_slide_to(goal):
                self.settle_wall(s)
                continue
            s.part = min(1.0, s.part + limit("bulldozer") * dt)
            blocked = False
            for t in self.tanks:
                if t.away or t is s.owner or not touching(s.place, t.x, t.y, t.half):
                    continue
                if t.shield:             # like a bomb, it breaks the shield instead
                    t.shield = None
                else:
                    self.damage(t, s.owner, cause="wall")
                blocked = blocked or t.alive and touching(s.place, t.x, t.y, t.half)
            if s.part >= 1 and any(t.under <= 0 and touching(goal, x, y, t.half) for t, x, y in self.footprints()):
                blocked = True
            if blocked:
                self.settle_wall(s)
            elif s.part >= 1:
                del self.grid.temp[s.cell]
                self.grid.temp[goal] = True
                s.cell, s.part = goal, 0.0

    def settle_wall(self, s):
        """Turn a pushed wall back into a normal one, unless it would cut off part of the level."""
        self.slides.remove(s)
        del self.grid.temp[s.cell]
        before = self.grid.pieces()
        if s.kind == "wall":
            self.grid.walls.add(s.cell)
        else:
            self.grid.temp[s.cell] = s.kind
        if self.grid.pieces() > before or centre(s.cell) in self.gears:
            self.grid.walls.discard(s.cell)
            self.grid.temp.pop(s.cell, None)
            self.events.append(("crumble", *centre(s.cell)))
            return
        if s.pad is not None:
            self.pads[s.cell] = s.pad
        self.events.append(("hit", *centre(s.cell)))

    def ram(self, tank):
        """An enemy with a Bulldozer pushes a wall when a target is straight behind it."""
        here = cell_of(tank.x, tank.y)
        if dist_to(tank, centre(here)) > 6:
            return
        where = {cell_of(t.x, t.y): t for t in self.tanks if not t.away and t is not tank}
        for way in DIRS:
            c = here[0] + way[0], here[1] + way[1]
            if not self.can_push(c, way):
                continue
            ahead = c[0] + way[0], c[1] + way[1]
            while self.grid.is_open(ahead) and ahead not in where:
                ahead = ahead[0] + way[0], ahead[1] + way[1]
            if ahead in where and where[ahead].team != tank.team:
                self.shove(tank, c, way)
                return

    def quake(self, tank, attacker):
        """Earthquake: crumble the walls around a destroyed enemy, saved for one that has some."""
        reach = limit("earthquake") * TILE
        near = [c for c in [*self.grid.walls, *self.grid.temp] if dist_to(tank, centre(c)) <= reach + 1e-6]
        if not near:
            return
        attacker.quakes_left -= 1
        for c in near:
            self.grid.walls.discard(c)
            self.grid.temp.pop(c, None)
            self.events.append(("crumble", *centre(c)))
        self.waves.append([tank.x, tank.y, reach, 0.3])
        self.events.append(("slam", tank.x, tank.y))

    def alternate(self, tank):
        if tank.rmb_now == "flame":
            return self.light(tank)
        if tank.rmb == "bomb":
            return self.drop_bomb(tank)
        if tank.rmb == "wall":
            return self.build_wall(tank)
        if tank.rmb == "big":
            return self.fire(tank, big=True)
        if tank.rmb == "decoy":
            return self.place_decoy(tank)
        if tank.rmb == "portal":
            return self.place_portal(tank)
        return False

    def use_shift(self, tank):
        """Whatever the player has chosen for the Shift key."""
        if tank.under > 0:               # come up early, where there is room
            return self.has_room(tank, tank.x, tank.y) and self.surface(tank)
        start = tank.x, tank.y
        if not tank.shift and tank.afterimage_ready:         # Afterimage works on its own, once a round
            used = tank.alive and not tank.helpless
            tank.afterimage_ready = not used
        else:
            used = self.shift_effect(tank)
        if used and tank.ups.get("afterimage"):
            self.make_decoy(tank, *start)
        return used

    def shift_effect(self, tank):
        if tank.shift == "jump":
            used = self.jump(tank, *(self.wish if any(self.wish) else
                                     (math.cos(tank.heading), math.sin(tank.heading))))
        elif tank.shift == "grapple":
            used = self.grapple(tank)
        elif tank.shift == "tunnel":
            used = self.tunnel(tank)
        else:
            return self.dash(tank)
        if used:
            self.stats["wasd"] = True    # it moved, so no Broken Down
        return used

    def raise_shield(self, tank):
        if not tank.alive or tank.helpless or not tank.shield_ready or tank.shield:
            return False
        tank.shield, tank.shield_time, tank.shield_ready = tank.shield_kind, limit(tank.shield_kind + "_shield"), False
        self.events.append(("click", tank.x, tank.y))
        return True

    def dash(self, tank):
        if not tank.alive or tank.helpless or not tank.dash_ready:
            return False
        tank.dash_ready = False
        tank.dash_time = limit("dash", 2) + tank.ups.get("longer_dash", 0) * limit("longer_dash")
        return True

    def tunnel(self, tank):
        if not tank.alive or tank.helpless or tank.hook or tank.tunnels_left <= 0:
            return False
        tank.tunnels_left -= 1
        tank.under, tank.shield = limit("tunnel"), None
        self.events.append(("slam", tank.x, tank.y))
        return True

    def surface(self, tank):
        """Come up here, or at the nearest tile with room when there is a wall or tank above."""
        spots = [(tank.x, tank.y)] + sorted(
            (centre((x, y)) for x in range(self.grid.w) for y in range(self.grid.h)), key=lambda p: dist_to(tank, p))
        spot = next((p for p in spots if self.has_room(tank, *p)), None)
        if not spot:
            tank.under = 0.1             # nowhere at all, so try again in a moment
            return False
        tank.x, tank.y = tank.oil_at = spot
        tank.under = 0.0
        if tank.train:
            trains.restart(tank)
        self.events.append(("jump", *spot))
        return True

    def rewind(self, tank):
        """Back to where it was a few seconds ago, or the next place on its trail that has room."""
        spots = [(x, y) for _, x, y in tank.trail] + sorted(
            (centre((x, y)) for x in range(self.grid.w) for y in range(self.grid.h)), key=lambda p: dist_to(tank, p))
        spot = next((p for p in spots if self.has_room(tank, *p)), None)
        if not spot:
            return False
        tank.rewinds_left -= 1
        for x, y in ((tank.x, tank.y), spot):
            self.waves.append([x, y, TILE, 0.3])
        self.events.append(("rewind", *spot))
        tank.x, tank.y = tank.oil_at = spot
        tank.hull, tank.protect, tank.stun, tank.hook = 1.0, limit("rewind", 2), 0.0, None
        tank.spin, tank.fling = 0.0, None
        tank.trail.clear()
        if tank.train:
            trains.restart(tank)
        return True

    def has_room(self, tank, x, y):
        return cell_of(x, y) not in self.grid.pools and self.grid.box_free(x, y, tank.half) and all(
            o is tank or o.under > 0 or math.hypot(x - ox, y - oy) >= tank.half + o.half for o, ox, oy in self.footprints())

    def landing(self, tank, dx, dy, tiles=None):
        """Where a jump that way comes down: the full distance, or the nearest place short of it."""
        length = math.hypot(dx, dy)
        for part in range(8, 1, -1):
            reach = (tiles or limit("jump")) * TILE * part / 8
            x, y = tank.x + dx / length * reach, tank.y + dy / length * reach
            for spot in ((x, y), centre(cell_of(x, y))):        # lined up with the tile if that helps
                if math.dist(spot, (tank.x, tank.y)) >= TILE / 2 and self.has_room(tank, *spot):
                    return spot
        return None

    def jump(self, tank, dx, dy):
        if not tank.alive or tank.helpless or tank.hook or tank.jumps_left <= 0:
            return False
        spot = self.landing(tank, dx, dy)
        if not spot:
            return False
        tank.jumps_left -= 1
        self.take_off(tank, spot, limit("jump", 2))
        return True

    def take_off(self, tank, spot, seconds):
        tank.flight = ((tank.x, tank.y), spot, 0.0, seconds)
        tank.heading = math.atan2(spot[1] - tank.y, spot[0] - tank.x)
        tank.path, tank.moving = [], False
        self.events.append(("jump", tank.x, tank.y))

    def use_launcher(self, tank):
        """A jump pad throws a tank the way it is driving, if there is anywhere to land."""
        cell = cell_of(tank.x, tank.y)
        if tank.ship:
            if cell in self.grid.pools and self.time >= tank.launch_at and not tank.swept and not tank.charge \
                    and dist_to(tank, centre(cell)) < TILE * 0.45:
                tank.spin, tank.path, tank.hook = terrain.limit("whirlpools"), [], None
                self.events.append(("whirl", tank.x, tank.y))
            return
        if cell not in self.felt["launchers"] or self.time < tank.launch_at or \
                dist_to(tank, centre(cell)) > TILE * 0.35:
            return
        spot = self.landing(tank, tank.vx, tank.vy, terrain.limit("launchers"))
        if spot and dist_to(tank, spot) >= TILE:
            tank.launch_at = self.time + terrain.limit("launchers", 2) + 0.3
            self.take_off(tank, spot, terrain.limit("launchers", 2))

    def swirl(self, tank, dt):
        """Spin a ship in a whirlpool, then throw it out."""
        if tank.spin > 0:
            turn = min(dt, tank.spin) * math.tau * 2 / terrain.limit("whirlpools")
            tank.spin = max(0.0, tank.spin - dt)
            tank.heading, tank.aim = angle_diff(tank.heading + turn, 0), angle_diff(tank.aim + turn, 0)
            x, y = centre(cell_of(tank.x, tank.y))
            tank.x, tank.y = tank.x + (x - tank.x) * min(1, 8 * dt), tank.y + (y - tank.y) * min(1, 8 * dt)
            tank.moving, tank.vx, tank.vy = False, 0.0, 0.0
            self.make_space(tank)
            if not tank.spin:
                tank.fling = self.throw_spot(tank)
                tank.heading = math.atan2(tank.fling[1] - tank.y, tank.fling[0] - tank.x)
                self.events.append(("jump", tank.x, tank.y))
            return
        x, y = tank.fling
        gap = dist_to(tank, (x, y))
        self.move(tank, x - tank.x, y - tank.y, dt, max_step=gap, speed=terrain.limit("whirlpools", 3))
        tank.launch_at = self.time + 0.3         # long enough to get clear, even if something is in the way
        if gap - dist_to(tank, (x, y)) < 0.25:
            tank.fling, tank.vx, tank.vy, tank.moving = None, 0.0, 0.0, False

    def throw_spot(self, tank):
        """A point in a random direction with open water all the way to it."""
        start, heading = (tank.x, tank.y), tank.heading
        straight = [i * math.pi / 2 for i in range(4)]
        self.rng.shuffle(straight)
        best = None
        for angle in [self.rng.random() * math.tau for _ in range(10)] + straight:
            tank.heading, spot = angle, None
            for far in range(6, int(terrain.limit("whirlpools", 2) * TILE) + 1, 6):
                x, y = start[0] + math.cos(angle) * far, start[1] + math.sin(angle) * far
                if not self.fits(tank, x, y) or any(
                        t is not tank and not t.away and dist_to(t, (x, y)) < t.half + tank.half for t in self.tanks):
                    break
                if far >= TILE and cell_of(x, y) not in self.grid.pools:
                    spot = x, y
            if spot and (best is None or math.dist(spot, start) > math.dist(best, start)):
                best = spot
            if spot and angle not in straight:
                break                    # any random direction will do
        tank.heading = heading
        here = cell_of(*start)
        beside = [centre(n) for n in self.grid.neighbours(here)]
        return best or (self.rng.choice(beside) if beside else (tank.x + 1, tank.y))

    def fly(self, tank, dt):
        (ax, ay), (bx, by), seconds, total = tank.flight
        seconds += dt
        part = min(1, seconds / total)
        tank.x, tank.y = ax + (bx - ax) * part, ay + (by - ay) * part
        tank.vx, tank.vy = (bx - ax) / total, (by - ay) / total
        tank.flight = (*tank.flight[:2], seconds, total)
        if part >= 1:
            tank.flight, tank.vx, tank.vy, tank.oil_at = None, 0.0, 0.0, (tank.x, tank.y)
            if tank.ups.get("heavy_landing"):
                radius = limit("heavy_landing", 2) * TILE
                self.wave(tank, radius)
                for t in self.foes(tank):
                    if not t.away and dist(t, tank) <= radius + t.r:
                        t.stun = limit("heavy_landing")
                        if t.hook:
                            self.let_go(t)

    def wave(self, tank, radius):
        """Destroys every bullet near a tank."""
        for b in self.bullets:
            if dist(b, tank) <= radius:
                b.alive = False
        self.waves.append([tank.x, tank.y, radius, 0.3])
        self.events.append(("slam", tank.x, tank.y))

    def grapple(self, tank):
        if not tank.alive or tank.helpless or tank.hook or not tank.grapple_ready:
            return False
        x, y = tank.x, tank.y
        while not self.grid.solid_at(x, y):
            x, y = x + math.cos(tank.aim) * 4, y + math.sin(tank.aim) * 4
        if math.dist((x, y), (tank.x, tank.y)) < tank.half + 12:
            return False                 # already there
        if not tank.player and self.would_sink(tank, (x, y)):
            return False                 # only the player can make that mistake
        tank.hook, tank.grapple_ready = (x, y), False
        self.events.append(("click", tank.x, tank.y))
        return True

    def pull(self, tank, dt):
        """Drag a tank towards its hook until it is there or something stops it."""
        if self.drag(tank, dt):
            self.let_go(tank)

    def drag(self, tank, dt):
        """One step of a pull, which goes over water. Returns whether it has stopped."""
        before = math.dist(tank.hook, (tank.x, tank.y))
        self.move(tank, tank.hook[0] - tank.x, tank.hook[1] - tank.y, dt, speed=limit("grapple"))
        tank.vx = tank.vy = 0.0          # too quick for enemies to lead their shots
        return before - math.dist(tank.hook, (tank.x, tank.y)) < 0.25

    def let_go(self, tank):
        tank.hook = None
        self.settle(tank)

    def settle(self, tank):
        """A tank whose middle is over water sinks, and one that is only partly over it is put on land."""
        cell = cell_of(tank.x, tank.y)
        if cell in self.felt["water"]:
            self.sink(tank)
        elif not self.fits(tank, tank.x, tank.y):
            (x, y), (cx, cy) = (tank.x, tank.y), centre(cell)
            tank.x, tank.y = next(((x + (cx - x) * i / 12, y + (cy - y) * i / 12) for i in range(1, 12)
                                   if self.fits(tank, x + (cx - x) * i / 12, y + (cy - y) * i / 12)), (cx, cy))

    def would_sink(self, tank, hook):
        """Would a pull to this point leave the tank in water? Tries it out with a copy of the tank."""
        trial = copy.copy(tank)
        trial.ups, trial.hook = {}, hook
        while not self.drag(trial, 1 / 60):
            pass
        return cell_of(trial.x, trial.y) in self.felt["water"]

    def sink(self, tank):
        """Destroyed at once, whatever shields or armor it has."""
        self.waves.append([tank.x, tank.y, TILE, 0.3])
        self.events.append(("whirl", tank.x, tank.y))
        if tank.rewinds_left and self.rewind(tank):
            return
        if tank.player:
            self.killer = tank, "water"
        self.destroy(tank, tank)

    def wrap(self, tank, right, down):
        """Move from one edge to the opposite one, lined up with a tile if that is needed to fit."""
        far = tank.half + 0.01
        x = tank.x if not right else far if right > 0 else self.grid.w * TILE - far
        y = tank.y if not down else far if down > 0 else self.grid.h * TILE - far
        cx, cy = centre(cell_of(x, y))
        for spot in ((x, y), (x, cy) if right else (cx, y)):
            if self.has_room(tank, *spot):
                tank.x, tank.y = tank.oil_at = spot
                self.events.append(("jump", *spot))
                return True
        return False

    def covers(self, tank, x, y):
        """Does the tank's raised shield face the point (x, y)?"""
        if not tank.shield:
            return False
        return tank.shield != "front" or abs(angle_diff(math.atan2(y - tank.y, x - tank.x), tank.aim)) < math.pi / 3

    # ---- damage ----
    def damage(self, tank, attacker, bomb=False, cause=None):
        """`cause` is what to say if this destroys the player, from "died.weapons" in text.json."""
        if not tank.alive or tank.away or tank.protect > 0:
            return
        if tank.post and attacker.team == tank.team:
            return
        if attacker is tank:
            if tank.ups.get("friendly_bomb_immunity" if bomb else "friendly_fire_immunity"):
                return
        if attacker.team == 1 and tank.team == 1:
            self.stats["friendly"] = True
        if tank.warded:
            tank.ward = None
            self.events.append(("hit", tank.x, tank.y))
            return
        if tank.armour > 0 or tank.frost_armour > 0:
            self.events.append(("hit", tank.x, tank.y))
            if tank.frost_armour > 0:    # first, as it only lasts for this level anyway
                tank.frost_armour -= 1
            else:
                tank.armour -= 1
                if tank.player:
                    self.run.keep_only("tank_armor", tank.armour)
                for friend, record in getattr(self, "friend_links", []):
                    if friend is tank:
                        record["armour"] = tank.armour
            if tank.ups.get("reactive_armor"):
                self.wave(tank, limit("reactive_armor", 2) * TILE)
                tank.protect = limit("reactive_armor")
            if tank.kind:
                bosses.hit(self, tank)
            return
        if attacker is tank and not bomb and tank.ups.get("friendly_fire_defence"):
            return
        tank.hull -= 1
        if tank.hull < 0.001 and not (tank.rewinds_left and self.rewind(tank)):
            if tank.player or tank is self.post:
                self.killer = attacker, cause or ("bomb" if bomb else "bullet")
            self.destroy(tank, attacker)
        elif tank.layered and tank.kind and tank.hull % 1 == 0:
            bosses.hit(self, tank)
        if tank.cars and tank.alive:     # it loses its last carriage, and gets faster
            self.events.append(("carriage", *tank.cars[-1][:2]))
            trains.place(tank)
        if tank.layered and tank.player:    # kept until it is repaired, or a life is lost
            self.run.hull_lost = tank.full_hull - tank.hull if tank.alive else 0.0

    def destroy(self, tank, attacker):
        tank.alive = False
        self.events.append(("death", tank.x, tank.y))
        if attacker.alive and attacker is not tank and attacker.ups.get("momentum"):
            attacker.momentum_time = limit("momentum")
        if attacker.quakes_left and attacker.team != tank.team:
            self.quake(tank, attacker)
        if tank.decoy and tank.maker.ups.get("explosive_decoy"):
            self.bombs.append(Bomb(tank.maker, tank.x, tank.y))
            self.bombs[-1].timer = 0     # goes off with the other bombs
            self.bombs[-1].careful = True
        if self.marked and tank in self.originals:       # the first enemy to fall
            if tank is self.marked:
                self.stats["bounty"] = limit("bounty")
            self.marked = None
        if tank in self.originals and self.run.count("scraps"):
            self.scraps.append((tank.x, tank.y))
        for friend, record in self.friend_links:
            if friend is tank:           # lost for good
                self.run.friendlies.remove(record)
                self.run.keep_only("friendly", len(self.run.friendlies))
        if tank.kind:
            bosses.fallen(self, tank)
        if tank.ups.get("splitting"):
            for _ in range(limit("splitting")):
                self.spawn(tank, {})

    # ---- elements ----
    def leave_frost(self, b):
        """Cover everything near the bullet, each time it has moved a little."""
        if b.frost_at and dist_to(b, b.frost_at) < FROST_CELL / 2:
            return
        b.frost_at, ups = (b.x, b.y), b.owner.ups
        seconds = limit("frost_bullet", 2) + ups.get("lingering_frost", 0) * limit("lingering_frost")
        speed = limit("frost_bullet") / 100 * (1 - limit("deep_freeze") / 100) ** ups.get("deep_freeze", 0)
        reach = limit("frost_bullet", 3) * TILE + FROST_CELL * 0.75   # so a tank one tile away is always in it
        for x in range(int((b.x - reach) // FROST_CELL), int((b.x + reach) // FROST_CELL) + 1):
            for y in range(int((b.y - reach) // FROST_CELL), int((b.y + reach) // FROST_CELL) + 1):
                middle = ((x + 0.5) * FROST_CELL, (y + 0.5) * FROST_CELL)
                if dist_to(b, middle) <= reach and self.grid.inside(cell_of(*middle)):
                    old = self.frost.get((x, y, b.owner.team), (0, 1, False))
                    self.frost[x, y, b.owner.team] = [max(old[0], seconds), min(old[1], speed),
                                                      old[2] or bool(ups.get("numbing_cold"))]

    def chill(self, thing, team):
        """The enemy frost a tank or bullet is in, or None."""
        return self.frost.get((int(thing.x // FROST_CELL), int(thing.y // FROST_CELL), 1 - team))

    def freeze(self, b):
        """Freezing Temperatures: the tile under a Frost Bullet becomes ice. Ships freeze land and trains freeze rivers."""
        c = cell_of(b.x, b.y)
        if c in self.frozen:
            self.frozen[c] = limit("freezing_temperatures")
            return
        grid, water = self.grid, c in self.felt["water"]
        if not grid.inside(c) or c in grid.walls or c in grid.temp:
            return
        if not water and (self.ships or self.trains or c in grid.water or c in self.felt["ice"] or c in self.felt["launchers"]):
            return
        self.frozen[c] = limit("freezing_temperatures")
        if water:
            grid.water.discard(c)
            self.felt["water"].discard(c)
            self.thawed.discard(c)
        if self.ships:
            grid.ice[c] = [0, 0.0]
            return
        if water:
            grid.melting.add(c)
        if not self.trains:              # their ice is something else
            self.felt["ice"].add(c)

    def melt(self, dt):
        """Turn ice back into what it was. Whatever is on it when it becomes water sinks."""
        grid = self.grid
        for c in self.frozen:
            self.frozen[c] -= dt
        for c in [c for c, left in self.frozen.items() if left <= 0]:
            del self.frozen[c]
            if self.ships:               # land again, unless a ship has broken through it
                del grid.ice[c]
                grid.water.add(c)
                self.felt["water"].add(c)
                continue
            self.felt["ice"].discard(c)
            if c in grid.melting:
                grid.melting.discard(c)
                grid.water.add(c)
                self.felt["water"].add(c)
                self.thawed.add(c)
        grid.thin = {c for c in grid.melting if self.frozen[c] <= limit("freezing_temperatures", 2)}
        for t in self.tanks if self.thawed else ():
            if t.away or t.hook or t.post or self.thawed.isdisjoint(grid.cells_under(t.x, t.y, *t.box())):
                continue
            if not t.train or cell_of(t.x, t.y) in self.thawed:        # a train's engine is what counts
                self.settle(t)

    # ---- fire ----
    def wildfire(self, t, owner):
        """Something a tank with Wildfire has burnt: if that destroyed it, it explodes."""
        if not t.alive and owner.ups.get("wildfire"):
            self.events.append(("blast", t.x, t.y))
            for other in self.others_near(t, owner, limit("wildfire") * TILE):
                self.damage(other, owner, cause="fire")

    def singe(self):
        """Fiery Aura: a Fire Bullet hurts an enemy it narrowly misses, once it starts to move away."""
        for b in self.bullets:
            if b.element != "fire" or not b.owner.ups.get("fiery_aura"):
                continue
            for t in self.foes(b.owner):
                gap = t.gap_to(b.x, b.y) - t.girth - b.r
                if t.away or t in b.singed or gap > limit("fiery_aura") * TILE or t.shield and self.covers(t, b.x, b.y):
                    b.closest.pop(t, None)
                elif gap <= b.closest.get(t, math.inf):
                    b.closest[t] = gap
                elif self.grid.line_clear((b.x, b.y), t.nearest_part(b.x, b.y)):
                    b.singed.add(t)
                    self.damage(t, b.owner, cause="fire")
                    self.wildfire(t, b.owner)

    def light(self, tank):
        """Start the Flamethrower, which burns for a few seconds, once per level."""
        if not tank.alive or tank.helpless or not tank.flames_left:
            return False
        tank.flames_left -= 1
        tank.flame = limit("flamethrower", 3)
        if tank.shield != "bubble":
            tank.shield = None           # as shooting does
        tank.shown = max(tank.shown, tank.flame)
        return True

    def nozzles(self, tank):
        """Where the flames start: the end of each gun."""
        reach = (tank.girth if tank.ship else tank.r) + 8
        return [(x + math.cos(tank.aim) * reach, y + math.sin(tank.aim) * reach) for x, y in self.guns(tank)]

    def in_flames(self, tank, x, y, radius, cell=None):
        """Do its flames reach something round at (x, y)? `cell` is its tile, if it is solid itself."""
        for nx, ny in self.nozzles(tank):
            far = math.hypot(x - nx, y - ny)
            if far > limit("flamethrower") * TILE + radius:
                continue
            spread = math.radians(limit("flamethrower", 4) / 2) + math.asin(min(1, radius / max(far, 1e-6)))
            if far > radius and abs(angle_diff(math.atan2(y - ny, x - nx), tank.aim)) > spread:
                continue
            steps, clear = int(far / 6) + 1, True
            for i in range(steps + 1):
                px, py = nx + (x - nx) * i / steps, ny + (y - ny) * i / steps
                if cell and cell_of(px, py) == cell:
                    return True
                if self.grid.solid_at(px, py):
                    clear = False
                    break
            if clear:
                return True
        return False

    def burn(self, dt):
        """Everything in the flames is destroyed, apart from walls that only bombs break and the tank's own side."""
        for tank in [t for t in self.tanks if t.flame > 0]:
            tank.flame = max(0.0, tank.flame - dt)
            if tank.helpless:
                continue
            for b in self.bullets:
                if b.owner.team != tank.team and self.in_flames(tank, b.x, b.y, b.r):
                    b.alive = False
                    self.events.append(("hit", b.x, b.y))
            self.clear_bullets()
            for bomb in [b for b in self.bombs if b.owner.team != tank.team and not b.barrel]:
                if self.in_flames(tank, bomb.x, bomb.y, bomb.r):
                    self.bombs.remove(bomb)
                    self.events.append(("hit", bomb.x, bomb.y))
            for c in [c for c, strong in self.grid.temp.items() if not strong]:
                if self.in_flames(tank, *centre(c), TILE / 2, c):
                    if c in self.barrels:
                        self.set_off(c, tank)
                    else:
                        del self.grid.temp[c]
                        self.events.append(("crumble", *centre(c)))
            for t in self.foes(tank):
                if t.away or tank.scorched.get(t, 0) > self.time or not any(
                        self.in_flames(tank, x, y, t.girth) for x, y in t.parts()):
                    continue
                tank.scorched[t] = self.time + limit("flamethrower", 2)
                if self.covers(t, tank.x, tank.y):
                    if tank.ups.get("burn_through"):
                        t.shield = None
                    continue
                self.damage(t, tank, cause="flamethrower")
                self.wildfire(t, tank)

    def hardens(self, b, t):
        """Frost Armor: would this bullet add to a tank's armour instead of hurting it? Only the first each level does."""
        return (b.element == "frost" and b.owner.team == t.team and bool(t.ups.get("frost_armor"))
                and (b.given is t or not t.hardened))

    def strike(self):
        """Lightning Bullets destroy enemy bullets near them, nearest first, until they have used up their strikes."""
        struck = []
        for b in self.bullets:
            if b.strikes and b.alive:
                near = [o for o in self.bullets if o.alive and not o.big and o not in struck
                        and not o.owner.ups.get("insulated_bullets")
                        and o.owner.team != b.owner.team and dist(b, o) <= b.owner.arc]
                for o in sorted(near, key=lambda o: dist(b, o))[:b.strikes]:
                    b.strikes -= 1
                    struck.append(o)
                    self.zap(b, o)
                    if b.owner.ups.get("static_charge"):
                        b.owner.cooldown = 0
        for o in struck:                 # afterwards, so two Lightning Bullets destroy each other
            o.alive = False

    def zap(self, a, b):
        self.zaps.append([(a.x, a.y), (b.x, b.y), None, 0.15])
        self.events.append(("zap", b.x, b.y))

    def others_near(self, tank, attacker, radius):
        """The attacker's other enemies near a tank that has been hit, nearest first."""
        near = [t for t in self.foes(attacker)
                if t is not tank and not t.away and dist(t, tank) <= radius + t.r
                and not self.covers(t, tank.x, tank.y)
                and self.grid.line_clear((tank.x, tank.y), (t.x, t.y))]
        return sorted(near, key=lambda t: dist(t, tank))

    # ---- movement ----
    def oiled(self, tank):
        return any(team != tank.team and math.hypot(x - tank.x, y - tank.y) < tank.r + OIL_RADIUS * 0.5
                   for x, y, team, _ in self.oil)

    def leave_oil(self, tank):
        if tank.ups.get("oil_trail") and math.dist(tank.oil_at, (tank.x, tank.y)) >= OIL_RADIUS:
            tank.oil_at = (tank.x, tank.y)
            self.oil.append([tank.x, tank.y, tank.team, limit("oil_trail")])

    def fits(self, tank, x, y):
        return self.grid.box_free(x, y, *tank.box())

    def make_space(self, tank):
        """Turning a ship can swing its ends into something, so nudge it towards the middle of its tile."""
        if not tank.ship or tank.away or self.fits(tank, tank.x, tank.y):
            return
        cx, cy = centre(cell_of(tank.x, tank.y))
        dx, dy = cx - tank.x, cy - tank.y
        for i in range(1, int(TILE / 2) + 1):
            x, y = tank.x + max(-i, min(i, dx)), tank.y + max(-i, min(i, dy))
            for spot in ((x, tank.y), (tank.x, y), (x, y)):
                if self.fits(tank, *spot):
                    tank.x, tank.y = spot
                    return

    def bump(self, tank, x, y):
        """A ship pushing into ice cracks and then breaks it. Touching a sea mine sets it off."""
        for c in self.grid.cells_under(x, y, *tank.box()):
            floe = self.grid.ice.get(c)
            if floe and self.time >= floe[1]:
                floe[0], floe[1] = floe[0] + 1, self.time + terrain.limit("floes", 2)
                broken = floe[0] >= terrain.limit("floes")
                if broken:
                    del self.grid.ice[c]
                    if self.frozen.pop(c, None) is not None:     # it has broken through the land for good
                        self.terrain["water"].discard(c)
                self.events.append(("floe" if broken else "hit", *centre(c)))
            elif c in self.barrels and SHIPS["mines_explode_on_touch"]:
                self.set_off(c, tank)

    def speed_of(self, tank, pace=1):
        """How fast it drives here and now. `pace` is a share of that."""
        speed = tank.speed * tank.boost * pace
        if tank.under > 0:
            return speed
        if cell_of(tank.x, tank.y) in self.felt["ice"]:
            speed *= 1 + terrain.limit("boost_rails" if tank.train else "ice") / 100
        if tank.slip_time > 0:
            speed *= 1 + limit("slipstream") / 100
        if tank.dash_time > 0:
            speed *= limit("dash")
        if tank.momentum_time > 0:
            speed *= limit("momentum", 2)
        if self.oil and self.oiled(tank):
            speed *= limit("oil_trail", 2) / 100
        cold = self.chill(tank, tank.team) if self.frost else None
        return speed * cold[1] if cold else speed

    def move(self, tank, dx, dy, dt, max_step=None, speed=None, pace=1):
        """Drive one step. `speed` replaces the tank's own speed, for the grapple. `pace` is a share of it."""
        length = math.hypot(dx, dy)
        tank.vx = tank.vy = 0.0
        tank.moving = False
        tank.bumped = None
        if length < 1e-6:
            tank.edge_push = tank.wall_push = 0.0
            return
        if tank.under > 0:               # nothing is in the way underground, except the edges
            step = tank.speed * tank.boost * dt / length
            self.face(tank, math.atan2(dy, dx), dt)
            tank.x = max(tank.half, min(self.grid.w * TILE - tank.half, tank.x + dx * step))
            tank.y = max(tank.half, min(self.grid.h * TILE - tank.half, tank.y + dy * step))
            return
        self.make_space(tank)
        driving = speed is None
        if driving:
            speed = self.speed_of(tank, pace)
        step = min(speed * dt, max_step if max_step is not None else 1e9, TILE / 4)
        ox, oy = tank.x, tank.y
        near = [o for o in self.tanks if o is not tank and not o.away       # the only ones it could touch this step
                and abs(o.x - ox) < 3 * TILE and abs(o.y - oy) < 3 * TILE]
        edge, over = None, self.felt["water"] if tank.hook else ()
        for sx, sy in ((dx / length * step, 0), (0, dy / length * step)):
            nx, ny = tank.x + sx, tank.y + sy
            half, tall = tank.box()
            if not self.grid.box_free(nx, ny, half, tall, over):
                if not (half <= nx <= self.grid.w * TILE - half and tall <= ny <= self.grid.h * TILE - tall):
                    edge = (sx, sy)
                if tank.ship and driving:
                    self.bump(tank, nx, ny)
                continue
            blocker = next((
                o for o in near
                if math.hypot(nx - o.x, ny - o.y) < self.apart(tank, o, nx, ny)
                and math.hypot(nx - o.x, ny - o.y) < math.hypot(tank.x - o.x, tank.y - o.y)), None)
            if blocker:
                tank.bumped = blocker
            else:
                tank.x, tank.y = nx, ny
        tank.vx, tank.vy = (tank.x - ox) / dt, (tank.y - oy) / dt
        tank.moving = math.hypot(tank.x - ox, tank.y - oy) > 1e-3
        if tank.moving:
            self.face(tank, math.atan2(tank.y - oy, tank.x - ox), dt)
        self.leave_oil(tank)
        tank.edge_push = tank.edge_push + dt if edge and driving else 0.0
        if tank.edge_push >= limit("wrap_around") and tank.ups.get("wrap_around"):
            tank.edge_push = 0.0
            self.wrap(tank, *edge)
        if driving and tank.pushes_left:
            self.push(tank, dx, dy, dt)
        if driving and tank.moving and self.felt["launchers"]:
            self.use_launcher(tank)

    def face(self, tank, way, dt):
        """Turn to the way it is going. Planes and ships bank round, and the player steers their own."""
        if not tank.turn_rate:
            tank.heading = way
        elif not tank.player:
            most = tank.turn_rate * dt
            tank.heading += max(-most, min(most, angle_diff(way, tank.heading)))

    def apart(self, a, b, x, y):
        """How far apart two tanks must stay, with the first one at (x, y)."""
        if not a.ship:
            return a.half + b.half
        angle = math.atan2(b.y - y, b.x - x)
        return a.reach(angle) + b.reach(angle)

    def blow(self, tank, dt):
        """Wind pushes a plane along until something is in the way."""
        way, tank.gust = self.sky["wind"].get(cell_of(tank.x, tank.y)), (0.0, 0.0)
        if not way or tank.away or tank.hook or tank.charge or tank.post:
            return
        speed = CFG["tank_speed"] * PLANES["speed"] / 100 * terrain.limit("wind") / 100
        x, y = tank.x + way[0] * speed * dt, tank.y + way[1] * speed * dt
        if self.grid.box_free(x, y, tank.half) and not any(
                o is not tank and not o.away and dist_to(o, (x, y)) < min(tank.half + o.half, dist(o, tank))
                for o in self.tanks):
            tank.x, tank.y = x, y
            tank.gust = way[0] * speed, way[1] * speed

    def watch_turns(self, tank, dt):
        """Drift: a sharp turn, even one made in two halves, speeds up the next bullet."""
        if not tank.moving:
            tank.still += dt
            if tank.still > 0.25:
                tank.turn_from = None
            return
        tank.still = 0.0
        tank.steady = tank.steady + dt if tank.heading == tank.last_heading else 0.0
        tank.last_heading = tank.heading
        if tank.turn_from is None or tank.steady > 0.25:
            tank.turn_from = tank.heading
        elif abs(angle_diff(tank.heading, tank.turn_from)) > math.radians(80):
            tank.drift_time, tank.turn_from = limit("drift"), tank.heading

    def watch_misses(self):
        """Slipstream: an enemy bullet that comes close and then moves away has missed."""
        for t in self.tanks:
            if not t.ups.get("slipstream") or t.away:
                continue
            for b in self.bullets:
                if b.owner.team == t.team:
                    continue
                if dist(b, t) > t.r + b.r + limit("slipstream", 3) * TILE or t.shield:
                    b.near.discard(t)
                elif (t.x - b.x) * b.vx + (t.y - b.y) * b.vy > 0:
                    b.near.add(t)
                elif t in b.near:
                    b.near.discard(t)
                    t.slip_time = limit("slipstream", 2)

    # ---- AI ----
    def threat(self, tank, window=0.3):
        """A bullet that will reach this tank very soon, or None."""
        for b in self.bullets:
            if b.owner is tank and (b.age < 0.3 or b.rubber and b.bounced):
                continue
            rx, ry = tank.x - b.x, tank.y - b.y
            speed2 = b.vx ** 2 + b.vy ** 2
            t = (rx * b.vx + ry * b.vy) / speed2
            if 0 < t < window and math.hypot(rx - b.vx * t, ry - b.vy * t) < tank.r + b.r:
                if self.grid.line_clear((b.x, b.y), (tank.x, tank.y), ghost=b.ghost):
                    return b
        return None

    def choose_target(self, tank):
        if tank.power_ready:
            allies = [t for t in self.tanks if t.team == tank.team and t is not tank and not t.post]
            seen = [t for t in allies if self.grid.line_clear((tank.x, tank.y), (t.x, t.y), ghost=tank.ghost)]
            if seen:
                return min(seen, key=lambda t: dist(tank, t))
        foes = self.visible_foes(tank)
        if not foes:
            return None
        if tank.quest in foes and not any(t.decoy for t in foes) and self.grid.line_clear(
                (tank.x, tank.y), (tank.quest.x, tank.quest.y), CFG["bullet_radius"], tank.ghost):
            return tank.quest
        if tank.shoot_style == "random_target" and not any(t.decoy for t in foes):
            if getattr(tank, "victim", None) not in foes:
                tank.victim = self.rng.choice(foes)
            return tank.victim
        seen = [t for t in foes if self.grid.line_clear((tank.x, tank.y), (t.x, t.y), ghost=tank.ghost)]
        seen = [t for t in seen if t.decoy] or seen
        return min(seen or foes, key=lambda t: dist(tank, t))

    def aim_point(self, tank, target):
        now = (target.x, target.y)
        if tank.shoot_style not in ("lead", "middle"):
            return now
        rx, ry = target.x - tank.x, target.y - tank.y
        vx, vy = target.vx + target.gust[0], target.vy + target.gust[1]
        a = vx ** 2 + vy ** 2 - tank.bullet_speed ** 2
        b = 2 * (rx * vx + ry * vy)
        disc = b * b - 4 * a * (rx * rx + ry * ry)
        t = (-b - math.sqrt(disc)) / (2 * a) if disc >= 0 and a else 0
        lead = (target.x + vx * max(t, 0), target.y + vy * max(t, 0))
        if tank.shoot_style == "lead":
            return lead
        return (now[0] + lead[0]) / 2, (now[1] + lead[1]) / 2

    def ally_in_way(self, tank, point):
        dx, dy = point[0] - tank.x, point[1] - tank.y
        d = math.hypot(dx, dy) or 1
        for o in self.tanks:
            if o is tank or o.team != tank.team:
                continue
            for x, y in o.parts():
                along = ((x - tank.x) * dx + (y - tank.y) * dy) / d
                across = abs((x - tank.x) * dy - (y - tank.y) * dx) / d
                if 0 < along < d and across < o.r + CFG["bullet_radius"] + 2:
                    return True
        return False

    def find_bank_shot(self, tank, target, offset, first, count):
        """Try some of the BANK_ANGLES directions for a shot that bounces into the target. Returns an angle or None.

        This is the slowest thing enemies do, so it follows the same path as Grid.trace without calling anything."""
        w, h, size, sin, cos = self.grid.w, self.grid.h, TILE, math.sin, math.cos
        shut = set() if tank.ghost else self.grid.walls | self.grid.temp.keys()
        allies = [(o is tank, o.x, o.y, o.r ** 2) for o in self.tanks
                  if o.team == tank.team and o is not target and not (o is tank and tank.rubber)]
        tx, ty, reach = target.x, target.y, target.r ** 2
        start = self.gun_point(tank)
        for i in range(first, min(first + count, BANK_ANGLES)):
            angle = offset + i * math.tau / BANK_ANGLES
            vx, vy = cos(angle) * 6, sin(angle) * 6
            (x, y), used = start, 0
            for _ in range(233):         # 1400 units of travel, 6 at a time
                hit = False
                cx, cy = int((x + vx) // size), int(y // size)
                if not (0 <= cx < w and 0 <= cy < h) or (cx, cy) in shut:
                    vx, hit = -vx, True
                cx, cy = int(x // size), int((y + vy) // size)
                if not (0 <= cx < w and 0 <= cy < h) or (cx, cy) in shut:
                    vy, hit = -vy, True
                if hit:
                    used += 1
                    if used > tank.bounces:
                        break
                x, y = x + vx, y + vy
                if used and (x - tx) ** 2 + (y - ty) ** 2 < reach:
                    return angle
                if any((used or not own) and (x - ox) ** 2 + (y - oy) ** 2 < near for own, ox, oy, near in allies):
                    break
        return None

    def plan_bank_shot(self, tank, target, dt):
        """Look for a bank shot about twice a second, a few directions per step so that no frame is held up."""
        tank.think_bank -= dt
        if tank.bank_search is None and tank.think_bank <= 0:
            tank.think_bank = 0.5 + self.rng.random() * 0.2
            tank.bank_search = (self.rng.random() * math.tau / BANK_ANGLES, 0)
        if tank.bank_search:
            offset, first = tank.bank_search
            busy = sum(t.bank_search is not None for t in self.tanks)    # they share the work of each step
            count = max(1, BANK_ANGLES_PER_STEP // busy)
            angle = self.find_bank_shot(tank, target, offset, first, count)
            first += count
            if angle is not None or first >= BANK_ANGLES:        # until then it keeps its last answer
                tank.bank_angle, tank.bank_search = angle, None
            else:
                tank.bank_search = offset, first

    def find_breach(self, tank, target):
        """A temporary wall tile this tank can shoot down: the one hiding its target, or else the nearest."""
        def first_hit(point):
            dx, dy = point[0] - ox, point[1] - oy
            steps = int(math.hypot(dx, dy) / 4) + 1
            for i in range(steps + 1):
                x, y = ox + dx * i / steps, oy + dy * i / steps
                if self.grid.solid_at(x, y):
                    return cell_of(x, y)
            return None

        ox, oy = self.gun_point(tank)
        blast = terrain.limit(self.barrel_kind) * TILE
        weak = [c for c, city in self.grid.temp.items() if not city and c not in self.barrels]
        for c in self.barrels:           # only one that would hit its target and none of its own side
            if dist_to(target, centre(c)) <= blast and all(
                    dist_to(t, centre(c)) > blast + TILE / 2 for t in self.tanks if t.team == tank.team):
                weak.append(c)
        if not weak:
            return None
        hiding = first_hit((target.x, target.y))
        if hiding in weak and first_hit(centre(hiding)) == hiding:
            return hiding
        weak.sort(key=lambda c: math.dist(centre(c), (tank.x, tank.y)))
        return next((c for c in weak if first_hit(centre(c)) == c), None)

    def unnoticed(self, bomb, tank):
        """Hidden Bombs: the other side doesn't notice one until just before it goes off."""
        return (bomb.owner.team != tank.team and not bomb.barrel and bool(bomb.owner.ups.get("hidden_bombs"))
                and bomb.timer > limit("hidden_bombs"))

    def flee_path(self, tank, here):
        if here in self.grid.thin:       # the ice is about to melt: the nearest way off it
            thin, self.grid.thin = self.grid.thin, set()
            path = self.grid.search(here, lambda c: c not in thin)
            self.grid.thin = thin
            return path
        near = [b for b in self.bombs if b.timer < math.inf and not self.unnoticed(b, tank) and dist(tank, b) < b.blast + tank.r + TILE * 0.5]
        if not near:
            return None
        return self.grid.search(here, lambda c: all(
            math.dist(centre(c), (b.x, b.y)) > b.blast + tank.r + 8 for b in near))

    def back_off(self, tank, other):
        """Head somewhere random that leads away from the tank we ran into."""
        here = cell_of(tank.x, tank.y)
        gap = math.hypot(tank.x - other.x, tank.y - other.y)
        options = [n for n in self.grid.neighbours(here) if math.dist(centre(n), (other.x, other.y)) > gap]
        options = options or self.grid.neighbours(here)
        tank.path = [self.rng.choice(options)] if options else []
        tank.avoid = 2.0

    def clear_run(self, tank, x, y):
        """Can it drive straight to a point without touching anything solid, a whirlpool or a jump pad?"""
        far = dist_to(tank, (x, y))
        steps = int(far / 10) + 1
        half = min(tank.half + 1, TILE / 2 - 1)
        thin = self.grid.thin if cell_of(tank.x, tank.y) not in self.grid.thin else ()
        for i in range(1, steps + 1):
            px, py = tank.x + (x - tank.x) * i / steps, tank.y + (y - tank.y) * i / steps
            if not self.grid.box_free(px, py, half) or cell_of(px, py) in self.felt["launchers"] or cell_of(px, py) in thin:
                return False
        return True

    def straighten(self, tank):
        """Skip the tiles on its path that it doesn't need to visit, so it cuts corners and never doubles back."""
        path = tank.path
        for i in range(min(len(path), 7) - 1, 0, -1):
            if self.clear_run(tank, *centre(path[i])):
                del path[:i]
                return
        if len(path) > 1:                # something is in the way, such as ice: at least don't go back first
            (ax, ay), (bx, by) = centre(path[0]), centre(path[1])
            along = ((tank.x - ax) * (bx - ax) + (tank.y - ay) * (by - ay)) / TILE
            across = abs((tank.x - ax) * (by - ay) - (tank.y - ay) * (bx - ax)) / TILE
            if along >= 0 and across < 2 and cell_of(tank.x, tank.y) == path[0]:
                del path[0]

    def roam(self, tank, here):
        """A path to somewhere a few tiles away, picked at random but preferring not to turn straight round."""
        ahead = math.cos(tank.heading), math.sin(tank.heading)
        spots = [(x, y) for x in range(self.grid.w) for y in range(self.grid.h)
                 if CFG["enemy_roam_tiles"][0] <= math.dist((x, y), here) <= CFG["enemy_roam_tiles"][1]
                 and self.grid.is_open((x, y)) and (x, y) not in self.grid.ice]
        if tank.guard:
            spots = [c for c in spots if dist_to(tank.guard, centre(c)) <= goals.BY_KIND["destroy"]["guard_tiles"] * TILE
                     ] or spots
        for _ in range(4 if spots else 0):
            goal = max(self.rng.choices(spots, k=2), key=lambda c: (
                (c[0] - here[0]) * ahead[0] + (c[1] - here[1]) * ahead[1]) / math.dist(c, here))
            path = self.grid.search(here, lambda c: c == goal)
            if path:
                return path
        options = self.grid.neighbours(here)         # walled in, so just shuffle about
        return [here, self.rng.choice(options)] if options else []

    def trim_patrol(self, tank, here):
        """Patrol only the part it can still reach, when a new wall has cut its route."""
        if all(self.grid.is_open(c) for c in tank.patrol):
            return
        if self.goal == "protect" and tank.team == 1 and self.watch_base(tank):
            return
        parts = [[]]
        for c in tank.patrol:
            if self.grid.is_open(c):
                parts[-1].append(c)
            else:
                parts.append([])
        tank.patrol = next((part for part in parts if here in part and len(part) > 1), [])

    def steer(self, tank, dt):
        here = cell_of(tank.x, tank.y)
        if tank.train:                   # plan from where it can next turn, without turning back on itself
            here = trains.next_cell(tank)
            self.grid.behind = here[0] - tank.way[0], here[1] - tank.way[1]
        old = tank.path
        flee = self.flee_path(tank, here)
        tank.wander = max(0, tank.wander - dt)
        tank.repath -= dt
        tank.avoid = max(0, tank.avoid - dt)
        if flee:
            tank.path = flee
        elif tank.move_style == "chase" and tank.wander <= 0 and not tank.avoid:
            foes = self.visible_foes(tank)
            if foes:
                prey = tank.quest if tank.quest in foes else min(foes, key=lambda t: dist(tank, t))
                near, rest = (enemy_types.limit("rusher", n) for n in (2, 3)) if tank.type == "rusher" else (2, 3.0)
                if dist(tank, prey) < near * TILE:
                    tank.wander, tank.path = rest, []
                elif tank.repath <= 0:
                    goal = cell_of(prey.x, prey.y)
                    beside = self.grid.neighbours(goal) if prey.post else [goal]
                    tank.path = self.grid.search(here, lambda c: c in beside) or tank.path
                    tank.repath = 0.5
        elif tank.type in ("sniper", "support") and not tank.avoid:
            tank.path = enemy_types.route(self, tank, here)
        if not tank.path:
            self.trim_patrol(tank, here)
            if tank.move_style == "patrol" and tank.patrol and not tank.avoid:
                if here not in tank.patrol:
                    tank.path = self.grid.search(here, lambda c: c in tank.patrol)
                else:
                    if here == tank.patrol[-1]:
                        tank.patrol.reverse()
                    tank.path = tank.patrol[tank.patrol.index(here):]
            if not tank.path and self.routes:        # only a few choose at once, so no step is held up
                self.routes -= 1
                tank.path = self.roam(tank, here)
        self.grid.behind = None
        if tank.train:
            trains.follow_path(self, tank, dt)
            return
        if not tank.path:
            return
        if tank.path is not old:
            self.straighten(tank)
        if not flee and tank.path[0] != here and not self.grid.is_open(tank.path[0]):
            self.trim_patrol(tank, here)
            tank.path = []               # a new wall is in the way
            return
        tx, ty = centre(tank.path[0])
        gap = math.hypot(tx - tank.x, ty - tank.y)
        if gap < 2:
            tank.path.pop(0)
            if tank.path:
                self.straighten(tank)
            return
        self.move(tank, tx - tank.x, ty - tank.y, dt, max_step=gap)
        other = tank.bumped
        if other and other.team == tank.team:    # both back off, so neither keeps pushing
            if not tank.avoid or not tank.moving:
                self.back_off(tank, other)
            if not other.player and not other.avoid:
                self.back_off(other, tank)
        tank.stuck += dt
        if dist_to(tank, tank.anchor) > 6:
            tank.stuck, tank.anchor = 0, (tank.x, tank.y)
        if tank.stuck > 0.5:                     # held up by a corner, the wind or a tank from the other side
            self.trim_patrol(tank, here)
            if other:
                self.back_off(tank, other)
            else:
                options = self.grid.neighbours(here)
                tank.path = [here] + ([self.rng.choice(options)] if options else [])
            tank.patrol.reverse()
            tank.stuck, tank.repath = 0, 1.0

    def defend(self, tank):
        b = self.threat(tank)
        if not b:
            return
        if tank.shield:
            if tank.shield == "front":
                tank.aim = math.atan2(b.y - tank.y, b.x - tank.x)
            return
        if tank.shield_ready:
            tank.aim = math.atan2(b.y - tank.y, b.x - tank.x)
            self.raise_shield(tank)
        elif tank.rmb == "wall" and tank.walls_left:
            tank.aim = math.atan2(b.y - tank.y, b.x - tank.x)
            self.build_wall(tank)
        elif tank.jumps_left and self.dodge(tank, b):
            pass
        elif tank.dash_ready:
            self.dash(tank)

    def dodge(self, tank, b):
        """Jump sideways out of a bullet's way, or any other way if there is no room."""
        across = math.atan2(b.vy, b.vx) + math.pi / 2
        for turn in (0, math.pi, math.pi / 4, -math.pi / 4, math.pi * 3 / 4, -math.pi * 3 / 4):
            if self.jump(tank, math.cos(across + turn), math.sin(across + turn)):
                return True
        return False

    def think(self, tank, dt):
        if not tank.decoy or tank.maker.ups.get("wandering_decoy"):
            self.steer(tank, dt)
        if not tank.alive:
            return
        if tank.decoy and not tank.maker.ups.get("armed_decoy"):
            foes = self.visible_foes(tank)
            if foes:                     # only looks as if it is about to shoot
                near = min(foes, key=lambda t: dist(tank, t))
                turn = angle_diff(math.atan2(near.y - tank.y, near.x - tank.x), tank.aim)
                tank.aim += max(-2 * dt, min(2 * dt, turn))
            return
        if tank.pushes_left:
            self.ram(tank)
        self.defend(tank)
        if tank.helpless:                # it jumped
            return
        tank.look -= dt
        if tank.look <= 0 or not (tank.seen and tank.seen[0].alive):
            tank.look = 0.1
            target = self.choose_target(tank)
            if target is None:
                tank.seen = None
                return
            ally = target.team == tank.team
            point = (target.x, target.y) if ally else self.aim_point(tank, target)
            here, br = self.gun_point(tank), CFG["bullet_radius"]
            direct = (self.grid.line_clear(here, (target.x, target.y), br, tank.ghost)
                      and self.grid.line_clear(here, point, br, tank.ghost))
            tank.seen = (target, point, direct)
            tank.breach = None           # only enemies do this, and ghost bullets go through anyway
            if not direct and not ally and tank.team == 1 and not tank.ghost:
                tank.breach = self.find_breach(tank, target)
        target, point, direct = tank.seen
        ally = target.team == tank.team
        if tank.rmb == "bomb" and not ally and dist(tank, target) < 2 * TILE:
            if tank.rmb_now != "flame":
                self.drop_bomb(tank)
            elif tank.flames_left and self.in_flames(tank, target.x, target.y, target.girth):
                self.light(tank)
        ox, oy = self.gun_point(tank)
        want = math.atan2(point[1] - oy, point[0] - ox)
        banking = False
        if not ally and tank.ups.get("bank_shots") and tank.bounces:
            self.plan_bank_shot(tank, target, dt)
            if tank.bank_angle is not None:
                want, banking = tank.bank_angle, True
        breaching = not direct and not banking and self.grid.temp.get(tank.breach) is False
        if breaching:
            point = centre(tank.breach)
            want = math.atan2(point[1] - oy, point[0] - ox)
        turn = math.radians(CFG["enemy_turret_turn_degrees"]) * tank.turret_turn * dt
        tank.aim += max(-turn, min(turn, angle_diff(want, tank.aim)))
        if tank.shield not in (None, "bubble") or abs(angle_diff(want, tank.aim)) > 0.06 or not (direct or banking or breaching):
            return                       # hold fire without a shot, or behind a shield that shooting would drop
        careful = CFG["enemies_avoid_hitting_allies"] and not ally and not banking
        if careful and self.ally_in_way(tank, point):
            return
        if tank.type and not ally and not enemy_types.ready(self, tank, target, breaching):
            return
        if tank.rmb == "big" and tank.big_left and tank.cooldown <= 0 and not breaching:
            self.fire(tank, big=True)
        else:
            self.fire(tank)

    # ---- update ----
    def drive_player(self, move, dt):
        p = self.player
        self.wish, pace = move, 1
        if p.swept:                      # see swirl
            return
        if p.train:
            trains.drive_player(self, p, move, dt)
            return
        if p.plane or p.ship:
            move, pace = self.steer_plane(p, move, dt)
        if p.flight:
            return
        if p.stun > 0:
            p.moving, p.vx, p.vy = False, 0.0, 0.0
            p.slide = (0.0, 0.0)
        elif p.hook:
            self.pull(p, dt)
        elif p.under <= 0 and cell_of(p.x, p.y) in self.felt["ice"]:
            self.skate(p, move, dt)
        else:
            length = math.hypot(*move) or 1
            p.slide = move[0] / length, move[1] / length
            self.move(p, move[0], move[1], dt, pace=pace)

    def steer_plane(self, p, move, dt):
        """Turn the player's plane or ship. Returns the way it flies, and what share of its speed it does that at.

        Quick bank: `move` is the way to go, and the plane curves round to it.
        Side-slip: `move` turns it (left or right) and flies it forward, and `side` slides it without turning."""
        look, bank = (SHIPS, True) if p.ship else (PLANES["controls"][self.controls], self.controls == "bank")
        most = math.radians(look["turn_degrees"]) * dt
        if p.flight or p.stun > 0:
            turn = 0
        elif bank:
            turn = angle_diff(math.atan2(move[1], move[0]), p.heading) if any(move) else 0
        else:
            turn = move[0] * most
        p.heading = angle_diff(p.heading + max(-most, min(most, turn)), 0)
        x, y = math.cos(p.heading), math.sin(p.heading)
        if bank:
            return ((x, y) if any(move) else (0, 0)), 1
        ahead = move[1] < 0
        self.wish = x * ahead - y * self.side, y * ahead + x * self.side
        return self.wish, 1 if ahead else look["slide_speed"] / 100

    def skate(self, p, move, dt):
        """On ice the player's tank only gradually changes speed and direction."""
        length = math.hypot(*move) or 1
        grip = 1 - math.exp(-terrain.limit("ice", 2) * dt)
        x, y = (was + (way / length - was) * grip for was, way in zip(p.slide, move))
        if math.hypot(x, y) < 0.03 and not any(move):
            x = y = 0.0
        self.move(p, x, y, dt, pace=min(1, math.hypot(x, y)))
        if not p.flight:                 # a wall stops it that way
            x, y = x if abs(p.vx) > 1e-6 else x * 0.5, y if abs(p.vy) > 1e-6 else y * 0.5
        p.slide = x, y

    def fade(self, dt):
        """Things that only last a moment."""
        for cold in self.frost.values():
            cold[0] -= dt
        if self.frost:
            self.frost = {place: cold for place, cold in self.frost.items() if cold[0] > 0}
        for things in (self.oil, self.waves, self.zaps):
            for thing in things:
                thing[3] -= dt
            things[:] = [thing for thing in things if thing[3] > 0]
        for t in self.tanks:
            if t.flight:
                self.fly(t, dt)
            elif t.swept:
                self.swirl(t, dt)
            elif t.under > 0:
                t.under -= dt
                if t.under <= 0:
                    self.surface(t)

    def update(self, dt, move=(0, 0), aim=None):
        if self.result:
            self.fade(dt)
            if self.result == "won" and self.scraps:     # a moment to drive over the last scraps
                self.drive_player(move, dt)
                self.collect_scraps()
            return
        self.time += dt
        self.routes = 3
        for t in self.tanks:
            cold = self.chill(t, t.team)
            if cold and cold[2] and not t.flight:        # Numbing Cold: only some of the time counts
                t.cooldown += min(t.cooldown, dt) * (1 - limit("numbing_cold") / 100)
            for attr in ("cooldown", "dash_time", "momentum_time", "protect", "stun", "drift_time", "slip_time", "shown"):
                setattr(t, attr, max(0, getattr(t, attr) - dt))
            if t.shield:
                t.shield_time -= dt
                if t.shield_time <= 0:
                    t.shield = None
        self.fade(dt)
        if self.frozen or self.thawed:
            self.melt(dt)
        p, self.pointer = self.player, aim or self.pointer
        if p.rewinds_left and not p.away:
            p.trail.append((self.time, p.x, p.y))
            while p.trail[0][0] < self.time - limit("rewind"):
                p.trail.popleft()
        if aim and not p.stun and not p.swept:
            p.aim = math.atan2(aim[1] - p.y, aim[0] - p.x)
        self.drive_player(move, dt)
        if any(self.wish):
            self.stats["wasd"] = True
        for t in self.tanks:
            if t.stun:
                t.moving, t.vx, t.vy = False, 0.0, 0.0
            elif t.swept:
                pass
            elif t.kind and not t.flight and bosses.act(self, t, dt):
                pass                     # charging, for example
            elif t.type and not t.flight and cell_of(t.x, t.y) not in self.grid.thin and enemy_types.act(self, t, dt):
                pass                     # a Sniper taking aim
            elif not (t.player or t.flight or t.asleep) and (
                    not t.decoy or t.maker.ups.get("wandering_decoy") or t.maker.ups.get("armed_decoy")):
                self.think(t, dt)
            if t.ups.get("drift"):
                self.watch_turns(t, dt)
            if t.train and t.alive:
                trains.follow(t)
        for t in self.tanks if self.sky["wind"] else ():
            self.blow(t, dt)
        for t in self.tanks if self.sky["clouds"] else ():
            t.cover = max(0.0, min(1.0, t.cover + (5 if self.hidden(t) else -5) * dt))
        self.update_slides(dt)
        self.update_bullets(dt)
        if self.links:
            self.use_portals()
        self.watch_misses()
        self.singe()
        self.burn(dt)
        bosses.watch_mines(self, dt)
        self.update_bombs(dt)
        bosses.update_shells(self, dt)
        bosses.update_fires(self, dt)
        self.collect_scraps()

    def collect_scraps(self):
        p = self.player
        if p.away:
            return
        for s in list(self.scraps):
            if p.gap_to(*s) < p.girth + 8:
                self.scraps.remove(s)
                self.stats["scraps"] += limit("scraps")
                self.events.append(("click", *s))
        for gear in list(self.gears):
            if p.gap_to(*gear) < p.girth + 10:
                self.gears.remove(gear)
                self.events.append(("click", *gear))

    def hit_wall(self, bullet, cell):
        """A bullet touching a temporary wall destroys it, unless it is a City Builder wall."""
        if cell in self.barrels:
            self.set_off(cell, bullet.owner)
        elif self.grid.temp.get(cell) is False:
            del self.grid.temp[cell]

    def set_off(self, cell, owner, delay=0.0):
        """Explode a barrel. Whoever caused it gets the credit, or the blame."""
        self.barrels.discard(cell)
        self.grid.temp.pop(cell, None)
        barrel = Bomb(owner, *centre(cell))
        barrel.barrel, barrel.timer, barrel.blast = True, delay, terrain.limit(self.barrel_kind) * TILE
        self.bombs.append(barrel)

    def advance(self, b, dt):
        hit = sprung = False
        for axis in (0, 1):
            nx = b.x + (b.vx * dt if axis == 0 else 0)
            ny = b.y + (b.vy * dt if axis == 1 else 0)
            if self.grid.solid_at(nx, ny, b.ghost):
                cell = cell_of(nx, ny)
                if b.smash and self.grid.inside(cell):       # Wrecking Ball: straight through
                    b.smash -= 1
                    self.grid.walls.discard(cell)
                    self.grid.temp.pop(cell, None)
                    self.events.append(("crumble", *centre(cell)))
                    b.x, b.y = nx, ny
                    continue
                temp = self.grid.temp.get(cell_of(nx, ny))
                self.hit_wall(b, cell_of(nx, ny))
                if temp is False:        # both are used up
                    b.alive = False
                    break
                hit = True
                sprung = sprung or self.pads.get(cell_of(nx, ny)) == b.owner.team and not b.ghost
                if axis == 0:
                    b.vx = -b.vx
                else:
                    b.vy = -b.vy
            else:
                b.x, b.y = nx, ny
        if hit:
            self.events.append(("hit", b.x, b.y))
            b.bounced = True
            if b.alive and sprung and b.springs < limit("bounce_pads", 3):
                b.springs += 1
                b.vx, b.vy = (v * (1 + limit("bounce_pads", 2) / 100) for v in (b.vx, b.vy))
                return
            if b.bounces <= 0:
                b.alive = False
            b.bounces -= 1

    def home(self, b, dt):
        """Homing Shells: turn towards the nearest target ahead that no wall is hiding."""
        way = math.atan2(b.vy, b.vx)
        seen = [t for t in self.visible_foes(b.owner) if t not in b.hit
                and abs(angle_diff(math.atan2(t.y - b.y, t.x - b.x), way)) < math.pi / 2
                and self.grid.line_clear((b.x, b.y), (t.x, t.y))]
        if seen:
            t = min(seen, key=lambda t: dist(b, t))
            most = math.radians(limit("homing_shells")) * dt
            way += max(-most, min(most, angle_diff(math.atan2(t.y - b.y, t.x - b.x), way)))
            speed = math.hypot(b.vx, b.vy)
            b.vx, b.vy = math.cos(way) * speed, math.sin(way) * speed

    def clear_bullets(self):
        """Take away the bullets that are used up. With Shrapnel, Big Bullets burst first."""
        for b in [b for b in self.bullets if b.big and not b.alive and b.owner.ups.get("shrapnel")]:
            count = limit("shrapnel")
            for i in range(count):
                shard = Bullet(b.owner, b.x, b.y, math.atan2(b.vy, b.vx) + math.tau * (i + 0.5) / count)
                shard.shard, shard.hit = True, set(b.hit)
                shard.counted = True     # not a shot of its own, for Sniper
                self.bullets.append(shard)
        self.bullets = [b for b in self.bullets if b.alive]

    def update_bullets(self, dt):
        for b in self.bullets:
            b.age += dt
            if b.big and b.owner.ups.get("homing_shells"):
                self.home(b, dt)
            cold = self.chill(b, b.owner.team) if self.frost else None
            self.advance(b, dt * cold[1] if cold else dt)
            if b.element == "frost":
                self.leave_frost(b)
                if b.owner.ups.get("freezing_temperatures"):
                    self.freeze(b)
        self.strike()
        # bullets against bullets
        for i, a in enumerate(self.bullets):
            for b in self.bullets[i + 1:]:
                if not (a.alive and b.alive) or (a.big and b.big) or math.hypot(a.x - b.x, a.y - b.y) > a.r + b.r:
                    continue
                if a.shard and b.shard and a.owner is b.owner or a.twins is b.twins:       # fired together
                    continue
                for one, other in ((a, b), (b, a)):
                    if not one.big:
                        one.alive = False
                        if other.owner.player and one.owner.team != 0:
                            self.stats["deflected"] += 1
                self.events.append(("hit", a.x, a.y))
        # bullets against shields and tanks
        for b in self.bullets:
            if not b.alive:
                continue
            for t in self.tanks:
                if t.away or t in b.hit:     # bullets pass underneath, or above
                    continue
                gap = math.hypot(b.x - t.x, b.y - t.y)
                own = b.owner is t
                if own and b.age < 0.3 and not b.bounced:
                    continue
                if own and (t.ups.get("friendly_fire_immunity") or b.rubber and b.bounced) and not self.hardens(b, t):
                    continue
                if own and t.train and not b.bounced:        # it shoots over its own carriages
                    continue
                if gap <= t.span + 9 + b.r and self.covers(t, b.x, b.y):
                    nx, ny = (b.x - t.x) / (gap or 1), (b.y - t.y) / (gap or 1)
                    dot = b.vx * nx + b.vy * ny
                    if dot < 0:
                        b.vx, b.vy = b.vx - 2 * dot * nx, b.vy - 2 * dot * ny
                        self.events.append(("hit", b.x, b.y))
                        if b.element == "fire" and b.owner.ups.get("burn_through"):
                            t.shield, b.alive = None, False
                    break
                if (gap <= t.span + 9 + b.r and enemy_types.plated(t, b.x, b.y)
                        and b.vx * (t.x - b.x) + b.vy * (t.y - b.y) > 0):        # stopped by a Heavy's plate
                    b.alive = False
                    self.events.append(("hit", b.x, b.y))
                    break
                if t.gap_to(b.x, b.y) <= t.girth * 0.9 + b.r:
                    b.alive = False
                    self.events.append(("hit", b.x, b.y))
                    if t.cars and t.shield in ("full", "bubble"):        # they go round its carriages too
                        break
                    if self.hardens(b, t):
                        if b.given is not t:
                            t.frost_armour, t.hardened = t.frost_armour + limit("frost_armor"), True
                            for twin in b.twins:        # a ship's two bullets are one shot
                                twin.given = t
                        break
                    armour = t.armour + t.frost_armour
                    b.singed.add(t)
                    self.bullet_hit(b, t)
                    if t.armour + t.frost_armour < armour and b.pierce and not t.ups.get("reactive_armor"):
                        b.pierce -= 1    # a Fire Bullet carries on, and hits again next step
                        b.alive = True
                    else:
                        b.hit.add(t)
                        b.alive = bool(b.big and b.owner.ups.get("unstoppable"))
                    break
        self.clear_bullets()
        # bullets against bombs
        for b in self.bullets:
            for bomb in self.bombs:
                if b.alive and math.hypot(b.x - bomb.x, b.y - bomb.y) <= b.r + bomb.r:
                    b.alive = False
                    self.events.append(("hit", b.x, b.y))
                    if CFG["bullets_explode_bombs"]:
                        bomb.timer = 0
                    else:
                        self.bombs.remove(bomb)
                    break
        self.clear_bullets()

    def bullet_hit(self, b, t):
        owner = b.owner
        if owner.power_ready and owner is not t and owner.team == t.team and not t.post:
            owner.power_ready = False
            t.boost = 1 + limit("power_up") / 100                # no damage from a Power Up shot
            return
        if owner.player and t.team != 0:
            s = self.stats
            s["hits"] += not b.counted
            for twin in b.twins:         # a ship's two bullets are one shot
                twin.counted = True
            diagonal = math.hypot(self.grid.w * TILE, self.grid.h * TILE)
            s["bank"] = s["bank"] or b.bounced
            s["close"] = s["close"] or dist(self.player, t) <= self.player.blast + t.r
            s["long"] = s["long"] or math.dist(b.origin, (t.x, t.y)) >= diagonal * CFG["long_range_percent"] / 100
        self.damage(t, owner, cause="big_bullet" if b.big else "bullet")
        if t.team == owner.team:
            return
        if b.big and not t.alive and not t.decoy and not b.salvaged and owner.ups.get("salvage"):
            for twin in b.twins:
                twin.salvaged = True
            owner.big_left += limit("salvage", 1, self.mode)
        if b.element == "fire":
            self.wildfire(t, owner)
        elif b.element == "lightning" and owner.ups.get("chain_lightning"):
            for other in self.others_near(t, owner, limit("chain_lightning") * TILE)[:1]:
                self.zap(t, other)
                self.damage(other, owner, cause="lightning")

    def update_bombs(self, dt):
        for c in [c for c in self.barrels if c not in self.grid.temp]:       # broken some other way
            self.set_off(c, self.player)
        for bomb in self.bombs:
            bomb.timer -= dt
        for bomb in [b for b in self.bombs if b.timer <= 0]:
            self.bombs.remove(bomb)
            self.explode(bomb)

    def explode(self, bomb):
        owner = bomb.owner
        self.events.append(("barrel" if bomb.barrel else "blast", bomb.x, bomb.y))
        for t in self.tanks:
            near = t.gap_to(bomb.x, bomb.y) <= bomb.blast + t.girth * 0.5
            if not near or t.away or not self.grid.line_clear((bomb.x, bomb.y), t.nearest_part(bomb.x, bomb.y)):
                continue
            if owner is t and t.ups.get("friendly_bomb_immunity") or bomb.careful and t.team == owner.team:
                continue
            if t.shield:
                covered = self.covers(t, bomb.x, bomb.y)
                t.shield = None          # bombs break shields; the shield takes the blast
                if covered:
                    continue
            if owner.player and t.team != 0:
                diagonal = math.hypot(self.grid.w * TILE, self.grid.h * TILE)
                s = self.stats
                s["close"] = s["close"] or dist(self.player, t) <= self.player.blast + t.r
                s["long"] = s["long"] or dist(self.player, t) >= diagonal * CFG["long_range_percent"] / 100
            self.damage(t, owner, bomb=True, cause=self.barrel_kind if bomb.barrel else "mine" if bomb.arming is not None else "bomb")
            if owner.player and t.team != 0 and not t.alive and not (t.decoy or t.post):
                self.stats["bombed"] = True
        # bullets. As with other bullets, nothing stops a Big Bullet
        for b in self.bullets:
            if b.alive and not b.big and math.hypot(b.x - bomb.x, b.y - bomb.y) <= bomb.blast + b.r and \
                    self.grid.line_clear((bomb.x, bomb.y), (b.x, b.y)):
                b.alive = False
                self.events.append(("hit", b.x, b.y))
        self.clear_bullets()
        # walls
        def reached(c):
            left, top = c[0] * TILE, c[1] * TILE
            return math.hypot(bomb.x - max(left, min(bomb.x, left + TILE)),
                              bomb.y - max(top, min(bomb.y, top + TILE))) <= bomb.blast

        for c in [c for c in self.barrels if reached(c)]:
            self.set_off(c, owner, terrain.limit(self.barrel_kind, 2))
        everything = owner.ups.get("city_destruction")
        pushed = {s.cell for s in self.slides if s.kind == "wall"}
        for c in list(self.grid.temp):
            if reached(c) and (everything or c not in pushed):       # any bomb breaks temporary walls, City Builder's too
                del self.grid.temp[c]
        if everything:
            self.grid.walls -= {c for c in self.grid.walls if reached(c)}
