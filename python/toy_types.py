"""The toy style's artwork for the special types of enemy. Everything faces right, on a square with its middle at (72, 72)."""
import pygame

from .colours import TOY
from .gfx import COLOURS, GUN_COLOUR, shade

INK = TOY["outline"]
STEEL, WARD, WHITE = (tuple(COLOURS["types"][c]) for c in "svw")


class Easel:
    """Draws on a square where a tank's hull is 96 wide. `pad` makes room all round for a long barrel."""

    def __init__(self, times, pad):
        self.times, self.pad = times, pad
        self.surf = pygame.Surface(((144 + pad * 2) * times,) * 2, pygame.SRCALPHA)

    def rect(self, colour, x, y, w, h, radius=0):
        pygame.draw.rect(self.surf, colour, [v * self.times for v in (x + self.pad, y + self.pad, w, h)],
                         border_radius=radius * self.times)

    def box(self, colour, x, y, w, h, radius=8, edge=4):
        """A rounded shape with a dark outline."""
        self.rect(INK, x, y, w, h, radius)
        self.rect(colour, x + edge, y + edge, w - edge * 2, h - edge * 2, max(0, radius - edge))

    def disc(self, colour, x, y, r):
        pygame.draw.circle(self.surf, colour, ((x + self.pad) * self.times, (y + self.pad) * self.times), r * self.times)

    def shape(self, colour, points, edge=0):
        """A polygon given by its top half, mirrored below. `edge` pulls it in, to leave an outline."""
        points = points + [(x, 144 - y) for x, y in reversed(points)]
        middle = (min(x for x, _ in points) + max(x for x, _ in points)) / 2
        wide = max(x for x, _ in points) - middle
        tall = 72 - min(y for _, y in points)
        pygame.draw.polygon(self.surf, colour, [
            ((middle + (x - middle) * (1 - edge / wide) + self.pad) * self.times,
             (72 + (y - 72) * (1 - edge / tall) + self.pad) * self.times) for x, y in points])

    def tracks(self, look, x, y, w, h):
        self.box(look["tracks"], x, y, w, h, 11, 3)
        for i in range(int((w - 14) / 14)):
            self.rect(look["track_light"], x + 9 + i * 14, y + 6, 6, h - 12, 3)

    def emitter(self, x, y, r):
        """The glowing disc of a Support."""
        for colour, size in ((INK, r), (WARD, r - 4), (shade(WARD, -0.45), r - 11), (WHITE, r - 16)):
            self.disc(colour, x, y, max(4, size))


def draw_type(part, look, times):
    e = Easel(times, 48 if part.startswith("sniper_") and part.endswith(("turret", "gun", "cannon")) else 0)
    PAINTERS[part](e, look, look["body"], shade(look["body"], -0.25), look["highlight"])
    return e.surf


# ---- tanks ----
def sniper_hull(e, look, body, dark, high):
    for y in (32, 90):
        e.tracks(look, 20, y, 104, 22)
    e.box(dark, 24, 48, 96, 48, 14)
    e.rect(body, 28, 52, 88, 34, 10)
    e.rect(high, 36, 56, 66, 6, 3)


def sniper_turret(e, look, body, dark, high):
    e.box(dark, 72, 63, 98, 18, 6)
    e.rect(high, 80, 67, 80, 5, 2)
    e.box(STEEL, 152, 56, 20, 32, 5)     # muzzle
    e.disc(INK, 72, 72, 23)
    e.disc(body, 72, 71, 18)
    e.box(STEEL, 58, 42, 36, 16, 6)      # scope
    e.disc(TOY["sniper_lens"], 88, 50, 4)


def rusher_hull(e, look, body, dark, high):
    for y in (18, 100):
        e.tracks(look, 16, y, 62, 26)
    for y in (58, 86):                   # exhausts
        e.box(STEEL, 10, y - 7, 22, 14, 4, 3)
    wedge = [(22, 38), (76, 34), (134, 68)]
    e.shape(INK, wedge)
    e.shape(dark, wedge, 5)
    e.shape(body, wedge, 9)
    e.shape(WHITE, [(88, 60), (98, 60), (110, 71)])


def rusher_turret(e, look, body, dark, high):
    for y in (52, 78):
        e.box(high, 74, y, 44, 14, 4)
    e.disc(INK, 68, 72, 24)
    e.disc(dark, 68, 72, 20)
    e.disc(body, 68, 70, 18)
    e.disc(high, 63, 64, 7)


def heavy_hull(e, look, body, dark, high):
    for y in (10, 98):
        e.tracks(look, 12, y, 120, 36)
    e.box(dark, 14, 38, 116, 68, 8)
    e.rect(body, 18, 42, 108, 54, 6)
    for x in (27, 117):                  # rivets
        for y in (50, 88):
            e.disc(STEEL, x, y, 5)


def heavy_turret(e, look, body, dark, high):
    e.box(dark, 72, 52, 66, 40, 7)
    e.rect(high, 122, 56, 12, 32, 3)
    e.box(dark, 34, 36, 68, 72, 14)
    e.rect(body, 38, 40, 60, 58, 11)
    e.rect(high, 46, 46, 40, 10, 5)


def support_hull(e, look, body, dark, high):
    for y in (22, 94):
        e.tracks(look, 34, y, 76, 28)
    e.box(dark, 22, 36, 100, 72, 32)
    e.rect(body, 26, 40, 92, 58, 28)
    e.rect(high, 34, 66, 76, 12, 6)


def support_turret(e, look, body, dark, high):
    e.box(high, 92, 62, 36, 20, 6)
    e.emitter(72, 72, 33)


# ---- planes ----
def propeller(e, look, x, y, h):
    e.rect(INK, x, y - h / 2, 7, h, 3)
    e.rect(look["track_light"], x + 2, y - h / 2 + 3, 3, h - 6, 1)


def sniper_plane(e, look, body, dark, high):
    e.box(dark, 6, 46, 20, 52, 8)        # tail
    e.box(body, 66, 0, 22, 144, 9)       # one long, thin wing
    e.rect(high, 80, 6, 4, 132, 2)
    e.box(body, 8, 60, 122, 24, 12)
    e.rect(high, 30, 66, 80, 5, 2)
    propeller(e, look, 128, 72, 56)


def rusher_plane(e, look, body, dark, high):
    wings = [(18, 14), (38, 10), (108, 62)]
    e.shape(INK, wings)
    e.shape(dark, wings, 5)
    e.shape(body, [(30, 28), (40, 24), (92, 60)])
    e.box(dark, 8, 50, 20, 44, 6)
    e.box(body, 12, 59, 112, 26, 12)
    e.rect(WHITE, 44, 69, 62, 6, 3)
    propeller(e, look, 122, 72, 60)


def heavy_plane(e, look, body, dark, high):
    e.box(dark, 4, 38, 26, 68, 8)
    e.box(dark, 44, 2, 58, 140, 14)      # one very wide wing
    e.rect(body, 48, 6, 44, 132, 10)
    e.box(body, 10, 52, 112, 40, 18)
    e.rect(high, 30, 58, 74, 9, 4)
    for y in (28, 116):                  # two engines
        e.box(STEEL, 62, y - 13, 60, 26, 10)
        propeller(e, look, 120, y, 48)


def support_plane(e, look, body, dark, high):
    e.box(dark, 6, 28, 20, 88, 8)
    e.box(body, 56, 6, 38, 132, 12)
    e.rect(high, 82, 12, 6, 120, 3)
    for y in (42, 102):                  # two bodies, joined by the wing and tail
        e.box(body, 10, y - 12, 112, 24, 11)
        propeller(e, look, 120, y, 44)
    e.emitter(72, 72, 32)


def sniper_gun(e, look, body, dark, high):
    e.box(GUN_COLOUR, 58, 65, 104, 14, 5)
    e.box(STEEL, 148, 59, 16, 26, 4)
    e.disc(INK, 62, 72, 16)
    e.disc(high, 62, 72, 11)
    e.disc(TOY["sniper_lens"], 62, 72, 5)


def heavy_gun(e, look, body, dark, high):
    e.box(GUN_COLOUR, 58, 57, 62, 30, 6)
    e.disc(INK, 58, 72, 22)
    e.disc(look["tracks"], 58, 72, 18)
    e.disc(high, 58, 72, 9)


# ---- ships ----
def sniper_ship(e, look, body, dark, high):
    e.box(dark, 0, 54, 144, 36, 18)      # a submarine
    e.rect(body, 4, 58, 136, 24, 13)
    e.rect(high, 16, 63, 108, 5, 2)
    e.box(STEEL, 54, 56, 40, 32, 13)
    e.disc(INK, 74, 72, 7)
    e.disc(TOY["sniper_lens"], 74, 72, 4)


def rusher_ship(e, look, body, dark, high):
    e.box(STEEL, 0, 58, 18, 28, 4)       # motors
    hull = [(12, 50), (62, 46), (106, 56), (142, 71)]
    e.shape(INK, hull)
    e.shape(dark, hull, 4)
    e.shape(body, hull, 7)
    e.rect(WHITE, 24, 69, 92, 6, 3)
    e.box(high, 48, 60, 26, 24, 7)


def heavy_ship(e, look, body, dark, high):
    hull = [(2, 46), (10, 38), (100, 38), (130, 52), (143, 70)]
    e.shape(INK, hull)
    e.shape(STEEL, hull, 4)              # armour all the way round
    e.shape(dark, hull, 10)
    e.shape(body, hull, 12)
    e.box(high, 40, 52, 58, 40, 7)
    for x in (56, 82):                   # funnels
        e.disc(INK, x, 72, 11)
        e.disc(look["track_light"], x, 72, 7)


def support_ship(e, look, body, dark, high):
    hull = [(3, 54), (10, 47), (104, 47), (128, 58), (142, 71)]
    e.shape(INK, hull)
    e.shape(dark, hull, 4)
    e.shape(body, hull, 7)
    e.rect(high, 18, 68, 104, 8, 4)
    e.emitter(72, 72, 26)


def sniper_cannon(e, look, body, dark, high):
    e.box(GUN_COLOUR, 70, 66, 62, 12, 4, 3)
    e.disc(INK, 72, 72, 14)
    e.disc(STEEL, 72, 72, 10)


def heavy_cannon(e, look, body, dark, high):
    e.box(GUN_COLOUR, 72, 60, 36, 24, 5)
    e.disc(INK, 70, 72, 18)
    e.disc(STEEL, 70, 72, 14)


# ---- trains (they use the tanks' turrets) ----
def wheels(e, look, y):
    for top in (72 - y, 72 + y - 14):
        for x in (32, 62, 92):
            e.box(look["track_light"], x, top, 24, 14, 5)


def sniper_engine(e, look, body, dark, high):
    wheels(e, look, 38)
    e.box(dark, 8, 44, 130, 56, 22)      # long and slim
    e.rect(body, 12, 48, 122, 42, 18)
    e.rect(high, 24, 53, 92, 6, 3)


def rusher_engine(e, look, body, dark, high):
    wheels(e, look, 50)
    nose = [(10, 26), (56, 30), (142, 72)]
    e.shape(INK, nose)
    e.shape(dark, nose, 5)
    e.shape(body, nose, 9)
    e.rect(WHITE, 24, 69, 96, 6, 3)


def heavy_engine(e, look, body, dark, high):
    wheels(e, look, 60)
    e.box(dark, 10, 24, 106, 96, 8)
    e.rect(body, 14, 28, 98, 80, 6)
    e.box(STEEL, 116, 18, 22, 108, 6)    # a plough
    for y in (36, 108):
        e.disc(STEEL, 26, y, 5)


def support_engine(e, look, body, dark, high):
    wheels(e, look, 50)
    e.box(dark, 12, 30, 122, 84, 40)
    e.rect(body, 16, 34, 114, 68, 34)
    e.rect(high, 30, 40, 84, 9, 4)


PAINTERS = {name: paint for name, paint in list(globals().items())
            if name.split("_")[0] in ("sniper", "rusher", "heavy", "support") and callable(paint)}
