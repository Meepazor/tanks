"""The toy-like look: rounded, glossy shapes on a play mat. Same methods as gfx.PixelStyle."""
import math

import pygame

from . import enemy_types, terrain
from .colours import BOTH, TOY
from .core import CFG, FROST_CELL, TILE, cell_of
from .gfx import (DEEP, EARTH, ELEMENT_COLOURS, FOAM, GEAR, GUN_COLOUR, GUN_SPOTS, PAD_COLOURS, PORTAL_COLOURS, SHELL_COLOUR, WARD, boss_marks,
                  charge_path, cracks,
                  bridge_runs_across, drawn_tanks, faded, rails, tunnel_colour, gear_marks, icon_plate, lane_floor, look_of, open_sides, parts_of, post_marks, shade, shadow_of, shell_at, smoke, swirls, track_bars,
                  track_colour, type_marks, ward_beams, wind_marks, zigzag)
from .ground import Ground
from .toy_types import draw_type

INK = TOY["outline"]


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


class ToyStyle:
    name = "toy"

    def __init__(self, art):
        self.art, self.ui = art, art["ui_toy"]
        self.cache = {}
        self.ground = Ground(self.paint_ground, self.paint_track, 79 / 72)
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

    def tank_icon(self, canvas, look, x, y, zoom=2, craft="tank", kind=None):
        for img, dx, dy in self.tank_images(look, round(14 * zoom * canvas.scale), -math.pi / 2, -math.pi / 2, craft, kind):
            canvas.blit_centred(img, x + dx / canvas.scale, y + dy / canvas.scale)
        for colour, dx, dy, r in icon_plate(craft, kind, zoom):
            self.disc(canvas.surface, colour, *canvas.at(x + dx, y + dy), r * canvas.scale)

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
    def tank_images(self, look, size, heading, aim, craft="tank", kind=None):
        """The body and then each gun, drawn large once, then turned and shrunk smoothly: (image, x, y from the middle)."""
        images = []
        body, gun = parts_of(craft, kind)
        for part, angle, along in [(body, heading, 0)] + [
                (gun, aim, spot * size) for spot in (GUN_SPOTS if craft == "ship" else (0,))]:
            images.append((self.part_image(part, look, size, angle), math.cos(heading) * along, math.sin(heading) * along))
        return images

    def part_image(self, part, look, size, angle):
        step = round(angle / (math.tau / 72)) % 72
        key = (part, tuple(look["body"]), size, step)
        if key not in self.cache:
            if len(self.cache) > 3000:
                self.cache.clear()
            times = math.ceil(size / 96)           # never enlarged, which would blur it
            base = self.draw_part(part, look, times)
            self.cache[key] = pygame.transform.rotozoom(base, -step * 5, size / 96 / times)
        return self.cache[key]

    def draw_part(self, part, look, times):
        """A part on a 144 pixel square where the hull is 96 wide, facing right. All sizes are multiplied."""
        if "_" in part:                  # a special type of enemy
            return draw_type(part, look, times)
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
        elif part == "plane":
            dark = shade(body, -0.3)
            rect(INK, 14, 44, 24, 56, 9)             # tail
            rect(dark, 18, 48, 16, 48, 6)
            rect(INK, 50, 10, 34, 124, 11)           # lower wing, a little further back
            rect(dark, 54, 14, 26, 116, 8)
            rect(INK, 18, 58, 100, 28, 13)           # body
            rect(body, 22, 62, 92, 20, 9)
            rect(track, 108, 59, 13, 26, 6)          # engine
            rect(INK, 72, 6, 36, 132, 12)            # upper wing
            rect(body, 76, 10, 28, 124, 9)
            rect(high, 94, 14, 6, 116, 3)
            for y in (32, 112):                      # markings
                disc(TOY["plane_badge"], 87, y, 10)
                disc(dark, 87, y, 5)
            rect(INK, 122, 38, 7, 68, 3)             # propeller
            rect(look["track_light"], 124, 41, 3, 62, 1)
            disc(high, 124, 72, 6)
        elif part == "ship":
            def hull(colour, inset):             # pointed at the bow, rounded at the stern
                points = [(4, 58), (10, 49), (98, 48), (122, 56), (141, 72), (122, 88), (98, 96), (10, 95), (4, 86)]
                pygame.draw.polygon(surf, colour, [((72 + (x - 72) * (1 - inset / 70)) * times,
                                                    (72 + (y - 72) * (1 - inset / 24)) * times) for x, y in points])
            hull(INK, 0)
            hull(shade(body, -0.25), 3)
            hull(body, 6)
            hull(shade(body, 0.12), 10)
            rect(INK, 50, 58, 38, 28, 7)         # bridge
            rect(high, 53, 61, 32, 22, 5)
            rect(track, 76, 63, 6, 18, 2)        # its window
            disc(INK, 62, 72, 8)                 # funnel
            disc(look["track_light"], 62, 72, 5)
        elif part in ("engine", "carriage"):
            for top in (24, 104):                # wheels
                for x in (34, 62, 90):
                    rect(INK, x, top, 24, 16, 6)
                    rect(look["track_light"], x + 4, top + 4, 16, 8, 3)
        if part == "engine":
            pygame.draw.polygon(surf, INK, [(v * times, u * times) for v, u in ((108, 34), (142, 66), (142, 78), (108, 110))])
            pygame.draw.polygon(surf, look["track_light"], [(v * times, u * times) for v, u in ((112, 44), (136, 68), (136, 76), (112, 100))])
            rect(INK, 44, 38, 82, 68, 18)        # boiler
            rect(shade(body, -0.25), 48, 42, 74, 60, 15)
            rect(body, 48, 42, 74, 50, 15)
            rect(INK, 14, 26, 46, 92, 10)        # cab
            rect(shade(body, -0.25), 18, 30, 38, 84, 7)
            rect(high, 22, 34, 30, 74, 5)
            disc(INK, 112, 72, 11)               # funnel
            disc(track, 112, 72, 7)
        elif part == "carriage":
            rect(INK, 14, 30, 116, 84, 12)
            rect(shade(body, -0.3), 18, 34, 108, 76, 9)
            rect(body, 18, 34, 108, 66, 9)
            rect(high, 28, 44, 88, 9, 4)
            for x in (44, 72, 100):
                rect(shade(body, -0.25), x - 2, 60, 5, 34, 2)
        elif part in ("hull", "plane", "ship"):
            pass                                 # drawn above
        elif part == "cannon":
            rect(INK, 70, 65, 40, 14, 5)
            rect(GUN_COLOUR, 72, 69, 35, 6, 3)
            disc(INK, 72, 72, 13)
            disc(track, 72, 72, 10)
            disc(high, 72, 72, 5)
        elif part == "gun":
            rect(INK, 58, 65, 58, 14, 6)
            rect(GUN_COLOUR, 60, 69, 52, 6, 3)
            disc(INK, 58, 72, 15)
            disc(track, 58, 72, 11)
            disc(high, 58, 72, 6)
        else:
            rect(INK, 72, 60, 68, 24, 8)
            rect(shade(body, -0.15), 72, 64, 64, 16, 5)
            rect(high, 126, 62, 11, 20, 4)
            disc(INK, 72, 72, 29)
            disc(shade(body, -0.2), 72, 72, 25)
            disc(body, 72, 70, 23)
            disc(high, 66, 63, 10)
            disc(TOY["turret_shine"], 63, 60, 4)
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
        for i, theme in enumerate(combat.themes):        # one side each when there are two
            canvas.clip((x + w / 2 if i else canvas.left, -2000, canvas.width, 4000))
            self.panel(canvas, (x - 6, y - 6, w + 12, h + 12), theme["border"], theme["border"])
        canvas.clip()
        left, top = canvas.at(x, y)
        inside = pygame.Rect(round(left), round(top), grid.w * self.tile, grid.h * self.tile)
        inside.clamp_ip(canvas.surface.get_rect())       # shaking must not push it out of the window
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

    def block(self, w, cell, colour, floor=TOY["block_shadow"]):
        t = self.tile
        k = t / 72                        # the sizes below are for a tile 72 pixels wide

        def paint(big):
            def layer(shown, x, y, width, height, radius):
                pygame.draw.rect(big, shown, [round(v * k * 2) for v in (x, y, width, height)],
                                 border_radius=round(radius * k * 2))
            layer(shade(floor, -0.3), 6, 9, 70, 70, 14)
            layer(INK, 0, 0, 72, 72, 14)
            layer(shade(colour, -0.3), 3, 3, 66, 66, 12)
            layer(colour, 3, 3, 66, 55, 12)
            layer(shade(colour, 0.35), 10, 8, 52, 9, 4)

        img = self.smooth(("block", t, tuple(colour), tuple(floor)), (math.ceil(76 * k), math.ceil(79 * k)), INK, paint)
        w.blit(img, (round(cell[0] * t), round(cell[1] * t)))

    def patch(self, surf, combat, kind, c):
        """One tile of ice, water or land, with rounded corners at the edge of the patch."""
        t, look = self.tile, combat.looks[kind]
        sides = open_sides(combat.grid.ice if combat.ships and kind == "ice" else combat.terrain[kind] | combat.terrain["bridges"]
                           if combat.trains and kind == "water" else combat.terrain[kind], c)
        left, right, top, bottom = sides

        def paint(big):
            size, corner, rim = t * 2, round(t * 0.55), max(2, round(t / 12))
            corners = {"border_top_left_radius": corner * (left and top), "border_top_right_radius": corner * (right and top),
                       "border_bottom_left_radius": corner * (left and bottom),
                       "border_bottom_right_radius": corner * (right and bottom)}
            pygame.draw.rect(big, look["edge"], (0, 0, size, size), **corners)
            pygame.draw.rect(big, look["colour"], (left * rim, top * rim, size - (left + right) * rim,
                                                   size - (top + bottom) * rim), **corners)
            thick = max(2, round(t / 14))
            if kind == "ice" and combat.trains:  # arrows, as it's faster
                for x in (0.34, 0.54):
                    pygame.draw.lines(big, look["edge"], False, [((x + i) * size, y * size) for i, y in ((0, 0.34), (0.14, 0.5), (0, 0.66))],
                                      thick * 2)
            elif kind == "ice":
                for x, y, long in ((0.25, 0.6, 0.3), (0.55, 0.8, 0.22)):
                    pygame.draw.line(big, shade(look["edge"], 0.45), (x * size, y * size),
                                     ((x + long) * size, (y - long) * size), thick)
            elif combat.ships:           # bushes
                for x, y, r in ((0.34, 0.36, 0.13), (0.47, 0.42, 0.1), (0.66, 0.68, 0.11)):
                    pygame.draw.circle(big, shade(look["plants"], -0.35), (round(x * size), round((y + 0.03) * size)), round(r * size))
                    pygame.draw.circle(big, look["plants"], (round(x * size), round(y * size)), round(r * size))
            else:
                for x, y in ((0.12, 0.32), (0.5, 0.72)):
                    pygame.draw.arc(big, shade(look["colour"], 0.4), (x * size, y * size, 0.2 * size, 0.14 * size),
                                    0, math.pi, thick)
                    pygame.draw.arc(big, shade(look["colour"], 0.4), ((x + 0.18) * size, y * size, 0.2 * size, 0.14 * size),
                                    math.pi, math.tau, thick)

        floor = terrain.theme_at(combat.themes, c, combat.grid.w)["floor"]
        surf.blit(self.smooth((kind, combat.mode, t, sides, tuple(floor), tuple(look["colour"])), (t, t), floor, paint), (c[0] * t, c[1] * t))

    def cloud(self, surf, combat, c, floor):
        """One tile of cloud, puffy along the edges of its patch."""
        t, look, sides = self.tile, terrain.SKY["clouds"], open_sides(combat.sky["clouds"], c)
        left, right, top, bottom = sides

        def paint(big):
            size = t * 2
            r = size * 0.18
            for colour, lift in ((look["edge"], 0), (look["colour"], size * 0.05 * bottom)):
                x0, x1, y0, y1 = left * r, size - right * r, top * r, size - bottom * r - lift
                pygame.draw.rect(big, colour, (round(x0), round(y0), round(x1 - x0), round(y1 - y0)))
                for i in (0.2, 0.5, 0.8):
                    along_x, along_y = x0 + (x1 - x0) * i, y0 + (y1 - y0) * i
                    for shown, x, y in ((left, x0, along_y), (right, x1, along_y), (top, along_x, y0), (bottom, along_x, y1)):
                        if shown:
                            pygame.draw.circle(big, colour, (round(x), round(y)), round(r))
            for x, y in ((0.3, 0.42), (0.62, 0.68)):         # soft curls
                pygame.draw.arc(big, look["edge"], (x * size, y * size, 0.24 * size, 0.18 * size), 0.3, math.pi, max(2, round(t / 14)))

        surf.blit(self.smooth(("cloud", t, sides, tuple(floor)), (t, t), floor, paint), (c[0] * t, c[1] * t))

    def paint_ground(self, surf, combat, cells, walls):
        t = self.tile
        for x, y in cells:
            theme = terrain.theme_at(combat.themes, (x, y), combat.grid.w)
            floor = lane_floor(combat, (x, y), theme["floor"])
            surf.fill(shade(floor, 0.1) if (x + y) % 2 else floor, (x * t, y * t, t, t))
            for px, py in terrain.decal_at(theme, (x, y)):
                self.disc(surf, theme["decal_colour"], (x + px / 16) * t, (y + py / 16) * t, t / 28)
            for kind in ("water",) if combat.ships else ("ice", "water"):        # ships can break ice
                if (x, y) in combat.terrain[kind]:
                    self.patch(surf, combat, kind, (x, y))
            if combat.trains and (x, y) in combat.terrain["bridges"]:
                self.bridge(surf, combat, (x, y))
            if combat.trains and (x, y) not in combat.terrain["water"] and (x, y) not in walls:
                for a, b in rails(combat, (x, y), walls):
                    pygame.draw.line(surf, shade(floor, -0.14), ((x + a[0]) * t, (y + a[1]) * t), ((x + b[0]) * t, (y + b[1]) * t),
                                     max(1, round(t / 20)))
            if (x, y) in combat.sky["clouds"]:
                self.cloud(surf, combat, (x, y), theme["floor"])
            if combat.trains and (x, y) in combat.terrain["launchers"]:
                look = combat.looks["launchers"]
                for r, colour in ((0.48, INK), (0.45, tunnel_colour(combat, (x, y))), (0.36, look["edge"]), (0.28, look["colour"])):
                    self.disc(surf, colour, (x + 0.5) * t, (y + 0.5) * t, r * t)
            elif (x, y) in combat.terrain["launchers"] and not combat.ships:
                look = terrain.KINDS["launchers"]
                for r, colour in ((0.45, INK), (0.42, look["edge"]), (0.33, look["colour"]), (0.22, look["edge"]),
                                  (0.12, look["colour"])):
                    self.disc(surf, colour, (x + 0.5) * t, (y + 0.5) * t, r * t)
        for c in sorted(walls.intersection(cells)):      # left to right, so a wall covers its neighbour's shadow
            theme = terrain.theme_at(combat.themes, c, combat.grid.w)
            self.block(surf, c, theme["wall"], theme["floor"])

    def bridge(self, surf, combat, c):
        """Planks over a tile of water."""
        t, look, across = self.tile, combat.looks["water"], bridge_runs_across(combat, c)
        self.patch(surf, combat, "water", c)
        for i in range(4):
            for colour, inset in ((look["bridge_edge"], 0), (look["bridge"], max(1, round(t / 24)))):
                x, y, wide, tall = i * t / 4, t * 0.08, t / 4, t * 0.84
                if not across:
                    x, y, wide, tall = y, x, tall, wide
                pygame.draw.rect(surf, colour, (round(c[0] * t + x) + inset, round(c[1] * t + y) + inset,
                                                round(wide) - inset * 2, round(tall) - inset * 2))

    def paint_track(self, surf, combat, mark):
        d, colour = self.tile / TILE, track_colour(combat, mark)
        for a, b in track_bars(mark):
            pygame.draw.line(surf, colour, [v * d for v in a], [v * d for v in b], max(1, round(2.5 * d)))

    def draw_sea(self, w, combat):
        """What moves or breaks in the Ships mode: ice and whirlpools."""
        t, d = self.tile, self.tile / TILE
        for c, floe in combat.grid.ice.items():
            self.patch(w, combat, "ice", c)
            for a, b in cracks(c) if floe[0] else ():
                pygame.draw.line(w, shade(combat.looks["ice"]["edge"], -0.45), [v * t for v in a], [v * t for v in b],
                                 max(1, round(t / 24)))
        for c in combat.grid.pools if combat.ships else ():
            look = combat.looks["launchers"]
            for r, colour in ((0.48, shade(look["edge"], 0.35)), (0.42, shade(look["edge"], 0.15)), (0.3, look["edge"]),
                              (0.12, shade(look["edge"], -0.5))):
                self.disc(w, colour, (c[0] + 0.5) * t, (c[1] + 0.5) * t, r * t)
            for x, y, r in swirls(combat, c):
                self.disc(w, look["colour"], x * d, y * d, r * d)

    def draw_barrel(self, w, c, combat):
        look, t = combat.looks["barrels"], self.tile
        x, y = (c[0] + 0.5) * t, (c[1] + 0.5) * t
        if combat.ships:                 # a sea mine, with its spikes
            self.disc(w, (*BOTH["shadow"], 60), x + t * 0.04, y + t * 0.07, t * 0.36)
            for i in range(8):
                a = i * math.pi / 4
                self.disc(w, INK, x + math.cos(a) * t * 0.36, y + math.sin(a) * t * 0.36, t * 0.07)
            for r, colour, up in ((0.35, INK, 0), (0.31, look["colour"], 0), (0.13, shade(look["colour"], 0.35), 0.13),
                                  (0.11, INK, 0), (0.08, look["edge"], 0)):
                self.disc(w, colour, x - up * t, y - up * t, t * r)
            return
        if combat.trains:                # a fuel wagon
            for px, py, wide, tall, colour in (
                    (-0.36, -0.42, 0.22, 0.84, INK), (0.14, -0.42, 0.22, 0.84, INK), (-0.48, -0.32, 0.96, 0.64, INK),
                    (-0.44, -0.28, 0.88, 0.56, shade(look["colour"], -0.25)), (-0.44, -0.28, 0.88, 0.44, look["colour"]),
                    (-0.36, -0.21, 0.72, 0.09, shade(look["colour"], 0.4)), (-0.11, -0.28, 0.22, 0.56, look["edge"])):
                pygame.draw.rect(w, colour, [round(v) for v in (x + px * t, y + py * t, wide * t, tall * t)],
                                 border_radius=round(min(wide, tall) * t * 0.3))
            self.disc(w, INK, x, y, t * 0.07)
            return
        self.disc(w, (*BOTH["shadow"], 60), x + t * 0.05, y + t * 0.1, t * 0.42)
        for r, colour in ((0.42, INK), (0.38, look["colour"]), (0.29, shade(look["colour"], -0.25)),
                          (0.25, look["colour"]), (0.16, look["edge"]), (0.07, INK)):
            self.disc(w, colour, x, y, t * r)

    def draw_world(self, w, combat, effects, laser):
        grid, d = combat.grid, self.tile / TILE      # d is screen pixels per game unit
        w.blit(self.ground.get(w.get_size(), self.tile, combat, effects.tracks), (0, 0))
        for a, b in wind_marks(combat):
            pygame.draw.line(w, terrain.SKY["wind"]["colour"], [v * d for v in a], [v * d for v in b], max(1, round(2.2 * d)))
        self.draw_sea(w, combat)
        pushed = {s.cell for s in combat.slides}
        for c, city in sorted(grid.temp.items()):
            if c in combat.barrels:
                self.draw_barrel(w, c, combat)
            elif c not in pushed:
                self.block(w, c, self.art["toy_city_wall" if city else "toy_temp_wall"])

        def dot(colour, x, y, r, width=0):
            self.disc(w, colour, x * d, y * d, r * d, max(1, width * d) if width else 0)

        for c, team in combat.pads.items():
            if c in grid.walls:
                x, y = (c[0] + 0.5) * TILE, (c[1] + 0.44) * TILE
                dot(INK, x, y, 15)
                dot(PAD_COLOURS[team], x, y, 13)
                dot(TOY["bounce_pad_ring"], x, y, 8, 3)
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
            dot(TOY["oil"], x, y, 14 * min(1, left / 0.6))
        for x, y in combat.scraps:
            dot(INK, x, y, 9)
            dot(TOY["scrap"], x, y, 7)
            dot(TOY["scrap_shine"], x - 2, y - 2, 2.5)
        for gear in combat.gears:
            for mark in gear_marks(gear, combat.time):
                dot(*mark)
        post = combat.post
        if post and post.alive:
            self.block(w, cell_of(post.x, post.y), GEAR)       # gold, so it isn't taken for a wall
            for mark in post_marks(self.art, post):
                dot(*mark)
            for x, y, r, part in smoke(combat, post):
                dot((*shade(BOTH["smoke"], part * 0.6), 60 + 20 * round(7 * (1 - part))), x, y, r)
        for tank in combat.tanks:
            for x, y in charge_path(combat, tank):
                dot(SHELL_COLOUR, x, y, 3.5)
        for x, y, r, left, _ in combat.fires:
            dot((*BOTH["fire"], 70 if left > 0.6 else 35), x, y, r)
            for i in range(10):
                a, far = i * 2.4 + int(combat.time * 6) * 0.7, r * (i + 1) / 11
                dot(BOTH["fire"] if i % 3 else TOY["blast_inside"], x + math.cos(a) * far, y + math.sin(a) * far, 6 if left > 0.6 else 3)
        for shell in combat.shells:      # closing in on where it will land
            dot((*SHELL_COLOUR, 60), shell.x, shell.y, shell.radius)
            dot(SHELL_COLOUR, shell.x, shell.y, shell.radius, 3)
            dot(SHELL_COLOUR, shell.x, shell.y, max(2, round(shell.radius * (1 - shell.part) / 2) * 2), 2)
        for bomb in combat.bombs:
            if bomb.barrel:              # about to go off, after another one did
                dot(TOY["barrel_flash"], bomb.x, bomb.y, 20)
                continue
            if bomb.arming is not None:  # a mine: flat, with a light that comes on when it is ready
                lit = bomb.arming <= 0 and int(combat.time * (12 if bomb.timer < math.inf else 2)) % 2
                dot(INK, bomb.x, bomb.y, 13)
                dot(BOTH["mine"], bomb.x, bomb.y, 11)
                dot(INK, bomb.x, bomb.y, 6)
                dot(TOY["mine_light_on"] if lit else TOY["mine_light_off"], bomb.x, bomb.y, 4)
                continue
            flash = bomb.timer <= CFG["bomb_flash"] and int(bomb.timer * 8) % 2 == 0
            dot(INK, bomb.x, bomb.y, bomb.r + 2)
            dot(TOY["bomb_flash"] if flash else TOY["bomb"], bomb.x, bomb.y, bomb.r)
            dot(TOY["bomb_shine"], bomb.x - bomb.r * 0.35, bomb.y - bomb.r * 0.35, bomb.r * 0.25)
            dot(TOY["bomb_fuse"], bomb.x + bomb.r * 0.7, bomb.y - bomb.r * 0.9, 3)
        for x, y in laser:
            dot(BOTH["laser_sight"], x, y, 1.6)
        for points, held in enemy_types.aim_lines(combat):       # closer together once it stops following
            for x, y in points[4::1 if held else 2]:
                dot(TOY["sniper_aim"], x, y, 3 if held else 1.8)
        for x, y in ward_beams(combat):
            dot(WARD, x, y, 2)
        for s in combat.slides:
            wall = terrain.theme_at(combat.themes, s.cell, grid.w)["wall"]
            self.block(w, s.place, wall if s.kind == "wall" else
                       self.art["toy_city_wall" if s.kind else "toy_temp_wall"])

        for tank in drawn_tanks(combat):         # soft shadows under every tank
            if tank.under > 0:           # only a mound of earth shows
                mound = (FOAM, DEEP, shade(DEEP, 0.3)) if tank.ship else (shade(EARTH, -0.5), EARTH, shade(EARTH, 0.3))
                dot(mound[0], tank.x, tank.y, 18)
                dot(mound[1], tank.x, tank.y, 16)
                dot(mound[2], tank.x - 3, tank.y - 4, 8)
                continue
            if tank.slip_time > 0 or tank.drift_time > 0:        # streaks behind the tracks
                colour = BOTH["slipstream"] if tank.slip_time > 0 else BOTH["drift"]
                for back in (22, 29, 36):
                    for side in (-10, 10):
                        dot(colour, tank.x - math.cos(tank.heading) * back - math.sin(tank.heading) * side,
                            tank.y - math.sin(tank.heading) * back + math.cos(tank.heading) * side, 3.5 - back / 18)
            if not tank.ship:            # theirs follows their shape, below
                for x, y in tank.parts():
                    dot((*BOTH["shadow"], 55), x + 3, y + 5, tank.r * 1.05)
        for tank in drawn_tanks(combat):
            if tank.under > 0:
                continue
            if tank.hook:
                gap = math.dist(tank.hook, (tank.x, tank.y))
                for i in range(int(gap / 5)):
                    dot(TOY["grapple"], tank.x + (tank.hook[0] - tank.x) * i * 5 / gap,
                        tank.y + (tank.hook[1] - tank.y) * i * 5 / gap, 2)
            up = tank.height             # a jumping tank is drawn larger, above its shadow
            size, y = max(8, round(tank.size * (1 + 0.3 * up) * d)), tank.y - 20 * up
            for cx, cy, angle in reversed(tank.cars):
                img = self.part_image("carriage", look_of(self.art, tank), max(8, round(size * 0.84)), angle)
                w.blit(img, (round(cx * d - img.get_width() / 2), round(cy * d - img.get_height() / 2)))
            for i, (img, dx, dy) in enumerate(
                    self.tank_images(look_of(self.art, tank), size, tank.heading, tank.aim, tank.craft, tank.type)):
                left, top = tank.x * d - img.get_width() / 2 + dx, y * d - img.get_height() / 2 + dy
                if i == 0 and tank.craft in ("plane", "ship"):
                    far = (3, 5) if tank.ship else (6, 12)
                    w.blit(faded(shadow_of(img), tank), (round(left + far[0] * d), round(top + far[1] * d)))
                w.blit(faded(img, tank), (round(left), round(top)))
            for mark in boss_marks(tank) + type_marks(tank):
                dot(*mark)
            for sx, sy, r, part in smoke(combat, tank):
                dot((*shade(BOTH["smoke"], part * 0.6), 60 + 20 * round(7 * (1 - part))), sx, sy, r)
            for i in range(min(tank.armour, 3)):
                dot(TOY["armor"], tank.x, y, tank.span * (1.3 + 0.35 * up) + i * 4, 2)
            if tank.protect > 0 and (tank.ups.get("reactive_armor") or tank.ups.get("rewind")):
                dot((*TOY["protected"], 200), tank.x, y, tank.span + 13, 3)
            if tank.warded:
                dot(WARD, tank.x, y, tank.span + 14, 3)
            if tank is combat.marked and combat.time > 0:
                dot(self.ui["gold"], tank.x, y, tank.span + 17, 3)
            for i in range(3 if tank.stun > 0 else 0):   # stars going round
                a = tank.stun * 6 + i * math.tau / 3
                dot(TOY["stun_stars"], tank.x + math.cos(a) * 16, y - 16 + math.sin(a) * 5, 3.5)
        for b in combat.bullets:
            dot(ELEMENT_COLOURS[b.element] if b.element else INK, b.x, b.y, b.r + (3.5 if b.element else 1.5))
            dot(CFG["bullet_colour"], b.x, b.y, b.r)
            dot(TOY["bullet_shine"], b.x - b.r * 0.3, b.y - b.r * 0.3, b.r * 0.35)

        for tank in drawn_tanks(combat):
            r, y = tank.span + 10, tank.y - 20 * tank.height
            if tank.shield == "front":
                self.arc(w, (*TOY["shield"], 230), tank.x * d, y * d, r * d, tank.aim, 6 * d)
            elif tank.shield:
                dot((*TOY["shield"], 70), tank.x, y, r)
                dot((*TOY["shield_edge"], 220), tank.x, y, r, 2.7)
        for shell in combat.shells:
            x, y = shell_at(shell)
            dot(INK, x, y, 9)
            dot(BOTH["mortar_shell"], x - 2, y - 2, 4)
        for start, end, _, _ in combat.zaps:
            pygame.draw.lines(w, ELEMENT_COLOURS["lightning"], False, [(x * d, y * d) for x, y in zigzag(start, end)],
                              max(2, round(3 * d)))
        for x, y, radius, left in combat.waves:
            dot(TOY["shock_wave"], x, y, radius * (1 - left / 0.6), 4)
        for x, y, _, _, size, colour, left, total in effects.debris:
            dot(colour, x, y, max(1, round(size * left / total * 2) / 2))
        for x, y, radius, life in effects.blasts:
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
            pygame.draw.circle(patch, TOY["frozen_ground"], (x - left, y - top), r)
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
            pygame.draw.circle(big, (*TOY["blast_outside"], fade * 2 // 3), (mid, mid), spread * 2)
            pygame.draw.circle(big, (*TOY["blast_inside"], fade), (mid, mid), spread * 1.2)
        self.layer(w, x, y, spread, TOY["blast_outside"], paint)
