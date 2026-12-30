"""The player's own settings from the Options screen, kept beside the saves. settings.json has the starting values."""
import json

from . import saves
from .core import CFG, PLANES


class Options:
    def __init__(self):
        self.music, self.sound = CFG["music_volume"], CFG["volume"]      # volumes from 0 to 1
        self.music_on, self.fullscreen = True, bool(CFG["fullscreen"])
        self.shake = True                 # screen shake
        self.plane_controls = "bank"      # or "slip", from planes.json
        # self.look = "retro"             # or "toy", which is in _archive/toy
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            for name, value in vars(self).copy().items():
                new = found.get(name, value)
                if isinstance(value, bool):
                    setattr(self, name, bool(new))
                elif isinstance(value, str):
                    known = PLANES["controls"]           # if name == "plane_controls" else ("retro", "toy")
                    # new = new.split()[0].lower()       # the look used to be saved as its full name
                    setattr(self, name, new if new in known else value)
                else:
                    setattr(self, name, max(0.0, min(1.0, float(new))))
        except (OSError, ValueError, TypeError, AttributeError, IndexError):
            pass                          # none saved yet, or damaged, so start again

    @property
    def file(self):
        return saves.FOLDER / "options.json"

    def save(self):
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            self.file.write_text(json.dumps(vars(self), indent=2), encoding="utf-8")
        except OSError:
            pass                          # they still work until the game is closed
