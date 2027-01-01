"""Run with: python main.py"""
import math
import os
import textwrap
from datetime import datetime

# stop Windows stretching the window itself on screens set to 125% and so on
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")

import pygame

from python import bosses, challenges, enemy_types, gfx, goals, saves, terrain
from python.audio import Audio
from python.canvas import Canvas
from python.colours import ART, MENUS
from python.core import CFG, TILE, Combat, centre
from python.effects import Effects
from python.levelmap import LevelMap
from python.mastery import CHOICES, AllMastery, key as mastery_key
from python.options import Options
from python.records import KINDS, Records
from python.modes import ABOUT, CRAFT, CRAFT_NAMES, MODE_NAMES, PICTURES, PLANES, UNLOCKS, Unlocks, reword
# from python.toy import ToyStyle        # the Toy look is in _archive/toy
from python.tutorial import STAGES, Stage
from python.upgrades import (ACHIEVEMENTS, BY_ID, BY_NAME, CATEGORY_NAMES, MODES, UPGRADES, Run, available, cats,
                             achievement_group, describe, for_mode, limit, most_copies, repeatable, requirements_met, roman)
from python.wording import entry, phrase, rows

STEP = 1 / 120
W, H = 960, 720                        # the layout every screen uses; see canvas.py
WHITE, BLACK = MENUS["text"], MENUS["dark_text"]
ACHIEVEMENT_NAMES = {a["internal_name"]: a["name"] for a in ACHIEVEMENTS}
ACHIEVEMENT_TEXT = {a["internal_name"]: describe(a) for a in ACHIEVEMENTS}
RING_GAP, NODE_SIZE = 120, 24          # map distances before zooming
SAVES_PER_PAGE, PAST_PER_PAGE = 5, 9
SIDE = 190                 # the width kept for the tank at each side of the losing screens
MENU_STATES = ("menu", "past", "records", "past_detail", "choose", "challenge", "options", "controls", "learned", "mastery")
OWNED_PER_PAGE = 21                    # upgrades listed in the shop: 7 rows of 3
MASTERY_PER_PAGE = 28                  # and on the Mastery screen: 14 rows of 2


def mix(a, b, amount):
    """Colour a blended towards b; amount 0 is all a, 1 is all b."""
    return tuple(round(x + (y - x) * amount) for x, y in zip(a, b))


def gold_amount(gold):
    return phrase("general.gold_amount", gold=f"{gold:g}")


def theme_name(categories):
    return " / ".join(CATEGORY_NAMES[c] for c in categories) or phrase("general.basic")


def run_name(mode, challenge):
    """'Planes', 'Tanks B' and so on, or nothing for the normal tanks game."""
    if challenge == challenges.FIRST:
        return MODE_NAMES[mode] if mode != "T" else ""
    return f"{MODE_NAMES[mode]} {challenge}"


def alike(enemies, details):
    """One group for each boss and one for the rest, if they all have the same upgrades. If not, everyone is separate.
    `details` gives (is it a boss, its upgrades)."""
    rest = [e for e in enemies if not details(e)[0]]
    if len(rest) < 2 or any(details(e)[1] != details(rest[0])[1] for e in rest):
        return [[e] for e in enemies]
    return [[e] for e in enemies if details(e)[0]] + [rest]


def upgrade_label(name, n, mode="T"):
    """'Faster Shots', then 'Faster Shots II' and so on."""
    # a Past Save can list an upgrade that is no longer in upgrades.json
    shown = for_mode(BY_NAME[name], mode)["name"] if name in BY_NAME else name.replace("_", " ").title()
    return shown + (f" {roman(min(n, 10))}" if n > 1 else "")


def clock(seconds):
    """'14:32', or '1:02:05'."""
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes // 60}:{minutes % 60:02}:{seconds:02}" if minutes >= 60 else f"{minutes}:{seconds:02}"


def when(started):
    return started.strftime("%d %b %Y  %H:%M")


class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 256)
        pygame.init()
        pygame.display.set_caption(phrase("general.title"))
        self.options, self.unlocks, self.masteries = Options(), Unlocks(), AllMastery()
        self.records = Records()
        self.new_records = []             # kinds of record that the run or victory being shown has beaten
        self.mastery_mode = "T"           # whose Mastery is shown: the last mode played, or the one picked there
        self.mastery_challenge = challenges.FIRST        # and which Challenge Level's
        self.converting = None            # the Challenge Level that Mastery is being converted to
        self.challenge_now = ""           # the Challenge Level this fight has just unlocked
        if self.unlocks.new:              # final bosses beaten before there were Challenge Levels
            self.count_old_victories()
        self.fullscreen, self.window_size = self.options.fullscreen, CFG["window"]
        self.open_window()
        self.styles = [gfx.PixelStyle(ART)]      # , ToyStyle(ART)]
        self.style = self.styles[0]      # always Retro. It was: next(s for s in self.styles if s.name == self.options.look)
        self.audio = Audio(self.options)
        self.tutorial = None              # the Stage being played, during the tutorial
        self.back = "menu"                # where Options and Controls go back to
        self.clock = pygame.time.Clock()
        self.view = None               # layout scale and offset in the window
        self.world_view = (1, 0, 0)    # world scale and offset in the layout
        self.buttons, self.hovers = [], []
        self.save_failed = False
        self.owned_page = 0               # page of owned upgrades shown in the shop
        self.from_shop = False            # is the preview being looked at from the shop?
        self.running = True
        self.closing = None               # what to say while asking about closing the game
        self.finishing = False            # asking whether to end a run that has beaten the final boss
        self.finished_at = 0              # when the last fight's result was shown, in milliseconds
        self.victory = False              # did this fight beat the run's first final boss?
        self.fit_window()
        self.open_menu()

    # ---- window ----
    def open_window(self):
        if self.fullscreen:
            self.screen = pygame.display.set_mode(pygame.display.get_desktop_sizes()[0], pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(self.window_size, pygame.RESIZABLE)

    def toggle_fullscreen(self):
        if not self.fullscreen:
            self.window_size = self.screen.get_size()
        self.fullscreen = self.options.fullscreen = not self.fullscreen
        self.options.save()
        self.open_window()
        self.fit_window()

    # ---- options, controls and tutorial ----
    def open_screen(self, name):
        self.back, self.state = self.state, name

    def leave_screen(self):
        if self.back == "paused":
            self.state = "paused"
        else:
            self.open_menu()

    def toggle_music(self):
        self.audio.toggle_music()
        self.options.music_on = self.audio.music_on
        self.options.save()

    def toggle_shake(self):
        self.options.shake = not self.options.shake
        self.options.save()

    def change_plane_controls(self):
        names = list(PLANES["controls"])
        self.options.plane_controls = names[(names.index(self.options.plane_controls) + 1) % len(names)]
        self.options.save()

    def change_volume(self, name, step):
        """In steps of 10%."""
        setattr(self.options, name, max(0, min(10, round(getattr(self.options, name) * 10) + step)) / 10)
        self.audio.set_volumes(self.options.music, self.options.sound)
        self.options.save()

    @property
    def mastery(self):
        return self.masteries[mastery_key(self.mastery_mode, self.mastery_challenge)]

    def count_old_victories(self):
        for _, past in saves.list_past():
            if past and past.finals:
                self.unlocks.beat_final(past.mode, past.challenge)
        for _, save in saves.list_saves():
            if save and save.map.finals_beaten():
                self.unlocks.beat_final(save.run.mode, save.run.challenge)

    def mastery_challenges(self):
        """The Challenge Levels to show Mastery for: the ones that are unlocked, or have some."""
        found = self.unlocks.challenges(self.mastery_mode)
        return [c for c in challenges.LETTERS if c in found or any(self.masteries[mastery_key(self.mastery_mode, c)].earned.values())]

    def convert_targets(self):
        return [c for c in challenges.neighbours(self.mastery_challenge) if c in self.unlocks.challenges(self.mastery_mode)]

    def start_converting(self):
        self.converting = None if self.converting else self.convert_targets()[-1]

    def convert_mastery(self, category):
        self.masteries.convert(self.mastery_mode, self.mastery_challenge, self.converting, category)
        self.mastery_paid = self.mastery.split(self.mastery_pick) if self.mastery_pick else None

    def mastery_modes(self):
        """The modes to show Mastery for: the ones that are unlocked, or have some from before."""
        return [m for m in MODES if self.unlocks.has(m) or any(self.masteries[m].earned.values())]

    def open_mastery(self, tab="all", mode=None, challenge=None):
        self.mastery_mode = mode or self.mastery_mode
        if self.mastery_mode not in self.mastery_modes():
            self.mastery_mode = "T"
        self.mastery_challenge, self.converting = challenge or self.mastery_challenge, None
        if self.mastery_challenge not in self.mastery_challenges():
            self.mastery_challenge = challenges.FIRST
        self.mastery_tab, self.page = tab, 0
        self.pick_mastery(next(iter(self.mastery_list()), None))
        self.state = "mastery"

    def mastery_list(self):
        if self.mastery_tab == "yours":
            return [n for n in CHOICES[self.mastery_mode] if self.mastery.count(n)]
        return [n for n in CHOICES[self.mastery_mode] if self.mastery_tab == "all" or self.mastery_tab in cats(BY_NAME[n])]

    def pick_mastery(self, name):
        """Show one upgrade, with a suggested way to pay for the next copy."""
        self.converting = None
        self.mastery_pick = name
        self.mastery_paid = self.mastery.split(name) if name else None

    def buy_mastery(self):
        self.mastery.buy(self.mastery_pick, self.mastery_paid)
        self.pick_mastery(self.mastery_pick)

    def refund_mastery(self):
        self.mastery.refund(self.mastery_pick)
        self.pick_mastery(self.mastery_pick)

    def start_tutorial(self, number=0, again=False):
        self.run_state, self.lost, self.save_failed = Run(CFG["player_lives"]), None, False
        self.tutorial = Stage(number, self.run_state, again)
        self.level = self.tutorial.level
        self.prepare()
        self.state = "play"

    def music_scene(self):
        state = self.back if self.state in ("options", "controls") else self.state
        if state == "victory":
            return "victory"
        if state not in ("play", "paused", "died", "won", "over"):
            return "calm"
        return "boss" if any(t.kind for t in self.combat.originals) else "fight"

    def fit_window(self):
        """Match the layout to the window. Fonts and shapes are remade when its scale changes."""
        self.screen = pygame.display.get_surface()
        self.canvas = Canvas(self.screen, W, H)
        view = (self.canvas.scale, self.canvas.x, self.canvas.y)
        if not self.view or view[0] != self.view[0]:
            for style in self.styles:
                style.resize(view[0])
        self.view = view

    @property
    def map_area(self):
        """The map fills the window's width, leaving room for the header, colour key and hints."""
        return self.canvas.left, 60, self.canvas.width, H - 92

    # ---- look ----
    @property
    def mode(self):
        """The mode of the run this screen is about: T, P or S, as in upgrades.json."""
        if self.state == "past_detail":
            return self.past_shown.mode
        if self.state == "mastery":
            return self.mastery_mode
        if self.state in MENU_STATES and self.back != "paused":
            return "T"
        return "T" if self.state in ("menu", "past", "learned") else self.run_state.mode

    def say(self, message):
        return message if message in MODE_NAMES.values() else reword(message, self.mode)

    def label(self, name, n):
        return upgrade_label(name, n, self.mode)

    def upgrade(self, name):
        """An upgrade's name, description and so on, for this run's mode and challenge."""
        u = for_mode(BY_NAME[name], self.mode)
        if name in ("re_roll", "cheaper_re_rolls") and self.state not in MENU_STATES:
            u = u | {"limits": [u["limits"][0] + self.run_state.rule("basic_prices", 2)]}
        return u

    @property
    def ui(self):
        return self.style.ui

    def __getattr__(self, name):          # self.font, self.small and so on come from the style
        if name in ("small", "font", "title", "body", "big"):
            return getattr(self.style, name)
        raise AttributeError(name)

    # def choose_style(self, style):
    #     """The look of the whole game, which is remembered."""
    #     self.style, self.options.look = style, style.name
    #     self.options.save()

    # ---- menu and saves ----
    def open_menu(self, page=0):
        self.saved = saves.list_saves()
        self.page = max(0, min(page, (len(self.saved) - 1) // SAVES_PER_PAGE))
        self.confirm = None               # (name, is it a Past Save) while asking about a delete
        self.tutorial, self.back = None, "menu"
        self.state = "menu"

    def open_past(self, page=0):
        self.past = saves.list_past()
        self.page = max(0, min(page, (len(self.past) - 1) // PAST_PER_PAGE))
        self.confirm = None
        self.state = "past"

    def ask_delete(self, name, past=False):
        self.confirm = (name, past)

    def delete_confirmed(self):
        name, past = self.confirm
        try:
            saves.delete(name, past)
        except OSError:
            pass                          # it stays in the list, so the player can try again
        (self.open_past if past else self.open_menu)(self.page)

    def show_past(self, past_save):
        self.past_shown, self.new_records = past_save, []
        self.state = "past_detail"

    def as_save(self, in_shop=False):
        return saves.Save(self.save_name, self.started, self.run_state, self.map,
                          self.node, self.lost, in_shop)

    def autosave(self, in_shop=False):
        try:
            saves.save(self.as_save(in_shop))
            self.save_failed = False
        except OSError:
            self.save_failed = True

    def load_run(self, name):
        try:
            save = saves.load(name)
        except saves.SaveError:
            self.open_menu(self.page)     # the list now shows it as unreadable
            return
        self.save_name, self.started, self.save_failed = name, save.started, False
        self.run_state, self.map, self.lost = save.run, save.map, save.lost
        self.mastery_mode, self.mastery_challenge = self.run_state.mode, self.run_state.challenge
        self.map_zoom = 1.0
        self.from_shop = False
        self.select(save.node)
        if save.in_shop:
            self.state = "shop"
        else:
            self.open_map()

    # ---- finishing a run that has beaten the final boss ----
    def ask_finish(self):
        self.finishing, self.drag = True, None

    def finish_run(self):
        """End the run as a victory, and show it in Past Saves."""
        self.finishing = False
        try:
            saves.retire(self.as_save())
            self.save_failed = False
        except OSError:
            self.save_failed = True       # the run carries on, so nothing is lost
            return
        found = self.offer_records()
        self.open_past()
        past = dict(self.past).get(self.save_name)
        if past:
            self.show_past(past)
            self.new_records = found

    # ---- closing the game ----
    def ask_close(self):
        """Ask first, and say what will be kept."""
        fighting = self.state == "paused" or self.state in MENU_STATES and self.back == "paused"
        kept = "paused.leaving_tutorial" if fighting and self.tutorial else "paused.leaving_run" if fighting else \
            "close.over" if self.state == "over" else "close.shop" if self.state == "shop" or self.from_shop else "close.run"
        self.closing = "" if self.state in MENU_STATES and not fighting else phrase(kept)
        self.drag = None

    def close(self):
        """Close the game, keeping what was bought in the shop. A fight still goes back to the last save."""
        if self.state in ("map", "preview", "shop") and self.closing != phrase("close.failed"):
            self.autosave(self.state == "shop" or self.from_shop)
            if self.save_failed:
                self.closing = phrase("close.failed")
                return
        self.running = False

    def draw_close(self):
        """The X on every screen except a fight, which has to be paused first, and the one after winning a level."""
        if self.closing is not None:
            self.ask(phrase("close.question"), [self.closing, ""], (phrase("close.close"), self.close),
                     (phrase("close.cancel"), lambda: setattr(self, "closing", None)))
        elif self.state not in ("play", "won") and not self.confirm and not self.finishing:
            self.button((*self.corner, 28, 28), phrase("close.button"), self.ask_close, font=self.small)

    # ---- run flow ----
    def unlock_from_run(self):
        """Beating a boss from every path in one run unlocks the next mode, and beating a final boss unlocks Trains.
        Returns the modes it just unlocked, or ""."""
        self.bossed = self.map.boss_categories()
        earned = UNLOCKS.get(self.run_state.mode, "") if len(self.bossed) == len(CATEGORY_NAMES) else ""
        if self.run_state.mode != "R" and self.map.finals_beaten():
            earned += "R"
        new = "".join(m for m in earned if not self.unlocks.has(m))
        for mode in new:
            self.unlocks.unlock(mode)
        return new

    def earn_mastery(self, node):
        """For beating a boss level for the first time. Returns the categories that earned it."""
        if not node.boss:
            return ""
        self.masteries[mastery_key(self.run_state.mode, self.run_state.challenge)].earn(node.categories, CFG["mastery_per_boss"])
        return node.categories

    def offer_records(self, **values):
        """See whether the run has set any records: by default, the ones that are settled when it ends."""
        run = self.run_state
        if run.tested:
            return []
        return self.records.offer(run.mode, run.challenge, **(values or {"position": self.map.totals()[3], "gold": run.total_gold}))

    def record_value(self, kind, value):
        return phrase("records.position", position=value) if kind == "position" else gold_amount(value) if kind == "gold" else clock(value)

    def unlock_challenge(self, node):
        """Beating a final boss unlocks the mode's next Challenge Level. Returns its letter, or "" if it isn't new."""
        return self.unlocks.beat_final(self.run_state.mode, self.run_state.challenge) if node.final else ""

    def open_challenge(self, mode):
        """Pick a Challenge Level for a new run."""
        self.chosen_mode, self.state = mode, "challenge"

    def open_choose(self):
        """Pick a mode for a new run."""
        self.state = "choose"

    def new_run(self, mode="T", challenge=challenges.FIRST):
        self.started = datetime.now()
        self.save_name, self.save_failed = saves.new_name(self.started), False
        self.run_state = Run(CFG["player_lives"], gold=CFG["starting_gold"])
        self.run_state.mode = self.mastery_mode = mode
        self.run_state.challenge = self.mastery_challenge = challenge
        self.run_state.start_with([name for name, _ in self.mastery.bought])
        self.map = LevelMap(self.run_state.enemy_budget, mode=mode, challenge=challenge)
        self.lost = None                  # the level that must be retried after losing a life
        self.map_zoom = 1.0
        self.select(self.map.start)
        self.open_map()

    def open_map(self):
        self.from_shop = False
        if self.lost:                     # there is nothing to choose, so show the level to retry
            self.select(self.lost)
            return
        self.map_centre = list(self.map_point(self.node))
        self.drag = None                  # [last mouse position, distance moved]
        self.state = "map"

    def can_visit(self, node):
        return bool(node.level)

    def select(self, node):
        self.node, self.level = node, node.level
        self.prepare()
        self.state = "preview"

    def skips_shop(self):
        """The start, replays and retries go straight to combat."""
        return self.node is self.map.start or self.node.beaten or self.lost is self.node

    def prepare(self):
        self.combat = self.tutorial.combat if self.tutorial else Combat(self.level, self.run_state)
        self.effects, self.track_timer, self.end_timer = Effects(), 0, 0
        self.settled = False              # has the result of this fight been counted and saved?

    def start(self):
        self.prepare()
        self.state = "play"

    def scout_walls(self):
        self.run_state.scouted += 1
        self.map.new_walls(self.node)
        self.select(self.node)
        self.autosave(self.from_shop)     # so that loading does not give the use back

    def check_preview(self):
        """Another look at the level from the shop. The only way on is back to the same offers."""
        self.from_shop = True
        self.prepare()                    # with anything bought since
        self.state = "preview"

    def preview_back(self):
        """To the shop it was opened from, to the map, or to the menu when the level must be retried."""
        (self.leave_preview if self.from_shop else self.open_menu if self.lost else self.open_map)()

    def leave_preview(self):
        if self.from_shop:
            self.from_shop, self.state = False, "shop"
        elif self.skips_shop():
            self.start()
        else:
            self.run_state.open_shop()
            self.state = "shop"
            self.autosave(in_shop=True)

    def settle(self):
        """Count and save the result at once, so quitting during the last explosion cannot undo it."""
        run, combat = self.run_state, self.combat
        self.settled, self.challenge_now = True, ""
        if self.tutorial:
            return
        if combat.result == "won":
            self.scraps_paid, self.first_win = combat.stats["scraps"], not self.node.beaten
            self.victory = self.node.final and not self.map.finals_beaten()      # the first final boss of the run
            if self.first_win:            # a goal can be met with enemies left, who still pay but weren't defeated
                self.level.spared = sum(t.alive for t in combat.originals)
            bosses = sum(t.boss for t in combat.originals)
            self.rows, self.new_achievements = run.reward(
                self.level.key, len(combat.originals), bosses, combat.start_gold,
                combat.stats["scraps"] + combat.stats["bounty"], combat.achievements())
            # after the rewards, so new levels are built from the updated total
            self.revealed = self.map.beat(self.node, run.enemy_budget)
            self.lost = None
            self.new_records = self.offer_records(time=run.seconds) if self.victory else []
            self.mastered = self.earn_mastery(self.node) if self.first_win else ""
            self.unlocked_now, self.challenge_now = self.unlock_from_run(), self.unlock_challenge(self.node)
        else:
            run.lives -= 1
            self.lost = self.node
            if run.lives <= 0:
                self.unlocked_now = self.unlock_from_run()
            if run.lives <= 0:            # before You Lose is shown, so closing the game cannot undo it
                try:
                    saves.retire(self.as_save())
                    self.save_failed = False
                except OSError:
                    self.save_failed = True
                self.new_records = self.offer_records()
                return
        self.autosave()

    def finish(self):
        """Show the result once the final explosion has been seen."""
        self.finished_at = pygame.time.get_ticks()
        if self.tutorial:
            number, won = self.tutorial.number, self.combat.result == "won"
            if won and number + 1 == len(STAGES):
                self.tutorial, self.state = None, "learned"
            else:
                self.start_tutorial(number + won, again=not won)
            return
        if self.combat.result == "won":
            late = self.combat.stats["scraps"] - self.scraps_paid
            if late and self.first_win:   # scraps collected after the last enemy fell
                self.run_state.pay_scraps(self.rows, late)
                self.autosave()
            self.state = "victory" if self.victory else "won"
        else:
            self.state = "died" if self.run_state.lives > 0 else "over"

    def advance_screen(self):
        if self.state == "map":
            if not self.map.start.beaten:     # only when there is just one choice
                self.select(self.map.start)
        elif self.state == "preview":
            self.leave_preview()
        elif self.state == "shop":
            self.start()
        elif self.state == "paused":
            self.state = "play"
        elif self.state in ("won", "victory", "died"):
            self.open_map()
        elif self.state == "over":
            self.open_menu()

    # ---- input ----
    def menu_key(self, key):
        if key == pygame.K_ESCAPE:
            self.audio.play("click")
            if self.confirm:
                self.confirm = None
            elif self.state in ("past_detail", "records"):
                self.state = "past"
            elif self.state in ("options", "controls"):
                self.leave_screen()
            elif self.state in ("past", "choose", "learned", "mastery"):
                self.open_menu()
            elif self.state == "challenge":
                self.open_choose()
            elif self.state == "menu":
                self.ask_close()
        elif self.state == "choose":
            for mode, choice in zip(MODES, (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)):
                if key == choice and self.unlocks.has(mode):
                    self.audio.play("click")
                    self.open_challenge(mode)
                    break
        elif self.state == "challenge":
            for c, number in zip(self.unlocks.challenges(self.chosen_mode), range(pygame.K_1, pygame.K_9 + 1)):
                if key == number:
                    self.audio.play("click")
                    self.new_run(self.chosen_mode, c)
                    break

    def key(self, key):
        if self.closing is not None:
            if key == pygame.K_ESCAPE:
                self.audio.play("click")
                self.closing = None
            return
        if self.finishing:
            if key == pygame.K_ESCAPE:
                self.audio.play("click")
                self.finishing = False
            return
        if self.state in MENU_STATES:
            self.menu_key(key)
            return
        p = self.combat.player
        if self.state == "play":
            if key == pygame.K_ESCAPE:
                self.state = "paused"
            elif key == pygame.K_SPACE:
                self.combat.raise_shield(p)
            elif key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                self.combat.use_shift(p)
            return
        if key == pygame.K_SPACE:
            # it also raises a shield in combat, so for a moment it can't skip the victory screen by accident
            if self.state != "victory" or pygame.time.get_ticks() - self.finished_at > 1000:
                self.audio.play("click")
                self.advance_screen()
        elif self.state == "paused":
            if key == pygame.K_ESCAPE:
                self.state = "play"
            elif key == pygame.K_q:
                self.audio.play("click")
                self.open_menu()
        elif self.state == "preview" and key == pygame.K_ESCAPE:
            self.audio.play("click")
            self.preview_back()
        elif self.state == "map" and key == pygame.K_ESCAPE:
            self.audio.play("click")
            self.open_menu()
        elif self.state == "shop" and key == pygame.K_ESCAPE:
            self.audio.play("click")
            self.ask_close()
        elif CFG["debug_keys"]:
            self.debug_key(key)

    def debug_key(self, key):
        run = self.run_state
        if key == pygame.K_g and self.state in ("map", "preview", "shop"):
            run.gold += 10
            run.tested = 1
        elif self.state == "map" and key == pygame.K_b:       # beat the level under the pointer
            node = self.node_at(self.canvas_point(pygame.mouse.get_pos()))
            if node and self.can_visit(node) and not node.beaten:
                run.tested, self.new_records = 1, []
                level, first_final = node.level, node.final and not self.map.finals_beaten()
                self.rows, self.new_achievements = run.reward(
                    level.key, len(level.enemies), sum(boss for _, _, boss, _ in level.enemies), run.gold, 0, [])
                self.revealed = self.map.beat(node, run.enemy_budget)
                self.mastered, self.unlocked_now, self.challenge_now = self.earn_mastery(node), "", self.unlock_challenge(node)
                if first_final:           # to see the victory screen without the fight
                    self.node, self.level, self.state = node, level, "victory"
                self.autosave()
        elif self.state == "preview" and not self.node.beaten and key in (pygame.K_t, pygame.K_r):
            run.tested = 1
            if key == pygame.K_t:
                run.enemy_gold += 5
            self.map.reveal(self.node, run.enemy_budget)
            self.select(self.node)

    def canvas_point(self, pos):
        scale, ox, oy = self.view
        return (pos[0] - ox) / scale, (pos[1] - oy) / scale

    def click(self, pos, button):
        x, y = self.canvas_point(pos)
        if self.state == "play":
            if not self.combat.player.stun:
                self.combat.player.aim = self.aim_from(pos)
            if button in (1, 3):
                self.combat.stats["lmb" if button == 1 else "rmb"] += 1
                if button == 1:
                    self.combat.fire(self.combat.player)
                else:
                    self.combat.alternate(self.combat.player)
        elif button == 1:
            for (bx, by, bw, bh), action in self.buttons:
                if bx <= x <= bx + bw and by <= y <= by + bh:
                    self.audio.play("click")
                    action()
                    break
            else:
                if self.state == "map" and self.closing is None and not self.finishing:
                    self.drag = [(x, y), 0]

    # ---- moving around the map ----
    def map_point(self, node, ring=None, angle=None):
        """Where a level sits on the map, before panning and zooming."""
        distance = (node.position if ring is None else ring) * RING_GAP
        angle = node.angle if angle is None else angle
        return math.cos(angle) * distance, math.sin(angle) * distance

    def on_canvas(self, point):
        x, y, w, h = self.map_area
        return (x + w / 2 + (point[0] - self.map_centre[0]) * self.map_zoom,
                y + h / 2 + (point[1] - self.map_centre[1]) * self.map_zoom)

    def node_at(self, point):
        ax, ay, aw, ah = self.map_area
        if not (ax <= point[0] <= ax + aw and ay <= point[1] <= ay + ah):
            return None
        reach = max(12, NODE_SIZE * self.map_zoom)
        near = [(math.dist(self.on_canvas(self.map_point(n)), point), n.uid) for n in self.map.visible()]
        distance, uid = min(near)
        return self.map.nodes[uid] if distance <= reach else None

    def pan(self, dx, dy):
        """Move the view, but never further out than the furthest visible level."""
        limit = max(n.position for n in self.map.visible()) * RING_GAP
        self.map_centre = [max(-limit, min(limit, c - d / self.map_zoom))
                           for c, d in zip(self.map_centre, (dx, dy))]

    def drag_map(self, pos):
        if self.state == "map" and self.drag:
            (x, y), moved = self.drag
            nx, ny = self.canvas_point(pos)
            self.drag = [(nx, ny), moved + math.dist((x, y), (nx, ny))]
            if self.drag[1] > 6:          # a small wobble still counts as a click
                self.pan(nx - x, ny - y)

    def release(self, pos):
        if self.state == "map" and self.drag:
            node = self.node_at(self.canvas_point(pos)) if self.drag[1] <= 6 else None
            self.drag = None
            if node and self.can_visit(node):
                self.audio.play("click")
                self.select(node)

    def zoom_map(self, steps, pos):
        if self.state != "map" or self.closing is not None:
            return
        x, y = self.canvas_point(pos)
        cx, cy = self.on_canvas(self.map_centre)
        old = self.map_zoom
        self.map_zoom = max(0.3, min(1.6, old * 1.15 ** steps))
        # keep whatever is under the pointer in place
        shift = 1 - self.map_zoom / old
        self.pan((x - cx) * shift, (y - cy) * shift)

    def world_point(self, pos):
        scale, ox, oy = self.view
        ws, wx, wy = self.world_view
        return ((pos[0] - ox) / scale - wx) / ws, ((pos[1] - oy) / scale - wy) / ws

    def aim_from(self, pos):
        x, y = self.world_point(pos)
        return math.atan2(y - self.combat.player.y, x - self.combat.player.x)

    # ---- update ----
    def update(self, dt):
        if self.effects.pause > 0:        # hold still for a moment when something big happens
            self.effects.pause -= dt
            return
        keys = pygame.key.get_pressed()
        move = (keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
        if self.combat.planes:
            self.combat.controls = self.options.plane_controls
            self.combat.side = keys[pygame.K_e] - keys[pygame.K_q]
            if self.combat.controls == "slip":       # S does nothing
                move = move[0], -keys[pygame.K_w]
        if not self.settled:
            self.run_state.seconds += dt
        self.combat.update(dt, move, self.world_point(pygame.mouse.get_pos()))
        for name, x, y in self.combat.events:
            self.audio.play(name)
            self.effects.add(name, x, y, self.combat, lambda t: gfx.look_of(ART, t)["body"])
        self.combat.events.clear()
        if self.tutorial:
            self.tutorial.update()
        self.track_timer -= dt
        if self.track_timer <= 0 and any(t.moving for t in self.combat.tanks):
            self.audio.play({"P": "engine", "S": "wash", "R": "rails"}.get(self.combat.mode, "track"))
            self.track_timer = 0.14
        self.effects.update(dt, self.combat)
        if self.combat.result:
            if not self.settled:
                self.settle()
            self.end_timer += dt     # short pause so the final explosion is seen
            if self.end_timer > (3 if self.combat.result == "won" and self.combat.scraps else 0.8):
                self.finish()

    # ---- drawing helpers ----
    def text(self, message, pos, font=None, colour=WHITE, centred=False, shadow=False):
        font, message = font or self.font, self.say(message)
        x, y = pos
        if centred:
            w, h = font.size(message)
            x, y = x - w / 2, y - h / 2
        if shadow:
            # a whole number of screen pixels, so that every shadow is the same size
            self.canvas.blit(font.render(message, True, BLACK), x, y, nudge=max(1, round(2 * self.canvas.scale)))
        self.canvas.blit(font.render(message, True, colour), x, y)

    def panel(self, rect, fill=None, border=None):
        self.style.panel(self.canvas, rect, fill, border)

    def button(self, rect, label, action, enabled=True, font=None):
        ui = self.ui
        self.panel(rect, ui["button"] if enabled else ui["disabled"], WHITE if enabled else ui["muted"])
        self.text(label, (rect[0] + rect[2] / 2, rect[1] + rect[3] / 2), font, centred=True, shadow=True)
        if enabled:
            self.buttons.append((rect, action))

    def draw_world(self, area):
        p, laser = self.combat.player, []
        if self.state == "play" and self.run_state.count("laser_sight") and p.alive and not p.away:
            for gun in range(len(self.combat.guns(p))):
                laser += [(x, y) for x, y, _ in self.combat.sight(gun)[2::3]]
        dx, dy = self.effects.offset() if self.state == "play" and self.options.shake else (0, 0)
        shaken = (area[0] + dx, area[1] + dy, area[2], area[3])
        scale, x, y = self.style.show_world(self.canvas, shaken, self.combat, self.effects, laser)
        self.world_view = scale, x - dx, y - dy          # so that aiming stays steady

    def header(self, title, x=12):
        run = self.run_state
        place = phrase("header.position_and_paths", position=self.level.position, paths=theme_name(self.level.categories))
        last = phrase("header.enemies", count=sum(e.alive for e in self.combat.enemies))
        # leave room for how the goal is going, or for the shop's warning
        if self.save_failed if self.state == "shop" else self.combat.goal and self.state != "preview":
            place = phrase("header.position", position=self.level.position)
        if self.state == "map":
            place = "" if run.challenge == challenges.FIRST else phrase("challenge.name", letter=run.challenge)
            last = phrase("header.levels_beaten", levels=run.levels_completed)
        for message, colour in ((title, WHITE), (place, self.ui["muted"]),
                                (phrase("header.lives", lives=run.lives), MENUS["lives"]),
                                (phrase("header.gold", gold=f"{run.gold:g}"), self.ui["gold"]),
                                (last, MENUS["enemies_left"])):
            if message:
                self.text(message, (x, 9), colour=colour, shadow=True)
                x += self.font.size(message)[0] + 30

    def draw_play(self):
        if self.tutorial:
            for i, line in enumerate(self.wrap(self.tutorial.text, self.small, W - 24)[:2]):
                self.text(line, (12, 5 + i * 17), self.small, self.ui["gold"], shadow=True)
        else:
            self.header("")
        boss = next((t for t in self.combat.enemies if t.kind and t.alive), None)
        if boss:
            message = self.say(phrase("combat.boss_hits" if boss.hits_left > 1 else "combat.boss_one_hit",
                                      name=bosses.name_of(boss.kind, boss.final), hits=boss.hits_left))
            self.text(message, (W - 12 - self.small.size(message)[0], 11), self.small, MENUS["boss_name"], shadow=True)
        if self.combat.goal:
            message = goals.status(self.combat)
            self.text(message, (W - 12 - self.font.size(message)[0], 9), colour=self.ui["gold"], shadow=True)
        self.draw_world((6, 40, W - 12, H - 76))
        p, parts = self.combat.player, []
        action, left = p.rmb_now, {"wall": p.walls_left, "big": p.big_left, "decoy": p.decoys_left, "portal": p.portals_left}
        placed = sum(b.owner is p and not b.barrel for b in self.combat.bombs)
        if action == "bomb" and self.run_state.count("remote_detonator") and placed >= p.max_bombs:
            action = "explode"

        def state(ready):
            return phrase("combat.ready" if ready else "combat.used")

        if p.train:
            parts.append(phrase("combat.carriages", left=max(0, math.ceil(p.hull) - 1), full=f"{p.full_hull - 1:g}"))
        if p.ship:
            parts.append(phrase("combat.hull", left=math.ceil(p.hull), full=f"{p.full_hull:g}"))
        parts.append(phrase("combat.rmb", action=phrase(f"combat.rmb_actions.{action}", left=left.get(action))))
        if p.shield_kind:
            parts.append(phrase("combat.shield", state=state(p.shield_ready)))
        shift = p.shift or ("afterimage" if self.run_state.count("afterimage") else None)
        if shift:
            ready = {"dash": p.dash_ready, "grapple": p.grapple_ready, "afterimage": p.afterimage_ready}.get(shift)
            left = {"jump": p.jumps_left, "tunnel": p.tunnels_left}.get(shift)
            shift = "come_up" if shift == "tunnel" and p.under > 0 else shift
            parts.append(phrase("combat.shift", action=phrase(f"combat.shift_actions.{shift}", state=state(ready), left=left)))
        if self.run_state.count("bulldozer"):
            parts.append(phrase("combat.push_wall", left=p.pushes_left))
        parts.append(phrase("combat.pause"))
        if self.tutorial:
            parts.append(phrase("tutorial.progress", number=self.tutorial.number + 1, total=len(STAGES)))
        self.text("   ".join(parts), (12, H - 25), self.small, shadow=True)

    def draw_map(self):
        ui, background = self.ui, self.ui["background"]
        colours = ART["category_colours"]
        nodes = self.map.visible()
        hovered = None if self.drag and self.drag[1] > 6 else self.node_at(self.canvas_point(pygame.mouse.get_pos()))
        needed = self.map.missing(hovered) if hovered and not hovered.level else []
        self.canvas.clip(self.map_area)
        for node in nodes:                # paths first, so levels sit on top of them
            for uid, category in node.parents:
                parent = self.map.nodes[uid]
                if not parent.level:      # not revealed yet, so do not give it away
                    continue
                origin = parent.angle if parent.position else node.angle      # straight out of the start
                turn = (node.angle - origin + math.pi) % math.tau - math.pi
                points = [self.on_canvas(self.map_point(None, parent.position + i / 12, origin + turn * i / 12))
                          for i in range(13)]
                colour = mix(colours[category], background, 0.25 if parent.beaten else 0.7)
                self.style.path(self.canvas, colour, points, max(2, 5 * self.map_zoom))
        for node in nodes:
            x, y = self.on_canvas(self.map_point(node))
            r = max(8, NODE_SIZE * self.map_zoom * (1.6 if node.final else 1.25 if node.boss else 1))
            fill = [colours[c] for c in node.categories] or [colours["basic"]]
            open_now = self.can_visit(node)
            if not node.level:
                fill = [mix(c, background, 0.75) for c in fill]
            elif node.beaten or not open_now:
                fill = [mix(c, background, 0.55) for c in fill]
            border = WHITE if node is hovered and open_now or node in needed else \
                ui["gold"] if node.boss else ui["border"]
            self.style.map_node(self.canvas, x, y, r, fill[0], fill[-1], border)
            if node.final:
                self.draw_crown(x, y - r * 1.15, r)
            if node.beaten:
                tick = [(x - r * 0.4, y), (x - r * 0.1, y + r * 0.3), (x + r * 0.4, y - r * 0.3)]
                self.style.path(self.canvas, WHITE, tick, max(2, r / 6))
            elif self.map_zoom > 0.55:
                if node.level and node.level.goal:       # a flag marks a level with its own goal
                    pole, top = x + r * 0.9, y - r * 1.7
                    self.style.path(self.canvas, WHITE, [(pole, y - r * 0.8), (pole, top), (pole + r * 0.7, top + r * 0.25),
                                                         (pole, top + r * 0.5)], max(2, r / 7))
                self.text(str(node.position) if node.level else "?", (x, y), centred=True, shadow=True)
        self.canvas.clip()

        left, right = self.canvas.left + 12, self.canvas.left + self.canvas.width - 12
        self.header(phrase("map.title"), left)
        self.text(phrase("map.keys"), (left, H - 23), self.small, shadow=True)
        if CFG["debug_keys"]:
            keys = phrase("map.test_keys")
            self.text(keys, (right - self.small.size(keys)[0], H - 23), self.small, ui["muted"])
        x = right
        for c in reversed(CATEGORY_NAMES):       # colour key
            x -= self.small.size(CATEGORY_NAMES[c])[0]
            self.text(CATEGORY_NAMES[c], (x, 38), self.small, shadow=True)
            x -= 20
            self.canvas.fill(colours[c], (x, 39, 14, 14))
            x -= 16
        if self.map.finals_beaten():      # the run can end here as a victory
            self.button((left, 66, 130, 34), phrase("victory.finish"), self.ask_finish, font=self.body)
        if hovered:
            self.draw_map_tooltip(hovered)

    def draw_crown(self, x, bottom, r):
        """The mark of a final boss, or of beating one. It is 1.2 r wide and 0.7 r tall."""
        crown = [(x - r * 0.6, bottom), (x - r * 0.6, bottom - r * 0.6), (x - r * 0.3, bottom - r * 0.25), (x, bottom - r * 0.7),
                 (x + r * 0.3, bottom - r * 0.25), (x + r * 0.6, bottom - r * 0.6), (x + r * 0.6, bottom), (x - r * 0.6, bottom)]
        self.style.path(self.canvas, self.ui["gold"], crown, max(2, r / 9))

    def level_title(self, node):
        """'Position 4 - Boss: Ram'. A locked boss level doesn't say which boss it has."""
        kind = "position" if not node.boss else "final" if node.final else "boss"
        name = ""
        if node.boss and node.level:
            kind, name = f"named_{kind}", bosses.name_of(bosses.kind_for(node.level), node.final)
        return phrase(f"map.{kind}", position=node.position, name=name)

    def draw_map_tooltip(self, node):
        lines = [(self.level_title(node), self.ui["gold"]),
                 (theme_name(node.categories), WHITE)]
        lines += [(self.feature(f)["name"], f["theme"]["border"])
                  for f in terrain.features(node.categories)]
        if not node.level:
            lines.append((phrase("map.locked"), WHITE))
        else:
            if node.level.goal:
                lines.append((goals.words(node.level, "line", self.mode), self.ui["gold"]))
            lines.append((phrase("map.enemies", count=len(node.level.enemies)), WHITE))
            if node.level.extras:
                lines.append((phrase("map.extras", count=len(node.level.extras)), WHITE))
            if node.level.types:
                lines.append((phrase("map.types", types=enemy_types.summary(node.level.types.values())), WHITE))
            if node.beaten:
                lines.append((phrase("map.beaten"), self.ui["muted"]))
            if self.run_state.count("scout"):
                looks = ART["enemy_colours"]
                for group in alike(node.level.enemies, lambda e: e[2:]):
                    _, shape, boss, ups = group[0]
                    names = ", ".join(self.label(n, k) for n, k in ups.items()) or phrase("general.no_upgrades")
                    colour = mix(looks[shape % len(looks)]["body"], WHITE, 0.35)
                    if boss or len(group) > 1:
                        names = phrase("map.boss_upgrades" if boss else "map.all_upgrades", count=len(group), upgrades=names)
                    for line in self.wrap(names, self.small, 460):
                        lines.append((line, colour))
                if len(lines) > 30:
                    lines[29:] = [(phrase("map.more"), self.ui["muted"])]
        x, y = self.on_canvas(self.map_point(node))
        width = 28 + max(self.small.size(message)[0] for message, _ in lines)
        height = 24 + 19 * len(lines)
        gap = NODE_SIZE * 1.25 * self.map_zoom + 12
        y = y - gap - height if y - gap - height > self.map_area[1] else y + gap      # above, or below if no room
        y = max(self.map_area[1] + 4, min(y, H - height - 8))      # a long list can be taller than the gap
        left = self.canvas.left
        x = max(left + 4, min(left + self.canvas.width - width - 8, x - width / 2))
        self.panel((x, y, width, height))
        for i, (message, colour) in enumerate(lines):
            self.text(message, (x + 14, y + 13 + i * 19), self.small, colour)

    def draw_preview(self):
        self.header(phrase("preview.title"))
        top = 40
        if self.level.goal:
            top, line = 64, phrase("preview.goal", goal=goals.words(self.level, "line", self.mode))
            self.text(line, (W / 2, 50), colour=self.ui["gold"], centred=True, shadow=True)
            self.hovers.append(((W / 2 - 240, 38, 480, 24), *self.about_goal()))
        self.draw_world((6, top, W - 12, 446 - top))
        groups = alike(self.combat.originals[:12], lambda t: (t.boss, t.ups))
        if self.combat.starters:
            groups.append(self.combat.starters[:12])
        grouped = any(len(group) > 1 for group in groups)      # then each group has a row to itself
        columns = 1 if grouped else 3
        row_height = min(96, 196 // max(1, math.ceil(len(groups) / columns)))
        for i, group in enumerate(groups):
            t, x, y = group[0], 14 + (i % columns) * 316, 462 + (i // columns) * row_height
            gap = 44 if t.plane else 34
            for j, other in enumerate(group):
                self.style.tank_icon(self.canvas, gfx.look_of(ART, other), x + 15 + j * gap, y + 15, craft=t.craft, kind=other.type)
                if len(group) > 1:       # each icon explains itself; the rest of the row is about all of them
                    self.hovers.append(((x + j * gap, y, 30, 30), self.enemy_name(other), other.ups, self.about_enemy(other)))
            if t.boss:                # gold frame marks the boss
                self.canvas.frame(self.ui["gold"], (x - 7, y - 7, 44, 44), 3)
            left = 40 + (len(group) - 1) * gap
            ups = ", ".join(self.upgrade(n)["name"] + (f" x{k}" if k > 1 else "") for n, k in t.ups.items())
            name, types = self.enemy_name(t), enemy_types.summary(other.type for other in group)
            ups = ups or phrase("general.no_upgrades")
            if t.starter:
                ups = phrase("preview.extras", count=len(self.combat.starters))
            elif t.kind or t.type or len(group) > 1:
                ups = phrase("preview.boss_upgrades" if t.kind else "preview.type_upgrades" if len(group) == 1 else
                             "preview.all_types" if types else "preview.all_upgrades",
                             name=name, count=len(group), types=types, upgrades=ups)
            lines = self.wrap(ups, self.small, (W - 28 if grouped else 308) - left)
            room = max(1, row_height // 16 - 1)    # leave a gap between rows
            if len(lines) > room:        # say so rather than silently cutting the list
                lines = lines[:room - 1] + [phrase("preview.more")]
            for j, line in enumerate(lines):
                self.text(line, (x + left, y + j * 16), self.small)
            self.hovers.append(((x, y, W - 28 if grouped else 306, row_height), phrase("general.enemy_tank") if len(group) > 1 else name, t.ups,
                                "" if len(group) > 1 else self.about_enemy(t)))
        run = self.run_state
        scouting = run.count("scout") and not self.node.beaten
        if scouting:
            self.button((W - 478, H - 44, 150, 36), phrase("preview.new_walls"), self.scout_walls, run.scouts_left > 0)
        if run.count("achievements"):
            here = run.earned_achievements.get(self.level.key, set())
            to_earn = set(run.unlocked_achievements) - here
            self.hovers.append(((12, 652, 460 if scouting else 610, 40), phrase("general.achievements"), {}, self.about_achievements(here)))
            for y, label, names in ((656, "earned", here), (674, "to_earn", to_earn)):
                message = phrase(f"preview.{label}", names=", ".join(sorted(ACHIEVEMENT_NAMES[n] for n in names)) or phrase("general.none"))
                room, more = 460 if scouting else 610, " " + phrase("preview.more")
                if len(self.wrap(message, self.small, room)) > 1:
                    message = self.wrap(message, self.small, room - self.small.size(more)[0])[0].rstrip(",") + more
                self.text(message, (12, y), self.small, self.ui["muted"])
        if not self.from_shop:
            self.button((W - 314, H - 44, 130, 36), phrase("general.menu" if self.lost else "preview.to_map"), self.preview_back)
        self.button((W - 170, H - 44, 156, 36), phrase("general.to_combat" if self.skips_shop() else "preview.to_shop"), self.leave_preview)
        if CFG["debug_keys"]:
            self.text(phrase("preview.test_keys"), (12, H - 22), self.small, self.ui["muted"])
        # hovering over a tank on the map explains its upgrades too
        scale, wx, wy = self.world_view
        for t in self.combat.tanks:
            r = max(18, t.r * scale * 1.3)
            if t.post:
                self.hovers.append(((wx + t.x * scale - r, wy + t.y * scale - r, r * 2, r * 2), *self.about_goal()))
                continue
            name = phrase("preview.your_tank" if t.player else "preview.friendly_tank" if t.team == 0 else
                          "preview.extra_tank") if t.team == 0 or t.extra else self.enemy_name(t)
            self.hovers.append(((wx + t.x * scale - r, wy + t.y * scale - r, r * 2, r * 2), name, t.ups, self.about_enemy(t)))
        for x, y in self.combat.gears:
            self.hovers.append(((wx + x * scale - 16, wy + y * scale - 16, 32, 32), *self.about_goal()))
        for feature in terrain.features(self.level.categories):       # and so do the level's own features
            sky = feature.get("planes") if self.mode == "P" else None
            tiles = [(c, sky) for c in self.combat.sky[sky["kind"]]] if sky else []
            for c, feature in tiles + [(c, feature) for c in self.combat.terrain[feature["kind"]]]:
                x, y = centre(c)
                self.hovers.append(((wx + (x - TILE / 2) * scale, wy + (y - TILE / 2) * scale, TILE * scale, TILE * scale),
                                    terrain.in_mode(feature, self.mode)["name"], {}, self.about_feature(feature)))
        self.draw_tooltip()

    def about_goal(self):
        """What to show when hovering over a goal: its name, no upgrades, and what to do."""
        return goals.BY_KIND[self.level.goal]["name"], {}, goals.words(self.level, "description", self.mode)

    def feature(self, feature):
        """A path's feature as it is in this run's mode."""
        return feature.get("planes", feature) if self.mode == "P" else terrain.in_mode(feature, self.mode)

    def about_feature(self, feature):
        feature = terrain.in_mode(feature, self.mode)
        if self.mode == "P" and "plane_description" in feature:
            feature = feature | {"description": feature["plane_description"]}
        return describe(feature)

    def enemy_name(self, tank):
        """Which boss or special type it is, or that it is a normal enemy."""
        if tank.final:
            return bosses.name_of(tank.kind, True)
        if tank.extra:
            return phrase("preview.extra_tank")
        kind = bosses.BY_NAME.get(tank.kind) or enemy_types.BY_NAME.get(tank.type)
        return kind["name"] if kind else phrase("general.enemy_tank")

    def killed_by(self):
        """'Destroyed by a Sniper', or nothing."""
        if not self.combat.killer:
            return ""
        tank, weapon = self.combat.killer
        if weapon == "water":
            return phrase("died.sunk")
        weapon_name = phrase(f"died.weapons.{weapon}")
        barrel = weapon in ("barrels", "sea_mines", "fuel_wagons")
        if tank.team == 0:
            return phrase("died.by_barrel" if barrel else "died.by_own" if tank.player else "died.by_friendly", weapon=weapon_name)
        name = self.enemy_name(tank)
        if not tank.kind and not tank.type:           # "an enemy tank", but "a Sniper"
            name = name[:1].lower() + name[1:]
        who = phrase("died.the" if tank.final else "died.an" if name[:1].lower() in "aeiou" else "died.a", name=name)
        return phrase("died.by_enemy_barrel" if barrel else "died.by" if weapon == "bullet" else "died.by_weapon", who=who, weapon=weapon_name)

    def draw_lost(self, title, lines, hint):
        """The overlay after losing a life. The player's tank is on the left and whatever destroyed it on the right, and each
        lists its upgrades when it is hovered over."""
        lines = [part for line in [self.killed_by(), "", *lines] for part in self.wrap(line, self.font, W - 160 - 2 * SIDE)]
        lines += [""] * (5 - len(lines))              # room for the tanks
        top, height = self.overlay(title, lines, hint)
        player, run = self.combat.player, self.run_state
        shown = [(80 + SIDE / 2, player, phrase("preview.your_tank"), {n: k for n, k in run.owned.items() if k})]
        killer = self.combat.killer and self.combat.killer[0]
        if killer and killer is not player:
            name = self.enemy_name(killer) if killer.team else phrase("preview.friendly_tank")
            shown.append((W - 80 - SIDE / 2, killer, name, {n: k for n, k in killer.ups.items() if k}))
        y = top + height / 2 - 14
        for x, tank, name, ups in shown:
            self.style.tank_icon(self.canvas, gfx.look_of(ART, tank), x, y, 3.4, tank.craft, tank.type)
            names, count = self.wrap(name, self.small, SIDE - 16), sum(ups.values())
            for i, line in enumerate(names):
                self.text(line, (x, y + 62 + i * 18), self.small, self.ui["gold"], centred=True)
            self.text(phrase("general.no_upgrades") if not count else phrase("died.one_upgrade" if count == 1 else "died.upgrades", count=count),
                      (x, y + 62 + len(names) * 18), self.small, self.ui["muted"], centred=True)
            self.hovers.append(((x - SIDE / 2, y - 56, SIDE, 120 + len(names) * 18), name, ups, None))
        self.draw_tooltip()

    def about_enemy(self, tank):
        if not tank.kind:
            return describe(enemy_types.BY_NAME[tank.type]) if tank.type else ""
        return phrase("preview.about_boss", hits=CFG["boss_extra_hits"] + math.ceil(tank.full_hull),
                      attack=describe(bosses.BY_NAME[tank.kind])) + (
                          " " + phrase("preview.about_final", effect=bosses.effect(tank.kind)) if tank.final else "")

    def about_achievements(self, earned=()):
        """What each unlocked achievement needs, for a tooltip."""
        return self.list_achievements(self.run_state.unlocked_achievements, earned)

    def list_achievements(self, names, earned=()):
        pay = {a["internal_name"]: a.get("gold", 1) for a in ACHIEVEMENTS}
        return [(phrase("preview.earned_here", name=ACHIEVEMENT_NAMES[n]) if n in earned else
                 phrase("shop.achievement", name=ACHIEVEMENT_NAMES[n], gold=pay[n]), ACHIEVEMENT_TEXT[n]) for n in names]

    def draw_tooltip(self):
        if self.closing is not None:
            return
        scale, ox, oy = self.view
        mx, my = pygame.mouse.get_pos()
        mx, my = (mx - ox) / scale, (my - oy) / scale
        found = next((h for h in self.hovers
                      if h[0][0] <= mx <= h[0][0] + h[0][2] and h[0][1] <= my <= h[0][1] + h[0][3]), None)
        if not found:
            return
        _, name, upgrades, about = found
        if about is None:                 # only the upgrades' names, in as many columns as they need
            self.draw_names(name, [self.label(n, k) for n, k in upgrades.items()] or [phrase("general.no_upgrades")], mx, my)
            return
        entries = []                      # one block of (line, colour) for each upgrade
        if isinstance(about, list):       # headings, each with some text
            entries = [[(heading, self.ui["gold"])] + [(line, WHITE) for line in self.wrap(message, self.small, 420)]
                       for heading, message in about]
        elif about:
            entries.append([(line, MENUS["about"]) for line in self.wrap(about, self.small, 420)])
        for key, count in upgrades.items():
            u = self.upgrade(key)
            told = describe(u | {"description": u.get("enemy_description", u["description"])})       # only enemies are listed here
            heading = u["name"] + (f" x{count}" if count > 1 else "")
            entries.append([(heading, self.ui["gold"])]
                           + [(line, WHITE) for line in self.wrap(told, self.small, 420)])
        entries = entries or [[(phrase("general.no_upgrades"), WHITE)]]
        columns, used = [[]], 0
        for entry in entries:             # start a new column when one is full
            if used + len(entry) > 34 and columns[-1]:
                columns.append([])
                used = 0
            columns[-1] += entry
            used += len(entry)
        width = 24 + 440 * len(columns)
        height = 48 + 17 * max(len(c) for c in columns)
        x, y = self.tooltip_place(width, height, mx, my)
        self.panel((x, y, width, height))
        self.text(name, (x + 16, y + 12), self.title)
        for i, column in enumerate(columns):
            for j, (line, colour) in enumerate(column):
                self.text(line, (x + 16 + i * 440, y + 38 + j * 17), self.small, colour)

    def tooltip_place(self, width, height, mx, my):
        x = max(4, min(W - width - 4, mx + 18))
        if x < mx + 18:                   # no room to the right of the pointer
            x = max(4, mx - width - 18) if mx - width - 18 >= 4 else x
        return x, max(4, min(H - height - 4, my - height // 2))

    def draw_names(self, title, names, mx, my):
        """A small tooltip with a name on each line."""
        columns = [names[i:i + 34] for i in range(0, len(names), 34)]
        widths = [max(self.small.size(self.say(n))[0] for n in column) + 20 for column in columns]
        width, height = max(sum(widths) + 12, self.title.size(self.say(title))[0] + 32), 48 + 17 * len(columns[0])
        x, y = self.tooltip_place(width, height, mx, my)
        self.panel((x, y, width, height))
        self.text(title, (x + 16, y + 12), self.title)
        for i, column in enumerate(columns):
            for j, line in enumerate(column):
                self.text(line, (x + 16 + sum(widths[:i]), y + 38 + j * 17), self.small)

    def wrap(self, message, font, width):
        lines = [""]
        for word in self.say(message).split():
            trial = (lines[-1] + " " + word).strip()
            if lines[-1] and font.size(trial)[0] > width:
                lines.append(word)
            else:
                lines[-1] = trial
        return lines

    def wrap_most(self, message, font, width, most):
        """Wrap a message, but end it with dots if it needs more than `most` lines."""
        lines = self.wrap(message, font, width)
        if len(lines) > most:
            lines = self.wrap(message, font, width - font.size(" ...")[0])[:most]
            lines[-1] += " ..."
        return lines

    def draw_card(self, i, x, y):
        run, offer = self.run_state, self.run_state.offers[i]
        rect = (x, y, 300, 198)
        if run.deposit_due:               # not to be seen yet
            self.panel(rect, self.ui["disabled"], self.ui["muted"])
            self.text("?", (x + 150, y + (52 if i < 3 else 150)), self.big, self.ui["muted"], centred=True)
            return
        if not offer:
            self.panel(rect)
            return
        u = self.upgrade(offer.name)
        colours = [ART["category_colours"][c] for c in cats(u)] or [MENUS["basic_corners"]]
        affordable = run.can_buy(i)
        self.panel(rect, MENUS["sold_card"] if offer.sold else self.ui["card"],
                   self.ui["gold"] if affordable else self.ui["border"])
        # coloured corners; with two categories, one on the left and one on the right
        self.style.corners(self.canvas, rect, colours[0], colours[-1])
        middle = x + 150
        n = run.count(offer.name) + (0 if offer.sold else 1)
        title = self.label(offer.name, n) if repeatable(u) and offer.name != "extra_life" else u["name"]
        self.text(title, (middle, y + 19), self.title, BLACK, centred=True)
        label = " / ".join(CATEGORY_NAMES[c] for c in cats(u)) or phrase("general.basic")
        self.text(label, (middle, y + 39), self.small, MENUS["card_path"], centred=True)
        about = describe(u)
        if offer.sold and offer.name in ("achievements", "more_achievements") and run.unlocked_achievements:
            about = phrase("shop.unlocked", names=", ".join(ACHIEVEMENT_NAMES[n] for n in run.unlocked_achievements))
            self.hovers.append((rect, phrase("general.achievements"), {}, self.about_achievements()))
        elif offer.name in ("achievements", "more_achievements"):
            unlocks = achievement_group(1 if offer.name == "achievements" else n + 1)
            about = phrase("shop.unlocks", names=", ".join(ACHIEVEMENT_NAMES[a] for a in unlocks))
            self.hovers.append((rect, phrase("general.achievements"), {}, self.list_achievements(unlocks)))
        for j, line in enumerate(self.wrap(about, self.body, 276)[:7]):
            self.text(line, (middle, y + 60 + j * 19), self.body, BLACK, centred=True)
        status = phrase("shop.bought") if offer.sold else gold_amount(run.price(offer.name))
        if not offer.sold and not affordable:
            status = phrase("shop.need_gold" if run.gold < run.price(offer.name) else "shop.locked", cost=f"{run.price(offer.name):g}")
        self.text(status, (middle, y + 184), self.title, BLACK, centred=True)
        if affordable:
            self.buttons.append((rect, lambda i=i: run.buy(i)))

    def draw_shop(self):
        run = self.run_state
        self.header(phrase("shop.title"))
        self.button((W - 140, 4, 100, 28), phrase("shop.to_preview"), self.check_preview, font=self.small)
        for i in range(6):
            self.draw_card(i, 14 + (i % 3) * 314, 38 + (i // 3) * 208)
        if run.deposit_due:
            self.draw_deposit()
        can_sell = run.count("barter")
        title = phrase("shop.held" if run.holding else "shop.your_upgrades")
        self.text(title + (" " + phrase("shop.sell", gold=f"{limit('barter'):g}") if can_sell else ""), (14, 458), colour=self.ui["muted"])
        fixes = []                       # each click restores one
        for name, label in (("tank_armor", "armor"), ("friendly", "friendly")):        # as named in text.json
            if run.restorable(name):
                fixes.append((label, run.restore_cost(name), run.restorable(name),
                              lambda name=name: run.restore(name), run.can_restore(name)))
        if run.hull_lost:
            fixes.append(("carriage" if self.mode == "R" else "hull", run.repair_cost, math.ceil(run.hull_lost), run.repair, run.can_repair()))
        x, width = 306, 238 if len(fixes) < 3 else 156
        for label, cost, lost, action, able in fixes:
            kind = "shop.repair" if len(fixes) < 3 else "shop.repair_short"
            label = phrase(kind, name=phrase(f"{kind}_names.{label}"), cost=f"{cost:g}", lost=lost)
            self.button((x, 453, width, 24), label, action, able, font=self.small)
            x += width + 6
        owned = [(n, k) for n, k in run.owned.items() if k]
        if run.lost_armor:
            owned.append((None, run.lost_armor))        # destroyed, but it still counts for some things
        pages = max(1, math.ceil(len(owned) / OWNED_PER_PAGE))
        self.owned_page = min(self.owned_page, pages - 1)      # selling can empty the last page
        if pages > 1:
            following_page = (self.owned_page + 1) % pages
            self.button((W - 164, 453, 150, 24), phrase("general.more_pages", page=self.owned_page + 1, pages=pages),
                        lambda: setattr(self, "owned_page", following_page), font=self.small)
        first = self.owned_page * OWNED_PER_PAGE
        for j, (name, k) in enumerate(owned[first:first + OWNED_PER_PAGE]):
            x, y, w, h = rect = (14 + (j % 3) * 314, 484 + (j // 3) * 26, 304, 22)
            if not name:
                label = phrase("shop.destroyed", name=self.label("tank_armor", k))
                self.canvas.fill(self.ui["disabled"], rect)
                self.text(label, (x + 8, y + (h - self.small.size(label)[1]) / 2), self.small, self.ui["muted"])
                self.hovers.append((rect, label, {}, phrase("shop.about_destroyed")))
                continue
            sellable = run.can_sell(name)
            self.canvas.fill(self.ui["button"] if sellable else self.ui["panel"], rect)
            label = self.label(name, k)
            self.text(label, (x + 8, y + (h - self.small.size(label)[1]) / 2), self.small)
            if sellable:
                self.buttons.append((rect, lambda name=name: run.sell(name)))
            if name in ("achievements", "more_achievements") and run.unlocked_achievements:
                self.hovers.append((rect, phrase("general.achievements"), {}, self.about_achievements()))
            self.hovers.append((rect, label, {}, describe(self.upgrade(name))))
        rmb = {name: phrase(f"shop.rmb_choices.{name}") for name in run.rmb_options()}
        if run.element == "fire" and run.count("flamethrower"):        # instead of bombs
            rmb["bomb"] = phrase("shop.rmb_choices.flame")
        shift = {name: self.upgrade(name)["name"] for name in run.shift_options()}
        element = {name: phrase(f"shop.elements.{name}") for name in run.element_options()}
        row = []                         # (label, its longest wording, action, enabled), from the left
        if run.count("re_roll"):
            row.append((phrase("shop.reroll", cost=f"{run.reroll_cost():g}"),) * 2 + (run.reroll, run.gold >= run.reroll_cost() and not run.deposit_due))
        hold, holding = phrase("shop.hold"), phrase("shop.holding")
        row.append((holding if run.holding else hold, max(hold, holding, key=lambda s: self.font.size(s)[0]), run.hold, not run.held and not run.deposit_due))
        hold_at = len(row) - 1
        crowded = len(row) == 2 and min(len(rmb), len(shift), len(element)) > 1        # leave "Bullet:" out to fit them all
        for setting, names in (("rmb", rmb), ("shift", shift), ("element", element)):
            options, start = list(names), phrase(f"shop.choices.{setting}") + ": "
            if crowded and setting == "element":
                start = ""
            if len(options) > 1:         # a button that steps through what a key or bullet can do
                chosen = getattr(run, setting)
                following = options[(options.index(chosen) + 1) % len(options)]
                longest = max(names.values(), key=lambda s: self.font.size(self.say(s))[0])
                row.append((start + names[chosen], start + longest,
                            lambda setting=setting, following=following: setattr(run, setting, following), True))
        fight = phrase("general.to_combat")
        widths = [self.font.size(self.say(longest))[0] for _, longest, _, _ in row] + [self.font.size(fight)[0]]
        spare = min(32, (W - 28 - 8 * len(row) - sum(widths)) / len(widths))         # the same room around every label
        x = 14
        for i, (label, _, action, able) in enumerate(row):
            rect = (x, H - 46, widths[i] + spare, 36)
            self.button(rect, label, action, able)
            if i == hold_at:
                self.hovers.append((rect, hold, {}, phrase("shop.about_hold")))
            x += rect[2] + 8
        width = min(136, W - 14 - x)
        self.button((W - 14 - width, H - 46, width, 36), fight, self.start)
        self.draw_tooltip()

    def draw_deposit(self):
        """Challenge E: over the hidden cards."""
        run, cost = self.run_state, gold_amount(self.run_state.deposit_due)
        self.panel((170, 142, W - 340, 206), border=self.ui["gold"])
        self.text(phrase("shop.deposit_title"), (W / 2, 172), self.title, self.ui["gold"], centred=True, shadow=True)
        for i, line in enumerate(self.wrap(phrase("shop.about_deposit", cost=cost), self.body, W - 390)[:4]):
            self.text(line, (W / 2, 204 + i * 21), self.body, centred=True)
        able = run.gold >= run.deposit_due
        self.button((W / 2 - 130, 292, 260, 42), phrase("shop.pay_deposit" if able else "shop.need_deposit", cost=cost), run.pay_deposit, able)

    def overlay(self, title, lines, hint):
        self.canvas.dim(BLACK, 150)
        height = 190 + len(lines) * 26
        top = max(40, (H - height) // 2)
        self.panel((80, top, W - 160, height))
        self.corner = W - 120, top + 12
        self.text(title, (W / 2, top + 55), self.big, self.ui["gold"], centred=True, shadow=True)
        for i, line in enumerate(lines):
            self.text(line, (W / 2, top + 112 + i * 26), centred=True)
        self.text(hint, (W / 2, top + height - 40), centred=True, colour=self.ui["muted"])
        return top, height

    def draw_pages(self, count, per_page):
        """Previous and Next, only when everything does not fit on one page."""
        pages = (count - 1) // per_page + 1
        if pages > 1:
            self.button((W / 2 - 200, H - 58, 110, 36), phrase("general.newer"), lambda: self.turn_page(-1), self.page > 0)
            self.text(f"{self.page + 1} / {pages}", (W / 2, H - 40), centred=True)
            self.button((W / 2 + 90, H - 58, 110, 36), phrase("general.older"), lambda: self.turn_page(1), self.page < pages - 1)

    def turn_page(self, step):
        self.page += step

    def draw_menu(self):
        ui = self.ui
        self.text(phrase("general.title"), (W / 2, 84), self.big, ui["gold"], centred=True, shadow=True)
        self.button((80, 130, 800, 62), phrase("general.new_run"), self.open_choose, font=self.title)
        for i, (name, action) in enumerate((("past_saves", self.open_past), ("tutorial", self.start_tutorial),
                                            ("controls", lambda: self.open_screen("controls")),
                                            ("options", lambda: self.open_screen("options")), ("mastery", self.open_mastery))):
            self.button((80 + i * 162, 204, 152, 48), phrase(f"general.{name}"), action)
        # for i, style in enumerate(self.styles):         # a switch between the two looks
        #     rect, chosen = (700 + i * 90, 18, 90, 34), style is self.style
        #     self.panel(rect, ui["button"] if chosen else ui["disabled"], WHITE if chosen else ui["muted"])
        #     self.text(phrase(f"menu.looks.{style.name}"), (rect[0] + 45, 35), self.body, WHITE if chosen else ui["muted"], centred=True, shadow=chosen)
        #     self.buttons.append((rect, lambda style=style: self.choose_style(style)))
        self.text(phrase("menu.saved_runs"), (80, 270), self.title, ui["muted"])
        if not self.saved:
            self.text(phrase("menu.no_saves"), (W / 2, 350), centred=True, colour=ui["muted"])
        first = self.page * SAVES_PER_PAGE
        for i, (name, save) in enumerate(self.saved[first:first + SAVES_PER_PAGE]):
            y = 298 + i * 68
            self.panel((80, y, W - 160, 58))
            if save:
                run = save.run
                self.text(when(save.started), (98, y + 11), self.title)
                if save.map.finals_beaten():
                    self.draw_crown(98 + self.title.size(when(save.started))[0] + 26, y + 27, 22)
                line = phrase("menu.save_line", lives=run.lives, gold=f"{run.gold:g}", levels=run.levels_completed)
                named = run_name(run.mode, run.challenge)
                self.text((named + "   " if named else "") + line, (98, y + 34), self.small, ui["muted"])
                self.button((W - 312, y + 12, 104, 34), phrase("menu.load"), lambda name=name: self.load_run(name))
            else:
                self.text(name, (98, y + 11), self.title)
                self.text(phrase("menu.unreadable"), (98, y + 34), self.small, MENUS["warning"])
            self.button((W - 200, y + 12, 104, 34), phrase("general.delete"), lambda name=name: self.ask_delete(name))
        self.draw_pages(len(self.saved), SAVES_PER_PAGE)
        self.draw_confirm()

    def draw_past(self):
        ui = self.ui
        self.text(phrase("general.past_saves"), (W / 2, 60), self.big, ui["gold"], centred=True, shadow=True)
        if not self.past:
            self.text(phrase("past.empty"), (W / 2, 300), centred=True, colour=ui["muted"])
        first = self.page * PAST_PER_PAGE
        for i, (name, past) in enumerate(self.past[first:first + PAST_PER_PAGE]):
            rect = (24 + (i % 3) * 308, 116 + (i // 3) * 176, 296, 160)
            won = past and past.finals
            self.panel(rect, border=ui["gold"] if won else None)
            x, y = rect[0] + 148, rect[1]
            if past:
                self.text(when(past.started), (x, y + 32), self.title, ui["gold"], centred=True)
                self.text(phrase("general.levels_beaten", levels=past.levels), (x, y + 74), centred=True)
                self.text(phrase("past.highest", position=self.highest(past)), (x, y + 102), centred=True)
                mode = run_name(past.mode, past.challenge)
                if won:
                    label = phrase("past.victory_in", mode=mode) if mode else phrase("past.victory")
                    self.text(label, (x + 16, y + 130), centred=True, colour=ui["gold"])
                    self.draw_crown(x + 16 - self.font.size(label)[0] / 2 - 22, y + 137, 22)
                elif mode:
                    self.text(mode, (x, y + 130), centred=True, colour=ui["muted"])
                self.buttons.append((rect, lambda past=past: self.show_past(past)))
            else:
                self.text(name, (x, y + 32), self.small, centred=True)
                self.text(phrase("past.unreadable"), (x, y + 74), self.small, MENUS["warning"], centred=True)
                self.button((x - 60, y + 100, 120, 34), phrase("general.delete"), lambda name=name: self.ask_delete(name, True))
        self.button((24, H - 58, 130, 36), phrase("general.back"), self.open_menu)
        self.button((W - 154, H - 58, 130, 36), phrase("records.title"), lambda: setattr(self, "state", "records"))
        self.draw_pages(len(self.past), PAST_PER_PAGE)
        self.draw_confirm()

    def draw_records(self):
        """A row for each mode that is unlocked, or has a record."""
        ui = self.ui
        self.text(phrase("records.title"), (W / 2, 60), self.big, ui["gold"], centred=True, shadow=True)
        columns = {kind: 370 + i * 210 for i, kind in enumerate(KINDS)}
        for kind, x in columns.items():
            self.text(phrase(f"records.kinds.{kind}"), (x, 134), self.body, ui["muted"], centred=True)
        shown = [m for m in MODES if self.unlocks.has(m) or self.records.best[m]]
        for i, mode in enumerate(shown):
            y = 158 + i * 96
            self.panel((60, y, W - 120, 84))
            self.text(MODE_NAMES[mode], (90, y + 42 - self.title.size(MODE_NAMES[mode])[1] / 2), self.title, ui["gold"])
            for kind, x in columns.items():
                value, letter = self.records.best[mode].get(kind, (None, challenges.FIRST))
                harder = letter != challenges.FIRST
                self.text(phrase("records.nothing") if value is None else self.record_value(kind, value), (x, y + (32 if harder else 42)),
                          centred=True, colour=ui["muted"] if value is None else WHITE)
                if harder:
                    self.text(phrase("challenge.name", letter=letter), (x, y + 58), self.small, ui["muted"], centred=True)
        for i, line in enumerate([phrase("records.about")] + [phrase("records.test_keys")] * bool(CFG["debug_keys"])):
            self.text(line, (W / 2, 564 + i * 22), self.small, ui["muted"], centred=True)
        self.button((24, H - 58, 130, 36), phrase("general.back"), self.open_past_again)

    def record_line(self, values):
        """'New record! Position 9, 62G', or nothing."""
        found = [self.record_value(kind, values[kind]) for kind in self.new_records]
        return [phrase("records.beaten" if len(found) == 1 else "records.several", records=", ".join(found))] if found else []

    def highest(self, past):
        return phrase("general.none") if past.highest is None else past.highest

    def draw_past_detail(self):
        past, ui = self.past_shown, self.ui
        self.text(when(past.started), (W / 2, 60), self.title, ui["gold"], centred=True, shadow=True)
        challenged = past.challenge != challenges.FIRST
        for line in self.record_line({"position": past.highest, "gold": past.gold}):
            self.text(line, (W / 2, 84), self.small, ui["gold"], centred=True)
        extra = 31 * (bool(past.finals) + challenged)      # one more line for each
        if past.finals:
            self.draw_crown(W / 2 - self.title.size(when(past.started))[0] / 2 - 34, 68, 30)
        self.panel((60, 96, W - 120, 190 + extra), border=ui["gold"] if past.finals else None)
        facts = (("levels", past.levels), ("gold", gold_amount(past.gold)), ("tanks", past.tanks), ("bosses", past.bosses),
                 ("highest", self.highest(past)))
        if past.finals:
            facts += (("finals", self.say(self.final_names(past.finals))),)
        if challenged:
            facts += (("challenge", past.challenge),)
        for i, (label, value) in enumerate(facts):
            y = 118 + i * 31
            self.text(phrase(f"past.facts.{label}"), (90, y), colour=ui["muted"])
            self.text(str(value), (W - 90 - self.font.size(str(value))[0], y))
        self.panel((60, 306 + extra, W - 120, 336 - extra))
        self.text(phrase("general.upgrades"), (90, 326 + extra), self.title, ui["gold"])
        labels = [self.label(n, k) for n, k in past.upgrades.items()] or [phrase("past.no_upgrades")]
        gap = min(17, (280 - extra) / math.ceil(len(labels) / 3))      # closer together if there are a lot
        for i, label in enumerate(labels):
            self.text(label, (90 + i % 3 * 268, 356 + extra + i // 3 * gap), self.small)
        self.button((60, H - 58, 130, 36), phrase("general.back"), self.open_past_again)

    def final_names(self, kinds):
        """'Iron Ram', 'Iron Ram, Mine King', or 'Iron Ram +2' for more."""
        names = [bosses.name_of(kind, True) for kind in kinds if kind in bosses.FINALS["bosses"]]
        if not names:                     # since taken out of finals.json
            return str(len(kinds))
        return ", ".join(names) if len(names) < 3 else f"{names[0]} +{len(names) - 1}"

    def open_past_again(self):
        self.state = "past"

    def draw_confirm(self):
        if not self.confirm:
            return
        self.ask(phrase("delete.question"), [self.confirm[0], phrase("delete.warning")],
                 (phrase("general.delete"), self.delete_confirmed),
                 (phrase("delete.keep"), lambda: setattr(self, "confirm", None)))

    def ask(self, question, lines, yes, no):
        """A question over the top of a screen. `lines` is two lines of text, and `yes` and `no` are (label, action)."""
        self.buttons = []                 # nothing behind the question can be clicked
        self.overlay(question, lines, "")
        top = (H - 242) // 2
        for x, (label, action) in ((W / 2 - 170, yes), (W / 2 + 10, no)):
            self.button((x, top + 180, 160, 40), label, action)

    def backdrop(self):
        """The background, tinted towards the level's path wherever a level is being shown."""
        colour = self.ui["background"]
        if self.state in MENU_STATES or self.state == "map":
            return colour
        looks = terrain.themes(self.level.categories, self.mode)
        for theme in looks:
            colour = mix(colour, theme["border"], theme["tint"] / len(looks))
        return colour

    def unlock_hint(self):
        """The last lines of the You Lose screen, until there is nothing left to unlock."""
        if self.unlocked_now:
            return ["", *self.unlocked_lines()]
        following = challenges.after(self.run_state.challenge)
        if self.unlocks.has("R") and self.unlocks.has("S") and following and following not in self.unlocks.challenges(self.run_state.mode):
            return ["", phrase("challenge.hint", position=bosses.FINALS["position"], letter=following)]
        craft = next((m for m, after in UNLOCKS.items() if not self.unlocks.has(after)), None)
        if not craft or (craft == "T" and self.run_state.mode != "T"):       # "tank" is reworded in the other modes
            return [] if self.unlocks.has("R") else ["", phrase("unlock.hint", how=self.final_how())]
        lines = ["", phrase("unlock.hint", how=phrase("unlock.how", craft=CRAFT_NAMES[craft]))]
        if self.run_state.mode == craft:
            found = ", ".join(CATEGORY_NAMES[c] for c in self.bossed) or phrase("unlock.none_yet")
            lines.append(phrase("unlock.bosses_beaten", paths=found))
        return lines

    def unlocked_lines(self):
        names = [MODE_NAMES[m] for m in self.unlocked_now]
        names += [phrase("challenge.name", letter=self.challenge_now)] if self.challenge_now else []
        return [*(phrase("unlock.unlocked", mode=name) for name in names), phrase("unlock.try_it")]

    def final_how(self):
        return phrase("unlock.final_how", position=bosses.FINALS["position"])

    def draw_options(self):
        ui, options = self.ui, self.options
        self.text(phrase("general.options"), (W / 2, 80), self.big, ui["gold"], centred=True, shadow=True)
        planes = self.unlocks.planes or self.mode == "P"
        self.panel((180, 150, W - 360, 402 + 72 * planes))
        for i, (label, name) in enumerate(((phrase("options.music_volume"), "music"), (phrase("options.sound_volume"), "sound"))):
            y, value = 180 + i * 72, getattr(options, name)
            self.text(label, (214, y + 12))
            self.button((520, y, 46, 42), "-", lambda name=name: self.change_volume(name, -1), value > 0)
            self.text(f"{round(value * 100)}%", (618, y + 21), centred=True)
            self.button((670, y, 46, 42), "+", lambda name=name: self.change_volume(name, 1), value < 1)
        for i, (label, on, action) in enumerate(((phrase("options.music"), self.audio.music_on, self.toggle_music),
                                                 (phrase("options.screen_shake"), options.shake, self.toggle_shake),
                                                 (phrase("options.fullscreen"), self.fullscreen, self.toggle_fullscreen))):
            y = 324 + i * 72
            self.text(label, (214, y + 12))
            self.button((520, y, 196, 42), phrase("options.on" if on else "options.off"), action)
        if planes:
            chosen = PLANES["controls"][options.plane_controls]
            self.text(phrase("options.plane_controls"), (214, 552))
            self.text(chosen["hint"], (214, 592), self.small, ui["muted"])
            self.button((520, 540, 196, 42), chosen["name"], self.change_plane_controls)
        self.button((180, 576 + 72 * planes, 130, 40), phrase("general.back"), self.leave_screen)

    def draw_controls(self):
        ui, y = self.ui, 92
        self.text(phrase("general.controls"), (W / 2, 50), self.big, ui["gold"], centred=True, shadow=True)
        self.panel((80, y, W - 160, 546))
        y += 8
        for table in ("combat", "map", "anywhere"):
            shown = rows(f"controls.{table}")
            self.text(phrase(f"controls.{table}_title"), (106, y), self.title, ui["gold"])
            y += 28
            if table == "combat":
                flying = rows(f"controls.planes_{self.options.plane_controls}")
                move = {"move": shown.pop("move")} if "move" in shown else {}
                if self.mode == "P":
                    move = flying
                elif self.mode == "S":           # what is different for ships
                    shown |= rows("controls.combat_in_ships")
                elif self.mode == "R":
                    shown |= rows("controls.combat_in_trains")
                    shown.pop("push", None)
                    move = rows("controls.trains")
                elif self.unlocks.planes and self.back != "paused":
                    move |= flying
                shown = move | shown
            for action, key in shown.values():
                self.text(action, (126, y), self.body)
                self.text(key, (W - 106 - self.body.size(key)[0], y), self.body, ui["gold"])
                y += 25
            y += 4
        self.button((80, H - 62, 130, 40), phrase("general.back"), self.leave_screen)

    def draw_mastery(self):
        ui, mastery = self.ui, self.mastery
        modes = self.mastery_modes()
        self.text(phrase("general.mastery"), (W / 2 if len(modes) == 1 else 170, 32), self.big, ui["gold"], centred=True, shadow=True)
        for i, mode in enumerate(modes if len(modes) > 1 else ()):       # each mode has its own
            x = 908 - (len(modes) - i) * 154 + 12
            self.button((x, 12, 142, 36), MODE_NAMES[mode], lambda mode=mode: self.open_mastery(self.mastery_tab, mode), font=self.body)
            if mode == self.mastery_mode:
                self.canvas.fill(ui["gold"], (x + 12, 52, 118, 3))
        letters = self.mastery_challenges()
        if len(letters) == 1:
            self.text(phrase("mastery.about", craft=CRAFT_NAMES[self.mastery_mode]), (W / 2, 70), self.small, ui["muted"], centred=True)
        else:                             # each Challenge Level has its own too
            self.text(phrase("mastery.challenge"), (24, 64), self.body, ui["muted"])
            for i, letter in enumerate(letters):
                chosen = letter == self.mastery_challenge
                rect = (160 + i * 42, 60, 36, 24)
                self.panel(rect, ui["button"] if chosen else ui["disabled"], ui["gold"] if chosen else ui["muted"])
                self.text(letter, (rect[0] + 18, 72), self.body, WHITE if chosen else ui["muted"], centred=True, shadow=chosen)
                self.buttons.append((rect, lambda letter=letter: self.open_mastery(self.mastery_tab, challenge=letter)))
            if self.convert_targets():
                label = phrase("mastery.stop_converting" if self.converting else "mastery.convert")
                self.button((746, 59, 190, 25), label, self.start_converting, font=self.small)
        tabs = [("all", phrase("mastery.all"))] + [(c, f"{name} {mastery.points(c)}") for c, name in CATEGORY_NAMES.items()]
        for i, (tab, label) in enumerate(tabs + [("yours", phrase("mastery.yours", count=len(mastery.bought)))]):
            x = 24 + i * 154
            self.button((x, 88, 142, 36), label, lambda tab=tab: self.open_mastery(tab), font=self.body)
            if tab in CATEGORY_NAMES:     # the colour of what it pays for
                self.canvas.fill(ART["category_colours"][tab], (x + 12, 128, 116, 5))
            if tab == self.mastery_tab:
                self.canvas.fill(ui["gold"], (x + 12, 135, 116, 3))
        names = self.mastery_list()
        pages = max(1, math.ceil(len(names) / MASTERY_PER_PAGE))
        self.page = min(self.page, pages - 1)          # refunding can empty the last page
        for i, name in enumerate(names[self.page * MASTERY_PER_PAGE:][:MASTERY_PER_PAGE]):
            u, n = self.upgrade(name), mastery.count(name)
            rect = (24 + i % 2 * 310, 148 + i // 2 * 31, 304, 27)
            self.canvas.fill(ui["button"] if mastery.can_buy(name, mastery.split(name)) else ui["panel"], rect)
            for j, c in enumerate(cats(u)):
                self.canvas.fill(ART["category_colours"][c], (rect[0] + j * 6, rect[1], 6, 27))
            if name == self.mastery_pick:
                self.canvas.fill(ui["gold"], (rect[0], rect[1] + 25, 304, 3))
            paid = self.mastery_paid if name == self.mastery_pick else mastery.split(name)
            colour = ui["gold"] if n else WHITE if requirements_met(u, mastery.owned) else ui["muted"]
            y = rect[1] + (27 - self.small.size(u["name"])[1]) / 2
            self.text(u["name"] + (f" x{n}" if n > 1 else ""), (rect[0] + 17, y), self.small, colour)
            parts = [] if n >= most_copies(u) else [(str(mastery.cost(name)), None)]
            if parts and paid and len(paid) > 1:         # each part underlined in the colour of the points that pay for it
                parts = [(str(paid[c]), ART["category_colours"][c]) for c in paid]
                parts.insert(1, ("+", None))
            x = rect[0] + 302 - sum(self.small.size(part)[0] + 3 for part, _ in parts)
            if len(parts) > 1 and x < rect[0] + 23 + self.small.size(u["name"])[0]:      # a long name leaves no room for the split
                parts = [(str(mastery.cost(name)), None)]
                x = rect[0] + 299 - self.small.size(parts[0][0])[0]
            for part, line in parts:
                self.text(part, (x, y), self.small, colour)
                if line:
                    self.canvas.fill(line, (x - 1, rect[1] + 21, self.small.size(part)[0] + 1, 3))
                x += self.small.size(part)[0] + 3
            self.buttons.append((rect, lambda name=name: self.pick_mastery(name)))
        if not names:
            self.text(phrase("mastery.nothing_bought"), (322, 300), centred=True, colour=ui["muted"])
        if pages > 1:
            self.button((488, 598, 150, 36), phrase("general.more_pages", page=self.page + 1, pages=pages),
                        lambda: self.turn_page(1 - pages if self.page + 1 == pages else 1))
        (self.draw_convert if self.converting else self.draw_mastery_pick)((648, 148, 288, 486))
        self.button((24, H - 62, 130, 40), phrase("general.back"), self.open_menu)
        note = phrase("general.could_not_save" if self.masteries.save_failed else "mastery.run_in_progress")
        self.text(note, (174, H - 50), self.small, MENUS["warning"] if self.masteries.save_failed else ui["muted"])

    def draw_convert(self, rect):
        """Swap one point of every path for one of any path, on the Challenge Level before or after this one."""
        ui, (x, y, w, h), here, there = self.ui, rect, self.mastery_challenge, self.converting
        middle, times = x + w / 2, self.masteries.conversions(self.mastery_mode, here)
        self.panel(rect, border=ui["gold"])
        self.text(phrase("mastery.convert_title"), (middle, y + 28), self.title, ui["gold"], centred=True)
        about = phrase("mastery.about_convert", cost=challenges.CONFIG["convert_cost"], here=here, there=there)
        lines = self.wrap(about, self.body, w - 36)
        for i, line in enumerate(lines[:7]):
            self.text(line, (middle, y + 56 + i * 19), self.body, centred=True)
        targets = self.convert_targets()
        for i, letter in enumerate(targets):
            left = middle - len(targets) * 66 + i * 132 + 4
            self.button((left, y + 200, 124, 32), phrase("mastery.convert_to", letter=letter), lambda letter=letter: setattr(self, "converting", letter),
                        font=self.body)
            if letter == there:
                self.canvas.fill(ui["gold"], (left + 10, y + 236, 104, 3))
        for i, (c, name) in enumerate(CATEGORY_NAMES.items()):
            row, have = y + 250 + i * 44, self.masteries[mastery_key(self.mastery_mode, there)].points(c)
            self.button((x + 16, row, w - 32, 36), phrase("mastery.convert_get", path=name, have=have, letter=there),
                        lambda c=c: self.convert_mastery(c), times > 0, font=self.body)
            self.canvas.fill(ART["category_colours"][c], (x + 16, row + 36, w - 32, 3))
        message = phrase("mastery.convert_times", count=times) if times else phrase("mastery.convert_none", cost=challenges.CONFIG["convert_cost"])
        for i, line in enumerate(self.wrap(message, self.small, w - 30)[:2]):
            self.text(line, (middle, y + h - 44 + i * 17), self.small, ui["muted"] if times else MENUS["warning"], centred=True)

    def draw_mastery_pick(self, rect):
        """The chosen upgrade: what it does, how to pay for it, and a refund."""
        name, mastery, ui = self.mastery_pick, self.mastery, self.ui
        self.panel(rect)
        if not name:
            return
        u, n, (x, y, w, h) = self.upgrade(name), mastery.count(name), rect
        middle, colours = x + w / 2, ART["category_colours"]
        self.style.corners(self.canvas, rect, colours[cats(u)[0]], colours[cats(u)[-1]])
        full = n >= most_copies(u)
        self.text(self.label(name, min(n + 1, most_copies(u))) if repeatable(u) and name != "extra_life" else u["name"],
                  (middle, y + 34), self.title, ui["gold"], centred=True)
        self.text(theme_name(cats(u)), (middle, y + 56), self.small, ui["muted"], centred=True)
        for i, line in enumerate(self.wrap(describe(u), self.body, w - 40)[:8]):
            self.text(line, (middle, y + 84 + i * 19), self.body, centred=True)
        notes = []
        if u["requires"]:
            notes.append(phrase("mastery.needs", names=", ".join(self.upgrade(BY_ID[i]["internal_name"])["name"] for i in u["requires"])))
        needed = mastery.needed_by(name)
        if needed:
            notes.append(phrase("mastery.refund_first", names=", ".join(self.upgrade(k)["name"] for k in needed)))
        elif n:
            points = ", ".join(f"{k} {CATEGORY_NAMES[c]}" for c, k in mastery.refund_value(name).items())
            notes.append(phrase("mastery.refund_gives", points=points))
        lines = [line for note in notes for line in self.wrap(note, self.small, w - 40)]
        for i, line in enumerate(lines[:5]):
            self.text(line, (middle, y + 250 + i * 17), self.small, ui["muted"], centred=True)
        paid, cost = self.mastery_paid, mastery.cost(name)
        if not full:
            for i, c in enumerate(cats(u)):
                row = y + 340 + i * 34
                self.text(CATEGORY_NAMES[c], (x + 24, row + 5), self.body)
                if paid and len(paid) > 1:           # choose how much to pay from each
                    for step, left, sign in ((-1, x + 140, "-"), (1, x + 232, "+")):
                        other = mastery.shift(name, paid, c, step)
                        self.button((left, row, 36, 28), sign, lambda other=other: setattr(self, "mastery_paid", other), bool(other))
                self.text(str(paid[c]) if paid else phrase("mastery.have", points=mastery.points(c)), (x + 204, row + 14), self.body, centred=True)
        ready = mastery.can_buy(name, paid)
        label = phrase("mastery.max") if full else phrase("mastery.buy", cost=cost)
        self.button((x + 12, y + h - 58, 126, 40), label, self.buy_mastery, ready, font=self.body)
        refund = phrase("mastery.refund", points=sum(mastery.refund_value(name).values())) if n else phrase("mastery.nothing_to_refund")
        self.button((x + w - 138, y + h - 58, 126, 40), refund,
                    self.refund_mastery, bool(n) and not needed, font=self.body)
        if not full and not ready:
            self.text(phrase("mastery.not_enough" if available(u, mastery.owned) else "mastery.needs_upgrade"),
                      (middle, y + h - 70), self.small, MENUS["warning"], centred=True)

    def draw_learned(self):
        """The last page of the tutorial."""
        ui, y = self.ui, 160
        self.text(phrase("tutorial.notes_title"), (W / 2, 80), self.big, ui["gold"], centred=True, shadow=True)
        self.panel((80, 140, W - 160, 440))
        for note in entry("tutorial.notes") or ():
            for line in self.wrap(note, self.body, W - 240):
                self.text(line, (120, y), self.body)
                y += 22
            y += 8
        self.button((W / 2 - 250, 610, 240, 48), phrase("general.new_run"), self.open_choose)
        self.button((W / 2 + 10, 610, 240, 48), phrase("general.menu"), self.open_menu)

    def draw_choose(self):
        """A card for each mode. A locked one says how to unlock it, but not what it is."""
        ui = self.ui
        self.text(phrase("choose.title"), (W / 2, 110), self.big, ui["gold"], centred=True, shadow=True)
        for i, mode in enumerate(MODES):
            x, y, has = 24 + i * 230, 180, self.unlocks.has(mode)
            rect, middle = (x, y, 222, 390), x + 111
            self.panel(rect, ui["panel"] if has else ui["disabled"], WHITE if has else ui["muted"])
            for j, look in enumerate((ART["player"], ART["enemy_colours"][0]) if has else ()):
                self.style.tank_icon(self.canvas, look, middle - 46 + j * 92, y + 90, 3.4, PICTURES[mode])
            if not has:
                self.text("?", (middle, y + 90), self.big, centred=True, shadow=True)
            self.text(MODE_NAMES[mode] if has else phrase("choose.locked"), (middle, y + 180), self.title, ui["gold"] if has else WHITE,
                      centred=True, shadow=True)
            # which run to do it in is a secret too, until that mode is unlocked
            before = next((m for m, after in UNLOCKS.items() if after == mode), "T")
            hint = phrase("unlock.how", craft=CRAFT_NAMES[before] if self.unlocks.has(before) else phrase("unlock.secret_craft"))
            hint = self.final_how() if mode == "R" else hint
            for j, line in enumerate(self.wrap(ABOUT[mode] if has else hint, self.body, 200)):
                self.text(line, (middle, y + 212 + j * 20), self.body, centred=True)
            if has:
                found = self.unlocks.challenges(mode)
                self.text(phrase("choose.challenges", count=len(found), total=len(challenges.LETTERS)), (middle, y + 334), self.small, ui["muted"], centred=True)
                self.text(phrase("choose.click_or_press", key=i + 1), (middle, y + 362), self.small, ui["muted"], centred=True)
                self.buttons.append((rect, lambda mode=mode: self.open_challenge(mode)))
            elif CRAFT[mode]["unlock_button"]:
                self.button((middle - 90, y + 330, 180, 42), phrase("choose.unlock_now"), lambda mode=mode: self.unlocks.unlock(mode))
        self.button((40, H - 72, 130, 40), phrase("general.back"), self.open_menu)

    def draw_challenge(self):
        """A row for each Challenge Level. A locked one says how to unlock it, but not what it changes."""
        ui, mode, found = self.ui, self.chosen_mode, self.unlocks.challenges(self.chosen_mode)
        self.text(phrase("challenge.title"), (W / 2, 50), self.big, ui["gold"], centred=True, shadow=True)
        self.text(MODE_NAMES[mode] + "  -  " + phrase("challenge.about", count=len(challenges.LEVELS)), (W / 2, 88), self.small, ui["muted"], centred=True)
        height = min(86, 540 // len(challenges.LEVELS))
        for i, level in enumerate(challenges.LEVELS):
            letter, has = level["letter"], level["letter"] in found
            rect = x, y, w, h = 60, 108 + i * height, W - 120, height - 8
            self.panel(rect, ui["panel"] if has else ui["disabled"], WHITE if has else ui["muted"])
            self.text(letter, (x + 46, y + h / 2), self.big, ui["gold"] if has else ui["muted"], centred=True, shadow=True)
            message = describe(level) if has else phrase("challenge.locked", position=bosses.FINALS["position"], letter=challenges.LETTERS[i - 1])
            lines = self.wrap(message, self.body, 540)[:3]
            for j, line in enumerate(lines):
                self.text(line, (x + 96, y + h / 2 - len(lines) * 10.5 + j * 21), self.body, WHITE if has else ui["muted"])
            if self.unlocks.has_beaten(mode, letter):
                self.draw_crown(x + w - 172, y + h / 2 + 8, 26)
            if has:
                bought = len(self.masteries[mastery_key(mode, letter)].bought)
                self.text(phrase("choose.mastery_upgrades", count=bought), (x + w - 78, y + h / 2), self.small, ui["muted"], centred=True)
                self.buttons.append((rect, lambda letter=letter: self.new_run(mode, letter)))
        self.button((40, H - 60, 130, 40), phrase("general.back"), self.open_choose)

    def reward_lines(self, wrap):
        """What beating a level earned. `wrap` splits the list of achievements into lines."""
        lines = [phrase("won.reward", name=label, gold=gold_amount(value)) for label, value in self.rows] or [phrase("won.no_rewards")]
        if self.new_achievements:
            lines += wrap(", ".join(ACHIEVEMENT_NAMES[n] for n in self.new_achievements))
        if self.mastered:
            points = ", ".join(f"+{CFG['mastery_per_boss']} {CATEGORY_NAMES[c]}" for c in self.mastered)
            lines.append(phrase("won.mastery", points=points))
        lines.append(phrase("won.gold", gold=f"{self.run_state.gold:g}"))
        return lines

    def draw_victory(self):
        """Beating the first final boss of a run. The run can end here, or carry on."""
        ui, run = self.ui, self.run_state
        seconds, colours = pygame.time.get_ticks() / 1000, list(ART["category_colours"].values())
        for i in range(70):               # confetti. Each piece falls at its own speed, then starts again at the top
            x = (i * 137.5 + 14 * math.sin(seconds * 2 + i)) % W
            y = (i * 71 + seconds * (50 + i * 29 % 60)) % (H + 20) - 20
            self.canvas.fill(colours[i % len(colours)], (x, y, 6, 10))
        self.draw_crown(W / 2, 58, 56)
        self.style.tank_icon(self.canvas, ART["player"], W / 2, 98, 3.4, PICTURES[run.mode])
        self.text(phrase("victory.title"), (W / 2, 160), self.big, ui["gold"], centred=True, shadow=True)
        name = bosses.name_of(bosses.kind_for(self.level), True)
        self.text(phrase("victory.beaten", name=name), (W / 2, 198), self.title, centred=True, shadow=True)

        levels, tanks, beaten, _ = self.map.totals()
        time = clock(run.seconds) if math.isfinite(run.seconds) else phrase("victory.not_timed")
        self.panel((60, 224, 412, 262))
        self.text(phrase("victory.run"), (84, 240), self.title, ui["gold"])
        for i, (label, value) in enumerate((("levels", levels), ("gold", gold_amount(run.total_gold)), ("tanks", tanks),
                                            ("bosses", beaten), ("lives", run.lives), ("time", time))):
            y = 276 + i * 34
            fastest = label == "time" and "time" in self.new_records
            self.text(phrase("victory.fastest" if fastest else f"victory.facts.{label}"), (84, y), self.body, ui["gold" if fastest else "muted"])
            self.text(str(value), (448 - self.font.size(str(value))[0], y - 2))
        self.panel((488, 224, 412, 262))
        self.text(phrase("victory.rewards"), (512, 240), self.title, ui["gold"])
        for i, line in enumerate(self.reward_lines(lambda names: self.wrap_most(names, self.small, 364, 3))):
            self.text(line, (512, 274 + i * 20), self.small)
        self.panel((60, 498, W - 120, 108))
        self.text(phrase("general.upgrades"), (84, 510), self.title, ui["gold"])
        taken = ", ".join(self.label(n, k) for n, k in run.owned.items() if k) or phrase("general.no_upgrades")
        for i, line in enumerate(self.wrap_most(taken, self.small, W - 168, 4)):
            self.text(line, (84, 536 + i * 16), self.small)
        if self.unlocked_now or self.challenge_now:
            lines = self.wrap_most(" ".join(self.unlocked_lines()), self.small, W - 80, 2)
            for i, line in enumerate(lines):
                self.text(line, (W / 2, 634 - len(lines) * 9 + i * 18), self.small, ui["gold"], centred=True, shadow=True)
        self.button((W / 2 - 250, 644, 240, 48), phrase("victory.carry_on"), self.open_map)
        self.button((W / 2 + 10, 644, 240, 48), phrase("victory.finish"), self.ask_finish)

    def draw(self):
        self.buttons, self.hovers = [], []
        self.corner = W - 34, 4           # where the X goes, unless something is drawn over the screen
        self.fit_window()
        self.audio.set_scene(self.music_scene())
        self.audio.burn(self.state == "play" and any(t.flame > 0 for t in self.combat.tanks))
        self.screen.fill(self.backdrop())
        if self.state == "choose":
            self.draw_choose()
        elif self.state == "challenge":
            self.draw_challenge()
        elif self.state == "menu":
            self.draw_menu()
        elif self.state == "options":
            self.draw_options()
        elif self.state == "controls":
            self.draw_controls()
        elif self.state == "mastery":
            self.draw_mastery()
        elif self.state == "learned":
            self.draw_learned()
        elif self.state == "past":
            self.draw_past()
        elif self.state == "records":
            self.draw_records()
        elif self.state == "past_detail":
            self.draw_past_detail()
        elif self.state == "shop":
            self.draw_shop()
        elif self.state == "map":
            self.draw_map()
        elif self.state == "preview":
            self.draw_preview()
        elif self.state == "victory":
            self.draw_victory()
        else:
            self.draw_play()
            run = self.run_state
            if self.state == "paused":
                note = phrase("paused.leaving_tutorial" if self.tutorial else "paused.leaving_run")
                self.overlay(phrase("paused.title"), [note, "", ""], phrase("paused.keys"))
                for i, (name, action) in enumerate((
                        ("paused.resume", self.advance_screen), ("general.controls", lambda: self.open_screen("controls")),
                        ("general.options", lambda: self.open_screen("options")), ("general.menu", self.open_menu))):
                    self.button((112 + i * 188, 364, 172, 44), phrase(name), action)
            elif self.state == "died":
                left = phrase("died.one_life_left" if run.lives == 1 else "died.lives_left", lives=run.lives)
                self.draw_lost(phrase("died.base" if self.combat.player.alive else "died.tank"), [left], phrase("died.keys"))
            elif self.state == "won":
                lines = self.reward_lines(lambda names: textwrap.wrap(names, 50))
                if self.node.final:
                    lines.append(phrase("won.final"))
                if self.revealed:
                    lines.append(phrase("won.revealed", count=len(self.revealed)))
                if self.unlocked_now or self.challenge_now:
                    lines += self.unlocked_lines()
                self.overlay(phrase("won.final_title" if self.node.final else "won.title"), lines, phrase("won.keys"))
            elif self.state == "over":
                lines = [phrase("general.levels_beaten", levels=run.levels_completed),
                         phrase("general.total_gold", gold=f"{run.total_gold:g}")]
                lines += self.record_line({"position": self.map.totals()[3], "gold": run.total_gold})
                if self.map.finals_beaten():
                    lines.insert(0, phrase("over.victory"))
                self.draw_lost(phrase("over.title"), lines + self.unlock_hint(), phrase("over.keys"))
        if self.save_failed and self.state not in MENU_STATES:
            message = phrase("general.could_not_save")
            right = {"shop": 150, "map": 44, "preview": 44, "victory": 44}.get(self.state, 12)      # beside the buttons
            self.text(message, (W - right - self.small.size(message)[0], 12), self.small, MENUS["save_warning"], shadow=True)
        if self.finishing:
            self.ask(phrase("victory.question"), [phrase("victory.kept"), phrase("victory.no_return")],
                     (phrase("victory.finish"), self.finish_run),
                     (phrase("close.cancel"), lambda: setattr(self, "finishing", False)))
        self.draw_close()
        pygame.display.flip()

    def run(self):
        pending = 0.0
        while self.running:
            pending += min(self.clock.tick(60) / 1000, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.close()          # the window's own close button does not ask first
                elif event.type == pygame.KEYDOWN:
                    alt_enter = event.key == pygame.K_RETURN and event.mod & pygame.KMOD_ALT
                    if event.key == pygame.K_F11 or alt_enter:
                        self.toggle_fullscreen()
                    elif event.key == pygame.K_m:
                        self.toggle_music()
                    else:
                        self.key(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.click(event.pos, event.button)
                elif event.type == pygame.MOUSEMOTION:
                    self.drag_map(event.pos)
                elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.release(event.pos)
                elif event.type == pygame.MOUSEWHEEL:
                    self.zoom_map(event.y, pygame.mouse.get_pos())
            while pending >= STEP:
                if self.state == "play":
                    self.update(STEP)
                pending -= STEP
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
