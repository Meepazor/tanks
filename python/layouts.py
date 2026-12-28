"""Wall layouts, drawn by hand in layouts.txt, and the final boss's arenas, in arenas.txt."""
from . import SETTINGS
from .wording import phrase

FILE = "settings/layouts.txt"
WIDTH, HEIGHT = 16, 12
ARENAS_FILE = "settings/arenas.txt"
ARENA_SIZE = 27, 21


class Layout:
    def __init__(self, name, size=(WIDTH, HEIGHT)):
        self.name, self.paths, self.start, self.rows = name, "", 1, []
        self.width, self.height = size

    def tiles(self, marks):
        return {(x, y) for y, row in enumerate(self.rows) for x, mark in enumerate(row) if mark in marks}

    def check(self):
        """What is wrong with the drawing, or None."""
        width, height = self.width, self.height
        corners = ((1, 1), (width - 2, 1), (1, height - 2), (width - 2, height - 2))
        if len(self.rows) != height:
            return phrase("problems.layout_rows", needed=height, rows=len(self.rows))
        for number, row in enumerate(self.rows, 1):
            if len(row) != width:
                return phrase("problems.layout_width", row=number, needed=width, width=len(row))
        floor = self.tiles(".B")                 # as if every ? became a wall
        if not floor.issuperset(corners):
            return phrase("problems.layout_corners")
        seen, stack = {corners[0]}, [corners[0]]
        while stack:
            x, y = stack.pop()
            for c in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if c in floor and c not in seen:
                    seen.add(c)
                    stack.append(c)
        if seen != floor:
            x, y = min(floor - seen, key=lambda c: (c[1], c[0]))
            return phrase("problems.layout_closed", row=y + 1, character=x + 1)
        return None


def read(text, file=FILE, size=(WIDTH, HEIGHT), marks="#?."):
    """Every layout in the file. A mistake stops the game and says where it is."""
    layouts = []
    for line in text.splitlines():
        line = line.strip()
        key, colon, value = line.partition(":")
        if line.startswith("[") and line.endswith("]"):
            layouts.append(Layout(line[1:-1], size))
        elif not layouts or not line:            # the notes at the top, or a gap
            continue
        elif not set(line) - set(marks):
            layouts[-1].rows.append(line)
        elif colon and key == "paths" and not set(value) - set("SADU "):
            layouts[-1].paths = value.replace(" ", "")
        elif colon and key == "from" and value.strip().isdigit():
            layouts[-1].start = int(value)
        else:
            raise ValueError(phrase("problems.layout_line", file=file, name=layouts[-1].name, line=line))
    for layout in layouts:
        problem = layout.check()
        if problem:
            raise ValueError(f"{file}: {layout.name}: {problem}")
    return layouts


LAYOUTS = read((SETTINGS / "layouts.txt").read_text(encoding="utf-8-sig"))
ARENAS = {a.name: a for a in read((SETTINGS / "arenas.txt").read_text(encoding="utf-8-sig"), ARENAS_FILE, ARENA_SIZE, "#?.B")}


def pick(position, categories, favour, rng):
    """A layout for a level, or None if there are none for its Position. `favour` is how many times more likely
    the ones for its paths are."""
    options = [layout for layout in LAYOUTS if layout.start <= position]
    weights = [favour if set(layout.paths) & set(categories) else 1 for layout in options]
    return rng.choices(options, weights)[0] if options and any(weights) else None


def build(layout, grid, rng, flip=True):
    """Put its walls on an empty grid: stretched to fit, and flipped half of the time each way."""
    across, down = flip and rng.random() < 0.5, flip and rng.random() < 0.5
    wide, tall = layout.width, layout.height
    sometimes = {c for c in sorted(layout.tiles("?")) if rng.random() < 0.5}
    walls = layout.tiles("#") | sometimes
    for x in range(grid.w):
        for y in range(grid.h):
            column, row = x * wide // grid.w, y * tall // grid.h
            if (wide - 1 - column if across else column, tall - 1 - row if down else row) in walls:
                grid.walls.add((x, y))
