"""The game's modules, used by main.py. Folder locations are kept here."""
import os
import sys
from pathlib import Path

GAME = Path(__file__).parent.parent
SETTINGS = GAME / "settings"
SAVES = GAME / "saves"
if getattr(sys, "frozen", False):      # the shared exe: kept outside its folder, so a new version doesn't lose them
    SAVES = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "Barter 4 Battle" / "saves"
