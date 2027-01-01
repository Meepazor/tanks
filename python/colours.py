"""Every colour in the game, from colours.json. MENUS["gold"] is the colour of titles."""
import json

from . import SETTINGS
from .wording import phrase

FILE = "settings/colours.json"
MISSING = (255, 0, 255)                   # bright pink, so that it is easy to spot


class Colours(dict):
    def __missing__(self, name):
        return MISSING


def checked(found, name):
    """A colour, or a list or group of them, checked at once rather than in the middle of a fight."""
    if isinstance(found, dict):
        return Colours((key, part if key == "name" else checked(part, f"{name}, {key}")) for key, part in found.items())
    if isinstance(found, list) and found and all(isinstance(part, (dict, list)) for part in found):
        return [checked(part, f"{name}, {number}") for number, part in enumerate(found, 1)]
    if not isinstance(found, list) or len(found) != 3 or any(type(v) is not int or not 0 <= v <= 255 for v in found):
        raise ValueError(phrase("problems.colour", file=FILE, name=name))
    return tuple(found)


def group(name):
    """One part of the file."""
    return checked(FOUND.get(name, {}), name)


def add_to(settings, colours):
    """Put the colours for a settings file in with the rest of its settings, which have the same names."""
    for name, part in colours.items():
        if isinstance(part, dict):
            add_to(settings.setdefault(name, {}), part)
        else:
            settings[name] = part


try:
    FOUND = json.loads((SETTINGS / "colours.json").read_text(encoding="utf-8-sig"))
except ValueError as error:               # say which file has the typing mistake
    raise ValueError(f"{FILE}: {error}") from None

MENUS, BOTH, RETRO = (group(name) for name in ("menus", "both", "retro"))      # TOY and "toy" are in _archive/toy
LEVELS, EFFECTS, SPRITES = (group(name) for name in ("levels", "effects", "sprites"))
TANKS = group("tanks")
# what the drawing code is given
ART = TANKS | {"enemy_colours": TANKS["enemies"], "category_colours": group("paths"), "ui": MENUS}
