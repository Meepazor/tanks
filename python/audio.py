"""Placeholder sound effects, generated in code so no sound files are needed."""
import math
import random
from array import array

import pygame

from .core import CFG


class Audio:
    def __init__(self):
        self.sounds = {}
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
        }

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()
