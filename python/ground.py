"""The floor with everything that stays on it, kept as one picture so that it costs nothing to draw again."""
import math

import pygame

from .core import TILE


class Ground:
    def __init__(self, paint, stamp, reach):
        """`paint` draws some tiles, `stamp` draws a track mark, and `reach` is how many tiles wide a wall looks."""
        self.paint, self.stamp, self.reach = paint, stamp, reach
        self.key = self.combat = self.picture = None
        self.walls, self.water, self.stamped = set(), set(), 0

    def get(self, size, tile, combat, tracks=()):
        grid, walls = combat.grid, set(combat.grid.walls)
        if self.key != (size, tile) or self.combat is not combat or len(tracks) < self.stamped:
            self.picture, self.key, self.combat, self.stamped = pygame.Surface(size), (size, tile), combat, 0
            self.water = set(combat.terrain["water"])
            self.paint(self.picture, combat, [(x, y) for x in range(grid.w) for y in range(grid.h)], walls)
        elif self.walls != walls:
            reach = math.ceil(tile * self.reach)
            for x, y in self.walls ^ walls:      # a wall's shadow spills onto its neighbours
                self.picture.set_clip((x * tile, y * tile, reach, reach))
                self.paint(self.picture, combat, [(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)
                                                  if grid.inside((x + i, y + j))], walls)
                for mark in tracks[:self.stamped]:
                    if abs(mark[0] / TILE - x - 0.5) < 2.5 and abs(mark[1] / TILE - y - 0.5) < 2.5:
                        self.stamp(self.picture, combat, mark)
            self.picture.set_clip(None)
        if self.water != combat.terrain["water"]:        # a ship has broken through some land
            for x, y in self.water ^ combat.terrain["water"]:
                self.picture.set_clip(((x - 1) * tile, (y - 1) * tile, tile * 3, tile * 3))
                self.paint(self.picture, combat, [(x + i, y + j) for i in range(-2, 3) for j in range(-2, 3)
                                                  if grid.inside((x + i, y + j))], walls)
            self.picture.set_clip(None)
        self.walls, self.water = walls, set(combat.terrain["water"])
        for mark in tracks[self.stamped:]:
            self.stamp(self.picture, combat, mark)
        self.stamped = len(tracks)
        return self.picture
