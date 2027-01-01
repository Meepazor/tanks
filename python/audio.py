"""Placeholder sound effects and music, generated in code so no sound files are needed."""
import io
import math
import random
import wave
from array import array

import pygame

RATE = 11025                             # samples per second, plenty for these soft notes

# Each bar is 8 steps. Notes are MIDI numbers (60 is middle C, 0 is silence).
# A chord is a bass note, then two notes above. "bass" is (step, notes above the bass note).
TUNES = {
    "calm": {                             # the menus, map and shop
        "step": 0.19, "bass": ((0, 0), (4, 7)), "plucks": (2, 3, 6),
        "melody": (
            (76, 0, 0, 0, 79, 0, 0, 0), (76, 0, 72, 0, 69, 0, 0, 0), (72, 0, 0, 0, 77, 0, 76, 0), (74, 0, 0, 0, 0, 0, 0, 0),
            (76, 0, 0, 0, 79, 0, 81, 0), (79, 0, 76, 0, 72, 0, 0, 0), (69, 0, 72, 0, 77, 0, 76, 0), (74, 0, 0, 71, 0, 0, 0, 0),
            (77, 0, 0, 0, 74, 0, 0, 0), (76, 0, 0, 72, 69, 0, 0, 0), (72, 0, 69, 0, 65, 0, 69, 0), (71, 0, 0, 0, 74, 0, 0, 0),
            (76, 0, 71, 0, 67, 0, 0, 0), (72, 0, 0, 0, 76, 0, 0, 0), (77, 0, 76, 0, 74, 0, 72, 0), (74, 0, 0, 0, 0, 0, 0, 0)),
        "chords": (
            (48, 64, 67), (45, 60, 64), (41, 57, 60), (43, 59, 62), (48, 64, 67), (45, 60, 64), (41, 57, 60), (43, 59, 62),
            (50, 57, 65), (45, 60, 64), (41, 57, 60), (43, 59, 62), (40, 59, 64), (45, 60, 64), (41, 57, 60), (43, 59, 62))},
    "fight": {
        "step": 0.14, "bass": ((0, 0), (3, 0), (4, 7)), "plucks": (2, 6),
        "melody": (
            (69, 0, 72, 0, 76, 0, 74, 72), (69, 0, 65, 0, 69, 0, 0, 0), (67, 0, 72, 0, 76, 0, 74, 72), (74, 0, 71, 0, 67, 0, 0, 0),
            (69, 0, 72, 0, 76, 0, 79, 76), (77, 0, 76, 74, 72, 0, 0, 0), (74, 0, 72, 0, 71, 0, 68, 0), (69, 0, 0, 76, 69, 0, 0, 0),
            (77, 0, 77, 76, 72, 0, 69, 0), (74, 0, 74, 72, 71, 0, 67, 0), (76, 0, 76, 74, 72, 0, 69, 0), (72, 71, 69, 0, 64, 0, 0, 0),
            (65, 0, 69, 0, 72, 0, 77, 0), (74, 0, 71, 0, 74, 0, 79, 0), (80, 0, 76, 0, 74, 0, 71, 0), (76, 0, 74, 0, 71, 0, 68, 0)),
        "chords": (
            (45, 60, 64), (41, 57, 60), (48, 64, 67), (43, 59, 62), (45, 60, 64), (41, 57, 60), (40, 56, 59), (45, 60, 64),
            (41, 57, 60), (43, 59, 62), (45, 60, 64), (45, 60, 64), (41, 57, 60), (43, 59, 62), (40, 56, 59), (40, 56, 59))},
    "boss": {
        "step": 0.115, "bass": ((0, 0), (2, 0), (3, 0), (4, 0), (6, 7), (7, 3)), "plucks": (2, 5),
        "melody": (
            (69, 0, 0, 69, 72, 0, 71, 0), (69, 0, 0, 0, 64, 0, 0, 0), (69, 0, 0, 69, 72, 0, 74, 0), (76, 0, 0, 0, 75, 0, 76, 0),
            (77, 0, 0, 76, 74, 0, 72, 0), (74, 0, 0, 72, 69, 0, 0, 0), (71, 0, 0, 72, 71, 0, 68, 0), (64, 0, 68, 0, 71, 0, 76, 0),
            (81, 0, 0, 81, 79, 0, 76, 0), (77, 0, 76, 0, 72, 0, 0, 0), (79, 0, 0, 79, 77, 0, 74, 0), (76, 0, 74, 0, 71, 0, 0, 0),
            (77, 0, 74, 0, 69, 0, 74, 0), (76, 0, 72, 0, 69, 0, 72, 0), (71, 0, 74, 0, 77, 0, 74, 0), (76, 0, 0, 80, 76, 0, 71, 0)),
        "chords": (
            (45, 60, 64), (45, 60, 64), (45, 60, 64), (45, 60, 64), (41, 57, 60), (50, 57, 65), (40, 56, 59), (40, 56, 59),
            (45, 60, 64), (41, 57, 60), (43, 59, 62), (40, 56, 59), (50, 57, 65), (45, 60, 64), (40, 56, 62), (40, 56, 59))},
    "victory": {                          # after beating the final boss
        "step": 0.13, "bass": ((0, 0), (3, 0), (4, 7), (6, 0)), "plucks": (2, 5, 6),
        "melody": (
            (72, 0, 72, 72, 76, 0, 79, 0), (81, 0, 79, 0, 77, 0, 76, 0), (79, 0, 0, 76, 72, 0, 76, 0), (74, 0, 0, 0, 67, 0, 71, 0),
            (72, 0, 72, 72, 76, 0, 79, 0), (81, 0, 83, 0, 84, 0, 81, 0), (79, 0, 77, 0, 76, 0, 74, 0), (72, 0, 0, 0, 72, 0, 0, 0)),
        "chords": (
            (48, 64, 67), (41, 57, 60), (45, 60, 64), (43, 59, 62), (48, 64, 67), (41, 57, 60), (43, 59, 62), (48, 64, 67))},
}


def make_music(name):
    """A tune as a WAV file in memory. Notes ring past the end into the start, so it loops smoothly."""
    tune = TUNES[name]
    step = int(RATE * tune["step"])
    total = step * 8 * len(tune["melody"])
    mix, made = [0.0] * total, {}

    def note(at, midi, seconds, volume, overtone):
        key = midi, seconds, volume, overtone
        if key not in made:               # most notes are used many times
            turn = 2 * math.pi * 440 * 2 ** ((midi - 69) / 12) / RATE
            length = int(RATE * seconds)
            made[key] = [(math.sin(turn * i) + overtone * math.sin(3 * turn * i)) * min(1, i / 60)
                         * (1 - i / length) ** 2 * volume for i in range(length)]
        for i, value in enumerate(made[key], at):
            mix[i % total] += value

    for bar, (melody, (bass, low, high)) in enumerate(zip(tune["melody"], tune["chords"])):
        start = bar * 8 * step
        for i, midi in enumerate(melody):
            if midi:
                note(start + i * step, midi, tune["step"] * 3, 0.3, 0.2)
        for i, above in tune["bass"]:
            note(start + i * step, bass + above, tune["step"] * 2.9, 0.4, 0.25)
        for i in tune["plucks"]:
            note(start + i * step, low, 0.16, 0.14, 0.1)
            note(start + i * step, high, 0.16, 0.14, 0.1)
    loudest = max(map(abs, mix))
    data = array("h", (int(v / loudest * 30000) for v in mix))
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(data.tobytes())
    file.seek(0)
    return file


class Audio:
    def __init__(self, options):
        self.sounds, self.tunes, self.scene = {}, {}, None
        self.roar = None                  # the channel playing the flames
        self.music_on = options.music_on
        if not pygame.mixer.get_init():
            return
        rate, _, channels = pygame.mixer.get_init()

        def make(seconds, noise, tone, volume):
            data, low = array("h"), 0.0
            total = int(rate * seconds)
            for i in range(total):
                fade = (1 - i / total) ** 2
                low += (random.uniform(-1, 1) - low) * 0.25
                wave = low * noise + math.sin(2 * math.pi * tone * i / rate) * (1 - noise)
                sample = int(max(-1, min(1, wave * fade * volume)) * 32000)
                data.extend([sample] * channels)
            return pygame.mixer.Sound(buffer=data.tobytes())

        def make_steady(seconds, volume):
            """A rumble that stays as loud, and whose end blends into its start so it can repeat."""
            low, total, blend = 0.0, int(rate * seconds), int(rate * 0.1)
            wave = []
            for _ in range(total + blend):
                low += (random.uniform(-1, 1) - low) * 0.25
                wave.append(low)
            for i in range(blend):
                part = i / blend
                wave[i] = wave[i] * math.sqrt(part) + wave[total + i] * math.sqrt(1 - part)
            data = array("h")
            for v in wave[:total]:
                data.extend([int(max(-1, min(1, v * volume)) * 32000)] * channels)
            return pygame.mixer.Sound(buffer=data.tobytes())

        self.sounds = {
            "flames": make_steady(1.5, 0.6),
            "shoot": make(0.12, 0.8, 180, 0.7),
            "hit": make(0.09, 0.9, 120, 0.6),
            "click": make(0.03, 0.1, 900, 0.5),
            "place": make(0.03, 0.1, 900, 0.5),
            "blast": make(0.6, 0.85, 55, 1.3),
            "death": make(0.45, 0.75, 80, 1.1),
            "track": make(0.04, 0.9, 60, 0.18),
            "engine": make(0.12, 0.35, 70, 0.16),
            "rails": make(0.05, 0.8, 90, 0.18),
            "carriage": make(0.35, 0.7, 110, 0.8),
            "wash": make(0.14, 0.97, 50, 0.16),
            "floe": make(0.2, 0.85, 700, 0.5),
            "whirl": make(0.5, 0.7, 110, 0.6),
            "jump": make(0.12, 0.3, 320, 0.4),
            "zap": make(0.08, 0.6, 1400, 0.35),
            "rewind": make(0.35, 0.2, 520, 0.6),
            "slam": make(0.3, 0.6, 70, 0.9),
            "barrel": make(0.65, 0.9, 48, 1.4),
            "crumble": make(0.3, 0.9, 90, 0.8),
            "shell": make(0.5, 0.85, 65, 1.1),
            "launch": make(0.2, 0.5, 140, 0.8),
            "warn": make(0.25, 0.05, 660, 0.5),
        }
        pygame.mixer.set_num_channels(9)         # one for the music, and the usual 8 for sounds
        pygame.mixer.set_reserved(1)
        self.tunes = {name: pygame.mixer.Sound(file=make_music(name)) for name in TUNES}
        self.set_volumes(options.music, options.sound)

    def set_volumes(self, music, sound):
        for tune in self.tunes.values():
            tune.set_volume(music)
        for effect in self.sounds.values():
            effect.set_volume(sound)

    def set_scene(self, name):
        """Play the tune for this part of the game, unless it is already playing."""
        if name != self.scene:
            self.scene = name
            self.play_music()

    def play_music(self):
        if self.tunes and self.music_on and self.scene:
            pygame.mixer.Channel(0).play(self.tunes[self.scene], loops=-1, fade_ms=400)

    def toggle_music(self):
        self.music_on = not self.music_on
        if self.music_on:
            self.play_music()
        elif self.tunes:
            pygame.mixer.Channel(0).stop()

    def burn(self, burning):
        """Called every frame: keeps the flames' sound going for exactly as long as there are any."""
        playing = self.roar and self.roar.get_sound() is self.sounds["flames"]
        if burning and not playing and self.sounds:
            self.roar = self.sounds["flames"].play(loops=-1, fade_ms=60)      # None if too much else is playing
        elif self.roar and not burning:
            if playing:
                self.roar.fadeout(150)
            self.roar = None

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()
