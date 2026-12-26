"""Pixel-art drawing: bitmap font and sprites, loaded from font.json and sprites.json."""
import json
import math

import pygame

from . import SETTINGS
from .canvas import crisp
from .core import CFG, FROST_CELL, TILE

GLYPHS = {k: [int(row, 16) for row in v.split()] for k, v in json.loads((SETTINGS / "font.json").read_text()).items()}
SPRITES = json.loads((SETTINGS / "sprites.json").read_text())
COLOURS = SPRITES["colours"]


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
    """A hull or turret, resized to the tank and turned in 16 steps."""
    step = round(angle / (math.pi / 8)) % 16

    def make():
        palette = {"o": COLOURS["o"], "t": look["tracks"], "l": look["track_light"],
                   "b": look["body"], "h": look["highlight"]}
        img = sprite(SPRITES[part], palette)
        size = max(6, round(len(SPRITES[part][0]) * pixels / len(SPRITES["hull"])))
        img = pygame.transform.scale(img, (size, size))
        return pygame.transform.rotate(img, -step * 22.5)

    return cached((part, tuple(look["body"]), pixels, step), make)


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


ELEMENT_COLOURS = {None: COLOURS["o"], "fire": (255, 110, 30), "frost": (90, 190, 255), "lightning": (255, 225, 60)}


PAD_COLOURS = ((90, 240, 150), (255, 120, 110))      # Bounce Pads for the player's side, and for enemies
PORTAL_COLOURS = ((255, 150, 40), (70, 160, 255))
EARTH = (120, 84, 56)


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


class PixelStyle:
    """Everything that makes the retro pixel look. toy.py has the same methods."""
    name = "Retro pixel"
    U = TILE / 16                    # game units covered by one art pixel

    def __init__(self, art):
        self.art, self.ui = art, art["ui"]
        self.world = None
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

    def tank_icon(self, canvas, look, x, y, zoom=2):
        for part in ("hull", "turret"):
            img = tank_part(part, look, 12, -math.pi / 2)
            size = zoom * canvas.scale
            canvas.blit_centred(crisp(img, (img.get_width() * size, img.get_height() * size)), x, y)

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
        shown = crisp(self.world, (ww * zoom, wh * zoom))
        w, h = shown.get_width() / canvas.scale, shown.get_height() / canvas.scale
        x, y = ax + (aw - w) / 2, ay + (ah - h) / 2
        canvas.fill(self.ui["border"], (x - 4, y - 4, w + 8, h + 8))
        canvas.blit(shown, x, y)
        return zoom / canvas.scale / self.U, x, y

    def draw_tank(self, surf, tank):
        x, y = round(tank.x / self.U), round(tank.y / self.U)
        pixels = max(8, round(tank.size / self.U))
        if tank.flight:                  # shadow on the ground, tank larger and above it
            pygame.draw.circle(surf, (120, 100, 84), (x, y), pixels // 2 - 1)
            y -= round(tank.height * 10)
            pixels += round(tank.height * 5)
        for part, angle in (("hull", tank.heading), ("turret", tank.aim)):
            img = tank_part(part, look_of(self.art, tank), pixels, angle)
            surf.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2))
        for i in range(min(tank.armour, 3)):
            pixel_ring(surf, (190, 200, 220), x, y, pixels * 0.72 + i * 2, gap=3)
        if tank.shield:
            r = pixels * 0.5 + 3
            arc = tank.aim if tank.shield == "front" else None
            pixel_ring(surf, (100, 220, 255), x, y, r, arc, gap=1)
            pixel_ring(surf, (244, 244, 244), x, y, r + 1, arc, gap=4)
        if tank.protect > 0 and (tank.ups.get("reactive_armor") or tank.ups.get("rewind")):
            pixel_ring(surf, (255, 220, 80), x, y, pixels * 0.5 + 5, gap=2)
        for i in range(3 if tank.stun > 0 else 0):       # stars going round
            a = tank.stun * 6 + i * math.tau / 3
            surf.fill((255, 240, 120), (round(x + math.cos(a) * 6) - 1, round(y - 6 + math.sin(a) * 2) - 1, 2, 2))

    def draw_world(self, w, combat, effects, laser):
        grid, U = combat.grid, self.U
        for x in range(grid.w):
            for y in range(grid.h):
                w.blit(tile("floor"), (x * 16, y * 16))
        for x, y in grid.walls:
            w.fill(COLOURS["o"], (x * 16 + 2, y * 16 + 2, 16, 16))      # drop shadow
        for x, y in grid.walls:
            w.blit(tile("wall"), (x * 16, y * 16))
        pushed = {s.cell for s in combat.slides}
        for (x, y), city in grid.temp.items():
            if (x, y) not in pushed:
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
            chilled.fill((150, 215, 255))
            for (x, y, _), cold in combat.frost.items():
                chilled.set_alpha(110 if cold[0] > 0.3 else 55)
                if combat.grid.is_open((x // 2, y // 2)):
                    w.blit(chilled, (round(x * FROST_CELL / U), round(y * FROST_CELL / U)))
        for x, y, _, left in combat.oil:
            pygame.draw.circle(w, (62, 52, 60), (round(x / U), round(y / U)), 5 if left > 0.6 else 3)
        for x, y in combat.scraps:
            place(tile("scrap"), x, y)
        for bomb in combat.bombs:
            size = max(7, round(bomb.r * 2 / U) + 3)
            place(pygame.transform.scale(tile("bomb"), (size, size)), bomb.x, bomb.y)
            if bomb.timer <= CFG["bomb_flash"] and int(bomb.timer * 8) % 2 == 0:
                block_at((255, 240, 120), bomb.x, bomb.y, size - 2)
        for x, y in laser:
            block_at((235, 50, 60), x, y, 1)
        for s in combat.slides:
            x, y = s.place
            kind = "wall" if s.kind == "wall" else "steel" if s.kind else "crate"
            w.fill(COLOURS["o"], (round(x * 16) + 2, round(y * 16) + 2, 16, 16))
            w.blit(tile(kind), (round(x * 16), round(y * 16)))
        for tank in sorted(combat.tanks, key=lambda t: t.flight is not None):    # jumping tanks on top
            if tank.hook:
                gap = math.dist(tank.hook, (tank.x, tank.y))
                for i in range(int(gap / 6)):
                    block_at((90, 80, 90), tank.x + (tank.hook[0] - tank.x) * i * 6 / gap,
                             tank.y + (tank.hook[1] - tank.y) * i * 6 / gap, 1)
            if tank.under > 0:           # only a mound of earth shows
                for r, colour in ((6, COLOURS["o"]), (5, EARTH), (2, (166, 122, 84))):
                    pygame.draw.circle(w, colour, (round(tank.x / U), round(tank.y / U)), r)
                continue
            if tank.slip_time > 0 or tank.drift_time > 0:        # streaks behind the tracks
                colour = (190, 240, 255) if tank.slip_time > 0 else (255, 190, 80)
                for back in (20, 26, 32):
                    for side in (-9, 9):
                        block_at(colour, tank.x - math.cos(tank.heading) * back - math.sin(tank.heading) * side,
                                 tank.y - math.sin(tank.heading) * back + math.cos(tank.heading) * side, 2)
            self.draw_tank(w, tank)
            if tank is combat.marked and combat.time > 0:
                pixel_ring(w, self.ui["gold"], tank.x / U, tank.y / U, tank.size / U * 0.5 + 6, gap=1)
        for b in combat.bullets:
            size = max(2, round(b.r * 2 / U))
            block_at(ELEMENT_COLOURS[b.element], b.x, b.y, size + (4 if b.element else 2))
            block_at(CFG["bullet_colour"], b.x, b.y, size)
            block_at((244, 244, 244), b.x - 2, b.y - 2, 1)
        for start, end, _, _ in combat.zaps:
            pygame.draw.lines(w, ELEMENT_COLOURS["lightning"], False, [(x / U, y / U) for x, y in zigzag(start, end)])
        for x, y, radius, left in combat.waves:
            pixel_ring(w, (150, 230, 255), x / U, y / U, radius / U * (1 - left / 0.6), gap=1)
        for x, y, radius, life in effects:
            spread = radius * (1 - life / 0.6)
            for i in range(14):
                a = i * math.tau / 14
                for scale, colour, size in ((1, (255, 110, 40), 3), (0.6, (255, 220, 80), 2)):
                    block_at(colour, x + math.cos(a) * spread * scale, y + math.sin(a) * spread * scale, size)
