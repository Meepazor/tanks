"""Placeholder sound effects and music, generated in code so no sound files are needed."""
import io
import math
import random
import wave
from array import array

import pygame

from .core import CFG

# The tune: 8 bars of 8 steps. Notes are MIDI numbers (60 is middle C, 0 is silence).
STEP_SECONDS = 0.14
MELODY = (
    (69, 0, 72, 0, 76, 0, 74, 72), (69, 0, 65, 0, 69, 0, 0, 0),
    (67, 0, 72, 0, 76, 0, 74, 72), (74, 0, 71, 0, 67, 0, 0, 0),
    (69, 0, 72, 0, 76, 0, 79, 76), (77, 0, 76, 74, 72, 0, 0, 0),
    (74, 0, 72, 0, 71, 0, 68, 0), (69, 0, 0, 76, 69, 0, 0, 0))
CHORDS = ((45, 60, 64), (41, 57, 60), (48, 64, 67), (43, 59, 62),       # bass note, then two notes above
          (45, 60, 64), (41, 57, 60), (40, 56, 59), (45, 60, 64))


def make_music():
    """The tune as a WAV file in memory. Notes ring past the end into the start, so it loops smoothly."""
    rate = 22050
    step = int(rate * STEP_SECONDS)
    total = step * 8 * len(MELODY)
    mix = [0.0] * total

    def note(at, midi, seconds, volume, overtone):
        turn = 2 * math.pi * 440 * 2 ** ((midi - 69) / 12) / rate
        length = int(rate * seconds)
        for i in range(length):
            fade = min(1, i / 120) * (1 - i / length) ** 2
            mix[(at + i) % total] += (math.sin(turn * i) + overtone * math.sin(3 * turn * i)) * fade * volume

    for bar, (tune, (bass, low, high)) in enumerate(zip(MELODY, CHORDS)):
        start = bar * 8 * step
        for i, midi in enumerate(tune):
            if midi:
                note(start + i * step, midi, 0.42, 0.3, 0.2)
        for i, midi in ((0, bass), (3, bass), (4, bass + 7)):
            note(start + i * step, midi, 0.4, 0.4, 0.25)
        for i in (2, 6):                 # off-beat plucks
            note(start + i * step, low, 0.16, 0.14, 0.1)
            note(start + i * step, high, 0.16, 0.14, 0.1)
    loudest = max(map(abs, mix))
    data = array("h", (int(v / loudest * 30000) for v in mix))
    file = io.BytesIO()
    with wave.open(file, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(data.tobytes())
    file.seek(0)
    return file


class Audio:
    def __init__(self):
        self.sounds, self.music, self.music_on = {}, None, True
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
            sound = pygame.mixer.Sound(buffer=data.tobytes())
            sound.set_volume(CFG["volume"])
            return sound

        self.sounds = {
            "shoot": make(0.12, 0.8, 180, 0.7),
            "hit": make(0.09, 0.9, 120, 0.6),
            "click": make(0.03, 0.1, 900, 0.5),
            "place": make(0.03, 0.1, 900, 0.5),
            "blast": make(0.6, 0.85, 55, 1.3),
            "death": make(0.45, 0.75, 80, 1.1),
            "track": make(0.04, 0.9, 60, 0.18),
            "jump": make(0.12, 0.3, 320, 0.4),
            "zap": make(0.08, 0.6, 1400, 0.35),
            "rewind": make(0.35, 0.2, 520, 0.6),
            "slam": make(0.3, 0.6, 70, 0.9),
        }
        if CFG["music_volume"] > 0:
            pygame.mixer.set_num_channels(9)     # one for the music, and the usual 8 for sounds
            pygame.mixer.set_reserved(1)
            self.music = pygame.mixer.Sound(file=make_music())
            self.music.set_volume(CFG["music_volume"])
            pygame.mixer.Channel(0).play(self.music, loops=-1)

    def toggle_music(self):
        self.music_on = not self.music_on
        if self.music:
            channel = pygame.mixer.Channel(0)
            channel.unpause() if self.music_on else channel.pause()

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()
