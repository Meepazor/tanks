"""The toy-like look: rounded, glossy shapes on a play mat. Same methods as gfx.PixelStyle."""
import math

import pygame

from .core import CFG, TILE
from .gfx import look_of

U = 1 / 1.5                      # game units per map pixel; the map is smoothed when scaled down
INK = (38, 40, 52)


class SmoothFont:
    def __init__(self, size):
        self.font = pygame.font.SysFont("arialroundedmtbold,nunito,segoeui,helvetica,arial", size, bold=True)

    def size(self, message):
        return self.font.size(message)

    def render(self, message, antialias, colour):
        return self.font.render(message, True, colour)


def shade(colour, amount):
    """Lighter for amount above zero, darker below."""
    target = 255 if amount > 0 else 0
    return tuple(round(v + (target - v) * abs(amount)) for v in colour)


class ToyStyle:
    name = "Toy box"

    def __init__(self, art):
        self.art, self.ui = art, art["ui_toy"]
        self.small, self.font = SmoothFont(15), SmoothFont(18)
        self.title, self.body, self.big = SmoothFont(19), SmoothFont(16), SmoothFont(46)
        self.cache = {}
        self.floor = None

    # ---- menus ----
    def panel(self, canvas, rect, fill=None, border=None):
        x, y, w, h = rect
        pygame.draw.rect(canvas, shade(self.ui["background"], -0.4), (x + 2, y + 5, w, h), border_radius=14)
        pygame.draw.rect(canvas, border or self.ui["border"], rect, border_radius=14)
        pygame.draw.rect(canvas, fill or self.ui["panel"], (x + 4, y + 4, w - 8, h - 8), border_radius=11)

    def corners(self, canvas, rect, first, second):
        x, y, w, h = rect
        s = 28
        for colour, cx, cy, rounded in (
                (first, x + 4, y + 4, ("top_left", "bottom_right")),
                (first, x + 4, y + h - 4 - s, ("bottom_left", "top_right")),
                (second, x + w - 4 - s, y + 4, ("top_right", "bottom_left")),
                (second, x + w - 4 - s, y + h - 4 - s, ("bottom_right", "top_left"))):
            radii = {f"border_{rounded[0]}_radius": 11, f"border_{rounded[1]}_radius": s}
            pygame.draw.rect(canvas, colour, (cx, cy, s, s), **radii)

    def tank_icon(self, canvas, look, x, y, zoom=2):
        for img in self.tank_images(look, 14 * zoom, -math.pi / 2, -math.pi / 2):
            canvas.blit(img, (x - img.get_width() // 2, y - img.get_height() // 2))

    def map_node(self, canvas, x, y, r, first, second, border):
        """A level on the map, split diagonally when it has two categories."""
        r = round(r)
        key = ("node", r, tuple(first), tuple(second), tuple(border))
        if key not in self.cache:
            big, inner = r * 3, r * 3 - 12           # drawn at three times the size, then smoothed
            face = pygame.Surface((big * 2, big * 2), pygame.SRCALPHA)
            face.fill(first)
            pygame.draw.polygon(face, second, ((0, 0), (big * 2, 0), (big * 2, big * 2)))
            mask = pygame.Surface(face.get_size(), pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (big, big), inner)
            face.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            surf = pygame.Surface((big * 2, big * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(surf, shade(self.ui["background"], -0.4), (big, big + 10), big)
            pygame.draw.circle(surf, border, (big, big), big)
            surf.blit(face, (0, 0))
            self.cache[key] = pygame.transform.smoothscale(surf, (r * 2, r * 2 + 4))
        canvas.blit(self.cache[key], (round(x) - r, round(y) - r))

    # ---- tanks ----
    def tank_images(self, look, size, heading, aim):
        """Hull and turret, each drawn large once, then turned and shrunk smoothly."""
        images = []
        for part, angle in (("hull", heading), ("turret", aim)):
            step = round(angle / (math.tau / 72)) % 72
            key = (part, tuple(look["body"]), size, step)
            if key not in self.cache:
                if len(self.cache) > 3000:
                    self.cache.clear()
                base = self.draw_part(part, look)
                self.cache[key] = pygame.transform.rotozoom(base, -step * 5, size / 96)
            images.append(self.cache[key])
        return images

    def draw_part(self, part, look):
        """A part on a 144 pixel square where the hull is 96 wide, facing right."""
        surf = pygame.Surface((144, 144), pygame.SRCALPHA)
        body, high, track = look["body"], look["highlight"], look["tracks"]

        def box(colour, x, y, w, h, radius):
            pygame.draw.rect(surf, colour, (x + 24, y + 24, w, h), border_radius=radius)

        if part == "hull":
            for top in (0, 70):
                box(INK, -2, top - 2, 100, 30, 15)
                box(track, 1, top + 1, 94, 24, 12)
                for i in range(6):
                    box(look["track_light"], 10 + i * 14, top + 4, 6, 18, 3)
            box(INK, 4, 14, 88, 68, 24)
            box(shade(body, -0.25), 7, 17, 82, 62, 21)
            box(body, 7, 17, 82, 52, 21)
            box(high, 16, 21, 60, 12, 6)
        else:
            pygame.draw.rect(surf, INK, (72, 60, 68, 24), border_radius=8)
            pygame.draw.rect(surf, shade(body, -0.15), (72, 64, 64, 16), border_radius=5)
            pygame.draw.rect(surf, high, (126, 62, 11, 20), border_radius=4)
            pygame.draw.circle(surf, INK, (72, 72), 29)
            pygame.draw.circle(surf, shade(body, -0.2), (72, 72), 25)
            pygame.draw.circle(surf, body, (72, 70), 23)
            pygame.draw.circle(surf, high, (66, 63), 10)
            pygame.draw.circle(surf, (255, 255, 255), (63, 60), 4)
        return surf

    # ---- the battlefield ----
    def new_world(self, grid):
        return pygame.Surface((round(grid.w * TILE / U), round(grid.h * TILE / U)))

    def show_world(self, canvas, w, area):
        ax, ay, aw, ah = area
        ww, wh = w.get_size()
        scale = min(aw / ww, ah / wh)
        size = (int(ww * scale), int(wh * scale))
        x, y = ax + (aw - size[0]) // 2, ay + (ah - size[1]) // 2
        pygame.draw.rect(canvas, self.ui["border"], (x - 6, y - 6, size[0] + 12, size[1] + 12), border_radius=12)
        canvas.blit(pygame.transform.smoothscale(w, size), (x, y))
        return scale / U, x, y

    def floor_for(self, w, grid):
        if not self.floor or self.floor[0] != w.get_size():
            surf, t = pygame.Surface(w.get_size()), TILE / U
            mat = self.art["toy_floor"]
            surf.fill(mat)
            for x in range(grid.w):
                for y in range(grid.h):
                    if (x + y) % 2:
                        pygame.draw.rect(surf, shade(mat, 0.07), (x * t, y * t, t + 1, t + 1))
                    pygame.draw.circle(surf, shade(mat, -0.08), ((x + 0.5) * t, (y + 0.5) * t), 4)
            self.floor = (w.get_size(), surf)
        return self.floor[1]

    def block(self, w, cell, colour):
        t = TILE / U
        x, y = cell[0] * t, cell[1] * t
        pygame.draw.rect(w, shade(self.art["toy_floor"], -0.3), (x + 6, y + 9, t - 2, t - 2), border_radius=14)
        pygame.draw.rect(w, INK, (x, y, t, t), border_radius=14)
        pygame.draw.rect(w, shade(colour, -0.3), (x + 3, y + 3, t - 6, t - 6), border_radius=12)
        pygame.draw.rect(w, colour, (x + 3, y + 3, t - 6, t - 17), border_radius=12)
        pygame.draw.rect(w, shade(colour, 0.35), (x + 10, y + 8, t - 20, 9), border_radius=4)

    def draw_world(self, w, combat, effects, laser):
        grid = combat.grid
        w.blit(self.floor_for(w, grid), (0, 0))
        for c in grid.walls:
            self.block(w, c, self.art["toy_wall"])
        for c, city in grid.temp.items():
            self.block(w, c, self.art["toy_city_wall" if city else "toy_temp_wall"])

        def at(x, y):
            return x / U, y / U

        def dot(colour, x, y, r):
            pygame.draw.circle(w, colour, at(x, y), r / U)

        for x, y in combat.scraps:
            dot(INK, x, y, 9)
            dot((180, 188, 204), x, y, 7)
            dot((235, 240, 250), x - 2, y - 2, 2.5)
        for bomb in combat.bombs:
            flash = bomb.timer <= CFG["bomb_flash"] and int(bomb.timer * 8) % 2 == 0
            dot(INK, bomb.x, bomb.y, bomb.r + 2)
            dot((255, 232, 110) if flash else (68, 70, 92), bomb.x, bomb.y, bomb.r)
            dot((235, 238, 255), bomb.x - bomb.r * 0.35, bomb.y - bomb.r * 0.35, bomb.r * 0.25)
            dot((255, 170, 50), bomb.x + bomb.r * 0.7, bomb.y - bomb.r * 0.9, 3)
        for x, y in laser:
            dot((235, 50, 60), x, y, 1.6)

        overlay = pygame.Surface(w.get_size(), pygame.SRCALPHA)
        for tank in combat.tanks:                # soft shadows under every tank
            pygame.draw.circle(overlay, (0, 0, 0, 55), at(tank.x + 3, tank.y + 5), tank.r * 1.05 / U)
        w.blit(overlay, (0, 0))
        for tank in combat.tanks:
            size = max(8, round(tank.size / U))
            for img in self.tank_images(look_of(self.art, tank), size, tank.heading, tank.aim):
                w.blit(img, (tank.x / U - img.get_width() / 2, tank.y / U - img.get_height() / 2))
            for i in range(min(tank.armour, 3)):
                pygame.draw.circle(w, (225, 232, 244), at(tank.x, tank.y), (tank.r * 1.3 + i * 4) / U, 3)
        for b in combat.bullets:
            dot(INK, b.x, b.y, b.r + 1.5)
            dot(CFG["bullet_colour"], b.x, b.y, b.r)
            dot((245, 248, 255), b.x - b.r * 0.3, b.y - b.r * 0.3, b.r * 0.35)

        overlay.fill((0, 0, 0, 0))
        for tank in combat.tanks:
            if not tank.shield:
                continue
            r = (tank.r + 10) / U
            x, y = at(tank.x, tank.y)
            if tank.shield == "front":
                pts = [(x + math.cos(tank.aim + k * math.pi / 18) * r,
                        y + math.sin(tank.aim + k * math.pi / 18) * r) for k in range(-6, 7)]
                pygame.draw.lines(overlay, (120, 220, 255, 230), False, pts, 9)
            else:
                pygame.draw.circle(overlay, (120, 220, 255, 70), (x, y), r)
                pygame.draw.circle(overlay, (200, 244, 255, 220), (x, y), r, 4)
        for x, y, radius, life in effects:
            spread, fade = radius * (1 - life / 0.6), int(255 * min(1, life / 0.3))
            pygame.draw.circle(overlay, (255, 130, 50, fade * 2 // 3), at(x, y), spread / U)
            pygame.draw.circle(overlay, (255, 230, 110, fade), at(x, y), spread * 0.6 / U)
        w.blit(overlay, (0, 0))
