"""
game/effects.py
===============
Two pieces of polish:
  * SoundManager — loads optional .wav files; if a file is missing it simply
    no-ops, so the game never crashes for lack of assets.
  * Confetti — a lightweight particle system played on a correct guess.
"""

import random
import pygame
import config


class SoundManager:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        try:
            pygame.mixer.init()
        except Exception:
            self.enabled = False
            return
        for name, path in config.SOUND_FILES.items():
            try:
                self.sounds[name] = pygame.mixer.Sound(path)
            except Exception:
                self.sounds[name] = None  # missing file -> silent

    def play(self, name):
        if not self.enabled:
            return
        snd = self.sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass


class _Particle:
    __slots__ = ("x", "y", "vx", "vy", "color", "life", "size", "spin", "angle")

    def __init__(self, x, y):
        ang = random.uniform(-1.4, -1.0) * 3.14159  # mostly upward
        speed = random.uniform(6, 13)
        self.x = x
        self.y = y
        self.vx = random.uniform(-5, 5)
        self.vy = -random.uniform(7, 14)
        self.color = random.choice([
            (255, 89, 94), (255, 202, 58), (138, 201, 38),
            (25, 130, 196), (106, 76, 219), (255, 146, 76),
        ])
        self.life = random.uniform(0.9, 1.6)
        self.size = random.randint(5, 10)
        self.angle = random.uniform(0, 360)
        self.spin = random.uniform(-12, 12)


class Confetti:
    """Burst of falling confetti. Call burst(), then update()/draw() per frame."""
    GRAVITY = 0.45

    def __init__(self):
        self.particles = []

    def burst(self, cx, cy, count=120):
        for _ in range(count):
            self.particles.append(_Particle(cx, cy))

    @property
    def active(self):
        return len(self.particles) > 0

    def update(self, dt):
        alive = []
        for p in self.particles:
            p.vy += self.GRAVITY
            p.x += p.vx
            p.y += p.vy
            p.angle += p.spin
            p.life -= dt
            if p.life > 0:
                alive.append(p)
        self.particles = alive

    def draw(self, surf):
        for p in self.particles:
            rect = pygame.Surface((p.size, p.size * 2), pygame.SRCALPHA)
            rect.fill((*p.color, 230))
            rot = pygame.transform.rotate(rect, p.angle)
            surf.blit(rot, (p.x, p.y))
