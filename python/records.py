"""The best runs in each mode, kept beside the saves. No pygame here."""
import json
import math

from . import challenges, saves
from .modes import MODES

KINDS = ("position", "gold", "time")      # deepest Position beaten, most gold earned, fastest victory in seconds of combat


class Records:
    def __init__(self):
        self.best = {mode: {} for mode in MODES}      # mode -> kind -> [value, the run's Challenge Level]
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            for mode in MODES:
                for kind, (value, challenge) in found.get(mode, {}).items():
                    if kind in KINDS and math.isfinite(float(value)):
                        self.best[mode][kind] = [value, challenges.known(challenges.current(challenge, found.get("letters", 1)))]
        except FileNotFoundError:
            self.read_past()              # runs from before records were kept
        except (OSError, ValueError, TypeError, AttributeError):
            pass                          # damaged, so start again

    @property
    def file(self):
        return saves.FOLDER / "records.json"

    def read_past(self):
        for _, past in saves.list_past():
            if past:
                self.offer(past.mode, past.challenge, position=past.highest, gold=past.gold)

    def offer(self, mode, challenge, **values):
        """Keep each value that is the best so far. Returns the kinds that beat an earlier record: the first run in a mode
        has nothing to beat."""
        beaten, changed = [], False
        for kind, value in values.items():
            if value is None or not math.isfinite(value) or kind == "gold" and value <= 0:
                continue
            old = self.best[mode].get(kind)
            if old is None or (value < old[0] if kind == "time" else value > old[0]):
                self.best[mode][kind], changed = [value, challenge], True
                if old:
                    beaten.append(kind)
        if changed:
            self.save()
        return beaten

    def save(self):
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps(self.best | {"letters": challenges.LETTERS_VERSION}, indent=2), encoding="utf-8")
        except OSError:
            pass                          # they still work until the game is closed
