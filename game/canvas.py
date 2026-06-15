"""
game/canvas.py
==============
The virtual drawing surface. Stores strokes as lists of points so we can:
  * render smooth anti-aliased lines,
  * support UNDO (pop the last stroke),
  * CLEAR everything,
  * ERASE (a stroke painted in the canvas background color with a fat brush),
  * export a flat image for recording / saving.

Coordinates are stored in CANVAS pixel space (not camera space). The UI maps
the camera cursor into canvas space before feeding points here.
"""

import pygame
import config


class Stroke:
    __slots__ = ("points", "color", "size", "is_eraser")

    def __init__(self, color, size, is_eraser=False):
        self.points = []
        self.color = color
        self.size = size
        self.is_eraser = is_eraser

    def add(self, pt):
        self.points.append(pt)


class Canvas:
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.surface = pygame.Surface((width, height))
        self.strokes = []
        self._active = None          # stroke currently being drawn
        self.clear(redraw=True)

    # -- stroke lifecycle ----------------------------------------------------
    def begin_stroke(self, color, size, is_eraser=False):
        col = config.COL_CANVAS_BG if is_eraser else color
        sz = config.ERASER_SIZE if is_eraser else size
        self._active = Stroke(col, sz, is_eraser)
        self.strokes.append(self._active)

    def extend_stroke(self, pt):
        if self._active is not None:
            self._active.add(pt)
            self._render_segment(self._active)

    def end_stroke(self):
        # Drop strokes that never registered a point (a tap with no movement
        # still leaves a dot, so keep single-point strokes).
        if self._active is not None and not self._active.points:
            self.strokes.pop()
        self._active = None

    @property
    def drawing(self):
        return self._active is not None

    # -- editing -------------------------------------------------------------
    def undo(self):
        if self._active is not None:   # finish current first
            self.end_stroke()
        if self.strokes:
            self.strokes.pop()
            self._rebuild()

    def clear(self, redraw=False):
        self.strokes = []
        self._active = None
        if redraw or True:
            self.surface.fill(config.COL_CANVAS_BG)

    # -- rendering -----------------------------------------------------------
    def _render_segment(self, stroke):
        """Draw only the newest segment of `stroke` (incremental, fast)."""
        pts = stroke.points
        if len(pts) == 1:
            pygame.draw.circle(self.surface, stroke.color,
                               (int(pts[0][0]), int(pts[0][1])),
                               max(1, stroke.size // 2))
        elif len(pts) >= 2:
            a, b = pts[-2], pts[-1]
            self._thick_line(stroke.color, a, b, stroke.size)

    def _thick_line(self, color, a, b, size):
        """Anti-aliased-ish thick line via a polygon + rounded caps."""
        pygame.draw.line(self.surface, color,
                         (int(a[0]), int(a[1])), (int(b[0]), int(b[1])), size)
        r = max(1, size // 2)
        pygame.draw.circle(self.surface, color, (int(b[0]), int(b[1])), r)

    def _rebuild(self):
        """Re-render the whole surface from the stroke list (after undo)."""
        self.surface.fill(config.COL_CANVAS_BG)
        for s in self.strokes:
            pts = s.points
            if len(pts) == 1:
                pygame.draw.circle(self.surface, s.color,
                                   (int(pts[0][0]), int(pts[0][1])),
                                   max(1, s.size // 2))
            for i in range(1, len(pts)):
                self._thick_line(s.color, pts[i - 1], pts[i], s.size)

    def get_surface(self):
        return self.surface
