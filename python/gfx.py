"""Pixel-art drawing: bitmap font and sprites, loaded from font.json and sprites.json."""
import json
import math

import pygame

from . import SETTINGS, enemy_types, terrain
from .canvas import crisp
from .colours import BOTH, EFFECTS as EFFECT_COLOURS, RETRO, SPRITES as COLOURS
from .core import CFG, FROST_CELL, TILE
from .effects import EFFECTS
from .ground import Ground
from .upgrades import limit

GLYPHS = {k: [int(row, 16) for row in v.split()] for k, v in json.loads((SETTINGS / "font.json").read_text()).items()}
SPRITES = json.loads((SETTINGS / "sprites.json").read_text())


class PixelFont:
    """A 5x7 capital-letter font. `pixel` is the layout size of one of its pixels."""

    def __init__(self, pixel, scale):
        self.scale, self.cache = scale, {}
        self.pixel = pixel * scale       # on screen
        whole = int(self.pixel + 1e-6)
        if whole / self.pixel > 0.9:
            self.pixel = whole           # a slightly smaller whole size is sharper

    def size(self, message):
        """In layout units, like every other position."""
        return max(0, len(message) * 6 - 1) * self.pixel / self.scale, 7 * self.pixel / self.scale

    def render(self, message, antialias, colour):
        key = (message, tuple(colour))
        if key not in self.cache:
            if len(self.cache) > 600:
                self.cache.clear()
            w = max(1, len(message) * 6 - 1)
            surf = pygame.Surface((w, 7), pygame.SRCALPHA)
            surf.fill((*colour, 0))      # so soft edges keep the text's colour
            for i, char in enumerate(message.upper()):
                for y, bits in enumerate(GLYPHS.get(char, GLYPHS["?"])):
                    for x in range(5):
                        if bits & (16 >> x):
                            surf.fill(colour, (i * 6 + x, y, 1, 1))
            self.cache[key] = crisp(surf, (w * self.pixel, 7 * self.pixel))
        return self.cache[key]


def sprite(rows, palette):
    """Turn rows of characters into a surface. '.' is transparent unless the palette colours it."""
    surf = pygame.Surface((len(rows[0]), len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, char in enumerate(row):
            if char in palette:
                surf.fill(palette[char], (x, y, 1, 1))
    return surf


_cache = {}


def cached(key, make):
    if key not in _cache:
        _cache[key] = make()
    return _cache[key]


def tile(name):
    return cached(name, lambda: sprite(SPRITES[name], COLOURS[name]))


def tank_part(part, look, pixels, angle):
    """A hull or turret, a biplane or its gun, or a ship or one of its guns, resized and turned in 16 steps."""
    step = round(angle / (math.pi / 8)) % 16
    base = part.split("_")[-1]           # "sniper_gun" is a kind of gun

    def make():
        palette = COLOURS["types"] | {"o": COLOURS["o"], "t": look["tracks"], "l": look["track_light"],
                   "b": look["body"], "h": look["highlight"]}
        if base in ("gun", "cannon"):    # stands out from the rest, to show where it is aiming
            palette["l"] = palette["h"] = GUN_COLOUR
        img = sprite(SPRITES[part], palette)
        whole = 11 if base in ("plane", "gun") else len(SPRITES["hull"])     # wings reach a little past the edge
        size = max(6, round(len(SPRITES[part][0]) * pixels / whole))
        if base == "cannon":             # any smaller and its thin barrel would vanish
            size = max(size, len(SPRITES[part]))
        img = pygame.transform.scale(img, (size, size))
        return pygame.transform.rotate(img, -step * 22.5)

    return cached((part, tuple(look["body"]), pixels, step), make)


_shadows = {}
GUN_COLOUR = BOTH["gun"]


PARTS = {"tank": ("hull", "turret"), "plane": ("plane", "gun"), "ship": ("ship", "cannon"),
         "train": ("engine", "turret")}  # body and gun
GUN_SPOTS = (-0.45, 0.45)                # where a ship's guns are along it, compared with a tank's size


def parts_of(craft, kind=None):
    """The names of its body and gun sprites. Each special type of enemy has its own, or uses the normal ones."""
    return tuple(own if (own := f"{kind}_{part}") in SPRITES else part for part in PARTS[craft])


def rails(combat, c, walls):
    """The rails on a tile in the Trains mode: a line for each, as two points in tiles from its corner."""
    lines = []
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        n = c[0] + dx, c[1] + dy
        if combat.grid.inside(n) and n not in walls and n not in combat.terrain["water"]:
            for side in (-0.19, 0.19):
                a, b = (0.5 + dx * 0.19, 0.5 + dy * 0.19), (0.5 + dx * 0.5, 0.5 + dy * 0.5)
                lines.append([(x + abs(dy) * side, y + abs(dx) * side) for x, y in (a, b)])
    return lines


def bridge_runs_across(combat, c):
    """Does a bridge go left to right?"""
    return all((c[0] + dx, c[1]) not in combat.terrain["water"] for dx in (-1, 1))


def tunnel_colour(combat, c):
    """The two ends of a tunnel have the same colour."""
    colours = combat.looks["launchers"]["pairs"]
    ends = sorted(min(a, b) for a, b in combat.tunnels.items() if a < b)
    return colours[ends.index(min(c, combat.tunnels[c])) % len(colours)] if c in combat.tunnels else colours[0]


def shadow_of(img):
    """A see-through dark copy of a picture, to draw on the ground below it."""
    if img not in _shadows:
        if len(_shadows) > 2000:
            _shadows.clear()
        _shadows[img] = pygame.mask.from_surface(img).to_surface(setcolor=(*BOTH["shadow"], 70), unsetcolor=(0, 0, 0, 0))
    return _shadows[img]


def shade(colour, amount):
    """Lighter for amount above zero, darker below."""
    target = 255 if amount > 0 else 0
    return tuple(round(v + (target - v) * abs(amount)) for v in colour)


def themed_tile(name, colour):
    """The wall or floor sprite in a theme's colour."""
    palettes = {"wall": {"m": -0.45, "b": 0, "h": 0.28}, "floor": {".": 0, "d": -0.08, "l": 0.18}}
    return cached((name, tuple(colour)), lambda: sprite(
        SPRITES[name], {char: shade(colour, amount) for char, amount in palettes[name].items()}))


def mix(a, b, amount):
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def lane_floor(combat, c, colour):
    """The floor under a wind lane is tinted, so the lane is easy to see."""
    return mix(colour, terrain.SKY["wind"]["colour"], 0.13) if c in combat.sky["wind"] else colour


def wind_marks(combat):
    """Arrows that blow along the wind lanes, as pairs of points in game units."""
    for (cx, cy), (dx, dy) in combat.sky["wind"].items():
        if (cx + cy) % 2 or (cx, cy) in combat.grid.temp:
            continue
        part = (combat.time * 1.1 + (cx * 7 + cy * 13) % 10 / 10) % 1
        x, y = (cx + 0.5 + dx * (part - 0.5)) * TILE, (cy + 0.5 + dy * (part - 0.5)) * TILE
        long, head = 24 * math.sin(math.pi * part), 7 * math.sin(math.pi * part)
        if head < 2:
            continue
        yield (x - dx * long, y - dy * long), (x, y)
        for side in (1, -1):
            yield (x, y), (x - dx * head - dy * head * side, y - dy * head - dx * head * side)


def drawn_tanks(combat):
    """Everything that can be seen, jumping tanks last so they are on top. Clouds hide enemies."""
    return sorted((t for t in combat.tanks if not t.post and (t.team == 0 or t.cover < 0.95)), key=lambda t: t.flight is not None)


def faded(img, tank):
    """See-through while a cloud is hiding it. The player's own side never disappears."""
    if tank.cover <= 0:
        return img
    img = img.copy()
    img.set_alpha(round(255 * (1 - tank.cover * (0.5 if tank.team == 0 else 1))))
    return img


def cloud_tile(sides):
    """A 16 pixel tile of cloud, with a bumpy edge on its open sides (left, right, top, bottom)."""
    look, (left, right, top, bottom) = terrain.SKY["clouds"], sides
    bump = (2, 1, 0, 0, 1)

    def inside(x, y):
        return not (left and x < bump[y % 5] or right and 15 - x < bump[y % 5] or top and y < bump[x % 5]
                    or bottom and 15 - y < bump[x % 5] or left and top and x + y < 5
                    or right and top and 15 - x + y < 5 or left and bottom and x + 15 - y < 5
                    or right and bottom and 30 - x - y < 5)

    def make():
        surf = pygame.Surface((16, 16), pygame.SRCALPHA)
        curls = {(4, 6), (5, 5), (6, 5), (7, 6), (9, 11), (10, 10), (11, 10), (12, 11)}
        for x in range(16):
            for y in range(16):
                if inside(x, y):
                    low = bottom and not (y < 13 and inside(x, y + 2))
                    surf.set_at((x, y), look["edge"] if low or (x, y) in curls else look["colour"])
        return surf

    return cached(("cloud", sides), make)


def open_sides(cells, c):
    """Which sides of a tile (left, right, top, bottom) are at the edge of its patch."""
    return tuple((c[0] + x, c[1] + y) not in cells for x, y in ((-1, 0), (1, 0), (0, -1), (0, 1)))


def track_bars(mark):
    """The two ends of each bar a tank's tracks leave, in game units."""
    x, y, heading, side = mark
    dx, dy = -math.sin(heading), math.cos(heading)
    return [((x + dx * (s - 4), y + dy * (s - 4)), (x + dx * (s + 4), y + dy * (s + 4))) for s in (side, -side)]


def track_colour(combat, mark):
    """A darker shade of whatever it drove over."""
    c = int(mark[0] // TILE), int(mark[1] // TILE)
    under = terrain.KINDS["ice"]["colour"] if c in combat.terrain["ice"] else \
        terrain.theme_at(combat.themes, c, combat.grid.w)["floor"]
    return shade(under, -EFFECTS["tracks"]["darken"])


def look_of(art, tank):
    if tank.decoy:
        return art["decoy"]
    if tank.team == 0:
        return art["player" if tank.player else "friendly"]
    if tank.extra:
        return art["extra_enemy"]
    colours = art["enemy_colours"]           # first enemy red, second yellow, and so on
    return colours[tank.shape % len(colours)]


def pixel_ring(surf, colour, x, y, r, arc=None, gap=2):
    """A dotted circle (or arc) made of single art pixels."""
    start, sweep = (0, math.tau) if arc is None else (arc - math.pi / 3, math.tau / 3)
    count = max(6, int(r * sweep / gap))
    for i in range(count + 1):
        a = start + sweep * i / count
        surf.fill(colour, (round(x + math.cos(a) * r), round(y + math.sin(a) * r), 1, 1))


ELEMENT_COLOURS = {None: COLOURS["o"], "fire": BOTH["fire"], "frost": BOTH["frost"], "lightning": BOTH["lightning"]}


PAD_COLOURS = (BOTH["your_bounce_pad"], BOTH["enemy_bounce_pad"])      # Bounce Pads for the player's side, and for enemies
PORTAL_COLOURS = (BOTH["first_portal"], BOTH["second_portal"])
EARTH = BOTH["earth"]
FOAM, DEEP = BOTH["foam"], BOTH["deep_water"]       # over a ship that has dived


def zigzag(start, end):
    """Points along a jagged line, the same every time for the same two ends."""
    (ax, ay), (bx, by) = start, end
    gap = math.dist(start, end) or 1
    steps = max(2, int(gap / 12))
    points = [start]
    for i in range(1, steps):
        side = 6 if i % 2 else -6
        points.append((ax + (bx - ax) * i / steps - (by - ay) / gap * side,
                       ay + (by - ay) * i / steps + (bx - ax) / gap * side))
    return points + [end]


def smoke(combat, tank):
    """Puffs from a ship that has been hit, as (x, y, radius, how faded from 0 to 1) in game units."""
    if tank.hull < tank.full_hull and not tank.train:       # a train just gets shorter
        for i in range(4):
            part = (combat.time * 0.8 + i / 4) % 1
            yield tank.x + 9 * part + 2 * math.sin(i * 5), tank.y - 26 * part, 3 + 4 * part, part


def swirls(combat, c):
    """The foam going round in a whirlpool, as (x, y, radius) in game units."""
    for i in range(18):
        out = i / 18
        a = i * 0.75 - combat.time * 5
        yield ((c[0] + 0.5 + math.cos(a) * out * 0.42) * TILE, (c[1] + 0.5 + math.sin(a) * out * 0.42) * TILE, 1.2 + 1.6 * out)


def cracks(c):
    """Lines across a floe that has been pushed once, as pairs of points in tiles."""
    points = [(0.12, 0.3), (0.38, 0.45), (0.5, 0.36), (0.62, 0.6), (0.9, 0.7)]
    return [((c[0] + ax, c[1] + ay), (c[0] + bx, c[1] + by)) for (ax, ay), (bx, by) in
            [*zip(points, points[1:]), ((0.5, 0.36), (0.58, 0.1)), ((0.62, 0.6), (0.45, 0.9))]]


def boss_marks(tank):
    """Shapes that show which boss a tank is, as (colour, x, y, radius) in game units, in drawing order."""
    marks, r, top = [], tank.r, tank.y - 20 * tank.height

    def mark(colour, angle, ahead, across, radius):
        if tank.ship and angle == tank.heading:          # to suit its shape
            ahead, across, radius = ahead * 1.35, across * 0.55, radius * 0.8
        marks.append((colour, tank.x + math.cos(angle) * ahead - math.sin(angle) * across,
                      top + math.sin(angle) * ahead + math.cos(angle) * across, radius))

    if tank.kind == "minelayer":         # a mine ready to drop at the back
        for colour, radius in ((COLOURS["o"], 9), (BOTH["minelayer_mine"], 7), (BOTH["minelayer_light"], 3)):
            mark(colour, tank.heading, -r * 0.9, 0, radius)
    elif tank.kind == "mortar":          # a short, wide barrel
        for ahead in (0.35, 0.65, 0.95):
            mark(COLOURS["o"], tank.aim, r * ahead, 0, 10)
        mark(BOTH["mortar_barrel"], tank.aim, r * 0.8, 0, 7.5)
        mark(COLOURS["o"], tank.aim, r, 0, 4.5)
    elif tank.kind == "ram":             # a steel plate, which flashes before it charges
        hot = tank.charge and int(tank.charge[1] * 12) % 2 == 0
        for radius, colour in ((6, COLOURS["o"]), (4, BOTH["ram_plate_charging"] if hot else BOTH["ram_plate"])):
            for across in range(-2, 3):
                mark(colour, tank.heading, r * 1.15, across * r * 0.42, radius)
    elif tank.kind == "mother_tank":     # one light for each tank inside
        for i in range(min(tank.armour, 3) + 1):
            across = (i - min(tank.armour, 3) / 2) * 11
            mark(COLOURS["o"], tank.heading, -r * 0.62, across, 6)
            mark(BOTH["mother_tank_light"], tank.heading, -r * 0.62, across, 4)
    return marks


WARD = tuple(COLOURS["types"]["v"])      # a Support, and the shields it gives


def plate(r, aim):
    """A Heavy's steel plate, as (colour, x, y, radius) from its middle, in drawing order."""
    half = math.radians(enemy_types.limit("heavy")) / 2
    count = max(2, round(r * half * 2 / 5))
    points = [(math.cos(a) * r, math.sin(a) * r) for a in (aim - half + half * 2 * i / count for i in range(count + 1))]
    return [(colour, x, y, radius) for colour, radius in ((COLOURS["o"], 5), (COLOURS["types"]["s"], 3)) for x, y in points]


def icon_plate(craft, kind, zoom):
    """The same for an icon that faces up. A ship's would not fit."""
    return [(colour, x * zoom * 0.35, y * zoom * 0.35, r * zoom * 0.27)
            for colour, x, y, r in plate(24, -math.pi / 2)] if kind == "heavy" and craft != "ship" else []


def type_marks(tank):
    """What is drawn over a special enemy, besides its own sprite: a Heavy's plate and a Rusher's exhaust."""
    if tank.type == "heavy":
        return [(colour, tank.x + x, tank.y + y - 20 * tank.height, radius) for colour, x, y, radius in plate(tank.span + 6, tank.aim)]
    if tank.type == "rusher" and tank.moving:
        flicker = 1 + int((tank.x + tank.y) / 7) % 2
        dx, dy = math.cos(tank.heading), math.sin(tank.heading)
        return [(colour, tank.x - dx * (tank.span + back), tank.y - dy * (tank.span + back), radius)
                for colour, back, radius in ((BOTH["exhaust_outside"], 2 + 2 * flicker, 4), (BOTH["exhaust_inside"], 1, 3))]
    return []


def ward_beams(combat):
    """Points between each Support and the enemies it is shielding."""
    points = []
    for tank in combat.tanks:
        if tank.warded and max(tank.cover, tank.ward.cover) < 0.95:
            a, count = tank.ward, int(math.dist((tank.x, tank.y), (tank.ward.x, tank.ward.y)) / 12)
            points += [(a.x + (tank.x - a.x) * i / count, a.y + (tank.y - a.y) * i / count) for i in range(2, count - 1)]
    return points


PALE = BOTH["base_pale"]


def post_marks(art, post):
    """The badge and hits left on a base or command post, as (colour, x, y, radius) in game units."""
    colour, x, y = look_of(art, post)["body"], post.x, post.y - 2
    rings = ((15, COLOURS["o"]), (12, PALE), (8, colour), (4, PALE)) if post.team == 0 else \
        ((15, COLOURS["o"]), (12, colour), (8, PALE), (4, colour))
    marks = [(shown, x, y, r) for r, shown in rings]
    most = min(10, round(post.full_hull))        # a dot for each hit, or a share of them when there are many
    left = math.ceil(post.hull / post.full_hull * most)
    for i in range(most):
        across = (i - (most - 1) / 2) * 5.6
        marks.append((COLOURS["o"], post.x + across, post.y - 30, 3.8))
    for i in range(most):
        across = (i - (most - 1) / 2) * 5.6
        marks.append((BOTH["base_hit_left"] if i < left else BOTH["base_hit_lost"], post.x + across, post.y - 30, 2.4))
    return marks


GEAR = BOTH["gear"]


def charge_path(combat, tank):
    """Points along the way a Ram is about to charge, or none."""
    if not tank.charge or tank.charge[1] <= 0:
        return []
    points, (x, y) = [], (tank.x, tank.y)
    dx, dy = math.cos(tank.charge[0]) * 14, math.sin(tank.charge[0]) * 14
    while combat.fits(tank, x + dx, y + dy) and len(points) < 80:
        x, y = x + dx, y + dy
        points.append((x, y))
    return points


SHELL_COLOUR = BOTH["shell_warning"]


def shell_at(shell):
    """Where a shell in the air is drawn: up from its owner and down on its target."""
    part, (x, y) = shell.part, shell.start
    return x + (shell.x - x) * part, y + (shell.y - y) * part - math.sin(math.pi * part) * 130


class PixelStyle:
    """Everything that makes the retro pixel look. A style in _archive/toy has the same methods."""
    name = "retro"
    U = TILE / 16                    # game units covered by one art pixel

    def __init__(self, art):
        self.art, self.ui = art, art["ui"]
        self.world = None
        self.kept = {}                   # pictures of the battlefield at the window's size, used again each frame
        self.ground = Ground(self.paint_ground, self.paint_track, 18 / 16)
        self.resize(1)

    def resize(self, scale):
        """Get ready to draw at a new number of screen pixels per layout unit."""
        self.small = self.font = self.title = self.body = PixelFont(2, scale)
        self.big = PixelFont(5, scale)

    # ---- menus ----
    def panel(self, canvas, rect, fill=None, border=None):
        x, y, w, h = rect
        canvas.fill(COLOURS["o"], (x + 4, y + 4, w, h))
        canvas.fill(border or self.ui["border"], rect)
        canvas.fill(fill or self.ui["panel"], (x + 4, y + 4, w - 8, h - 8))

    def path(self, canvas, colour, points, width):
        pygame.draw.lines(canvas.surface, colour, False, [canvas.at(*p) for p in points],
                          max(2, round(width * canvas.scale)))

    def corners(self, canvas, rect, first, second):
        x, y, w, h = rect
        for colour, cx, cy, dx, dy in ((first, x + 4, y + 4, 1, 1), (first, x + 4, y + h - 4, 1, -1),
                                       (second, x + w - 4, y + 4, -1, 1), (second, x + w - 4, y + h - 4, -1, -1)):
            for step in range(4):
                left = cx + step * 6 if dx > 0 else cx - (step + 1) * 6
                height = (4 - step) * 6
                canvas.fill(colour, (left, cy if dy > 0 else cy - height, 6, height))

    def tank_icon(self, canvas, look, x, y, zoom=2, craft="tank", kind=None):
        body, gun = parts_of(craft, kind)
        spots = [(body, 0)] + [(gun, along * 12 * zoom) for along in (GUN_SPOTS if craft == "ship" else (0,))]
        for part, along in spots:
            img = tank_part(part, look, 11 if craft == "plane" else 12, -math.pi / 2)
            size = zoom * canvas.scale
            canvas.blit_centred(crisp(img, (img.get_width() * size, img.get_height() * size)), x, y - along)
        for colour, dx, dy, r in icon_plate(craft, kind, zoom):
            canvas.fill(colour, (x + dx - r, y + dy - r, r * 2, r * 2))

    def map_node(self, canvas, x, y, r, first, second, border):
        """A level on the map, split diagonally when it has two categories."""
        x, y, r = round(x), round(y), round(r)
        canvas.fill(COLOURS["o"], (x - r + 3, y - r + 3, r * 2, r * 2))
        canvas.fill(border, (x - r, y - r, r * 2, r * 2))
        r -= 4
        canvas.fill(first, (x - r, y - r, r * 2, r * 2))
        for i in range(r):                # stepped, to match the pixel look
            canvas.fill(second, (x + r - (i + 1) * 2, y - r + i * 2, (i + 1) * 2, 2))

    # ---- the battlefield ----
    def show_world(self, canvas, area, combat, effects, laser):
        """Draw the battlefield in an area. Returns (layout units per game unit, x, y)."""
        grid = combat.grid
        ww, wh = grid.w * 16, grid.h * 16
        if not self.world or self.world.get_size() != (ww, wh):
            self.world = pygame.Surface((ww, wh))
        self.draw_world(self.world, combat, effects, laser)
        ax, ay, aw, ah = area
        zoom = min(aw / ww, ah / wh) * canvas.scale      # screen pixels per art pixel
        if int(zoom) >= 1 and int(zoom) / zoom > 0.85:
            zoom = int(zoom)            # whole-number scaling keeps pixels even
        shown = crisp(self.world, (ww * zoom, wh * zoom), self.kept)
        w, h = shown.get_width() / canvas.scale, shown.get_height() / canvas.scale
        x, y = ax + (aw - w) / 2, ay + (ah - h) / 2
        for i, theme in enumerate(combat.themes):        # one side each when there are two
            part = (w + 8) / len(combat.themes)
            canvas.fill(theme["border"], (x - 4 + i * part, y - 4, part, h + 8))
        canvas.blit(shown, x, y)
        return zoom / canvas.scale / self.U, x, y

    def draw_tank(self, surf, tank):
        x, y = round(tank.x / self.U), round(tank.y / self.U)
        pixels = max(8, round(tank.size / self.U))
        for cx, cy, angle in reversed(tank.cars):
            img = tank_part("carriage", look_of(self.art, tank), max(7, round(pixels * 0.86)), angle)
            surf.blit(img, (round(cx / self.U) - img.get_width() // 2, round(cy / self.U) - img.get_height() // 2))
        if tank.flight:                  # shadow on the ground, tank larger and above it
            pygame.draw.circle(surf, RETRO["jump_shadow"], (x, y), pixels // 2 - 1)
            y -= round(tank.height * 10)
            pixels += round(tank.height * 5)
        body, gun = parts_of(tank.craft, tank.type)
        for part, angle, along in [(body, tank.heading, 0)] + [
                (gun, tank.aim, spot * pixels) for spot in (GUN_SPOTS if tank.ship else (0,))]:
            img = tank_part(part, look_of(self.art, tank), pixels, angle)
            if along:
                left, top = round(math.cos(tank.heading) * along), round(math.sin(tank.heading) * along)
                surf.blit(img, (x + left - img.get_width() // 2, y + top - img.get_height() // 2))
                continue
            if part == body and tank.plane:
                surf.blit(faded(shadow_of(img), tank), (x - img.get_width() // 2 + 2, y - img.get_height() // 2 + 4))
            surf.blit(faded(img, tank), (x - img.get_width() // 2, y - img.get_height() // 2))
        pixels = round(pixels * tank.span / tank.r)      # so that rings go right round a ship
        for i in range(min(tank.armour, 3)):
            pixel_ring(surf, RETRO["armor"], x, y, pixels * 0.72 + i * 2, gap=3)
        for i in range(min(tank.frost_armour, 3)):
            pixel_ring(surf, RETRO["frost_armor"], x, y, pixels * 0.72 + (i + min(tank.armour, 3)) * 2, gap=2)
        if tank.shield:
            r = pixels * 0.5 + 3
            arc = tank.aim if tank.shield == "front" else None
            pixel_ring(surf, RETRO["shield"], x, y, r, arc, gap=1)
            pixel_ring(surf, RETRO["shield_sparkle"], x, y, r + 1, arc, gap=4)
        if tank.protect > 0 and (tank.ups.get("reactive_armor") or tank.ups.get("rewind")):
            pixel_ring(surf, RETRO["protected"], x, y, pixels * 0.5 + 5, gap=2)
        if tank.warded:
            pixel_ring(surf, WARD, x, y, pixels * 0.5 + 5, gap=2)
        for i in range(3 if tank.stun > 0 else 0):       # stars going round
            a = tank.stun * 6 + i * math.tau / 3
            surf.fill(RETRO["stun_stars"], (round(x + math.cos(a) * 6) - 1, round(y - 6 + math.sin(a) * 2) - 1, 2, 2))

    def draw_barrel(self, w, x, y, combat):
        look = combat.looks["barrels"]
        if combat.ships:                 # a sea mine, with its spikes
            for px, py, size in ((7, 1, 2), (7, 13, 2), (1, 7, 2), (13, 7, 2), (3, 3, 2), (11, 3, 2), (3, 11, 2), (11, 11, 2)):
                w.fill(COLOURS["o"], (x + px, y + py, size, size))
            pygame.draw.circle(w, COLOURS["o"], (x + 8, y + 8), 6)
            pygame.draw.circle(w, look["colour"], (x + 8, y + 8), 5)
            w.fill(shade(look["colour"], 0.45), (x + 5, y + 5, 2, 2))
            w.fill(look["edge"], (x + 7, y + 7, 3, 3))
            return
        if combat.trains:                # a fuel wagon
            for px in (3, 10):
                w.fill(COLOURS["o"], (x + px, y + 1, 3, 14))
            w.fill(COLOURS["o"], (x, y + 3, 16, 10))
            w.fill(look["colour"], (x + 1, y + 4, 14, 8))
            w.fill(shade(look["colour"], 0.4), (x + 2, y + 5, 12, 2))
            w.fill(look["edge"], (x + 6, y + 4, 4, 8))
            w.fill(COLOURS["o"], (x + 7, y + 7, 2, 2))
            return
        w.fill(COLOURS["o"], (x + 2, y + 1, 12, 14))
        w.fill(look["colour"], (x + 3, y + 2, 10, 12))
        w.fill(shade(look["colour"], 0.4), (x + 4, y + 2, 2, 12))
        w.fill(look["edge"], (x + 3, y + 6, 10, 4))
        for i in range(3):               # hazard stripes
            w.fill(COLOURS["o"], (x + 4 + i * 3, y + 6, 1, 2))
            w.fill(COLOURS["o"], (x + 5 + i * 3, y + 8, 1, 2))

    def paint_ground(self, surf, combat, cells, walls):
        def dots(pattern, x, y, colour):
            for px, py in pattern:
                surf.fill(colour, (x * 16 + px, y * 16 + py, 1, 1))

        for x, y in cells:
            theme = terrain.theme_at(combat.themes, (x, y), combat.grid.w)
            surf.blit(themed_tile("floor", lane_floor(combat, (x, y), theme["floor"])), (x * 16, y * 16))
            dots(terrain.decal_at(theme, (x, y)), x, y, theme["decal_colour"])
            if combat.trains and (x, y) in combat.terrain["bridges"]:
                self.paint_bridge(surf, combat, (x, y))
            for kind in ("water",) if combat.ships else ("ice", "water"):        # ships can break ice
                tiles, look = combat.terrain[kind], combat.looks[kind]
                if (x, y) in tiles:
                    shore = combat.terrain["bridges"] if combat.trains and kind == "water" else set()
                    self.paint_patch(surf, look, tiles | shore, (x, y))
                    if combat.trains and kind == "ice":      # an arrow, as it's faster
                        dots([(6, 5), (7, 6), (8, 7), (8, 8), (7, 9), (6, 10)], x, y, look["edge"])
                        continue
                    if combat.ships:
                        dots([(4, 5), (5, 4), (6, 5), (5, 6), (4, 6), (6, 6), (10, 10), (11, 9), (12, 10), (11, 11),
                              (10, 11), (12, 11)], x, y, look["plants"])
                    elif kind == "ice":
                        dots(self.GLINTS, x, y, shade(look["edge"], 0.45))
                    else:
                        dots([(2, 5), (3, 4), (4, 4), (5, 5), (6, 5), (9, 11), (10, 10), (11, 10), (12, 11), (13, 11)],
                             x, y, shade(look["colour"], 0.4))
            if combat.trains and (x, y) not in combat.terrain["water"] and (x, y) not in walls:
                for a, b in rails(combat, (x, y), walls):
                    pygame.draw.line(surf, shade(theme["floor"], -0.16), [round(v * 16) for v in (x + a[0], y + a[1])],
                                     [min(round(v * 16), round(top * 16) + 15) for v, top in ((x + b[0], x), (y + b[1], y))])
            if (x, y) in combat.sky["clouds"]:
                surf.blit(cloud_tile(open_sides(combat.sky["clouds"], (x, y))), (x * 16, y * 16))
            if combat.trains and (x, y) in combat.terrain["launchers"]:
                look = combat.looks["launchers"]
                for inset, colour in ((0, COLOURS["o"]), (1, tunnel_colour(combat, (x, y))), (3, look["edge"]), (5, look["colour"])):
                    surf.fill(colour, (x * 16 + inset, y * 16 + inset, 16 - inset * 2, 16 - inset * 2))
            elif (x, y) in combat.terrain["launchers"] and not combat.ships:
                look = terrain.KINDS["launchers"]
                for inset, colour in ((1, COLOURS["o"]), (2, look["edge"]), (4, look["colour"]), (6, look["edge"])):
                    surf.fill(colour, (x * 16 + inset, y * 16 + inset, 16 - inset * 2, 16 - inset * 2))
        near = walls.intersection(cells)
        for x, y in near:
            surf.fill(COLOURS["o"], (x * 16 + 2, y * 16 + 2, 16, 16))      # drop shadow
        for x, y in near:
            theme = terrain.theme_at(combat.themes, (x, y), combat.grid.w)
            surf.blit(themed_tile("wall", theme["wall"]), (x * 16, y * 16))

    def paint_bridge(self, surf, combat, c):
        """Planks over a tile of water."""
        look, (x, y) = combat.looks["water"], c
        self.paint_patch(surf, look, combat.terrain["water"] | combat.terrain["bridges"], c)
        for i in range(0, 16, 4):
            across = bridge_runs_across(combat, c)
            for colour, start, long in ((look["bridge_edge"], 1, 14), (look["bridge"], 2, 12)):
                rect = (x * 16 + i, y * 16 + start, 3, long) if across else (x * 16 + start, y * 16 + i, long, 3)
                surf.fill(colour, rect)

    GLINTS = [(4 + i, 9 - i) for i in range(5)] + [(9 + i, 12 - i) for i in range(4)]

    def paint_patch(self, surf, look, tiles, c):
        """One plain tile of a patch, with an edge on its open sides."""
        left, right, top, bottom = open_sides(tiles, c)
        x, y = c[0] * 16, c[1] * 16
        surf.fill(look["edge"], (x, y, 16, 16))
        surf.fill(look["colour"], (x + left, y + top, 16 - left - right, 16 - top - bottom))

    def draw_sea(self, w, combat):
        """What moves or breaks in the Ships mode: ice and whirlpools."""
        for (x, y), floe in combat.grid.ice.items():
            look = combat.looks["ice"]
            self.paint_patch(w, look, combat.grid.ice, (x, y))
            for px, py in self.GLINTS:
                w.fill(shade(look["edge"], 0.45), (x * 16 + px, y * 16 + py, 1, 1))
            for a, b in cracks((x, y)) if floe[0] else ():
                pygame.draw.line(w, shade(look["edge"], -0.55), [round(v * 16) for v in a], [round(v * 16) for v in b])
        for x, y in combat.grid.pools if combat.ships else ():
            look = combat.looks["launchers"]
            for r, colour in ((8, shade(look["edge"], 0.3)), (6, look["edge"]), (2, shade(look["edge"], -0.5))):
                pygame.draw.circle(w, colour, (x * 16 + 8, y * 16 + 8), r)
            for px, py, _ in swirls(combat, (x, y)):
                w.fill(look["colour"], (round(px / self.U), round(py / self.U), 1, 1))

    def draw_post(self, w, combat, block_at):
        post = combat.post
        x, y = int(post.x // TILE) * 16, int(post.y // TILE) * 16
        colour = look_of(self.art, post)["body"]
        w.fill(COLOURS["o"], (x, y, 16, 16))
        w.fill(GEAR, (x + 1, y + 1, 14, 14))            # a gold frame, so it isn't taken for a wall
        w.fill(shade(colour, -0.35), (x + 3, y + 3, 10, 10))
        for shown, px, py, r in post_marks(self.art, post):
            block_at(shown, px, py, 2 * round(r / self.U) if r >= 4 else max(1, round(r * 2 / self.U)))
        for px, py, r, part in smoke(combat, post):
            block_at(mix(BOTH["smoke"], RETRO["faded_smoke"], part), px, py, max(1, round(r / self.U)))

    def draw_ice(self, w, combat):
        """Tiles frozen by Freezing Temperatures. Frozen water is bluer, and cracks when it is about to melt."""
        ice, water = terrain.KINDS["ice"], combat.looks["water"]["colour"]
        for (x, y) in combat.frozen if not combat.ships else ():      # ships have floes, in draw_sea
            look = ice | {"colour": mix(ice["colour"], water, 0.3)} if (x, y) in combat.grid.melting else ice
            self.paint_patch(w, look, combat.frozen, (x, y))
            for px, py in self.GLINTS:
                w.fill(shade(look["edge"], 0.45), (x * 16 + px, y * 16 + py, 1, 1))
            for a, b in cracks((x, y)) if (x, y) in combat.grid.thin else ():
                pygame.draw.line(w, shade(look["edge"], -0.55), [round(v * 16) for v in a], [round(v * 16) for v in b])

    def draw_flames(self, tank, nozzles, block_at):
        """Flames from the end of each gun, flickering."""
        reach, half = limit("flamethrower") * TILE, math.radians(limit("flamethrower", 4) / 2)
        for x, y in nozzles:
            for i in range(round(limit("flamethrower") * 80)):
                part = (i * 0.618 + tank.flame * 3) % 1
                a = tank.aim + half * (i * 0.7549 % 1 * 2 - 1) * 0.9
                colour = RETRO["blast_inside"] if part < 0.45 else BOTH["fire"]
                block_at(colour, x + math.cos(a) * reach * part, y + math.sin(a) * reach * part, 1 + round(part * 3))

    def paint_track(self, surf, combat, mark):
        if (int(mark[0] // TILE), int(mark[1] // TILE)) in combat.terrain["water"]:
            return                       # it was driving on ice that will melt
        colour = track_colour(combat, mark)
        for a, b in track_bars(mark):
            pygame.draw.line(surf, colour, [round(v / self.U) for v in a], [round(v / self.U) for v in b])

    def draw_world(self, w, combat, effects, laser):
        grid, U = combat.grid, self.U
        w.blit(self.ground.get(w.get_size(), 16, combat, effects.tracks), (0, 0))
        for a, b in wind_marks(combat):
            pygame.draw.line(w, terrain.SKY["wind"]["colour"], [round(v / self.U) for v in a], [round(v / self.U) for v in b])
        self.draw_ice(w, combat)
        self.draw_sea(w, combat)
        pushed = {s.cell for s in combat.slides}
        for (x, y), city in grid.temp.items():
            if (x, y) in combat.barrels:
                self.draw_barrel(w, x * 16, y * 16, combat)
            elif (x, y) not in pushed:
                w.blit(tile("steel" if city else "crate"), (x * 16, y * 16))
        for (x, y), team in combat.pads.items():
            if (x, y) in grid.walls:
                w.fill(PAD_COLOURS[team], (x * 16 + 2, y * 16 + 2, 12, 12))
                w.fill(COLOURS["o"], (x * 16 + 4, y * 16 + 4, 8, 8))
                w.fill(PAD_COLOURS[team], (x * 16 + 6, y * 16 + 6, 4, 4))
        for i, (x, y) in enumerate(combat.portals):
            colour = PORTAL_COLOURS[i % 2]
            linked = (x, y) in combat.links
            for r in (7, 6, 3 + int(combat.time * 6) % 3) if linked else (7,):
                pixel_ring(w, colour, x / U, y / U, r, gap=1)

        def place(img, x, y):
            w.blit(img, (round(x / U) - img.get_width() // 2, round(y / U) - img.get_height() // 2))

        def block_at(colour, x, y, size):
            w.fill(colour, (round(x / U - size / 2), round(y / U - size / 2), size, size))

        if combat.frost:
            chilled = pygame.Surface((round(FROST_CELL / U),) * 2)
            chilled.fill(RETRO["frozen_ground"])
            for (x, y, _), cold in combat.frost.items():
                chilled.set_alpha(110 if cold[0] > 0.3 else 55)
                if combat.grid.is_open((x // 2, y // 2)):
                    w.blit(chilled, (round(x * FROST_CELL / U), round(y * FROST_CELL / U)))
        for x, y, _, left in combat.oil:
            pygame.draw.circle(w, RETRO["oil"], (round(x / U), round(y / U)), 5 if left > 0.6 else 3)
        for x, y in combat.scraps:
            place(tile("scrap"), x, y)
        for x, y in combat.gears:
            place(tile("gear"), x, y)
        if combat.post and combat.post.alive:
            self.draw_post(w, combat, block_at)
        for tank in combat.tanks:
            for x, y in charge_path(combat, tank):
                block_at(SHELL_COLOUR, x, y, 2)
        for x, y, r, left, _ in combat.fires:
            for i in range(12):
                a, far = i * 2.4 + int(combat.time * 6) * 0.7, r * (i + 1) / 13
                block_at(BOTH["fire"] if i % 3 else RETRO["blast_inside"], x + math.cos(a) * far, y + math.sin(a) * far,
                         4 if left > 0.6 else 2)
            pixel_ring(w, BOTH["fire"], x / U, y / U, r / U, gap=3)
        for shell in combat.shells:      # closing in on where it will land
            pixel_ring(w, SHELL_COLOUR, shell.x / U, shell.y / U, shell.radius / U, gap=1)
            pixel_ring(w, SHELL_COLOUR, shell.x / U, shell.y / U, shell.radius / U * (1 - shell.part), gap=2)
        for bomb in combat.bombs:
            if bomb.barrel:              # about to go off, after another one did
                block_at(RETRO["barrel_flash"], bomb.x, bomb.y, 14)
                continue
            if bomb.arming is not None:  # a mine: flat, with a light that comes on when it is ready
                lit = bomb.arming <= 0 and int(combat.time * (12 if bomb.timer < math.inf else 2)) % 2
                block_at(COLOURS["o"], bomb.x, bomb.y, 8)
                block_at(BOTH["mine"], bomb.x, bomb.y, 6)
                block_at(RETRO["mine_light_on"] if lit else RETRO["mine_light_off"], bomb.x, bomb.y, 2)
                continue
            size = max(7, round(bomb.r * 2 / U) + 3)
            place(pygame.transform.scale(tile("bomb"), (size, size)), bomb.x, bomb.y)
            if bomb.timer <= CFG["bomb_flash"] and int(bomb.timer * 8) % 2 == 0:
                block_at(RETRO["bomb_flash"], bomb.x, bomb.y, size - 2)
        for x, y in laser:
            block_at(BOTH["laser_sight"], x, y, 1)
        for points, held in enemy_types.aim_lines(combat):       # closer together once it stops following
            for x, y in points[4::1 if held else 2]:
                block_at(RETRO["sniper_aim"], x, y, 2 if held else 1)
        for x, y in ward_beams(combat):
            block_at(WARD, x, y, 1)
        for s in combat.slides:
            x, y = s.place
            kind = "wall" if s.kind == "wall" else "steel" if s.kind else "crate"
            w.fill(COLOURS["o"], (round(x * 16) + 2, round(y * 16) + 2, 16, 16))
            wall = terrain.theme_at(combat.themes, s.cell, grid.w)["wall"]
            w.blit(themed_tile("wall", wall) if kind == "wall" else tile(kind), (round(x * 16), round(y * 16)))
        for tank in drawn_tanks(combat):
            if tank.hook:
                gap = math.dist(tank.hook, (tank.x, tank.y))
                for i in range(int(gap / 6)):
                    block_at(RETRO["grapple"], tank.x + (tank.hook[0] - tank.x) * i * 6 / gap,
                             tank.y + (tank.hook[1] - tank.y) * i * 6 / gap, 1)
            if tank.under > 0:           # only a mound of earth shows
                mound = ((6, FOAM), (5, DEEP), (2, FOAM)) if tank.ship else \
                    ((6, COLOURS["o"]), (5, EARTH), (2, RETRO["tunnel_top"]))
                for r, colour in mound:
                    pygame.draw.circle(w, colour, (round(tank.x / U), round(tank.y / U)), r)
                continue
            if tank.slip_time > 0 or tank.drift_time > 0:        # streaks behind the tracks
                colour = BOTH["slipstream"] if tank.slip_time > 0 else BOTH["drift"]
                for back in (20, 26, 32):
                    for side in (-9, 9):
                        block_at(colour, tank.x - math.cos(tank.heading) * back - math.sin(tank.heading) * side,
                                 tank.y - math.sin(tank.heading) * back + math.cos(tank.heading) * side, 2)
            self.draw_tank(w, tank)
            for colour, x, y, r in boss_marks(tank) + type_marks(tank):
                block_at(colour, x, y, max(1, round(r * 2 / U)))
            for x, y, r, part in smoke(combat, tank):
                block_at(mix(BOTH["smoke"], RETRO["faded_smoke"], part), x, y, max(1, round(r / U)))
            if tank is combat.marked and combat.time > 0:
                pixel_ring(w, self.ui["gold"], tank.x / U, tank.y / U, tank.span / U + 6, gap=1)
        for tank in combat.tanks:
            if tank.flame > 0 and not tank.helpless:
                self.draw_flames(tank, combat.nozzles(tank), block_at)
        for b in combat.bullets:
            if b.element == "fire" and b.owner.ups.get("fiery_aura"):
                pixel_ring(w, BOTH["fire"], b.x / U, b.y / U, (b.r + limit("fiery_aura") * TILE) / U, gap=3)
            size = max(2, round(b.r * 2 / U))
            block_at(ELEMENT_COLOURS[b.element], b.x, b.y, size + (4 if b.element else 2))
            block_at(EFFECT_COLOURS["bullet"], b.x, b.y, size)
            block_at(RETRO["bullet_shine"], b.x - 2, b.y - 2, 1)
        for shell in combat.shells:
            x, y = shell_at(shell)
            block_at(COLOURS["o"], x, y, 5)
            block_at(BOTH["mortar_shell"], x - 2, y - 2, 2)
        for start, end, _, _ in combat.zaps:
            pygame.draw.lines(w, ELEMENT_COLOURS["lightning"], False, [(x / U, y / U) for x, y in zigzag(start, end)])
        for x, y, radius, left in combat.waves:
            pixel_ring(w, RETRO["shock_wave"], x / U, y / U, radius / U * (1 - left / 0.6), gap=1)
        for x, y, _, _, size, colour, left, total in effects.debris:
            block_at(colour, x, y, max(1, round(size * left / total * 2 / U)))
        for x, y, radius, life in effects.blasts:
            spread = radius * (1 - life / 0.6)
            for i in range(14):
                a = i * math.tau / 14
                for scale, colour, size in ((1, RETRO["blast_outside"], 3), (0.6, RETRO["blast_inside"], 2)):
                    block_at(colour, x + math.cos(a) * spread * scale, y + math.sin(a) * spread * scale, size)
