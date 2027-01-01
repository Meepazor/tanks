"""Challenge Levels: each one adds a rule to all the rules before it. The rules' numbers are in challenges.json.

A run's challenge is a letter, such as "C". Ask for a rule's numbers with rule(run.challenge, "enemy_gold")."""
import json

from . import SETTINGS
from .wording import phrase

FILE = "settings/challenges.json"
CONFIG = json.loads((SETTINGS / "challenges.json").read_text(encoding="utf-8"))
LEVELS = CONFIG["levels"]
LETTERS = "".join(level["letter"] for level in LEVELS)
FIRST = LETTERS[0]
LIMITS_NEEDED = {"none": 0, "more_enemies": 1, "special_enemies": 2, "enemy_gold": 1, "basic_prices": 2, "deposit": 1, "extra_enemies": 1}


def check():
    """Say what is wrong with the settings at once, rather than stopping in the middle of a run."""
    if len(LETTERS) != len(LEVELS) or len(set(LETTERS)) != len(LETTERS):
        raise ValueError(phrase("problems.challenge_letter", file=FILE))
    for level in LEVELS:
        if level["rule"] not in LIMITS_NEEDED:
            raise ValueError(phrase("problems.challenge_rule", file=FILE, name=level["rule"], known=", ".join(LIMITS_NEEDED)))
        needed = LIMITS_NEEDED[level["rule"]]
        if len(level.get("limits", [])) < needed:
            raise ValueError(phrase("problems.upgrade_limits", file=FILE, name=level["letter"], needed=needed))


check()


def rule(challenge, name):
    """The numbers of a rule if this challenge has it, or None. A challenge also has every rule before its own."""
    for level in LEVELS[:LETTERS.index(challenge) + 1]:
        if level["rule"] == name:
            return level["limits"]
    return None


def known(letter):
    """A letter from a save. The hardest is used if that challenge has since been taken out of the file."""
    return letter if letter and letter in tuple(LETTERS) else LETTERS[-1]


# Goes up when letters change meaning. Saves, Mastery, records and unlocks all say which version they were made with.
LETTERS_VERSION = 2


def current(letter, version):
    """What a letter from a file is called now. In version 1, C to G were B to F."""
    return chr(ord(letter) + 1) if version < 2 and letter and letter in tuple("BCDEF") else letter


def after(letter):
    """The next challenge, or "" after the last."""
    return LETTERS[LETTERS.index(letter) + 1:][:1]


def neighbours(letter):
    """The challenges either side, which Mastery can be converted to."""
    at = LETTERS.index(letter)
    return [LETTERS[i] for i in (at - 1, at + 1) if 0 <= i < len(LETTERS)]
