"""Draws at the window's real resolution, from positions on a fixed 960 x 720 layout."""
import math

import pygame


def crisp(img, size, kept=None):
    """Resize pixel art evenly. Sizes between whole multiples get soft edges, not uneven pixels.
    `kept` is a dictionary for something resized every frame. The pictures in it are drawn over each time, which takes
    about half as long as making new ones, so the result only lasts until the next call."""
    def resize(how, img, size):
        if kept is None:
            return how(img, size)
        if how not in kept or kept[how].get_size() != size:
            kept[how] = pygame.Surface(size, 0, img)
        return how(img, size, kept[how])

    w, h = img.get_size()
    size = (max(1, round(size[0])), max(1, round(size[1])))
    if size[0] % w == 0 and size[1] % h == 0:
        return resize(pygame.transform.scale, img, size)
    times = max(1, math.ceil(size[0] / w), math.ceil(size[1] / h))
    return resize(pygame.transform.smoothscale, resize(pygame.transform.scale, img, (w * times, h * times)), size)


class Canvas:
    """The layout sits in the middle of the window; `scale` is screen pixels per layout unit."""

    def __init__(self, surface, width, height):
        sw, sh = surface.get_size()
        self.surface = surface
        self.scale = max(0.1, min(sw / width, sh / height))
        self.x, self.y = int((sw - width * self.scale) / 2), int((sh - height * self.scale) / 2)
        # the left edge and width of the whole window, in layout units
        self.left, self.width = -self.x / self.scale, sw / self.scale

    def at(self, x, y):
        return self.x + x * self.scale, self.y + y * self.scale

    def box(self, rect):
        """Both edges are rounded, so shapes that touch in the layout also touch on screen."""
        x, y = self.at(rect[0], rect[1])
        right, bottom = self.at(rect[0] + rect[2], rect[1] + rect[3])
        return pygame.Rect(round(x), round(y), round(right) - round(x), round(bottom) - round(y))

    def fill(self, colour, rect):
        self.surface.fill(colour, self.box(rect))

    def frame(self, colour, rect, width):
        pygame.draw.rect(self.surface, colour, self.box(rect), max(1, round(width * self.scale)))

    def blit(self, img, x, y, nudge=0):
        """Images are already at screen resolution; only their position is scaled.
        `nudge` moves the image down and right by whole screen pixels."""
        x, y = self.at(x, y)
        self.surface.blit(img, (round(x) + nudge, round(y) + nudge))

    def blit_centred(self, img, x, y):
        x, y = self.at(x, y)
        self.surface.blit(img, (round(x - img.get_width() / 2), round(y - img.get_height() / 2)))

    def clip(self, rect=None):
        self.surface.set_clip(self.box(rect) if rect else None)

    def dim(self, colour, alpha):
        """Darken the whole window, including the space beside the layout."""
        shade = pygame.Surface(self.surface.get_size())
        shade.fill(colour)
        shade.set_alpha(alpha)
        self.surface.blit(shade, (0, 0))
