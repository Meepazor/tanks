"""The tutorial: three small levels that teach the controls, and a page about how a run works."""
import math

from .core import TILE, Combat, Grid, Level

# walls, the player's tile, enemy tiles, whether the enemies fight back, and [text, what completes it] in order
STAGES = (
    {"walls": [(7, 2), (7, 3), (7, 8), (7, 9)], "player": (2, 5), "enemies": [(13, 5)], "fights": False,
     "steps": (("Drive around with W, A, S and D", lambda c, driven: driven > 3 * TILE),
               ("Aim with the mouse and left click to shoot the enemy tank", None))},
    {"walls": [(5, 3), (5, 4), (10, 7), (10, 8)], "player": (2, 9), "enemies": [(12, 3), (13, 3)], "fights": False,
     "steps": (("Right click to place a bomb in front of you. It explodes after a few seconds, so get clear. "
                "Try to destroy both tanks with one bomb", lambda c, driven: bool(c.bombs)),
               ("Shooting a bomb sets it off early. Destroy both tanks", None))},
    {"walls": [(5, 4), (5, 5), (5, 6), (10, 4), (10, 5), (10, 6), (7, 9), (8, 9), (7, 2), (8, 2)], "player": (2, 5),
     "enemies": [(13, 5)], "fights": True,
     "steps": (("This one fights back, and one hit destroys you. Dodge, hide behind walls, or shoot its bullets "
                "out of the air", None),)},
)

RUN_NOTES = (
    "Pick a level on the map. Beating it reveals the levels it leads to.",
    "Before each new level, spend your gold in the Shop. Upgrades last for the whole run.",
    "Enemies get stronger as you earn more gold. Hover over them in the preview to see their upgrades.",
    "Each path has its own feature: ice, water, explosive barrels or jump pads. Hover over one in the preview "
    "to see what it does.",
    "Every fourth Position has a boss that takes several hits and has its own attack.",
    "You have 3 lives. If you lose one, you must beat the same level before going anywhere else.",
    "The game saves by itself in the Shop, after a win and when you lose a life.",
    "The map never ends, so see how far you can get!",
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
        return ("You were hit, so try again. " if self.again else "") + self.steps[self.step][0]

    def update(self):
        p = self.combat.player
        self.driven += math.dist(self.last, (p.x, p.y))
        self.last = p.x, p.y
        done = self.steps[self.step][1]
        if done and done(self.combat, self.driven):
            self.step += 1
