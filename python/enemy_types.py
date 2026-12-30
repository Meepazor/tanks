"""The special types of enemy: Sniper, Rusher, Heavy and Support. The rest are basic, and handled by core.py."""
import json
import math
import random

from . import SETTINGS, challenges, core
from .upgrades import UPGRADES
from .wording import phrase

FILE = "settings/enemies.json"
CONFIG = json.loads((SETTINGS / "enemies.json").read_text(encoding="utf-8"))
TYPES = CONFIG["types"]
BY_NAME = {t["internal_name"]: t for t in TYPES}
LIMITS_NEEDED = {"sniper": 3, "rusher": 3, "heavy": 1, "support": 3}
STYLES = {"sniper": ("direct", "random"), "rusher": ("lead", "chase"), "heavy": ("middle", "chase"),
          "support": ("direct", "random")}       # how each shoots and moves, unless a function below says otherwise
JOBS = {"protect": ("rusher", "heavy"), "destroy": ("heavy",)}       # who goes for the base, or guards the command post


def check():
    """Say what is wrong with the settings at once, rather than stopping in the middle of a run."""
    for t in TYPES:
        name = t["internal_name"]
        if name not in LIMITS_NEEDED:
            raise ValueError(phrase("problems.enemy_type", file=FILE, name=name, known=", ".join(LIMITS_NEEDED)))
        if len(t.get("limits", [])) < LIMITS_NEEDED[name]:
            raise ValueError(phrase("problems.upgrade_limits", file=FILE, name=t["name"], needed=LIMITS_NEEDED[name]))
    for u in UPGRADES:
        for name in u.get("not_for", ()):
            if name not in LIMITS_NEEDED:
                raise ValueError(phrase("problems.enemy_type", file="settings/upgrades.json", name=name,
                                        known=", ".join(LIMITS_NEEDED)))


check()


def limit(name, number=1):
    """One of a type's limits from enemies.json, counted from 1."""
    return BY_NAME[name]["limits"][number - 1]


def choose(key, position, count, every=False, challenge=challenges.FIRST):
    """Which of a level's enemies are special: {enemy number: type}. The rest are basic.
    It has its own random numbers, so switching types off changes nothing else about a level.
    `every` is for a level that must have one of each, as with the final boss."""
    if not CONFIG["enabled"]:
        return {}
    rng, chosen = random.Random(f"types {key!r}"), {}
    normal = range(1 if core.has_boss(position) else 0, count)
    if every:
        names = [t["internal_name"] for t in TYPES]
        return dict(zip(rng.sample(normal, len(names)), names))
    most, starts = CONFIG["most_percent"], {t["internal_name"]: t["from"] for t in TYPES}
    changed = challenges.rule(challenge, "special_enemies")
    if changed:
        starts["heavy"], most = min(changed[0], starts["heavy"]), max(changed[1], most)
    room = int(count * most / 100 + 1e-9)
    for number in rng.sample(normal, max(0, min(room, len(normal)))):
        names = list(chosen.values())
        options = [t for t in TYPES if position >= starts[t["internal_name"]] and names.count(t["internal_name"]) < t["most"]]
        if options and rng.random() < CONFIG["chance"] / 100:
            chosen[number] = rng.choices(options, [t["weight"] for t in options])[0]["internal_name"]
    return chosen


def summary(names):
    """'Sniper, Rusher x2', in the order they are in enemies.json."""
    names = list(names)
    return ", ".join(t["name"] + (f" x{n}" if n > 1 else "") for t in TYPES if (n := names.count(t["internal_name"])))


def prepare(tank, name):
    """Turn a basic enemy into one of the types. Its percentages come on top of its upgrades and its mode."""
    kind = BY_NAME[name]
    tank.type, tank.plain_reload = name, tank.reload
    tank.set_size(tank.size * kind["size"] / 100)
    tank.speed *= kind["speed"] / 100
    tank.bullet_speed *= kind["bullet_speed"] / 100
    tank.reload *= kind["reload"] / 100
    tank.turret_turn = kind["turret_turn"] / 100
    tank.shoot_style, tank.move_style = STYLES[name]
    tank.path, tank.patrol = [], []
    tank.special = limit("support") / 2 if name == "support" else 0.0


def volunteers(tanks, goal):
    """The half of the enemies that go for the base or guard the command post, starting with the types that suit it."""
    keen = [t for t in tanks if t.type in JOBS[goal]]
    return (keen + [t for t in tanks[::2] + tanks[1::2] if not t.type])[:(len(tanks) + 1) // 2]


def act(combat, tank, dt):
    """The type's own move. Returns True when it is too busy to drive and shoot as usual."""
    if tank.type == "sniper" and tank.sight is not None:
        take_aim(combat, tank, dt)
        return True
    if tank.type == "support":
        give_ward(combat, tank, dt)
    return False


def ready(combat, tank, target, breaching):
    """Asked when an enemy has a shot and is about to take it."""
    if tank.type == "sniper":            # its warning line comes first
        if combat.loaded(tank):
            tank.sight = limit("sniper")
            combat.events.append(("click", tank.x, tank.y))
        return False
    return tank.type != "rusher" or breaching or core.dist(tank, target) <= limit("rusher") * core.TILE


# ---- Sniper ----
def take_aim(combat, tank, dt):
    """Stand still with a line showing the shot. It follows its target at first, then holds still, then fires."""
    tank.sight -= dt
    tank.moving, tank.vx, tank.vy = False, 0.0, 0.0
    tank.shown = max(tank.shown, 0.2)    # the line gives it away in a cloud
    target, hold = tank.seen[0] if tank.seen else None, limit("sniper", 2)
    if target and target.alive and not target.away and tank.sight > hold:
        x, y = combat.gun_point(tank)
        later = hold + math.hypot(target.x - x, target.y - y) / tank.bullet_speed
        point = target.x + target.vx * later, target.y + target.vy * later
        width = core.CFG["bullet_radius"]
        if not combat.grid.line_clear((x, y), point, width, tank.ghost):
            point = target.x, target.y
        if combat.grid.line_clear((x, y), point, width, tank.ghost):         # or else it waits for you to come back
            turn = math.radians(core.CFG["enemy_turret_turn_degrees"]) * tank.turret_turn * dt
            tank.aim += max(-turn, min(turn, core.angle_diff(math.atan2(point[1] - y, point[0] - x), tank.aim)))
    if tank.sight > 0:
        return
    tank.sight = None
    far = tank.x + math.cos(tank.aim) * 1400, tank.y + math.sin(tank.aim) * 1400
    if target and core.CFG["enemies_avoid_hitting_allies"] and combat.ally_in_way(
            tank, (target.x, target.y) if target.alive else far):
        tank.cooldown = 0.5              # one of its own has driven into the line
        return
    combat.fire(tank)


def aim_lines(combat):
    """The line of each Sniper that is aiming: (its points, whether it has stopped following its target)."""
    return [([(x, y) for x, y, _ in combat.grid.trace(*gun, tank.aim, 0, tank.ghost)], tank.sight <= limit("sniper", 2))
            for tank in combat.tanks if tank.sight is not None for gun in combat.guns(tank)]


# ---- Heavy ----
def plated(tank, x, y):
    """Is the point (x, y) on the side covered by a Heavy's plate?"""
    side = math.atan2(y - tank.y, x - tank.x)
    return tank.type == "heavy" and abs(core.angle_diff(side, tank.aim)) < math.radians(limit("heavy")) / 2


# ---- Support ----
def friends_of(combat, tank):
    return [t for t in combat.tanks if t.team == tank.team and t.type != "support" and not (t.post or t.decoy)]


def give_ward(combat, tank, dt):
    friends = friends_of(combat, tank)
    if not friends:
        tank.reload = tank.plain_reload          # nobody is left to help, so it fights
    tank.special = max(0.0, tank.special - dt)
    near = [t for t in friends if not t.warded and not t.away and core.dist(t, tank) <= limit("support", 2) * core.TILE]
    if tank.special <= 0 and near and sum(t.ward is tank for t in combat.tanks) < limit("support", 3):
        friend = min(near, key=lambda t: core.dist(t, tank))
        friend.ward, tank.special = tank, limit("support")
        combat.events.append(("click", friend.x, friend.y))


# ---- where a Sniper or a Support goes ----
def route(combat, tank, here):
    """Its next path: a Sniper looks for a view of its target from far away, and a Support stays near other enemies."""
    if not combat.routes or tank.path and tank.repath > 0:
        return tank.path
    foes, tile = combat.visible_foes(tank), core.TILE
    prey = min(foes, key=lambda t: core.dist(tank, t), default=None)
    if tank.type == "sniper":
        keep = limit("sniper", 3) * tile
        if not prey:
            return tank.path
        if tank.path and min(core.dist(tank, prey), core.dist_to(prey, core.centre(tank.path[-1]))) >= keep:
            tank.repath = 0.5
            return tank.path

        def fits(spot):
            return core.dist_to(tank, spot) <= 8 * tile and core.dist_to(prey, spot) >= keep

        def score(spot):
            clear = combat.grid.line_clear(spot, (prey.x, prey.y), core.CFG["bullet_radius"], tank.ghost)
            return 5 * clear - abs(core.dist_to(prey, spot) / tile - limit("sniper", 3) - 2) / 2 + min(
                2, core.dist_to(tank, spot) / tile)
    else:
        friends = friends_of(combat, tank)
        if not friends:
            return tank.path
        friend = min(friends, key=lambda t: core.dist(tank, t))

        def fits(spot):
            return tile < core.dist_to(friend, spot) <= min(3, limit("support", 2)) * tile

        def score(spot):
            return core.dist_to(prey, spot) / tile if prey else 0
    grid = combat.grid
    spots = [c for c in ((x, y) for x in range(grid.w) for y in range(grid.h))
             if c != here and grid.is_open(c) and c not in grid.ice and fits(core.centre(c))]
    combat.routes -= 1                   # only a few enemies choose at once, so no step is held up
    tank.repath = 1.0
    if not spots:
        return tank.path
    best = max(combat.rng.sample(spots, min(len(spots), 12)), key=lambda c: score(core.centre(c)))
    return grid.search(here, lambda c: c == best) or tank.path
