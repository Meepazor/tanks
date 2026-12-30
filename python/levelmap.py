"""The branching level map: rings of levels around the start. No pygame here."""
import math
import random

from . import challenges
from .core import CFG, Level, has_boss, is_final
from .upgrades import CATEGORIES

SMALLEST_RING = 4


class Node:
    """One place on the map. `level` stays None until the node is revealed."""

    def __init__(self, uid, position, angle, parents):
        self.uid, self.position, self.angle = uid, position, angle
        self.parents = parents         # [(parent uid, category of the path from it)]
        self.categories = "".join(c for c in CATEGORIES if c in {cat for _, cat in parents})
        self.children = []             # uids, filled in once the next ring exists
        self.beaten = False
        self.level = None

    @property
    def boss(self):
        return has_boss(self.position)

    @property
    def final(self):
        """The final boss. A level revealed before there was one keeps its normal boss."""
        return self.level.final if self.level else is_final(self.position)


class LevelMap:
    def __init__(self, budget=0, seed=None, mode="T", challenge=challenges.FIRST):
        self.rng = random.Random(seed)
        self.mode = mode           # enemies only get upgrades that are for this mode
        self.challenge = challenge
        self.nodes = []                # a node's uid is its index here
        self.rings = []                # uids in order around the circle, one list per Position
        self.start = self.add(0, 0.0, [])
        self.rings.append([self.start.uid])
        self.reveal(self.start, budget)

    def add(self, position, angle, parents):
        node = Node(len(self.nodes), position, angle, parents)
        self.nodes.append(node)
        for uid, _ in parents:
            self.nodes[uid].children.append(node.uid)
        return node

    # ---- growing ----
    def grow(self):
        """Add the next ring. Neighbours stay in order, so paths never cross."""
        rng, ring = self.rng, [self.nodes[uid] for uid in self.rings[-1]]
        position = len(self.rings)
        if position == 1:
            order = rng.sample(CATEGORIES, len(CATEGORIES))
            slots = [[(self.start, c)] for c in order]
        else:
            slots = self.join(ring, self.fork(ring, CFG["map_ring_cap"] * position))
        # spread the ring evenly, turned to sit as close to its parents as possible
        gap = math.tau / len(slots)
        ideal = [sum(p.angle for p, _ in slot) / len(slot) for slot in slots]
        if len(slots[0]) == 2 and slots[0][0][0] is ring[-1]:    # joins the last parent to the first
            ideal[0] = (ring[0].angle + ring[-1].angle - math.tau) / 2
        turn = sum(a - i * gap for i, a in enumerate(ideal)) / len(slots)
        self.rings.append([self.add(position, turn + i * gap, [(p.uid, c) for p, c in slot]).uid
                           for i, slot in enumerate(slots)])

    def fork(self, ring, cap):
        """The paths out of each node: one or two, each carrying one of its categories."""
        counts = [2 if self.rng.random() < CFG["map_fork_chance"] else 1 for _ in ring]
        while sum(counts) > cap and 2 in counts:
            counts[self.rng.choice([i for i, n in enumerate(counts) if n == 2])] = 1
        paths = []
        for node, count in zip(ring, counts):
            picked = self.rng.sample(node.categories, len(node.categories))
            paths.append([(node, picked[i % len(picked)]) for i in range(count)])
        return paths

    def join(self, ring, paths):
        """Turn paths into the next ring's levels, merging some neighbouring paths."""
        slots = [[path] for group in paths for path in group]
        ends, total = [], 0            # slot index of each node's last path
        for group in paths:
            total += len(group)
            ends.append(total - 1)
        share = CFG["map_merge_share"]
        chance = share * total / (len(ring) * (1 + share))
        merged, gone = set(), set()
        for i in self.rng.sample(ends, len(ends)):
            after = (i + 1) % total
            if (self.rng.random() < chance and total - len(gone) > SMALLEST_RING
                    and not {i, after} & (merged | gone)):
                slots[after] = slots[i] + slots[after]
                merged.add(after)
                gone.add(i)
        return [slot for i, slot in enumerate(slots) if i not in gone]

    # ---- playing ----
    def reveal(self, node, budget):
        """Create the level: its walls, enemies and their upgrades are fixed from now on."""
        node.level = Level(node.position, budget, node.categories, self.rng.random(), self.mode, self.challenge)

    def new_walls(self, node):
        """Scout: lay the level out again with the same enemies."""
        node.level.new_walls(random.Random(self.rng.random()))

    def beat(self, node, budget):
        """Mark a level as beaten. Returns the nodes this reveals."""
        if node.beaten:
            return []
        node.beaten = True
        if node.position == len(self.rings) - 1:
            self.grow()
        revealed = [self.nodes[uid] for uid in node.children if not self.missing(self.nodes[uid])]
        for child in revealed:
            self.reveal(child, budget)
        return revealed

    def missing(self, node):
        """The levels that must still be beaten before this one is revealed."""
        return [self.nodes[uid] for uid, _ in node.parents if not self.nodes[uid].beaten]

    def locked(self, node):
        """Merged levels with only some of the levels before them beaten."""
        return node.level is None and any(self.nodes[uid].beaten for uid, _ in node.parents)

    def totals(self):
        """(levels, enemy tanks, bosses, highest Position) beaten, counting each level once.
        Enemies that were left standing when a level's goal was met don't count."""
        beaten = [n for n in self.nodes if n.beaten]
        return (len(beaten), sum(len(n.level.enemies) - n.level.spared for n in beaten),
                sum(boss for n in beaten for _, _, boss, _ in n.level.enemies),
                max((n.position for n in beaten), default=None))

    def finals_beaten(self):
        """The final boss levels that have been beaten. Any at all makes the run a victory."""
        return [n for n in self.nodes if n.beaten and n.final]

    def boss_categories(self):
        """The categories of every boss level that has been beaten."""
        return "".join(c for c in CATEGORIES if any(n.beaten and n.boss and c in n.categories for n in self.nodes))

    def visible(self):
        return [n for n in self.nodes if n.level or self.locked(n)]
