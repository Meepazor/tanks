"""The game's wording, from text.json."""
import json
import re

from . import SETTINGS

FILE = "settings/text.json"
try:
    TEXT = json.loads((SETTINGS / "text.json").read_text(encoding="utf-8-sig"))
except ValueError as error:               # say which file has the typing mistake
    raise ValueError(f"{FILE}: {error}") from None


def entry(key):
    """Anything in the file, such as a list: entry("tutorial.notes"). None if it has been taken out."""
    found = TEXT
    for part in key.split("."):
        if isinstance(found, dict):
            found = found.get(part)
        elif isinstance(found, list) and part.isdigit() and int(part) < len(found):
            found = found[int(part)]
        else:
            return None
    return found


def phrase(key, /, **values):
    """Some wording with its {values} filled in: phrase("menu.saved_runs"). A mistake in the file shows up on screen
    rather than stopping the game: missing wording shows its key, and an unknown {value} is left as it is."""
    found = entry(key)
    if not isinstance(found, str):
        return key
    return re.sub(r"{(\w+)}", lambda m: str(values.get(m[1], m[0])), found)


def rows(key):
    """The (action, key to press) pairs of a table, by name."""
    found = entry(key)
    return {name: row for name, row in found.items() if len(row) == 2} if isinstance(found, dict) else {}
