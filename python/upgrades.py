"""The run: owned upgrades, shop, enemy upgrade rolls, rewards. No pygame here."""
import json
import random

from . import SETTINGS

UPGRADES = json.loads((SETTINGS / "upgrades.json").read_text())
BY_NAME = {u["internal_name"]: u for u in UPGRADES}
BY_ID = {u["id"]: u for u in UPGRADES}
ACHIEVEMENTS = json.loads((SETTINGS / "achievements.json").read_text())
CATEGORIES = "SADU"
CATEGORY_NAMES = {"S": "Speed", "A": "Attack", "D": "Defence", "U": "Utility"}
BASICS = [u["internal_name"] for u in UPGRADES if "B" in u["category"]]
MAX_COPIES = 10
RMB_UPGRADES = {"temporary_wall": "wall", "big_bullet": "big", "decoy": "decoy"}     # what RMB does with each
SHIFT_UPGRADES = ("dash", "jump", "grapple")


def cats(u):
    return [c for c in u["category"] if c in CATEGORIES]


def repeatable(u):
    return "R" in u["category"]


def roman(n):
    return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][n]


def requirements_met(u, owned):
    return all(owned.get(BY_ID[i]["internal_name"], 0) > 0 for i in u["requires"])


def group_taken(u, owned):
    """Only one upgrade from each "group" in upgrades.json can be owned at a time."""
    return "group" in u and any(k and n != u["internal_name"] and BY_NAME.get(n, {}).get("group") == u["group"]
                                for n, k in owned.items())


def available(u, owned):
    have = owned.get(u["internal_name"], 0)
    limit = MAX_COPIES if repeatable(u) else 1
    return have < limit and requirements_met(u, owned) and not group_taken(u, owned)


# ---- enemies ----
def enemy_can_take(u, owned):
    if "F" in u["category"] or "B" in u["category"] or not available(u, owned):
        return False
    return not (u.get("needs_bombertank") and not owned.get("bombertank"))


def roll_enemy_upgrades(budget, level_cats, rng):
    owned, spent = {}, 0
    while True:
        pool = [u for u in UPGRADES if enemy_can_take(u, owned)]
        themed = [u for u in pool if set(cats(u)) & set(level_cats)]
        if not themed or rng.random() < 0.5 ** len(level_cats):
            choices, weights = pool, [u.get("enemy_weight", 1) for u in pool]
        else:
            choices = themed
            weights = [u.get("enemy_weight", 1) * len(set(cats(u)) & set(level_cats)) for u in themed]
        if not choices:
            return owned
        u = rng.choices(choices, weights)[0]
        cost = u["cost"] + owned.get(u["internal_name"], 0)
        if spent + cost > budget:
            return owned
        spent += cost
        owned[u["internal_name"]] = owned.get(u["internal_name"], 0) + 1


class Offer:
    def __init__(self, name):
        self.name, self.sold = name, False


class Run:
    def __init__(self, lives, seed=None, gold=0):
        self.rng = random.Random(seed)
        self.owned = {}                # for armour and friendlies: how many you still have
        self.gold = float(gold)        # starting gold does not count as earned
        self.total_gold = 0.0
        self.lives = lives
        self.enemy_gold = 0            # rewards (1) and (2), used for enemy budgets
        self.levels_completed = 0
        self.friendlies = []           # one dict per living friendly tank
        self.hold_bought = 0
        self.extra_lives_bought = 0
        self.holding = False
        self.offers = [None] * 6
        self.free_rerolls = 0
        self.rmb = "bomb"
        self.shift = None              # "dash", "jump" or "grapple", once one is owned
        self.beaten = set()
        self.earned_achievements = {}  # level key -> set of achievement names

    @property
    def enemy_budget(self):
        return self.enemy_gold + self.levels_completed

    def count(self, name):
        return self.owned.get(name, 0)

    # ---- shop ----
    def cost(self, name):
        u = BY_NAME[name]
        times = {"hold": self.hold_bought, "extra_life": self.extra_lives_bought}
        return u["cost"] + times.get(name, self.count(name))

    def category_weights(self):
        weights = dict.fromkeys(CATEGORIES, 0)
        for name, n in self.owned.items():
            u = BY_NAME[name]
            if "B" not in u["category"] and name != "hold":
                for c in cats(u):
                    weights[c] += n
        return weights

    def shop_pool(self):
        return [u for u in UPGRADES if "E" not in u["category"] and "B" not in u["category"]
                and available(u, self.owned)]

    def pick_row1(self):
        pool = self.shop_pool()
        weights = {c: w for c, w in self.category_weights().items()
                   if w and any(c in cats(u) for u in pool)}
        if weights:
            c = self.rng.choices(list(weights), list(weights.values()))[0]
            pool = [u for u in pool if c in cats(u)]
        return self.rng.choice(pool)["internal_name"] if pool else None

    def fill_shop(self):
        """Replace every slot that has not been bought."""
        for i in range(3):
            if self.offers[i] and self.offers[i].sold:
                continue
            name = BASICS[i] if not self.count(BASICS[i]) else self.pick_row1()
            self.offers[i] = Offer(name) if name else None
        for i in range(3, 6):
            if self.offers[i] and self.offers[i].sold:
                continue
            taken = {o.name for j, o in enumerate(self.offers) if o and (j < 3 or j < i or o.sold)}
            pool = [u["internal_name"] for u in self.shop_pool() if u["internal_name"] not in taken]
            self.offers[i] = Offer(self.rng.choice(pool)) if pool else None

    def open_shop(self):
        if self.holding:
            self.holding = False       # keep what was left last time
        else:
            self.offers = [None] * 6
            self.fill_shop()
        self.free_rerolls = self.count("free_re_rolls")

    def can_buy(self, i):
        o = self.offers[i]
        return bool(o and not o.sold and available(BY_NAME[o.name], self.owned)
                    and self.gold >= self.cost(o.name)
                    and not (o.name == "hold" and self.holding))

    def buy(self, i):
        if not self.can_buy(i):
            return False
        name = self.offers[i].name
        self.gold -= self.cost(name)
        self.offers[i].sold = True
        if name == "hold":
            self.holding = True
            self.hold_bought += 1
            return True
        if name == "extra_life":
            self.lives += 1
            self.extra_lives_bought += 1
        self.owned[name] = self.count(name) + 1
        if name == "friendly":
            self.friendlies.append({"armour": 1 if self.count("better_friendlies") else 0})
        elif name == "better_friendlies":
            for f in self.friendlies:
                f["armour"] = 1
        elif name == "free_re_rolls":
            self.free_rerolls += 1
        elif name in RMB_UPGRADES and self.rmb == "bomb":
            self.rmb = RMB_UPGRADES[name]
        elif name in SHIFT_UPGRADES and not self.shift:
            self.shift = name
        return True

    def reroll_cost(self):
        if self.free_rerolls:
            return 0
        if self.count("even_cheaper_re_rolls"):
            return 1
        return 2 if self.count("cheaper_re_rolls") else 3

    def reroll(self):
        if not self.count("re_roll") or self.gold < self.reroll_cost():
            return False
        if self.free_rerolls:
            self.free_rerolls -= 1
        else:
            self.gold -= self.reroll_cost()
        self.fill_shop()
        return True

    def can_sell(self, name):
        if not self.count("barter") or not self.count(name) or name in ("extra_life", "hold"):
            return False
        if self.count(name) > 1:
            return True
        uid = BY_NAME[name]["id"]
        return not any(uid in BY_NAME[n]["requires"] for n, k in self.owned.items() if k and n != name)

    def sell(self, name):
        if not self.can_sell(name):
            return False
        self.owned[name] -= 1
        if not self.owned[name]:
            del self.owned[name]
        self.gold += 2
        if name == "friendly":
            self.friendlies.pop()
        elif name == "better_friendlies":
            for f in self.friendlies:
                f["armour"] = 0
        elif name == "free_re_rolls":
            self.free_rerolls = max(0, self.free_rerolls - 1)
        if self.rmb not in self.rmb_options():
            self.rmb = self.rmb_options()[-1]
        if self.shift not in self.shift_options():
            self.shift = next(iter(self.shift_options()), None)
        return True

    def rmb_options(self):
        return ["bomb"] + [rmb for name, rmb in RMB_UPGRADES.items() if self.count(name)]

    def shift_options(self):
        return [name for name in SHIFT_UPGRADES if self.count(name)]

    def lose_one(self, name):
        if self.count(name):
            self.owned[name] -= 1
            if not self.owned[name]:
                del self.owned[name]

    # ---- end of a won round ----
    def reward(self, level_key, enemies, bosses, start_gold, scraps, achieved):
        rows = []
        if level_key not in self.beaten:
            rows.append(("Level cleared", 1))
            rows.append(("Enemy tanks", enemies))
            if bosses:
                rows.append(("Boss bonus", bosses))
            extra = self.count("money_money_money")
            if self.count("interesting"):
                extra += int(start_gold // 5)
            extra += scraps
            if extra:
                rows.append(("Upgrades", extra))
            self.beaten.add(level_key)
            self.enemy_gold += enemies + bosses
            self.levels_completed += 1
        new = []
        if self.count("achievements"):
            have = self.earned_achievements.setdefault(level_key, set())
            new = [a for a in achieved if a not in have]
            have.update(new)
            if new:
                rows.append(("Achievements", len(new) + len(new) // 2))
        total = sum(v for _, v in rows)
        self.gold += total
        self.total_gold += total
        return rows, new

    def pay_scraps(self, rows, amount):
        """Scraps picked up after the last enemy fell, added to rewards already paid."""
        self.gold += amount
        self.total_gold += amount
        for i, (label, value) in enumerate(rows):
            if label == "Upgrades":
                rows[i] = (label, value + amount)
                return
        at = next((i for i, (label, _) in enumerate(rows) if label == "Achievements"), len(rows))
        rows.insert(at, ("Upgrades", amount))
