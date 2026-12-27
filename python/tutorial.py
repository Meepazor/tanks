"""The tutorial: three small levels that teach the controls, and a page about how a run works."""
import math

from .core import TILE, Combat, Grid, Level
from .wording import phrase

# walls, the player's tile, enemy tiles, whether the enemies fight back, and what completes each step in order. None is
# beating the level. The text of the steps is in text.json
STAGES = (
    {"walls": [(7, 2), (7, 3), (7, 8), (7, 9)], "player": (2, 5), "enemies": [(13, 5)], "fights": False,
     "steps": (lambda c, driven: driven > 3 * TILE, None)},
    {"walls": [(5, 3), (5, 4), (10, 7), (10, 8)], "player": (2, 9), "enemies": [(12, 3), (13, 3)], "fights": False,
     "steps": (lambda c, driven: bool(c.bombs), None)},
    {"walls": [(5, 4), (5, 5), (5, 6), (10, 4), (10, 5), (10, 6), (7, 9), (8, 9), (7, 2), (8, 2)], "player": (2, 5),
     "enemies": [(13, 5)], "fights": True,
     "steps": (None,)},
)


class Stage:
    """One tutorial level and how far through its steps the player is."""

    def __init__(self, number, run, again=False):
        self.number, self.again = number, again
        plan = STAGES[number]
        self.steps, self.step, self.driven = plan["steps"], 0, 0.0
        level = Level.__new__(Level)      # laid out by hand rather than generated
        level.key, level.position, level.categories = 0.0, 0, ""
        level.grid = Grid(16, 12)
        level.grid.walls = set(plan["walls"])
        level.player_cell = plan["player"]
        level.enemies = [(cell, i, False, {}) for i, cell in enumerate(plan["enemies"])]
        self.level = level
        self.combat = Combat(level, run)
        for enemy in self.combat.enemies:
            enemy.asleep = not plan["fights"]
        self.last = self.combat.player.x, self.combat.player.y

    @property
    def text(self):
        step = phrase(f"tutorial.steps.{self.number}.{self.step}")
        return phrase("tutorial.try_again", step=step) if self.again else step

    def update(self):
        p = self.combat.player
        self.driven += math.dist(self.last, (p.x, p.y))
        self.last = p.x, p.y
        done = self.steps[self.step]
        if done and done(self.combat, self.driven):
            self.step += 1
