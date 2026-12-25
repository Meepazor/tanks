"""Levels and combat simulation. No pygame here, so it can be tested alone."""
import json
import math
import random
from collections import deque

from . import SETTINGS
from .upgrades import roll_enemy_upgrades

CFG = json.loads((SETTINGS / "settings.json").read_text())
TILE = CFG["tank_size"] * 1.2          # wall tile size
DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def level_tiles(position):
    scale = 1 + (position // 3) * 0.1
    w, h = CFG["start_level_tiles"]
    return round(w * scale), round(h * scale)


def enemy_count(position):
    return position // 3 + 2


def has_boss(position):
    return position > 0 and position % 4 == 0


def centre(cell):
    return (cell[0] + 0.5) * TILE, (cell[1] + 0.5) * TILE


def cell_of(x, y):
    return int(x // TILE), int(y // TILE)


def angle_diff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


class Grid:
    def __init__(self, w, h):
        self.w, self.h, self.walls = w, h, set()
        self.temp = {}                 # cell -> True if only bombs can destroy it

    def copy(self):
        g = Grid(self.w, self.h)
        g.walls = set(self.walls)
        return g

    def inside(self, c):
        return 0 <= c[0] < self.w and 0 <= c[1] < self.h

    def is_open(self, c):
        return self.inside(c) and c not in self.walls and c not in self.temp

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
                if n not in came:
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

    def solid_at(self, x, y, ghost=False):
        c = cell_of(x, y)
        return not self.inside(c) if ghost else not self.is_open(c)

    def box_free(self, x, y, half):
        if x - half < 0 or y - half < 0 or x + half > self.w * TILE or y + half > self.h * TILE:
            return False
        for cx in range(int((x - half) // TILE), int((x + half - 1e-6) // TILE) + 1):
            for cy in range(int((y - half) // TILE), int((y + half - 1e-6) // TILE) + 1):
                if (cx, cy) in self.walls or (cx, cy) in self.temp:
                    return False
        return True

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

    def trace(self, x, y, angle, bounces, ghost=False, step=6, length=1400):
        """Predicted bullet path as (x, y, bounces so far) points."""
        vx, vy = math.cos(angle) * step, math.sin(angle) * step
        used, points = 0, []
        for _ in range(int(length / step)):
            hit = False
            if self.solid_at(x + vx, y, ghost):
                vx, hit = -vx, True
            if self.solid_at(x, y + vy, ghost):
                vy, hit = -vy, True
            if hit:
                used += 1
                if used > bounces:
                    break
            x, y = x + vx, y + vy
            points.append((x, y, used))
        return points


def wall_stop_chance(position):
    """Positions 3, 5, 7 and so on get more walls."""
    return 0.05 if position >= 3 and position % 2 else 0.15


def generate_walls(grid, n, stop, rng):
    """The wall algorithm from section 3.1 of the GDD. `stop` is the chance to stop after each extra wall."""
    def place():
        free = [(x, y) for x in range(grid.w) for y in range(grid.h) if (x, y) not in grid.walls]
        wall = rng.choice(free)
        grid.walls.add(wall)
        if grid.connected():
            return True
        grid.walls.remove(wall)
        return False

    while True:                       # step 1: at least n walls
        if not place():
            return
        if len(grid.walls) >= n:
            break
    if rng.random() < stop:           # step 2
        return
    while place():                    # step 3
        if rng.random() < stop:
            return


class Level:
    def __init__(self, position, budget=0, categories="", seed=None):
        rng = random.Random(seed)
        self.key = rng.random()
        self.position = position
        self.categories = categories
        self.grid = Grid(*level_tiles(position))
        count = enemy_count(position)
        generate_walls(self.grid, count - 1, wall_stop_chance(position), rng)
        cells = [(x, y) for x in range(self.grid.w) for y in range(self.grid.h)
                 if self.grid.is_open((x, y))]
        self.player_cell = min(cells, key=lambda c: (c[0] - 1) ** 2 + (c[1] - self.grid.h + 2) ** 2)
        self.enemies = []             # (cell, shape index, is boss, upgrades)
        taken = []
        for i in range(count):
            for gap, spread in ((8, 3), (6, 2), (4, 1), (0, 1)):
                options = [c for c in cells if c != self.player_cell
                           and math.dist(c, self.player_cell) >= gap
                           and all(math.dist(c, t) >= spread for t in taken)]
                if options:
                    break
            cell = rng.choice(options)
            taken.append(cell)
            boss = has_boss(position) and i == 0
            ups = roll_enemy_upgrades(budget * (1.5 if boss else 1), self.categories, rng) if position else {}
            self.enemies.append((cell, i, boss, ups))


class Tank:
    def __init__(self, x, y, ups=None, team=1, player=False, shape=0, boss=False, armour=None):
        self.x, self.y = x, y
        self.ups, self.team, self.player, self.shape, self.boss = dict(ups or {}), team, player, shape, boss
        n = self.ups.get
        self.size = CFG["tank_size"] * CFG["tank_scale"] * (1.2 if boss else 1) * 0.96 ** n("smaller_tank", 0)
        self.r = self.size / 2
        self.half = min(self.r, TILE / 2 - 2)   # so a big tank still fits down a corridor
        self.speed = CFG["tank_speed"] * 1.1 ** n("faster_tank", 0)
        self.bullet_speed = CFG["bullet_speed"] * 1.1 ** n("faster_shots", 0)
        self.reload = 0.9 ** n("quick_reload", 0)
        self.max_bullets = CFG["max_bullets"] + n("more_bullets", 0) + 4 * n("bullet_hell", 0)
        self.rubber = bool(n("rubber_bullets", 0))
        self.ghost = bool(n("ghost_bullets", 0))
        self.bounces = n("bouncy_bullets", 0) + 3 * n("rubber_bullets", 0)
        self.max_bombs = 1 + n("more_bombs", 0)
        self.blast = CFG["bomb_blast_radius"] * 1.1 ** n("bigger_bombs", 0)
        self.bomb_size = CFG["bomb_radius"] * 1.1 ** n("bigger_bombs", 0)
        self.fuse = max(1.0, CFG["bomb_fuse"] - n("short_fuse", 0) - n("shorter_fuse", 0))
        self.walls_left = 1 + n("tank_engineering", 0) if n("temporary_wall", 0) else 0
        self.big_left = 1 + n("many_grand_bullets", 0) if n("big_bullet", 0) else 0
        self.rmb = None
        self.armour = n("tank_armor", 0) if armour is None else armour
        self.hull = 1.0
        self.alive = True
        # shields
        self.shield_kind = "full" if n("full_shield", 0) else "front" if n("front_shield", 0) else None
        self.shield_ready = self.shield_kind is not None
        self.shield = None              # "front", "full" or "bubble" while raised
        self.shield_time = 0.0
        if n("tank_bubble", 0):
            self.shield, self.shield_time = "bubble", CFG["bubble_duration"]
        self.dash_ready = bool(n("dash", 0))
        self.dash_time = self.momentum_time = 0.0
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
        self.bank_angle = self.seen = None
        self.look = 0.0
        self.bumped, self.avoid = None, 0.0


class Bullet:
    def __init__(self, owner, x, y, angle, big=False):
        self.owner, self.x, self.y, self.big = owner, x, y, big
        speed = owner.bullet_speed * owner.boost * (0.5 if big else 1)
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.r = CFG["bullet_radius"] * (1.5 if big else 1)
        self.bounces = (1 if owner.ups.get("bouncy_big_bullets") else 0) if big else owner.bounces
        self.rubber = owner.rubber and not big
        self.ghost = owner.ghost and not big
        self.origin = (owner.x, owner.y)
        self.bounced = False
        self.age = 0.0
        self.alive = True


class Bomb:
    def __init__(self, owner, x, y):
        self.owner, self.x, self.y = owner, x, y
        self.timer, self.blast, self.r = owner.fuse, owner.blast, owner.bomb_size


class Combat:
    """One attempt at a level. `events` collects things to play sounds or effects for."""

    def __init__(self, level, run, seed=None):
        self.level, self.run = level, run
        self.grid = level.grid.copy()
        self.rng = random.Random(seed)
        self.bullets, self.bombs, self.events, self.scraps = [], [], [], []
        self.time = 0.0
        self.start_gold = run.gold
        self.stats = {"lmb": 0, "rmb": 0, "wasd": False, "shots": 0, "hits": 0, "deflected": 0,
                      "bank": False, "friendly": False, "close": False, "long": False, "scraps": 0.0}
        px, py = centre(level.player_cell)
        self.player = Tank(px, py, run.owned, team=0, player=True)
        self.player.rmb = run.rmb
        self.tanks_all = [self.player]
        self.enemies, self.originals = [], []
        for cell, shape, boss, ups in level.enemies:
            t = Tank(*centre(cell), ups, shape=shape, boss=boss)
            self.setup_ai(t, self.rng.choice(("direct", "lead", "middle")),
                          self.rng.choice(("chase", "random", "patrol")))
            alt = [n for n, k in (("wall", "temporary_wall"), ("big", "big_bullet")) if ups.get(k)]
            if ups.get("bombertank"):
                t.rmb = self.rng.choice(alt) if alt else "bomb"
            self.enemies.append(t)
            self.originals.append(t)
            self.tanks_all.append(t)
            for _ in range(ups.get("friendly", 0)):
                self.spawn(t, {"better": ups.get("better_friendlies")})
        self.friend_links = []
        for record in run.friendlies:
            t = self.spawn(self.player, {"better": run.count("better_friendlies")}, record["armour"])
            self.friend_links.append((t, record))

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

    def spawn(self, parent, extra, armour=0):
        """A basic tank created by Friendly or Splitting, next to its parent."""
        used = {cell_of(t.x, t.y) for t in self.tanks_all if t.alive}
        here = cell_of(parent.x, parent.y)
        path = self.grid.search(here, lambda c: c not in used)
        x, y = centre(path[-1]) if path else (parent.x, parent.y)
        ups = {"faster_shots": 1, "faster_tank": 1} if extra.get("better") else {}
        if extra.get("better") and parent.team == 1:
            armour = 1
        t = Tank(x, y, ups, team=parent.team, shape=parent.shape, armour=armour)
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
        return [t for t in self.tanks if t.team != tank.team]

    @property
    def result(self):
        if not self.player.alive:
            return "lost"
        if not any(e.alive for e in self.enemies):
            return "won"
        return None

    def achievements(self):
        s = self.stats
        checks = {
            "sniper": s["lmb"] and s["shots"] and s["hits"] >= s["shots"],
            "main_fire_only": s["lmb"] and not s["rmb"],
            "alternate_fire_only": s["rmb"] and not s["lmb"],
            "passive": not s["lmb"] and not s["rmb"],
            "broken_down": not s["wasd"],
            "speedrun": self.time < 10,
            "bank_shot_artist": s["bank"],
            "deflector": s["deflected"] >= 3,
            "friendly_enemy_fire": s["friendly"],
            "demolition_expert": bool(self.level.grid.walls) and not self.grid.walls,
            "very_close_quarters": s["close"],
            "long_range": s["long"],
        }
        return [name for name, ok in checks.items() if ok]

    # ---- actions ----
    def muzzle(self, tank, extra=8):
        reach = tank.r + extra
        return tank.x + math.cos(tank.aim) * reach, tank.y + math.sin(tank.aim) * reach

    def fire(self, tank, big=False):
        if not tank.alive or tank.cooldown > 0:
            return False
        if big:
            if tank.big_left <= 0:
                return False
        elif sum(1 for b in self.bullets if b.owner is tank and not b.big) >= tank.max_bullets:
            return False
        x, y = self.muzzle(tank)
        base = CFG["player_fire_delay"] if tank.player else self.rng.uniform(*CFG["enemy_fire_delay"])
        tank.cooldown = base * tank.reload
        tank.shield = None               # shooting drops a shield
        if big:
            tank.big_left -= 1
        b = Bullet(tank, x, y, tank.aim, big)
        if tank.player:
            self.stats["shots"] += 1
        self.events.append(("shoot", x, y))
        if not self.grid.line_clear((tank.x, tank.y), (x, y), ghost=b.ghost):
            if not b.bounces:            # barrel is against a wall
                self.hit_wall(b, cell_of(x, y))
                self.events.append(("hit", tank.x, tank.y))
                return True
            b.x, b.y = tank.x, tank.y    # start inside the barrel so it can bounce
        self.bullets.append(b)
        return True

    def drop_bomb(self, tank):
        if not tank.alive or sum(1 for b in self.bombs if b.owner is tank) >= tank.max_bombs:
            return False
        tx, ty = self.muzzle(tank, CFG["bomb_place_distance"])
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

    def build_wall(self, tank):
        if not tank.alive or tank.walls_left <= 0:
            return False
        for reach in (tank.r + TILE * 0.5, tank.r + TILE):
            c = cell_of(tank.x + math.cos(tank.aim) * reach, tank.y + math.sin(tank.aim) * reach)
            left, top = c[0] * TILE, c[1] * TILE
            clear = all(math.hypot(t.x - max(left, min(t.x, left + TILE)),
                                   t.y - max(top, min(t.y, top + TILE))) > t.half * 1.42
                        for t in self.tanks)
            if self.grid.is_open(c) and clear:
                self.grid.temp[c] = bool(tank.ups.get("city_builder"))
                tank.walls_left -= 1
                tank.shield = None
                self.events.append(("place", *centre(c)))
                return True
        return False

    def alternate(self, tank):
        if tank.rmb == "bomb":
            return self.drop_bomb(tank)
        if tank.rmb == "wall":
            return self.build_wall(tank)
        if tank.rmb == "big":
            return self.fire(tank, big=True)
        return False

    def raise_shield(self, tank):
        if not tank.alive or not tank.shield_ready or tank.shield:
            return False
        tank.shield, tank.shield_time, tank.shield_ready = tank.shield_kind, CFG["shield_duration"], False
        self.events.append(("click", tank.x, tank.y))
        return True

    def dash(self, tank):
        if not tank.alive or not tank.dash_ready:
            return False
        tank.dash_ready = False
        tank.dash_time = 3 + tank.ups.get("longer_dash", 0)
        return True

    def covers(self, tank, x, y):
        """Does the tank's raised shield face the point (x, y)?"""
        if not tank.shield:
            return False
        return tank.shield != "front" or abs(angle_diff(math.atan2(y - tank.y, x - tank.x), tank.aim)) < math.pi / 3

    # ---- damage ----
    def damage(self, tank, attacker, bomb=False, rubber=False):
        if not tank.alive or tank.protect > 0:
            return
        if attacker is tank:
            if tank.ups.get("friendly_bomb_immunity" if bomb else "friendly_fire_immunity"):
                return
        if attacker.team == 1 and tank.team == 1:
            self.stats["friendly"] = True
        if tank.armour > 0:
            tank.armour -= 1
            self.events.append(("hit", tank.x, tank.y))
            if tank.player:
                self.run.lose_one("tank_armor")
            for friend, record in getattr(self, "friend_links", []):
                if friend is tank:
                    record["armour"] = 0
            return
        if attacker is tank and not bomb and tank.ups.get("friendly_fire_defence"):
            return
        tank.hull -= 0.5 if rubber else 1
        if tank.hull <= 0:
            self.destroy(tank, attacker)

    def destroy(self, tank, attacker):
        tank.alive = False
        self.events.append(("death", tank.x, tank.y))
        if attacker.alive and attacker is not tank and attacker.ups.get("momentum"):
            attacker.momentum_time = 2.0
        if tank in self.originals and self.run.count("scraps"):
            self.scraps.append((tank.x, tank.y))
        for friend, record in self.friend_links:
            if friend is tank:           # lost for good
                self.run.friendlies.remove(record)
                self.run.lose_one("friendly")
        if tank.ups.get("splitting"):
            for _ in range(2):
                self.spawn(tank, {})

    # ---- movement ----
    def move(self, tank, dx, dy, dt, max_step=None):
        length = math.hypot(dx, dy)
        tank.vx = tank.vy = 0.0
        tank.moving = False
        tank.bumped = None
        if length < 1e-6:
            return
        speed = tank.speed * tank.boost
        if tank.dash_time > 0:
            speed *= 2
        if tank.momentum_time > 0:
            speed *= 1.5
        step = min(speed * dt, max_step if max_step is not None else 1e9, TILE / 4)
        ox, oy = tank.x, tank.y
        for sx, sy in ((dx / length * step, 0), (0, dy / length * step)):
            nx, ny = tank.x + sx, tank.y + sy
            if not self.grid.box_free(nx, ny, tank.half):
                continue
            blocker = next((
                o for o in self.tanks
                if o is not tank and math.hypot(nx - o.x, ny - o.y) < tank.half + o.half
                and math.hypot(nx - o.x, ny - o.y) < math.hypot(tank.x - o.x, tank.y - o.y)), None)
            if blocker:
                tank.bumped = blocker
            else:
                tank.x, tank.y = nx, ny
        tank.vx, tank.vy = (tank.x - ox) / dt, (tank.y - oy) / dt
        tank.moving = math.hypot(tank.x - ox, tank.y - oy) > 1e-3
        if tank.moving:
            tank.heading = math.atan2(tank.y - oy, tank.x - ox)

    # ---- AI ----
    def threat(self, tank, window=0.3):
        """A bullet that will reach this tank very soon, or None."""
        for b in self.bullets:
            if b.owner is tank and b.age < 0.3:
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
            allies = [t for t in self.tanks if t.team == tank.team and t is not tank]
            seen = [t for t in allies if self.grid.line_clear((tank.x, tank.y), (t.x, t.y), ghost=tank.ghost)]
            if seen:
                return min(seen, key=lambda t: dist(tank, t))
        foes = self.foes(tank)
        if not foes:
            return None
        if tank.shoot_style == "random_target":
            if getattr(tank, "victim", None) not in foes:
                tank.victim = self.rng.choice(foes)
            return tank.victim
        seen = [t for t in foes if self.grid.line_clear((tank.x, tank.y), (t.x, t.y), ghost=tank.ghost)]
        return min(seen or foes, key=lambda t: dist(tank, t))

    def aim_point(self, tank, target):
        now = (target.x, target.y)
        if tank.shoot_style not in ("lead", "middle"):
            return now
        rx, ry = target.x - tank.x, target.y - tank.y
        a = target.vx ** 2 + target.vy ** 2 - tank.bullet_speed ** 2
        b = 2 * (rx * target.vx + ry * target.vy)
        disc = b * b - 4 * a * (rx * rx + ry * ry)
        t = (-b - math.sqrt(disc)) / (2 * a) if disc >= 0 and a else 0
        lead = (target.x + target.vx * max(t, 0), target.y + target.vy * max(t, 0))
        if tank.shoot_style == "lead":
            return lead
        return (now[0] + lead[0]) / 2, (now[1] + lead[1]) / 2

    def ally_in_way(self, tank, point):
        dx, dy = point[0] - tank.x, point[1] - tank.y
        d = math.hypot(dx, dy) or 1
        for o in self.tanks:
            if o is tank or o.team != tank.team:
                continue
            along = ((o.x - tank.x) * dx + (o.y - tank.y) * dy) / d
            across = abs((o.x - tank.x) * dy - (o.y - tank.y) * dx) / d
            if 0 < along < d and across < o.r + CFG["bullet_radius"] + 2:
                return True
        return False

    def find_bank_shot(self, tank, target):
        offset = self.rng.random() * math.tau / 72
        for i in range(72):
            angle = offset + i * math.tau / 72
            path = self.grid.trace(tank.x, tank.y, angle, tank.bounces, tank.ghost)
            for x, y, used in path:
                if used and math.hypot(x - target.x, y - target.y) < target.r:
                    return angle
                if any(o is not target and (o is not tank or used) and math.hypot(x - o.x, y - o.y) < o.r
                       for o in self.tanks if o.team == tank.team):
                    break
        return None

    def flee_path(self, tank, here):
        near = [b for b in self.bombs if dist(tank, b) < b.blast + tank.r + TILE * 0.5]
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

    def steer(self, tank, dt):
        here = cell_of(tank.x, tank.y)
        flee = self.flee_path(tank, here)
        tank.wander = max(0, tank.wander - dt)
        tank.repath -= dt
        tank.avoid = max(0, tank.avoid - dt)
        if flee:
            tank.path = flee
        elif tank.move_style == "chase" and tank.wander <= 0 and not tank.avoid:
            foes = self.foes(tank)
            if foes:
                prey = min(foes, key=lambda t: dist(tank, t))
                if dist(tank, prey) < 2 * TILE:
                    tank.wander, tank.path = 3.0, []
                elif tank.repath <= 0:
                    goal = cell_of(prey.x, prey.y)
                    tank.path = self.grid.search(here, lambda c: c == goal)
                    tank.repath = 0.5
        if not tank.path:
            if tank.move_style == "patrol" and tank.patrol and not tank.avoid:
                if here not in tank.patrol:
                    tank.path = self.grid.search(here, lambda c: c in tank.patrol)
                else:
                    if here == tank.patrol[-1]:
                        tank.patrol.reverse()
                    tank.path = tank.patrol[tank.patrol.index(here):]
            if not tank.path:
                options = self.grid.neighbours(here)
                if options:
                    tank.path = [here, self.rng.choice(options)]
        if not tank.path:
            return
        if tank.path[0] != here and not self.grid.is_open(tank.path[0]):
            tank.path = []               # a new wall is in the way
            return
        tx, ty = centre(tank.path[0])
        gap = math.hypot(tx - tank.x, ty - tank.y)
        if gap < 2:
            tank.path.pop(0)
            return
        self.move(tank, tx - tank.x, ty - tank.y, dt, max_step=gap)
        other = tank.bumped
        if other and other.team == tank.team:    # both back off, so neither keeps pushing
            if not tank.avoid or not tank.moving:
                self.back_off(tank, other)
            if not other.player and not other.avoid:
                self.back_off(other, tank)
        tank.stuck = 0 if tank.moving else tank.stuck + dt
        if tank.stuck > 0.5:                     # snagged on something else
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
        elif tank.dash_ready:
            self.dash(tank)

    def think(self, tank, dt):
        self.steer(tank, dt)
        if not tank.alive:
            return
        self.defend(tank)
        tank.look -= dt
        if tank.look <= 0 or not (tank.seen and tank.seen[0].alive):
            tank.look = 0.1
            target = self.choose_target(tank)
            if target is None:
                tank.seen = None
                return
            ally = target.team == tank.team
            point = (target.x, target.y) if ally else self.aim_point(tank, target)
            here, br = (tank.x, tank.y), CFG["bullet_radius"]
            direct = (self.grid.line_clear(here, (target.x, target.y), br, tank.ghost)
                      and self.grid.line_clear(here, point, br, tank.ghost))
            tank.seen = (target, point, direct)
        target, point, direct = tank.seen
        ally = target.team == tank.team
        if tank.rmb == "bomb" and not ally and dist(tank, target) < 2 * TILE:
            self.drop_bomb(tank)
        want = math.atan2(point[1] - tank.y, point[0] - tank.x)
        banking = False
        if not ally and tank.ups.get("bank_shots") and tank.bounces:
            tank.think_bank -= dt
            if tank.think_bank <= 0:
                tank.think_bank = 0.5 + self.rng.random() * 0.2
                tank.bank_angle = self.find_bank_shot(tank, target)
            if tank.bank_angle is not None:
                want, banking = tank.bank_angle, True
        turn = math.radians(CFG["enemy_turret_turn_degrees"]) * dt
        tank.aim += max(-turn, min(turn, angle_diff(want, tank.aim)))
        if tank.shield or abs(angle_diff(want, tank.aim)) > 0.06 or not (direct or banking):
            return                       # hold fire while shielded or without a shot
        careful = CFG["enemies_avoid_hitting_allies"] and not ally and not banking
        if careful and self.ally_in_way(tank, point):
            return
        if tank.rmb == "big" and tank.big_left and tank.cooldown <= 0:
            self.fire(tank, big=True)
        else:
            self.fire(tank)

    # ---- update ----
    def update(self, dt, move=(0, 0), aim=None):
        if self.result:
            if self.result == "won" and self.scraps:     # a moment to drive over the last scraps
                self.move(self.player, move[0], move[1], dt)
                self.collect_scraps()
            return
        self.time += dt
        for t in self.tanks:
            for attr in ("cooldown", "dash_time", "momentum_time", "protect"):
                setattr(t, attr, max(0, getattr(t, attr) - dt))
            if t.shield:
                t.shield_time -= dt
                if t.shield_time <= 0:
                    t.shield = None
        p = self.player
        if aim:
            p.aim = math.atan2(aim[1] - p.y, aim[0] - p.x)
        if move[0] or move[1]:
            self.stats["wasd"] = True
        self.move(p, move[0], move[1], dt)
        for t in self.tanks:
            if not t.player:
                self.think(t, dt)
        self.update_bullets(dt)
        self.update_bombs(dt)
        self.collect_scraps()

    def collect_scraps(self):
        p = self.player
        for s in list(self.scraps):
            if math.hypot(p.x - s[0], p.y - s[1]) < p.r + 8:
                self.scraps.remove(s)
                self.stats["scraps"] += 0.5
                self.events.append(("click", *s))

    def hit_wall(self, bullet, cell):
        """A bullet touching a temporary wall destroys it, unless it is a City Builder wall."""
        if self.grid.temp.get(cell) is False:
            del self.grid.temp[cell]

    def advance(self, b, dt):
        hit = False
        for axis in (0, 1):
            nx = b.x + (b.vx * dt if axis == 0 else 0)
            ny = b.y + (b.vy * dt if axis == 1 else 0)
            if self.grid.solid_at(nx, ny, b.ghost):
                temp = self.grid.temp.get(cell_of(nx, ny))
                self.hit_wall(b, cell_of(nx, ny))
                if temp is False:        # both are used up
                    b.alive = False
                    break
                hit = True
                if axis == 0:
                    b.vx = -b.vx
                else:
                    b.vy = -b.vy
            else:
                b.x, b.y = nx, ny
        if hit:
            self.events.append(("hit", b.x, b.y))
            if b.bounces <= 0:
                b.alive = False
            b.bounces -= 1
            b.bounced = True

    def update_bullets(self, dt):
        for b in self.bullets:
            b.age += dt
            self.advance(b, dt)
        # bullets against bullets
        for i, a in enumerate(self.bullets):
            for b in self.bullets[i + 1:]:
                if not (a.alive and b.alive) or (a.big and b.big) or math.hypot(a.x - b.x, a.y - b.y) > a.r + b.r:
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
                gap = math.hypot(b.x - t.x, b.y - t.y)
                own = b.owner is t
                if own and b.age < 0.3 and not b.bounced:
                    continue
                if own and t.ups.get("friendly_fire_immunity"):
                    continue
                if gap <= t.r + 9 + b.r and self.covers(t, b.x, b.y):
                    nx, ny = (b.x - t.x) / (gap or 1), (b.y - t.y) / (gap or 1)
                    dot = b.vx * nx + b.vy * ny
                    if dot < 0:
                        b.vx, b.vy = b.vx - 2 * dot * nx, b.vy - 2 * dot * ny
                        self.events.append(("hit", b.x, b.y))
                        if b.rubber:     # one rubber bullet breaks a shield
                            t.shield, b.alive = None, False
                    break
                if gap <= t.r * 0.9 + b.r:
                    b.alive = False
                    self.events.append(("hit", b.x, b.y))
                    self.bullet_hit(b, t)
                    break
        self.bullets = [b for b in self.bullets if b.alive]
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
        self.bullets = [b for b in self.bullets if b.alive]

    def bullet_hit(self, b, t):
        owner = b.owner
        if owner.power_ready and owner is not t and owner.team == t.team:
            owner.power_ready = False
            t.boost = 1.2                # no damage from a Power Up shot
            return
        if owner.player and t.team != 0:
            s = self.stats
            s["hits"] += 1
            diagonal = math.hypot(self.grid.w * TILE, self.grid.h * TILE)
            s["bank"] = s["bank"] or b.bounced
            s["close"] = s["close"] or dist(self.player, t) <= self.player.blast + t.r
            s["long"] = s["long"] or math.dist(b.origin, (t.x, t.y)) >= diagonal * CFG["long_range_percent"] / 100
        self.damage(t, owner, rubber=b.rubber)

    def update_bombs(self, dt):
        for bomb in self.bombs:
            bomb.timer -= dt
        for bomb in [b for b in self.bombs if b.timer <= 0]:
            self.bombs.remove(bomb)
            self.explode(bomb)

    def explode(self, bomb):
        owner = bomb.owner
        self.events.append(("blast", bomb.x, bomb.y))
        for t in self.tanks:
            near = math.hypot(t.x - bomb.x, t.y - bomb.y) <= bomb.blast + t.r * 0.5
            if not near or not self.grid.line_clear((bomb.x, bomb.y), (t.x, t.y)):
                continue
            if owner is t and t.ups.get("friendly_bomb_immunity"):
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
            self.damage(t, owner, bomb=True)
        # walls
        def reached(c):
            left, top = c[0] * TILE, c[1] * TILE
            return math.hypot(bomb.x - max(left, min(bomb.x, left + TILE)),
                              bomb.y - max(top, min(bomb.y, top + TILE))) <= bomb.blast

        everything = owner.ups.get("city_destruction")
        for c, city in list(self.grid.temp.items()):
            if reached(c) and (city or everything or owner.ups.get("town_destruction")):
                del self.grid.temp[c]
        if everything:
            self.grid.walls -= {c for c in self.grid.walls if reached(c)}
