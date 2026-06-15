"""
vision/smoothing.py
===================
Jitter is the #1 enemy of air-drawing. A raw fingertip signal wobbles a few
pixels every frame even when your hand is "still", and naive averaging adds
lag that makes fast strokes feel mushy.

We use the One-Euro Filter (Casiez et al., 2012): it adapts its smoothing to
speed — heavy smoothing when the finger is slow (kills jitter), light
smoothing when fast (stays responsive). This is the same filter used in many
VR/AR cursor systems.
"""

import math


class _LowPass:
    """Simple exponential low-pass with settable alpha each step."""
    def __init__(self):
        self._y = None

    def __call__(self, x, alpha):
        if self._y is None:
            self._y = x
        else:
            self._y = alpha * x + (1.0 - alpha) * self._y
        return self._y

    @property
    def last(self):
        return self._y

    def reset(self):
        self._y = None


class OneEuroFilter:
    """
    Smooths a single scalar. We run two of these (x and y) via Vec2OneEuro.

    min_cutoff: baseline smoothing (lower = smoother, more lag)
    beta:       speed coefficient (higher = snappier on fast motion)
    """
    def __init__(self, min_cutoff=1.0, beta=0.0, d_cutoff=1.0):
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self._x = _LowPass()
        self._dx = _LowPass()
        self._last_t = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def __call__(self, x, t):
        if self._last_t is None:
            self._last_t = t
            self._x(x, 1.0)
            return x
        dt = max(1e-6, t - self._last_t)
        self._last_t = t

        prev = self._x.last if self._x.last is not None else x
        dx = (x - prev) / dt
        edx = self._dx(dx, self._alpha(self.d_cutoff, dt))
        cutoff = self.min_cutoff + self.beta * abs(edx)
        return self._x(x, self._alpha(cutoff, dt))

    def reset(self):
        self._x.reset()
        self._dx.reset()
        self._last_t = None


class Vec2OneEuro:
    """Convenience wrapper smoothing a 2D point (x, y)."""
    def __init__(self, min_cutoff=1.0, beta=0.0, d_cutoff=1.0):
        self.fx = OneEuroFilter(min_cutoff, beta, d_cutoff)
        self.fy = OneEuroFilter(min_cutoff, beta, d_cutoff)

    def __call__(self, pt, t):
        return (self.fx(pt[0], t), self.fy(pt[1], t))

    def reset(self):
        self.fx.reset()
        self.fy.reset()
