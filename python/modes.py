"""The Planes, Ships and Trains modes: how they differ from tanks, and how they are unlocked.

The numbers are in planes.json, ships.json and trains.json. A mode is one letter, as in "modes" in upgrades.json."""
import json
import re

from . import SETTINGS, challenges
from .wording import phrase

PLANES = json.loads((SETTINGS / "planes.json").read_text(encoding="utf-8"))
SHIPS = json.loads((SETTINGS / "ships.json").read_text(encoding="utf-8"))
TRAINS = json.loads((SETTINGS / "trains.json").read_text(encoding="utf-8"))
MODES = "TPSR"                         # tanks, planes, ships and trains (on rails)
CRAFT = {"P": PLANES, "S": SHIPS, "R": TRAINS}      # the settings of each mode that is not tanks
MODE_NAMES = {mode: phrase(f"general.modes.{mode}") for mode in MODES}
UNLOCKS = {"T": "P", "P": "S"}         # beating a boss from every path in one run of a mode unlocks the next.
                                       # Trains are unlocked by beating a final boss in any other mode
PICTURES = {"T": "tank", "P": "plane", "S": "ship", "R": "train"}         # which picture to draw. These are names in the code
CRAFT_NAMES = {mode: phrase(f"general.crafts.{mode}") for mode in MODES}
ABOUT = {"T": phrase("choose.about_tanks"), "P": PLANES["about"], "S": SHIPS["about"],
         "R": TRAINS["about"]}
_patterns = {mode: re.compile("|".join(sorted(map(re.escape, craft["words"]), key=len, reverse=True)), re.IGNORECASE)
             for mode, craft in CRAFT.items()}


def reword(text, mode):
    """'Tank Armor' becomes 'Plane Armor' or 'Ship Armor', and so on."""
    if mode not in CRAFT:
        return text

    def swap(match):
        word = CRAFT[mode]["words"][match[0].lower()]
        return word.capitalize() if match[0][0].isupper() else word

    return _patterns[mode].sub(swap, text)


class Unlocks:
    """Remembered between runs, in a file beside the saves."""

    def __init__(self):
        self.planes = self.ships = self.trains = False       # nothing unlocked yet
        self.beaten = {}                  # mode -> the hardest challenge whose final boss has been beaten
        self.new = True                   # has the file never kept track of challenges?
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            self.planes, self.ships = found.get("planes") is True, found.get("ships") is True
            self.trains = found.get("trains") is True
            if "challenges_beaten" in found:
                self.new = False
                beaten = {m: challenges.current(c, found.get("letters", 1)) for m, c in found["challenges_beaten"].items()}
                self.beaten = {m: c for m, c in beaten.items() if m in tuple(MODES) and c in tuple(challenges.LETTERS)}
        except (OSError, ValueError, AttributeError):
            pass

    @property
    def file(self):
        from . import saves               # here, as saves needs core, which needs this file
        return saves.FOLDER / "unlocks.json"

    def has(self, mode):
        return {"P": self.planes, "S": self.ships, "R": self.trains}.get(mode, True)

    def unlock(self, mode):
        setattr(self, {"P": "planes", "S": "ships", "R": "trains"}[mode], True)
        self.save()

    def challenges(self, mode):
        """The letters of the challenges that can be played in a mode."""
        if challenges.CONFIG["unlock_all"]:
            return challenges.LETTERS
        return challenges.LETTERS[:challenges.LETTERS.index(self.beaten[mode]) + 2] if mode in self.beaten else challenges.FIRST

    def has_beaten(self, mode, challenge):
        return mode in self.beaten and challenges.LETTERS.index(challenge) <= challenges.LETTERS.index(self.beaten[mode])

    def beat_final(self, mode, challenge):
        """Beating a final boss. Returns the challenge this unlocks, or ""."""
        before = self.challenges(mode)
        if not self.has_beaten(mode, challenge):
            self.beaten[mode] = challenge
            self.save()
        return self.challenges(mode)[len(before):][-1:]

    def save(self):
        self.new = False
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps({"planes": self.planes, "ships": self.ships, "trains": self.trains, "letters": challenges.LETTERS_VERSION,
                                             "challenges_beaten": self.beaten}, indent=2), encoding="utf-8")
        except OSError:
            pass                          # it still works until the game is closed
