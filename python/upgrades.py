"""The run: owned upgrades, shop, enemy upgrade rolls, rewards. No pygame here."""
import json
import math
import random
import re

from . import SETTINGS, challenges
from .modes import CRAFT, MODES
from .wording import phrase

FILE = "settings/upgrades.json"
UPGRADES = json.loads((SETTINGS / "upgrades.json").read_text())
BY_NAME = {u["internal_name"]: u for u in UPGRADES}
BY_ID = {u["id"]: u for u in UPGRADES}
ACHIEVEMENTS = json.loads((SETTINGS / "achievements.json").read_text())
ACHIEVEMENTS.sort(key=lambda a: a.get("group", 1))      # group 1 is unlocked first
ACHIEVEMENT_BY_NAME = {a["internal_name"]: a for a in ACHIEVEMENTS}
ACHIEVEMENT_GROUPS = max(a.get("group", 1) for a in ACHIEVEMENTS)
CATEGORIES = "SADU"
CATEGORY_NAMES = {c: phrase(f"general.paths.{c}") for c in CATEGORIES}
BASICS = [u["internal_name"] for u in UPGRADES if "B" in u["category"]]
MAX_COPIES = 10
RMB_UPGRADES = {"temporary_wall": "wall", "big_bullet": "big", "decoy": "decoy",
                "portals": "portal"}     # what RMB does with each
SHIFT_UPGRADES = ("dash", "jump", "grapple", "tunnel")
# what can be destroyed for good -> (the upgrade that restores it, where Run counts the losses). Friendly can restore its
# own, and Friendly Repair makes it cheaper
REPAIRS = {"tank_armor": ("armor_repair", "lost_armor"), "friendly": ("friendly_repair", "lost_friendlies")}
ELEMENTS = {"fire_bullet": "fire", "frost_bullet": "frost", "lightning_bullet": "lightning"}
# how many "limits" each upgrade needs in upgrades.json; the upgrades document says what each one is
LIMITS_NEEDED = dict.fromkeys("""
    re_roll barter faster_shots faster_tank smaller_tank tank_armor front_shield full_shield tank_bubble
    temporary_wall tank_engineering more_bombs many_grand_bullets bouncy_big_bullets bouncy_bullets rubber_bullets
    more_bullets bullet_hell splitting power_up money_money_money cheaper_re_rolls
    scraps bombertank quick_reload longer_dash short_fuse hidden_bombs extra_life extra_springs
    grapple wrap_around bounty long_throw fire_bullet melting_point wildfire deep_freeze lingering_frost
    numbing_cold longer_arcs chain_lightning forked_lightning extra_fuel extra_shovels earthquake tunnel
    scout extra_decoys tough_decoy wrecking_ball homing_shells salvage shrapnel
    armor_repair friendly_repair wandering_decoy armed_decoy
""".split(), 1) | {"bigger_bombs": 2, "friendly": 2, "big_bullet": 3, "interesting": 3, "free_re_rolls": 2,
                 "dash": 2, "momentum": 2, "jump": 2, "heavy_landing": 2, "oil_trail": 2, "reactive_armor": 2,
                 "frost_bullet": 3, "lightning_bullet": 2, "portals": 3, "bulldozer": 2, "bounce_pads": 3,
                 "drift": 2, "slipstream": 3, "rewind": 2, "fiery_aura": 1, "flamethrower": 4, "frost_armor": 1,
                 "freezing_temperatures": 2}


def for_mode(u, mode):
    """An upgrade with anything that is different in another mode, from its "planes", "ships" or "trains" in upgrades.json."""
    return u | u.get({"P": "planes", "S": "ships", "R": "trains"}.get(mode), {})


def check_limits():
    """Say what is wrong with upgrades.json at once, rather than stopping in the middle of a run."""
    for u in UPGRADES + [for_mode(u, mode) for u in UPGRADES for mode in "PSR"]:
        limits = u.get("limits", [])
        shown = [int(n) for n in re.findall(r"{(\d+)}", u["description"])]
        needed = max([LIMITS_NEEDED.get(u["internal_name"], 0), *shown])
        if len(limits) < needed or 0 in shown:
            raise ValueError(phrase("problems.upgrade_limits", file=FILE, name=u["name"], needed=needed))
        if set(u.get("modes", MODES)) - set(MODES):
            raise ValueError(phrase("problems.upgrade_modes", file=FILE, name=u["name"]))


check_limits()


def limit(name, number=1, mode="T"):
    """One of an upgrade's limits, counted from 1. An upgrade missing from upgrades.json has no effect."""
    return for_mode(BY_NAME[name], mode)["limits"][number - 1] if name in BY_NAME else 0


def describe(u):
    """The description, with {1}, {2} and so on replaced by the upgrade's limits."""
    return re.sub(r"{(\d+)}", lambda m: f"{u['limits'][int(m[1]) - 1]:g}", u["description"])


def instances(amount, name):
    """How many copies of an upgrade it takes to have this many of what it gives."""
    return math.ceil(amount / max(1, limit(name)))


def cats(u):
    return [c for c in u["category"] if c in CATEGORIES]


def in_mode(u, mode):
    """Can it be used in this mode? One without "modes" can be used in all of them, and one with "" in none."""
    return mode in u.get("modes", MODES)


def repeatable(u):
    return "R" in u["category"]


def roman(n):
    return ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"][n]


def requirements_met(u, owned):
    return all(owned.get(BY_ID[i]["internal_name"], 0) > 0 for i in u["requires"])


def group_taken(u, owned):
    """Enemies can only have one upgrade from each "group" in upgrades.json."""
    return "group" in u and any(k and n != u["internal_name"] and BY_NAME.get(n, {}).get("group") == u["group"]
                                for n, k in owned.items())


def most_copies(u):
    if u["internal_name"] == "more_achievements":        # no more than it takes to unlock them all
        return min(MAX_COPIES, ACHIEVEMENT_GROUPS - 1)
    return MAX_COPIES if repeatable(u) else 1


def available(u, owned):
    return owned.get(u["internal_name"], 0) < most_copies(u) and requirements_met(u, owned)


# ---- enemies ----
def enemy_can_take(u, owned):
    if "F" in u["category"] or "B" in u["category"] or not available(u, owned):
        return False
    if group_taken(u, owned):
        return False
    return not (u.get("needs_bombertank") and not owned.get("bombertank"))


def roll_enemy_upgrades(budget, level_cats, rng, mode="T", kinds=()):
    """Random upgrades worth up to the budget. None of them are "not_for" any of the kinds of enemy given."""
    owned, spent = {}, 0
    usable = [u for u in UPGRADES if in_mode(u, mode) and not set(u.get("not_for", ())) & set(kinds)]
    while True:
        pool = [u for u in usable if enemy_can_take(u, owned)]
        themed = [u for u in pool if set(cats(u)) & set(level_cats)]
        if not themed or rng.random() < 0.5 ** len(level_cats):
            choices, weights = pool, [u.get("enemy_weight", 1) for u in pool]
        else:
            choices = themed
            weights = [u.get("enemy_weight", 1) * len(set(cats(u)) & set(level_cats)) for u in themed]
        if not choices:
            return owned
        u = rng.choices(choices, weights)[0]
        cost = u.get("enemy_cost", u["cost"]) + owned.get(u["internal_name"], 0)
        if spent + cost > budget:
            return owned
        spent += cost
        owned[u["internal_name"]] = owned.get(u["internal_name"], 0) + 1


def achievement_group(number):
    """The achievements that this copy of the upgrades unlocks: 1 is Achievements, then 2 onwards are More Achievements."""
    return [a["internal_name"] for a in ACHIEVEMENTS if a.get("group", 1) == number]


class Offer:
    def __init__(self, name):
        self.name, self.sold = name, False


class Run:
    def __init__(self, lives, seed=None, gold=0):
        self.rng = random.Random(seed)
        self.owned = {}                # for armour and friendlies: how many you still have
        self.started = {}              # the copies bought with Mastery, which can't be sold
        self.gold = float(gold)        # starting gold does not count as earned
        self.total_gold = 0.0
        self.lives = lives
        self.enemy_gold = 0            # rewards (1) and (2), used for enemy budgets
        self.levels_completed = 0
        self.friendlies = []           # one dict per living friendly tank
        self.extra_lives_bought = 0
        self.holding = False           # keep this Shop for the next one
        self.held = 0                  # was this Shop kept from the last one? Then it can't be held again
        self.offers = [None] * 6
        self.free_rerolls = 0
        self.lost_armor = self.lost_friendlies = 0       # copies destroyed in combat and not restored
        self.scouted = 0               # Scout re-rolls used since the last new level was beaten
        self.challenge = challenges.FIRST        # a letter from challenges.json
        self.deposit_due = 0           # gold to pay before this Shop can be seen
        self.discount = 0              # the deposit, once paid, until the first upgrade is bought
        self.mode = "T"                # tanks, "P" for planes, "S" for ships or "R" for trains
        self.hull_lost = 0.0           # hits a ship has taken, or carriages a train has lost, and not repaired
        self.rmb = "bomb"
        self.element = None            # "fire", "frost" or "lightning", once one is owned
        self.shift = None              # one of SHIFT_UPGRADES, once one is owned
        self.seconds = 0.0             # spent in combat, for the fastest victory
        self.tested = 0                # 1 once a test key has been used, as the run can't set records
        self.beaten = set()
        self.earned_achievements = {}  # level key -> set of achievement names

    @property
    def enemy_budget(self):
        return self.enemy_gold + self.levels_completed + self.rule("enemy_gold")

    def rule(self, name, number=1):
        """One of the numbers of a challenge's rule, or 0 if this run doesn't have that rule."""
        limits = challenges.rule(self.challenge, name)
        return limits[number - 1] if limits else 0

    def count(self, name):
        return self.owned.get(name, 0)

    @property
    def unlocked_achievements(self):
        if not self.count("achievements"):
            return []
        return [n for i in range(self.count("more_achievements") + 1) for n in achievement_group(i + 1)]

    # ---- shop ----
    def cost(self, name):
        u = BY_NAME[name]
        times = {"extra_life": self.extra_lives_bought}
        return u["cost"] + times.get(name, self.count(name)) + ("B" in u["category"] and self.rule("basic_prices"))

    def price(self, name):
        """Its cost in this Shop, after any deposit. The deposit gives no change."""
        return max(0, self.cost(name) - self.discount)

    def category_weights(self):
        weights = dict.fromkeys(CATEGORIES, 0)
        for name, n in self.owned.items():
            u = BY_NAME[name]
            if "B" not in u["category"]:
                for c in cats(u):
                    weights[c] += n
        return weights

    @property
    def bought(self):
        """What counts as owned for buying other upgrades. Destroyed Tank Armor still does, so shields stay on offer."""
        return self.owned | ({"tank_armor": self.count("tank_armor") or 1} if self.lost_armor else {})

    def can_have(self, name):
        """Is it on offer to a run with these upgrades? Only copies that are still there count towards the most allowed."""
        u = BY_NAME[name]
        return self.count(name) < most_copies(u) and requirements_met(u, self.bought)

    def shop_pool(self):
        return [u for u in UPGRADES if "E" not in u["category"] and "B" not in u["category"]
                and in_mode(u, self.mode) and self.can_have(u["internal_name"])]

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
            basic = in_mode(BY_NAME[BASICS[i]], self.mode) and not self.count(BASICS[i])
            name = BASICS[i] if basic else self.pick_row1()
            self.offers[i] = Offer(name) if name else None
        for i in range(3, 6):
            if self.offers[i] and self.offers[i].sold:
                continue
            taken = {o.name for j, o in enumerate(self.offers) if o and (j < 3 or j < i or o.sold)}
            pool = [u["internal_name"] for u in self.shop_pool() if u["internal_name"] not in taken]
            self.offers[i] = Offer(self.rng.choice(pool)) if pool else None

    def open_shop(self):
        self.deposit_due, self.discount = self.rule("deposit"), 0        # a held Shop needs another
        self.held = int(self.holding)
        if self.holding:
            self.holding = False       # keep what was left last time
        else:
            self.offers = [None] * 6
            self.fill_shop()
        self.free_rerolls = self.count("free_re_rolls") * limit("free_re_rolls")

    def hold(self):
        """Hold this Shop, or change your mind."""
        if not self.held and not self.deposit_due:
            self.holding = not self.holding

    def pay_deposit(self):
        """See the Shop. It comes off the first upgrade bought."""
        if self.deposit_due and self.gold >= self.deposit_due:
            self.gold -= self.deposit_due
            self.deposit_due, self.discount = 0, self.deposit_due

    def can_buy(self, i):
        o = self.offers[i]
        return bool(o and not o.sold and not self.deposit_due and self.can_have(o.name) and self.gold >= self.price(o.name))

    def buy(self, i):
        if not self.can_buy(i):
            return False
        name = self.offers[i].name
        self.gold -= self.price(name)
        self.discount = 0
        self.offers[i].sold = True
        self.gain(name)
        return True

    def start_with(self, names):
        """Upgrades bought with Mastery, in the order they were bought. Any that aren't for this mode are left out."""
        for name in names:
            if in_mode(BY_NAME[name], self.mode) and available(BY_NAME[name], self.owned):
                self.gain(name)
                self.started[name] = self.started.get(name, 0) + 1

    def gain(self, name):
        if name == "extra_life":
            self.lives += limit("extra_life")
            self.extra_lives_bought += 1
        self.owned[name] = self.count(name) + 1
        if name == "friendly":
            self.add_friendly()
        elif name == "better_friendlies":
            for f in self.friendlies:
                f["armour"] = limit("tank_armor")
        elif name == "free_re_rolls":
            self.free_rerolls += limit("free_re_rolls")
        elif name in RMB_UPGRADES and self.rmb == "bomb":
            self.rmb = RMB_UPGRADES[name]
        elif name in SHIFT_UPGRADES and not self.shift:
            self.shift = name
        elif name in ELEMENTS and not self.element:
            self.element = ELEMENTS[name]

    def add_friendly(self):
        armour = limit("tank_armor") if self.count("better_friendlies") else 0
        self.friendlies += [{"armour": armour} for _ in range(limit("friendly"))]

    def restorable(self, name):
        """How many destroyed copies of Tank Armor or Friendly the player could pay to get back."""
        return getattr(self, REPAIRS[name][1]) if self.restore_cost(name) is not None else 0

    def restore_cost(self, name):
        """The gold to get a destroyed copy back, or None without the upgrade it needs."""
        if self.count(REPAIRS[name][0]):
            return limit(REPAIRS[name][0])
        return limit("friendly", 2) if name == "friendly" else None

    def can_restore(self, name):
        return (self.restorable(name) > 0 and self.count(name) < MAX_COPIES
                and self.gold >= self.restore_cost(name))

    def restore(self, name):
        if not self.can_restore(name):
            return False
        lost = REPAIRS[name][1]
        self.gold -= self.restore_cost(name)
        setattr(self, lost, getattr(self, lost) - 1)
        self.owned[name] = self.count(name) + 1
        if name == "friendly":
            self.add_friendly()
        return True

    @property
    def repair_cost(self):
        """What a ship's hit or a train's carriage costs to get back."""
        return CRAFT.get(self.mode, {}).get("repair_cost", 0)

    def can_repair(self):
        return self.hull_lost > 0 and self.gold >= self.repair_cost

    def repair(self):
        """Ships and trains: get one hit or carriage back."""
        if not self.can_repair():
            return False
        self.gold -= self.repair_cost
        self.hull_lost = max(0.0, self.hull_lost - 1)
        return True

    def reroll_cost(self):
        if self.free_rerolls:
            return limit("free_re_rolls", 2)
        return limit("cheaper_re_rolls" if self.count("cheaper_re_rolls") else "re_roll") + self.rule("basic_prices", 2)

    def reroll(self):
        if not self.count("re_roll") or self.deposit_due or self.gold < self.reroll_cost():
            return False
        self.gold -= self.reroll_cost()
        if self.free_rerolls:
            self.free_rerolls -= 1
        self.fill_shop()
        return True

    def can_sell(self, name):
        if not self.count("barter") or not self.count(name) or name == "extra_life":
            return False
        if self.count(name) <= self.started.get(name, 0):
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
        self.gold += limit("barter")
        if name == "friendly":
            del self.friendlies[self.count("friendly") * limit("friendly"):]
        elif name == "better_friendlies":
            for f in self.friendlies:
                f["armour"] = 0
        elif name == "free_re_rolls":
            self.free_rerolls = max(0, self.free_rerolls - limit("free_re_rolls"))
        if self.rmb not in self.rmb_options():
            self.rmb = self.rmb_options()[-1]
        if self.shift not in self.shift_options():
            self.shift = next(iter(self.shift_options()), None)
        if self.element not in self.element_options():
            self.element = next(iter(self.element_options()), None)
        return True

    def rmb_options(self):
        return ["bomb"] + [rmb for name, rmb in RMB_UPGRADES.items() if self.count(name)]

    def shift_options(self):
        return [name for name in SHIFT_UPGRADES if self.count(name)]

    @property
    def scouts_left(self):
        return max(0, limit("scout") - self.scouted) if self.count("scout") else 0

    def element_options(self):
        return [element for name, element in ELEMENTS.items() if self.count(name)]

    def keep_only(self, name, amount):
        """Lose copies of an upgrade for good, once too little of what they gave is left."""
        lost = REPAIRS[name][1]
        while self.count(name) > instances(amount, name):
            setattr(self, lost, getattr(self, lost) + 1)
            self.owned[name] -= 1
            if not self.owned[name]:
                del self.owned[name]

    # ---- end of a won round ----
    def reward(self, level_key, enemies, bosses, start_gold, scraps, achieved):
        rows = []
        if level_key not in self.beaten:
            rows.append((phrase("won.rewards.level"), 1))
            rows.append((phrase("won.rewards.tanks"), enemies))
            if bosses:
                rows.append((phrase("won.rewards.bosses"), bosses))
            extra = self.count("money_money_money") * limit("money_money_money")
            if self.count("interesting"):
                extra += min(limit("interesting", 3),
                             start_gold // max(1, limit("interesting", 2)) * limit("interesting"))
            extra += scraps
            if extra:
                rows.append((phrase("won.rewards.upgrades"), extra))
            self.beaten.add(level_key)
            self.enemy_gold += enemies + bosses
            self.levels_completed += 1
            self.scouted = 0
        new = []
        if self.count("achievements"):
            have = self.earned_achievements.get(level_key, set())
            new = [a for a in achieved if a not in have and a in self.unlocked_achievements]
            if new:
                self.earned_achievements[level_key] = have | set(new)
                rows.append((phrase("won.rewards.achievements"), sum(ACHIEVEMENT_BY_NAME[a].get("gold", 1) for a in new)))
        total = sum(v for _, v in rows)
        self.gold += total
        self.total_gold += total
        return rows, new

    def pay_scraps(self, rows, amount):
        """Scraps picked up after the last enemy fell, added to rewards already paid."""
        self.gold += amount
        self.total_gold += amount
        for i, (label, value) in enumerate(rows):
            if label == phrase("won.rewards.upgrades"):
                rows[i] = (label, value + amount)
                return
        at = next((i for i, (label, _) in enumerate(rows) if label == phrase("won.rewards.achievements")), len(rows))
        rows.insert(at, (phrase("won.rewards.upgrades"), amount))
