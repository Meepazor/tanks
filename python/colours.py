"""The colours that aren't in another file, from colours.json. BOTH["gear"] is the gear's colour."""
import json

from . import SETTINGS
from .wording import phrase

FILE = "settings/colours.json"
MISSING = (255, 0, 255)                   # bright pink, so that it is easy to spot


class Colours(dict):
    def __missing__(self, name):
        return MISSING


def group(name):
    """One part of the file, checked at once rather than in the middle of a fight."""
    found = Colours()
    for colour, parts in FOUND.get(name, {}).items():
        if not isinstance(parts, list) or len(parts) != 3 or any(type(v) is not int or not 0 <= v <= 255 for v in parts):
            raise ValueError(phrase("problems.colour", file=FILE, name=f"{name}, {colour}"))
        found[colour] = tuple(parts)
    return found


try:
    FOUND = json.loads((SETTINGS / "colours.json").read_text(encoding="utf-8-sig"))
except ValueError as error:               # say which file has the typing mistake
    raise ValueError(f"{FILE}: {error}") from None

MENUS, BOTH, RETRO = (group(name) for name in ("menus", "both", "retro"))      # TOY and "toy" are in _archive/toy
