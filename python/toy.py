"""The toy-like look: rounded, glossy shapes on a play mat. Same methods as gfx.PixelStyle."""
import math

import pygame

from .core import CFG, FROST_CELL, TILE
from .gfx import EARTH, ELEMENT_COLOURS, PAD_COLOURS, PORTAL_COLOURS, look_of, zigzag

INK = (38, 40, 52)


class SmoothFont:
    def __init__(self, size, scale):
        self.scale = scale
        self.font = pygame.font.SysFont("arialroundedmtbold,nunito,segoeui,helvetica,arial",
                                        max(1, round(size * scale)), bold=True)

    def size(self, message):
        """In layout units, like every other position."""
        w, h = self.font.size(message)
        return w / self.scale, h / self.scale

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
        self.cache = {}
        self.ground, self.ground_key, self.ground_walls = None, None, set()
        self.tile = 72                   # screen pixels per map tile
        self.resize(1)

    def resize(self, scale):
        """Get ready to draw at a new number of screen pixels per layout unit."""
        self.scale = scale
        self.small, self.font = SmoothFont(15, scale), SmoothFont(18, scale)
        self.title, self.body, self.big = SmoothFont(19, scale), SmoothFont(16, scale), SmoothFont(46, scale)
        self.cache.clear()

    # ---- menus ----
    def smooth(self, key, size, around, paint):
        """An image painted at twice its size and shrunk, so curves have smooth edges."""
        if key not in self.cache:
            big = pygame.Surface((size[0] * 2, size[1] * 2), pygame.SRCALPHA)
            big.fill((*around, 0))       # so soft edges keep this colour
            paint(big)
            self.cache[key] = pygame.transform.smoothscale(big, size)
        return self.cache[key]

    def panel(self, canvas, rect, fill=None, border=None):
        x, y, w, h = canvas.box(rect)
        fill, border = tuple(fill or self.ui["panel"]), tuple(border or self.ui["border"])
        s = canvas.scale

        def paint(big):
            def layer(colour, left, top, width, height, radius):
                pygame.draw.rect(big, colour, [round(v * 2) for v in (left, top, width, height)],
                                 border_radius=round(radius * s * 2))
            layer(shade(self.ui["background"], -0.4), 2 * s, 5 * s, w, h, 14)
            layer(border, 0, 0, w, h, 14)
            layer(fill, 4 * s, 4 * s, w - 8 * s, h - 8 * s, 11)

        size = (w + round(2 * s), h + round(5 * s))
        canvas.surface.blit(self.smooth(("panel", w, h, fill, border), size, border, paint), (x, y))

    def corners(self, canvas, rect, first, second):
        x, y, w, h = rect
        s, size = 28, round(28 * canvas.scale)
        for colour, cx, cy, rounded in (
                (first, x + 4, y + 4, ("top_left", "bottom_right")),
                (first, x + 4, y + h - 4 - s, ("bottom_left", "top_right")),
                (second, x + w - 4 - s, y + 4, ("top_right", "bottom_left")),
                (second, x + w - 4 - s, y + h - 4 - s, ("bottom_right", "top_left"))):
            radii = {f"border_{rounded[0]}_radius": round(22 * canvas.scale),
                     f"border_{rounded[1]}_radius": size * 2}

            def paint(big, colour=colour, radii=radii):
                pygame.draw.rect(big, colour, big.get_rect(), **radii)

            canvas.blit(self.smooth(("corner", tuple(colour), rounded), (size, size), colour, paint), cx, cy)

    def path(self, canvas, colour, points, width):
        """A thick line with smooth edges."""
        points = [canvas.at(*p) for p in points]
        half = max(1.0, width * canvas.scale / 2)
        left, right = [], []
        for i, (x, y) in enumerate(points):
            (ax, ay), (bx, by) = points[max(0, i - 1)], points[min(len(points) - 1, i + 1)]
            length = math.hypot(bx - ax, by - ay) or 1
            nx, ny = -(by - ay) / length * half, (bx - ax) / length * half
            left.append((x + nx, y + ny))
            right.append((x - nx, y - ny))
        outline = left + right[::-1]
        pygame.draw.polygon(canvas.surface, colour, outline)
        pygame.draw.aalines(canvas.surface, colour, True, outline)

    def tank_icon(self, canvas, look, x, y, zoom=2):
        for img in self.tank_images(look, round(14 * zoom * canvas.scale), -math.pi / 2, -math.pi / 2):
            canvas.blit_centred(img, x, y)

    def map_node(self, canvas, x, y, r, first, second, border):
        """A level on the map, split diagonally when it has two categories."""
        r = round(r * canvas.scale)
        key = ("node", r, tuple(first), tuple(second), tuple(border))
        if key not in self.cache:
            edge = round(12 * canvas.scale)
            big, inner = r * 3, r * 3 - edge         # drawn at three times the size, then smoothed
            face = pygame.Surface((big * 2, big * 2), pygame.SRCALPHA)
            face.fill(first)
            pygame.draw.polygon(face, second, ((0, 0), (big * 2, 0), (big * 2, big * 2)))
            mask = pygame.Surface(face.get_size(), pygame.SRCALPHA)
            pygame.draw.circle(mask, (255, 255, 255, 255), (big, big), inner)
            face.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
            surf = pygame.Surface((big * 2, big * 2 + edge), pygame.SRCALPHA)
            surf.fill((*border, 0))
            pygame.draw.circle(surf, shade(self.ui["background"], -0.4), (big, big + edge * 5 // 6), big)
            pygame.draw.circle(surf, border, (big, big), big)
            surf.blit(face, (0, 0))
            self.cache[key] = pygame.transform.smoothscale(surf, (r * 2, r * 2 + edge // 3))
        x, y = canvas.at(x, y)
        canvas.surface.blit(self.cache[key], (round(x) - r, round(y) - r))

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
                times = math.ceil(size / 96)       # never enlarged, which would blur it
                base = self.draw_part(part, look, times)
                self.cache[key] = pygame.transform.rotozoom(base, -step * 5, size / 96 / times)
            images.append(self.cache[key])
        return images

    def draw_part(self, part, look, times):
        """A part on a 144 pixel square where the hull is 96 wide, facing right. All sizes are multiplied."""
        surf = pygame.Surface((144 * times, 144 * times), pygame.SRCALPHA)
        body, high, track = look["body"], look["highlight"], look["tracks"]

        def rect(colour, x, y, w, h, radius):
            pygame.draw.rect(surf, colour, [v * times for v in (x, y, w, h)], border_radius=radius * times)

        def box(colour, x, y, w, h, radius):
            rect(colour, x + 24, y + 24, w, h, radius)

        def disc(colour, x, y, r):
            pygame.draw.circle(surf, colour, (x * times, y * times), r * times)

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
            rect(INK, 72, 60, 68, 24, 8)
            rect(shade(body, -0.15), 72, 64, 64, 16, 5)
            rect(high, 126, 62, 11, 20, 4)
            disc(INK, 72, 72, 29)
            disc(shade(body, -0.2), 72, 72, 25)
            disc(body, 72, 70, 23)
            disc(high, 66, 63, 10)
            disc((255, 255, 255), 63, 60, 4)
        return surf

    # ---- the battlefield ----
    def show_world(self, canvas, area, combat, effects, laser):
        """Draw the battlefield in an area. Returns (layout units per game unit, x, y)."""
        grid = combat.grid
        ax, ay, aw, ah = area
        # a whole number of pixels, so tiles meet exactly
        self.tile = max(2, int(min(aw / grid.w, ah / grid.h) * canvas.scale))
        w, h = grid.w * self.tile / canvas.scale, grid.h * self.tile / canvas.scale
        x, y = ax + (aw - w) / 2, ay + (ah - h) / 2
        self.panel(canvas, (x - 6, y - 6, w + 12, h + 12), self.ui["border"])
        left, top = canvas.at(x, y)
        inside = pygame.Rect(round(left), round(top), grid.w * self.tile, grid.h * self.tile)
        self.draw_world(canvas.surface.subsurface(inside), combat, effects, laser)
        return self.tile / TILE / canvas.scale, x, y

    def disc(self, w, colour, x, y, r, width=0):
        """A smooth circle, or a ring of the given width, at a point in pixels."""
        r, width = round(r * 4) / 4, round(width)
        half = math.ceil(r) + 1

        def paint(big):
            pygame.draw.circle(big, colour, (half * 2, half * 2), r * 2, width * 2)

        img = self.smooth(("disc", tuple(colour), r, width), (half * 2, half * 2), colour[:3], paint)
        w.blit(img, (round(x) - half, round(y) - half))

    def block(self, w, cell, colour):
        t = self.tile
        k = t / 72                        # the sizes below are for a tile 72 pixels wide

        def paint(big):
            def layer(shown, x, y, width, height, radius):
                pygame.draw.rect(big, shown, [round(v * k * 2) for v in (x, y, width, height)],
                                 border_radius=round(radius * k * 2))
            layer(shade(self.art["toy_floor"], -0.3), 6, 9, 70, 70, 14)
            layer(INK, 0, 0, 72, 72, 14)
            layer(shade(colour, -0.3), 3, 3, 66, 66, 12)
            layer(colour, 3, 3, 66, 55, 12)
            layer(shade(colour, 0.35), 10, 8, 52, 9, 4)

        img = self.smooth(("block", t, tuple(colour)), (math.ceil(76 * k), math.ceil(79 * k)), INK, paint)
        w.blit(img, (round(cell[0] * t), round(cell[1] * t)))

    def ground_for(self, size, grid):
        """The floor and the permanent walls, kept between frames. Only the parts that change are redrawn."""
        key, walls = (size, self.tile, grid.w, grid.h), set(grid.walls)
        if self.ground_key != key:
            self.ground, self.ground_key = pygame.Surface(size), key
            self.paint_ground(self.ground, grid, [(x, y) for x in range(grid.w) for y in range(grid.h)], walls)
        elif self.ground_walls != walls:
            t, reach = self.tile, math.ceil(self.tile * 79 / 72)
            for x, y in self.ground_walls ^ walls:       # a wall's shadow spills onto its neighbours
                self.ground.set_clip((x * t, y * t, reach, reach))
                self.paint_ground(self.ground, grid, [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)], walls)
            self.ground.set_clip(None)
        self.ground_walls = walls
        return self.ground

    def paint_ground(self, surf, grid, cells, walls):
        t, mat = self.tile, self.art["toy_floor"]
        for x, y in cells:
            if grid.inside((x, y)):
                surf.fill(shade(mat, 0.07) if (x + y) % 2 else mat, (x * t, y * t, t, t))
                self.disc(surf, shade(mat, -0.08), (x + 0.5) * t, (y + 0.5) * t, t / 18)
        for c in sorted(walls.intersection(cells)):      # left to right, so a wall covers its neighbour's shadow
            self.block(surf, c, self.art["toy_wall"])

    def draw_world(self, w, combat, effects, laser):
        grid, d = combat.grid, self.tile / TILE      # d is screen pixels per game unit
        w.blit(self.ground_for(w.get_size(), grid), (0, 0))
        pushed = {s.cell for s in combat.slides}
        for c, city in sorted(grid.temp.items()):
            if c not in pushed:
                self.block(w, c, self.art["toy_city_wall" if city else "toy_temp_wall"])

        def dot(colour, x, y, r, width=0):
            self.disc(w, colour, x * d, y * d, r * d, max(1, width * d) if width else 0)

        for c, team in combat.pads.items():
            if c in grid.walls:
                x, y = (c[0] + 0.5) * TILE, (c[1] + 0.44) * TILE
                dot(INK, x, y, 15)
                dot(PAD_COLOURS[team], x, y, 13)
                dot((255, 255, 255), x, y, 8, 3)
        for i, (x, y) in enumerate(combat.portals):
            colour = PORTAL_COLOURS[i % 2]
            dot(INK, x, y, 21)
            dot(colour, x, y, 19)
            dot(shade(colour, -0.6), x, y, 14)
            if (x, y) in combat.links:
                for j in range(3):       # sparks going round once it works
                    a = combat.time * 4 + j * math.tau / 3
                    dot(shade(colour, 0.6), x + math.cos(a) * 9, y + math.sin(a) * 9, 3)
        self.draw_frost(w, combat, d)
        for x, y, _, left in combat.oil:
            dot((52, 46, 66), x, y, 14 * min(1, left / 0.6))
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
        for s in combat.slides:
            self.block(w, s.place, self.art["toy_wall" if s.kind == "wall" else
                                            "toy_city_wall" if s.kind else "toy_temp_wall"])

        for tank in combat.tanks:                # soft shadows under every tank
            if tank.under > 0:           # only a mound of earth shows
                dot(shade(EARTH, -0.5), tank.x, tank.y, 18)
                dot(EARTH, tank.x, tank.y, 16)
                dot(shade(EARTH, 0.3), tank.x - 3, tank.y - 4, 8)
                continue
            if tank.slip_time > 0 or tank.drift_time > 0:        # streaks behind the tracks
                colour = (190, 240, 255) if tank.slip_time > 0 else (255, 190, 80)
                for back in (22, 29, 36):
                    for side in (-10, 10):
                        dot(colour, tank.x - math.cos(tank.heading) * back - math.sin(tank.heading) * side,
                            tank.y - math.sin(tank.heading) * back + math.cos(tank.heading) * side, 3.5 - back / 18)
            dot((0, 0, 0, 55), tank.x + 3, tank.y + 5, tank.r * 1.05)
        for tank in sorted(combat.tanks, key=lambda t: t.flight is not None):    # jumping tanks on top
            if tank.under > 0:
                continue
            if tank.hook:
                gap = math.dist(tank.hook, (tank.x, tank.y))
                for i in range(int(gap / 5)):
                    dot((70, 66, 84), tank.x + (tank.hook[0] - tank.x) * i * 5 / gap,
                        tank.y + (tank.hook[1] - tank.y) * i * 5 / gap, 2)
            up = tank.height             # a jumping tank is drawn larger, above its shadow
            size, y = max(8, round(tank.size * (1 + 0.3 * up) * d)), tank.y - 20 * up
            for img in self.tank_images(look_of(self.art, tank), size, tank.heading, tank.aim):
                w.blit(img, (round(tank.x * d - img.get_width() / 2), round(y * d - img.get_height() / 2)))
            for i in range(min(tank.armour, 3)):
                dot((225, 232, 244), tank.x, y, tank.r * (1.3 + 0.35 * up) + i * 4, 2)
            if tank.protect > 0 and (tank.ups.get("reactive_armor") or tank.ups.get("rewind")):
                dot((255, 214, 90, 200), tank.x, y, tank.r + 13, 3)
            if tank is combat.marked and combat.time > 0:
                dot(self.ui["gold"], tank.x, y, tank.r + 17, 3)
            for i in range(3 if tank.stun > 0 else 0):   # stars going round
                a = tank.stun * 6 + i * math.tau / 3
                dot((255, 232, 110), tank.x + math.cos(a) * 16, y - 16 + math.sin(a) * 5, 3.5)
        for b in combat.bullets:
            dot(ELEMENT_COLOURS[b.element] if b.element else INK, b.x, b.y, b.r + (3.5 if b.element else 1.5))
            dot(CFG["bullet_colour"], b.x, b.y, b.r)
            dot((245, 248, 255), b.x - b.r * 0.3, b.y - b.r * 0.3, b.r * 0.35)

        for tank in combat.tanks:
            r, y = tank.r + 10, tank.y - 20 * tank.height
            if tank.shield == "front":
                self.arc(w, (120, 220, 255, 230), tank.x * d, y * d, r * d, tank.aim, 6 * d)
            elif tank.shield:
                dot((120, 220, 255, 70), tank.x, y, r)
                dot((200, 244, 255, 220), tank.x, y, r, 2.7)
        for start, end, _, _ in combat.zaps:
            pygame.draw.lines(w, ELEMENT_COLOURS["lightning"], False, [(x * d, y * d) for x, y in zigzag(start, end)],
                              max(2, round(3 * d)))
        for x, y, radius, left in combat.waves:
            dot((190, 240, 255), x, y, radius * (1 - left / 0.6), 4)
        for x, y, radius, life in effects:
            spread, fade = radius * (1 - life / 0.6) * d, int(255 * min(1, life / 0.3))
            self.burst(w, x * d, y * d, spread, fade)

    def draw_frost(self, w, combat, d):
        """One see-through patch, made of circles that overlap without showing."""
        spots = [((x + 0.5) * FROST_CELL * d, (y + 0.5) * FROST_CELL * d, (20 if cold[0] > 0.3 else 13) * d)
                 for (x, y, _), cold in combat.frost.items() if combat.grid.is_open((x // 2, y // 2))]
        if not spots:
            return
        left, top = int(min(x - r for x, _, r in spots)), int(min(y - r for _, y, r in spots))
        patch = pygame.Surface((int(max(x + r for x, _, r in spots)) - left + 1,
                                int(max(y + r for _, y, r in spots)) - top + 1))
        patch.set_colorkey((0, 0, 0))
        patch.set_alpha(120)
        for x, y, r in spots:
            pygame.draw.circle(patch, (170, 225, 255), (x - left, y - top), r)
        w.blit(patch, (left, top))

    def layer(self, w, x, y, r, around, paint):
        """Something that changes every frame, painted on a small layer and smoothed."""
        half = math.ceil(r) + 1
        big = pygame.Surface((half * 4, half * 4), pygame.SRCALPHA)
        big.fill((*around, 0))
        paint(big, half * 2)
        w.blit(pygame.transform.smoothscale(big, (half * 2, half * 2)), (round(x) - half, round(y) - half))

    def arc(self, w, colour, x, y, r, aim, width):
        def paint(big, mid):
            points = []
            for edge, turns in ((r + width / 2, range(-6, 7)), (r - width / 2, range(6, -7, -1))):
                points += [(mid + math.cos(aim + step * math.pi / 18) * edge * 2,
                            mid + math.sin(aim + step * math.pi / 18) * edge * 2) for step in turns]
            pygame.draw.polygon(big, colour, points)
        self.layer(w, x, y, r + width, colour[:3], paint)

    def burst(self, w, x, y, spread, fade):
        def paint(big, mid):
            pygame.draw.circle(big, (255, 130, 50, fade * 2 // 3), (mid, mid), spread * 2)
            pygame.draw.circle(big, (255, 230, 110, fade), (mid, mid), spread * 1.2)
        self.layer(w, x, y, spread, (255, 130, 50), paint)
