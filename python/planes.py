"""The Planes mode: what is different about it, and how it is unlocked. The numbers are in planes.json."""
import json
import re

from . import SETTINGS, saves

PLANES = json.loads((SETTINGS / "planes.json").read_text(encoding="utf-8"))
_words = re.compile("|".join(sorted(map(re.escape, PLANES["words"]), key=len, reverse=True)), re.IGNORECASE)


def reword(text):
    """'Tank Armor' becomes 'Plane Armor', and so on."""
    def swap(match):
        word = PLANES["words"][match[0].lower()]
        return word.capitalize() if match[0][0].isupper() else word

    return _words.sub(swap, text)


class Unlocks:
    """Remembered between runs, in a file beside the saves."""

    def __init__(self):
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            self.planes = found.get("planes") is True
        except (OSError, ValueError, AttributeError):
            self.planes = False           # nothing unlocked yet

    @property
    def file(self):
        return saves.FOLDER / "unlocks.json"

    def unlock_planes(self):
        self.planes = True
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps({"planes": True}, indent=2), encoding="utf-8")
        except OSError:
            pass                          # it still works until the game is closed
