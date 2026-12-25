"""Run with: python main.py"""
import json
import math
import textwrap
from pathlib import Path

import pygame

import gfx
from audio import Audio
from core import CFG, Combat, Level
from toy import ToyStyle
from upgrades import (ACHIEVEMENTS, BY_NAME, CATEGORY_NAMES, UPGRADES, Run, cats, repeatable, roman)

ART = json.loads((Path(__file__).parent / "tanks.json").read_text())
STEP = 1 / 120
W, H = 960, 720                        # everything is laid out on this canvas, then scaled
WHITE, BLACK = (246, 246, 246), (24, 20, 37)
ACHIEVEMENT_NAMES = {a["internal_name"]: a["name"] for a in ACHIEVEMENTS}


def upgrade_label(name, n):
    """'Faster Shots', then 'Faster Shots II' and so on."""
    return BY_NAME[name]["name"] + (f" {roman(min(n, 10))}" if n > 1 else "")


class Game:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 256)
        pygame.init()
        pygame.display.set_caption("Tank Roguelike")
        self.screen = pygame.display.set_mode(CFG["window"], pygame.RESIZABLE)
        self.canvas = pygame.Surface((W, H))
        self.styles = [gfx.PixelStyle(ART), ToyStyle(ART)]
        self.style = self.styles[0]
        self.audio = Audio()
        self.clock = pygame.time.Clock()
        self.view = (1, 0, 0)          # canvas scale and offset in the window
        self.world_view = (1, 0, 0)    # world scale and offset on the canvas
        self.buttons, self.hovers = [], []
        self.new_run()

    # ---- look ----
    @property
    def ui(self):
        return self.style.ui

    def __getattr__(self, name):          # self.font, self.small and so on come from the style
        if name in ("small", "font", "title", "body", "big"):
            return getattr(self.style, name)
        raise AttributeError(name)

    def choose_style(self, style):
        self.style = style
        self.prepare()
        self.state = "preview"

    # ---- run flow ----
    def new_run(self):
        self.run_state = Run(CFG["player_lives"], gold=CFG["starting_gold"])
        self.position = 0
        self.new_level()
        self.state = "style"              # pick a look at the start of each run

    def new_level(self):
        self.level = Level(self.position, self.run_state.enemy_budget)
        self.prepare()
        self.state = "preview"

    def prepare(self):
        self.combat = Combat(self.level, self.run_state)
        self.effects, self.track_timer, self.end_timer = [], 0, 0
        self.world = self.style.new_world(self.level.grid)

    def start(self):
        self.prepare()
        self.state = "play"

    def leave_preview(self):
        if self.position == 0:
            self.start()
        else:
            self.run_state.open_shop()
            self.state = "shop"

    def finish(self):
        run, combat = self.run_state, self.combat
        if combat.result == "won":
            bosses = sum(t.boss for t in combat.originals)
            self.rows, self.new_achievements = run.reward(
                self.level.key, len(combat.originals), bosses, combat.start_gold,
                combat.stats["scraps"], combat.achievements())
            self.state = "won"
        else:
            run.lives -= 1
            self.state = "died" if run.lives > 0 else "over"

    def advance_screen(self):
        if self.state == "preview":
            self.leave_preview()
        elif self.state in ("shop", "died"):
            self.start()
        elif self.state == "paused":
            self.state = "play"
        elif self.state == "won":
            self.position += 1
            self.new_level()
        elif self.state == "over":
            self.new_run()

    # ---- input ----
    def key(self, key):
        p = self.combat.player
        if self.state == "play":
            if key == pygame.K_ESCAPE:
                self.state = "paused"
            elif key == pygame.K_SPACE:
                self.combat.raise_shield(p)
            elif key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                self.combat.dash(p)
            return
        if self.state == "style":
            for style, choice in zip(self.styles, (pygame.K_1, pygame.K_2)):
                if key == choice:
                    self.audio.play("click")
                    self.choose_style(style)
            return
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            self.audio.play("click")
            self.advance_screen()
        elif self.state == "paused":
            if key == pygame.K_ESCAPE:
                self.state = "play"
            elif key == pygame.K_q:
                self.new_run()
        elif CFG["debug_keys"] and self.state in ("preview", "shop"):
            run = self.run_state
            if key == pygame.K_g:
                run.gold += 10
            elif self.state == "preview":
                if key in (pygame.K_UP, pygame.K_DOWN):
                    self.position = max(0, self.position + (1 if key == pygame.K_UP else -1))
                    self.new_level()
                elif key == pygame.K_t:
                    run.enemy_gold += 5
                    self.new_level()
                elif key == pygame.K_r:
                    self.new_level()

    def click(self, pos, button):
        scale, ox, oy = self.view
        x, y = (pos[0] - ox) / scale, (pos[1] - oy) / scale
        if self.state == "play":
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

    def world_point(self, pos):
        scale, ox, oy = self.view
        ws, wx, wy = self.world_view
        return ((pos[0] - ox) / scale - wx) / ws, ((pos[1] - oy) / scale - wy) / ws

    def aim_from(self, pos):
        x, y = self.world_point(pos)
        return math.atan2(y - self.combat.player.y, x - self.combat.player.x)

    # ---- update ----
    def update(self, dt):
        keys = pygame.key.get_pressed()
        move = (keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_s] - keys[pygame.K_w])
        self.combat.update(dt, move, self.world_point(pygame.mouse.get_pos()))
        for name, x, y in self.combat.events:
            self.audio.play(name)
            if name in ("blast", "death", "hit"):
                radius = {"blast": CFG["bomb_blast_radius"], "death": 34, "hit": 10}[name]
                self.effects.append([x, y, radius, 0.3])
        self.combat.events.clear()
        self.track_timer -= dt
        if self.track_timer <= 0 and any(t.moving for t in self.combat.tanks):
            self.audio.play("track")
            self.track_timer = 0.14
        for e in self.effects:
            e[3] -= dt
        self.effects = [e for e in self.effects if e[3] > 0]
        if self.combat.result:
            self.end_timer += dt      # short pause so the final explosion is seen
            if self.end_timer > (3 if self.combat.result == "won" and self.combat.scraps else 0.8):
                self.finish()

    # ---- drawing helpers ----
    def text(self, message, pos, font=None, colour=WHITE, centred=False, shadow=False):
        font = font or self.font
        x, y = pos
        if centred:
            w, h = font.size(message)
            x, y = x - w // 2, y - h // 2
        x, y = int(x), int(y)
        if shadow:
            self.canvas.blit(font.render(message, True, BLACK), (x + 2, y + 2))
        self.canvas.blit(font.render(message, True, colour), (x, y))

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
        if self.state == "play" and self.run_state.count("laser_sight") and p.alive:
            path = self.combat.grid.trace(p.x, p.y, p.aim, p.bounces, p.ghost)
            laser = [(x, y) for x, y, _ in path[2::3]]
        self.style.draw_world(self.world, self.combat, self.effects, laser)
        self.world_view = self.style.show_world(self.canvas, self.world, area)

    def header(self, title):
        run = self.run_state
        left = sum(e.alive for e in self.combat.enemies)
        theme = CATEGORY_NAMES.get(self.level.categories, "Basic")
        x = 12
        for message, colour in ((title, WHITE), (f"Position {self.position} {theme}", self.ui["muted"]),
                                (f"Lives {run.lives}", (255, 130, 140)), (f"Gold {run.gold:g}", self.ui["gold"]),
                                (f"Enemies {left}", (255, 182, 108))):
            if message:
                self.text(message, (x, 9), colour=colour, shadow=True)
                x += self.font.size(message)[0] + 30

    def draw_play(self):
        self.header("")
        self.draw_world((6, 40, W - 12, H - 76))
        p, parts = self.combat.player, []
        names = {"bomb": "bomb", "wall": f"wall ({p.walls_left})", "big": f"big bullet ({p.big_left})"}
        parts.append("RMB: " + names[p.rmb])
        if p.shield_kind:
            parts.append("Space: shield " + ("ready" if p.shield_ready else "used"))
        if self.run_state.count("dash"):
            parts.append("Shift: dash " + ("ready" if p.dash_ready else "used"))
        parts.append("Esc: pause")
        self.text("   ".join(parts), (12, H - 25), self.small, shadow=True)

    def draw_preview(self):
        self.header("Preview")
        self.draw_world((6, 40, W - 12, 406))
        shown = self.combat.originals[:12]
        row_height = min(96, 196 // max(1, (len(shown) + 2) // 3))
        for i, t in enumerate(shown):
            x, y = 12 + (i % 3) * 316, 456 + (i // 3) * row_height
            self.canvas.fill(self.ui["card"], (x, y, 30, 30))
            self.style.tank_icon(self.canvas, gfx.look_of(ART, t), x + 15, y + 15)
            if t.boss:                # gold frame marks the boss
                pygame.draw.rect(self.canvas, self.ui["gold"], (x - 3, y - 3, 36, 36), 3)
            ups = ", ".join(BY_NAME[n]["name"] + (f" x{k}" if k > 1 else "") for n, k in t.ups.items())
            lines = self.wrap(ups or "No upgrades", self.small, 268)
            room = max(1, row_height // 16 - 1)    # leave a gap between rows
            if len(lines) > room:        # say so rather than silently cutting the list
                lines = lines[:room - 1] + ["+ more (hover)"]
            for j, line in enumerate(lines):
                self.text(line, (x + 40, y + j * 16), self.small)
            self.hovers.append(((x, y, 306, row_height), "Boss" if t.boss else "Enemy tank", t.ups))
        run = self.run_state
        if run.count("achievements"):
            here = run.earned_achievements.get(self.level.key, set())
            elsewhere = set().union(*run.earned_achievements.values(), set()) - here
            for y, label, names in ((656, "Earned here: ", here), (674, "Elsewhere: ", elsewhere)):
                message = label + (", ".join(sorted(ACHIEVEMENT_NAMES[n] for n in names)) or "none")
                self.text(self.wrap(message, self.small, 760)[0], (12, y), self.small, self.ui["muted"])
        self.button((W - 170, H - 44, 156, 36), "Continue", self.leave_preview)
        if CFG["debug_keys"]:
            self.text("Test: Up/Down position, R map, G gold, T enemies", (12, H - 22), self.small, self.ui["muted"])
        # hovering over a tank on the map explains its upgrades too
        scale, wx, wy = self.world_view
        for t in [self.combat.player] + self.combat.originals:
            r = max(18, t.r * scale * 1.3)
            name = "Your tank" if t.player else "Boss" if t.boss else "Enemy tank"
            self.hovers.append(((wx + t.x * scale - r, wy + t.y * scale - r, r * 2, r * 2), name, t.ups))
        self.draw_tooltip()

    def draw_tooltip(self):
        scale, ox, oy = self.view
        mx, my = pygame.mouse.get_pos()
        mx, my = (mx - ox) / scale, (my - oy) / scale
        found = next((h for h in self.hovers
                      if h[0][0] <= mx <= h[0][0] + h[0][2] and h[0][1] <= my <= h[0][1] + h[0][3]), None)
        if not found:
            return
        _, name, upgrades = found
        entries = []                      # one block of (line, colour) for each upgrade
        for key, count in upgrades.items():
            u = BY_NAME[key]
            heading = u["name"] + (f" x{count}" if count > 1 else "")
            entries.append([(heading, self.ui["gold"])]
                           + [(line, WHITE) for line in self.wrap(u["description"], self.small, 420)])
        entries = entries or [[("No upgrades", WHITE)]]
        columns, used = [[]], 0
        for entry in entries:             # start a new column when one is full
            if used + len(entry) > 34 and columns[-1]:
                columns.append([])
                used = 0
            columns[-1] += entry
            used += len(entry)
        width = 24 + 440 * len(columns)
        height = 48 + 17 * max(len(c) for c in columns)
        x = max(4, min(W - width - 4, mx + 18))
        y = max(4, min(H - height - 4, my - height // 2))
        if x < mx + 18:                   # no room to the right of the pointer
            x = max(4, mx - width - 18) if mx - width - 18 >= 4 else x
        self.panel((x, y, width, height))
        self.text(name, (x + 16, y + 12), self.title)
        for i, column in enumerate(columns):
            for j, (line, colour) in enumerate(column):
                self.text(line, (x + 16 + i * 440, y + 38 + j * 17), self.small, colour)

    def wrap(self, message, font, width):
        lines = [""]
        for word in message.split():
            trial = (lines[-1] + " " + word).strip()
            if lines[-1] and font.size(trial)[0] > width:
                lines.append(word)
            else:
                lines[-1] = trial
        return lines

    def draw_card(self, i, x, y):
        run, offer = self.run_state, self.run_state.offers[i]
        rect = (x, y, 300, 198)
        if not offer:
            self.panel(rect)
            return
        u = BY_NAME[offer.name]
        colours = [ART["category_colours"][c] for c in cats(u)] or [(150, 150, 150)]
        affordable = run.can_buy(i)
        self.panel(rect, (170, 166, 180) if offer.sold else self.ui["card"],
                   self.ui["gold"] if affordable else self.ui["border"])
        # coloured corners; with two categories, one on the left and one on the right
        self.style.corners(self.canvas, rect, colours[0], colours[-1])
        middle = x + 150
        n = run.count(offer.name) + (0 if offer.sold else 1)
        title = upgrade_label(offer.name, n) if repeatable(u) and offer.name not in ("hold", "extra_life") else u["name"]
        self.text(title, (middle, y + 19), self.title, BLACK, centred=True)
        label = " / ".join(CATEGORY_NAMES[c] for c in cats(u)) or "Basic"
        self.text(label, (middle, y + 39), self.small, (112, 104, 130), centred=True)
        for j, line in enumerate(self.wrap(u["description"], self.body, 276)[:7]):
            self.text(line, (middle, y + 60 + j * 19), self.body, BLACK, centred=True)
        status = "Bought" if offer.sold else f"{run.cost(offer.name)}G"
        if not offer.sold and not affordable:
            status += " - need gold" if run.gold < run.cost(offer.name) else " - locked"
        self.text(status, (middle, y + 184), self.title, BLACK, centred=True)
        if affordable:
            self.buttons.append((rect, lambda i=i: run.buy(i)))

    def draw_shop(self):
        run = self.run_state
        self.header("Shop")
        for i in range(6):
            self.draw_card(i, 14 + (i % 3) * 314, 38 + (i // 3) * 208)
        can_sell = run.count("barter")
        self.text("Your upgrades" + (" - click to sell for 2G" if can_sell else ""), (14, 458), colour=self.ui["muted"])
        owned = [(n, k) for n, k in run.owned.items() if k]
        for j, (name, k) in enumerate(owned):
            rect = (14 + (j % 3) * 314, 480 + (j // 3) * 17, 306, 15)
            sellable = run.can_sell(name)
            self.canvas.fill(self.ui["button"] if sellable else self.ui["panel"], rect)
            self.text(upgrade_label(name, k), (rect[0] + 6, rect[1]), self.small)
            if sellable:
                self.buttons.append((rect, lambda name=name: run.sell(name)))
        if run.count("re_roll"):
            self.button((14, H - 46, 210, 36), f"Re-roll {run.reroll_cost()}G", run.reroll,
                        run.gold >= run.reroll_cost())
        options = run.rmb_options()
        if len(options) > 1:
            names = {"bomb": "Bomb", "wall": "Wall", "big": "Big bullet"}
            following = options[(options.index(run.rmb) + 1) % len(options)]
            self.button((238, H - 46, 290, 36), f"RMB: {names[run.rmb]}",
                        lambda: setattr(run, "rmb", following))
        if run.holding:
            self.text("Shop held", (550, H - 34), self.small, self.ui["muted"])
        self.button((W - 194, H - 46, 180, 36), "To combat", self.start)

    def overlay(self, title, lines, hint):
        shade = pygame.Surface((W, H), pygame.SRCALPHA)
        shade.fill((24, 20, 37, 150))
        self.canvas.blit(shade, (0, 0))
        height = 190 + len(lines) * 26
        top = max(40, (H - height) // 2)
        self.panel((80, top, W - 160, height))
        self.text(title, (W / 2, top + 55), self.big, self.ui["gold"], centred=True, shadow=True)
        for i, line in enumerate(lines):
            self.text(line, (W / 2, top + 112 + i * 26), centred=True)
        self.text(hint, (W / 2, top + height - 40), centred=True, colour=self.ui["muted"])

    def draw_style_choice(self):
        chosen = self.style
        self.text("Choose your style", (W / 2, 110), self.big, chosen.ui["gold"], centred=True, shadow=True)
        for i, style in enumerate(self.styles):
            self.style = style            # each card is drawn in its own look
            rect = (110 + i * 390, 220, 350, 300)
            self.panel(rect, style.ui["background"])
            for j, look in enumerate((ART["player"], ART["enemy_colours"][0])):
                style.tank_icon(self.canvas, look, rect[0] + 115 + j * 120, 330, 4)
            self.text(style.name, (rect[0] + 175, 440), self.title, centred=True, shadow=True)
            self.text(f"Click or press {i + 1}", (rect[0] + 175, 480), self.small, style.ui["muted"], centred=True)
            self.buttons.append((rect, lambda style=style: self.choose_style(style)))
        self.style = chosen

    def draw(self):
        self.buttons, self.hovers = [], []
        self.canvas.fill(self.ui["background"])
        if self.state == "style":
            self.draw_style_choice()
        elif self.state == "shop":
            self.draw_shop()
        elif self.state == "preview":
            self.draw_preview()
        else:
            self.draw_play()
            run = self.run_state
            if self.state == "paused":
                self.overlay("Paused", [], "Esc: resume    Q: restart run")
            elif self.state == "died":
                self.overlay("Tank destroyed", [f"{run.lives} lives left"], "Enter: retry")
            elif self.state == "won":
                lines = [f"{label}: {value:g}G" for label, value in self.rows] or ["No new rewards"]
                if self.new_achievements:
                    lines += textwrap.wrap(", ".join(ACHIEVEMENT_NAMES[n] for n in self.new_achievements), 50)
                lines.append(f"Gold: {run.gold:g}G")
                self.overlay("Level cleared", lines, "Enter: next level")
            elif self.state == "over":
                taken = [upgrade_label(n, k) for n, k in run.owned.items() if k]
                lines = [f"Levels beaten: {run.levels_completed}", f"Total gold earned: {run.total_gold:g}G"]
                self.overlay("You lose", lines + textwrap.wrap(", ".join(taken), 50)[:8], "Enter: new run")
        sw, sh = self.screen.get_size()
        scale = min(sw / W, sh / H)
        size = (int(W * scale), int(H * scale))
        self.view = (scale, (sw - size[0]) // 2, (sh - size[1]) // 2)
        self.screen.fill(BLACK)
        self.screen.blit(pygame.transform.scale(self.canvas, size), self.view[1:])
        pygame.display.flip()

    def run(self):
        running, pending = True, 0.0
        while running:
            pending += min(self.clock.tick(60) / 1000, 0.05)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    self.key(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self.click(event.pos, event.button)
            while pending >= STEP:
                if self.state == "play":
                    self.update(STEP)
                pending -= STEP
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
