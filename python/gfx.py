"""Pixel-art drawing: bitmap font and sprites, loaded from font.json and sprites.json."""
import json
import math

import pygame

from . import SETTINGS
from .core import CFG, TILE

GLYPHS = {k: [int(row, 16) for row in v.split()] for k, v in json.loads((SETTINGS / "font.json").read_text()).items()}
SPRITES = json.loads((SETTINGS / "sprites.json").read_text())
COLOURS = SPRITES["colours"]


class PixelFont:
    """A 5x7 capital-letter font drawn at a whole-number scale."""

    def __init__(self, scale):
        self.scale, self.cache = scale, {}

    def size(self, message):
        return max(0, len(message) * 6 - 1) * self.scale, 7 * self.scale

    def render(self, message, antialias, colour):
        key = (message, tuple(colour))
        if key not in self.cache:
            if len(self.cache) > 600:
                self.cache.clear()
            w, h = self.size(message)
            surf = pygame.Surface((max(1, w), h), pygame.SRCALPHA)
            s = self.scale
            for i, char in enumerate(message.upper()):
                for y, bits in enumerate(GLYPHS.get(char, GLYPHS["?"])):
                    for x in range(5):
                        if bits & (16 >> x):
                            surf.fill(colour, ((i * 6 + x) * s, y * s, s, s))
            self.cache[key] = surf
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
    if tank.team == 0:
        return art["player" if tank.player else "friendly"]
    colours = art["enemy_colours"]           # first enemy red, second yellow, and so on
    return colours[tank.shape % len(colours)]


def pixel_ring(surf, colour, x, y, r, arc=None, gap=2):
    """A dotted circle (or arc) made of single art pixels."""
    start, sweep = (0, math.tau) if arc is None else (arc - math.pi / 3, math.tau / 3)
    count = max(6, int(r * sweep / gap))
    for i in range(count + 1):
        a = start + sweep * i / count
        surf.fill(colour, (round(x + math.cos(a) * r), round(y + math.sin(a) * r), 1, 1))


class PixelStyle:
    """Everything that makes the retro pixel look. toy.py has the same methods."""
    name = "Retro pixel"
    U = TILE / 16                    # game units covered by one art pixel

    def __init__(self, art):
        self.art, self.ui = art, art["ui"]
        self.small = self.font = self.title = self.body = PixelFont(2)
        self.big = PixelFont(5)

    # ---- menus ----
    def panel(self, canvas, rect, fill=None, border=None):
        x, y, w, h = rect
        pygame.draw.rect(canvas, COLOURS["o"], (x + 4, y + 4, w, h))
        pygame.draw.rect(canvas, border or self.ui["border"], rect)
        pygame.draw.rect(canvas, fill or self.ui["panel"], (x + 4, y + 4, w - 8, h - 8))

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
            img = pygame.transform.scale(img, (img.get_width() * zoom, img.get_height() * zoom))
            canvas.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2))

    def map_node(self, canvas, x, y, r, first, second, border):
        """A level on the map, split diagonally when it has two categories."""
        x, y, r = round(x), round(y), round(r)
        pygame.draw.rect(canvas, COLOURS["o"], (x - r + 3, y - r + 3, r * 2, r * 2))
        pygame.draw.rect(canvas, border, (x - r, y - r, r * 2, r * 2))
        r -= 4
        pygame.draw.rect(canvas, first, (x - r, y - r, r * 2, r * 2))
        for i in range(r):                # stepped, to match the pixel look
            canvas.fill(second, (x + r - (i + 1) * 2, y - r + i * 2, (i + 1) * 2, 2))

    # ---- the battlefield ----
    def new_world(self, grid):
        return pygame.Surface((grid.w * 16, grid.h * 16))

    def show_world(self, canvas, w, area):
        """Scale the map into an area. Returns (canvas pixels per game unit, x, y)."""
        ax, ay, aw, ah = area
        ww, wh = w.get_size()
        scale = min(aw / ww, ah / wh)
        if int(scale) >= 1 and int(scale) / scale > 0.85:
            scale = int(scale)          # whole-number scaling keeps pixels even
        size = (int(ww * scale), int(wh * scale))
        x, y = ax + (aw - size[0]) // 2, ay + (ah - size[1]) // 2
        pygame.draw.rect(canvas, self.ui["border"], (x - 4, y - 4, size[0] + 8, size[1] + 8))
        canvas.blit(pygame.transform.scale(w, size), (x, y))
        return scale / self.U, x, y

    def draw_tank(self, surf, tank):
        x, y = round(tank.x / self.U), round(tank.y / self.U)
        pixels = max(8, round(tank.size / self.U))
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

    def draw_world(self, w, combat, effects, laser):
        grid, U = combat.grid, self.U
        for x in range(grid.w):
            for y in range(grid.h):
                w.blit(tile("floor"), (x * 16, y * 16))
        for x, y in grid.walls:
            w.fill(COLOURS["o"], (x * 16 + 2, y * 16 + 2, 16, 16))      # drop shadow
        for x, y in grid.walls:
            w.blit(tile("wall"), (x * 16, y * 16))
        for (x, y), city in grid.temp.items():
            w.blit(tile("steel" if city else "crate"), (x * 16, y * 16))

        def place(img, x, y):
            w.blit(img, (round(x / U) - img.get_width() // 2, round(y / U) - img.get_height() // 2))

        def block_at(colour, x, y, size):
            w.fill(colour, (round(x / U - size / 2), round(y / U - size / 2), size, size))

        for x, y in combat.scraps:
            place(tile("scrap"), x, y)
        for bomb in combat.bombs:
            size = max(7, round(bomb.r * 2 / U) + 3)
            place(pygame.transform.scale(tile("bomb"), (size, size)), bomb.x, bomb.y)
            if bomb.timer <= CFG["bomb_flash"] and int(bomb.timer * 8) % 2 == 0:
                block_at((255, 240, 120), bomb.x, bomb.y, size - 2)
        for x, y in laser:
            block_at((235, 50, 60), x, y, 1)
        for tank in combat.tanks:
            self.draw_tank(w, tank)
        for b in combat.bullets:
            size = max(2, round(b.r * 2 / U))
            block_at(COLOURS["o"], b.x, b.y, size + 2)
            block_at(CFG["bullet_colour"], b.x, b.y, size)
            block_at((244, 244, 244), b.x - 2, b.y - 2, 1)
        for x, y, radius, life in effects:
            spread = radius * (1 - life / 0.6)
            for i in range(14):
                a = i * math.tau / 14
                for scale, colour, size in ((1, (255, 110, 40), 3), (0.6, (255, 220, 80), 2)):
                    block_at(colour, x + math.cos(a) * spread * scale, y + math.sin(a) * spread * scale, size)
