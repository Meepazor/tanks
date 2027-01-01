"""Mastery: points earned by beating boss levels, kept between runs and spent on upgrades to start each run with.

Each mode has its own points and upgrades, and so does each of its Challenge Levels."""
import json
import os

from . import challenges, saves
from .modes import MODES, reword
from .upgrades import BY_ID, BY_NAME, CATEGORIES, UPGRADES, available, cats, for_mode, in_mode


def buyable(u, mode):
    """Can Mastery buy it? It needs a category to pay from and to be in this mode, and so does everything it requires."""
    return (bool(cats(u)) and not set("BE") & set(u["category"]) and in_mode(u, mode)
            and u["cost"] >= len(cats(u)) and all(buyable(BY_ID[i], mode) for i in u["requires"]))


def shown_name(u, mode):
    return reword(for_mode(u, mode)["name"], mode)


# for each mode, in alphabetical order, as the Mastery screen lists them
CHOICES = {mode: [u["internal_name"] for u in sorted(UPGRADES, key=lambda u: shown_name(u, mode).lower()) if buyable(u, mode)]
           for mode in MODES}


def key(mode, challenge=challenges.FIRST):
    """What a mode's Mastery is kept under: "T" for the first challenge, as before there were any, then "TB" and so on."""
    return mode if challenge == challenges.FIRST else mode + challenge


class AllMastery(dict):
    """Every mode's Mastery, by `key`, and the file they are kept in."""

    def __init__(self):
        super().__init__((key(mode, c), Mastery(mode, self.save)) for mode in MODES for c in challenges.LETTERS)
        self.save_failed = False
        self.others = {}                  # from challenges that have been taken out of challenges.json, kept in case they return
        try:
            found = json.loads(self.file.read_text(encoding="utf-8"))
            if "earned" in found.keys():  # from before each mode had its own, when nearly all runs were in tanks
                found = {"T": found}
            version = found.pop("letters", 1)
            for name, kept in found.items():
                name = name[:1] + challenges.current(name[1:], version)
                if name in self:
                    self[name].read(kept)
                else:
                    self.others[name] = kept
        except FileNotFoundError:
            pass                          # nothing earned yet
        except (OSError, ValueError, LookupError, TypeError, AttributeError):
            self.set_aside()

    @property
    def file(self):
        return saves.FOLDER / "mastery.json"

    def set_aside(self):
        """Keep a damaged file under another name, so that it isn't written over."""
        try:
            os.replace(self.file, self.file.with_name("mastery (damaged).json"))
        except OSError:
            pass

    def save(self):
        """Write a temporary file, then swap it in, so a crash never leaves half of one."""
        data = {name: {"earned": m.earned, "bought": [{"name": upgrade, "paid": paid} for upgrade, paid in m.bought]}
                for name, m in self.items() if name in tuple(MODES) or any(m.earned.values())} | self.others
        data["letters"] = challenges.LETTERS_VERSION
        temporary = self.file.with_name("mastery.tmp")
        try:
            self.file.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
            os.replace(temporary, self.file)
            self.save_failed = False
        except OSError:
            self.save_failed = True       # it still works until the game is closed

    # ---- converting points between neighbouring challenges ----
    def conversions(self, mode, source):
        """How many times points can be converted from this challenge."""
        return min(self[key(mode, source)].points(c) for c in CATEGORIES) // challenges.CONFIG["convert_cost"]

    def convert(self, mode, source, target, category):
        """Pay some of every category in one challenge for 1 point of any category in the next, or the one before."""
        if target not in challenges.neighbours(source) or not self.conversions(mode, source):
            return False
        for c in CATEGORIES:
            self[key(mode, source)].earned[c] -= challenges.CONFIG["convert_cost"]
        self[key(mode, target)].earned[category] += 1
        self.save()
        return True


class Mastery:
    """One mode's points in one challenge, and what they have bought. `save` is called after every change."""

    def __init__(self, mode, save):
        self.mode, self.save = mode, save
        self.earned = dict.fromkeys(CATEGORIES, 0)     # in total, including points that have been spent
        self.bought = []                  # (upgrade, {category: points paid}) for each copy, oldest first

    def read(self, found):
        self.earned = {c: max(0, int(found["earned"].get(c, 0))) for c in CATEGORIES}
        for item in found["bought"]:
            self.keep(item["name"], {c: int(n) for c, n in item["paid"].items()})

    def keep(self, name, paid):
        """Add a copy from the file. One that can't be bought any more is left out, which gives its points back."""
        if (name in CHOICES[self.mode] and available(BY_NAME[name], self.owned) and set(paid) <= set(CATEGORIES)
                and all(0 < n <= self.points(c) for c, n in paid.items())):
            self.bought.append((name, paid))

    # ---- points ----
    def points(self, category):
        """What is left to spend."""
        return self.earned[category] - sum(paid.get(category, 0) for _, paid in self.bought)

    def earn(self, categories, amount):
        for c in categories:
            self.earned[c] += amount
        self.save()

    # ---- upgrades ----
    @property
    def owned(self):
        found = {}
        for name, _ in self.bought:
            found[name] = found.get(name, 0) + 1
        return found

    def count(self, name):
        return self.owned.get(name, 0)

    def cost(self, name):
        """As in the Shop, each copy costs 1 more than the last."""
        return BY_NAME[name]["cost"] + self.count(name)

    def split(self, name):
        """A way to pay for it, with at least 1 from each of its categories, or None if there isn't one."""
        paid = dict.fromkeys(cats(BY_NAME[name]), 1)
        if any(self.points(c) < 1 for c in paid):
            return None
        for _ in range(self.cost(name) - len(paid)):
            c = max(paid, key=lambda c: self.points(c) - paid[c])
            if self.points(c) <= paid[c]:
                return None
            paid[c] += 1
        return paid

    def shift(self, name, paid, category, step):
        """Pay 1 more (or less) from this category and 1 less (or more) from another, or None if that isn't possible."""
        others = [c for c in paid if c != category]
        new = [paid | {category: paid[category] + step, c: paid[c] - step} for c in others]
        return next((p for p in sorted(new, key=lambda p: -min(p.values())) if self.pays(name, p)), None)

    def pays(self, name, paid):
        return (set(paid) == set(cats(BY_NAME[name])) and sum(paid.values()) == self.cost(name)
                and all(1 <= n <= self.points(c) for c, n in paid.items()))

    def can_buy(self, name, paid):
        return bool(name in CHOICES[self.mode] and paid and available(BY_NAME[name], self.owned) and self.pays(name, paid))

    def buy(self, name, paid):
        if not self.can_buy(name, paid):
            return False
        self.bought.append((name, dict(paid)))
        self.save()
        return True

    def needed_by(self, name):
        """The upgrades that stop the last copy of this one from being refunded."""
        uid = BY_NAME[name]["id"]
        return [n for n in self.owned if uid in BY_NAME[n]["requires"]] if self.count(name) == 1 else []

    def refund_value(self, name):
        """What was paid for the newest copy."""
        return next((paid for n, paid in reversed(self.bought) if n == name), {})

    def refund(self, name):
        """Give back the newest copy for exactly what was paid for it."""
        if not self.count(name) or self.needed_by(name):
            return False
        del self.bought[max(i for i, (n, _) in enumerate(self.bought) if n == name)]
        self.save()
        return True
