"""
game/ui.py
==========
All Pygame rendering and on-screen widgets. Keeps drawing logic out of main.py.

Responsibilities:
  * Fonts and reusable draw helpers (panels, text, buttons).
  * Screens: menu, get-ready, drawing HUD, round-end, game-over.
  * The live cursor dot + finger trail overlay.
  * The webcam picture-in-picture.
  * A simple text input + scrolling chat log.

The UI is "dumb": it reads GameState and renders. main.py owns the loop,
the camera, and event handling.
"""

import pygame
import config


# --------------------------------------------------------------------------
# Fonts (lazy so pygame.font is initialized first)
# --------------------------------------------------------------------------
class Fonts:
    def __init__(self):
        pygame.font.init()
        self.tiny = pygame.font.SysFont("Arial", 14)
        self.small = pygame.font.SysFont("Arial", 18)
        self.mid = pygame.font.SysFont("Arial", 24, bold=True)
        self.big = pygame.font.SysFont("Arial", 40, bold=True)
        self.huge = pygame.font.SysFont("Arial", 64, bold=True)
        self.mono = pygame.font.SysFont("Consolas", 34, bold=True)


def draw_text(surf, font, text, color, pos, center=False, right=False):
    img = font.render(text, True, color)
    rect = img.get_rect()
    if center:
        rect.center = pos
    elif right:
        rect.topright = pos
    else:
        rect.topleft = pos
    surf.blit(img, rect)
    return rect


def panel(surf, rect, color=config.COL_PANEL, radius=12):
    pygame.draw.rect(surf, color, rect, border_radius=radius)


class Button:
    def __init__(self, rect, label, font):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.font = font
        self.hover = False

    def draw(self, surf):
        col = config.COL_ACCENT if self.hover else config.COL_PANEL_LIGHT
        pygame.draw.rect(surf, col, self.rect, border_radius=10)
        draw_text(surf, self.font, self.label, config.COL_TEXT,
                  self.rect.center, center=True)

    def handle(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hover = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False


class TextInput:
    """Minimal single-line text box for typing guesses / names."""
    def __init__(self, rect, font, placeholder=""):
        self.rect = pygame.Rect(rect)
        self.font = font
        self.text = ""
        self.placeholder = placeholder
        self.active = True

    def handle(self, event):
        """Returns the submitted string on Enter, else None."""
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        elif event.type == pygame.KEYDOWN and self.active:
            if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                out = self.text
                self.text = ""
                return out
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.unicode and event.unicode.isprintable():
                if len(self.text) < 40:
                    self.text += event.unicode
        return None

    def draw(self, surf):
        col = config.COL_PANEL_LIGHT if self.active else config.COL_PANEL
        pygame.draw.rect(surf, col, self.rect, border_radius=8)
        pygame.draw.rect(surf, config.COL_ACCENT, self.rect, 2, border_radius=8)
        shown = self.text if self.text else self.placeholder
        color = config.COL_TEXT if self.text else config.COL_TEXT_DIM
        draw_text(surf, self.font, shown, color,
                  (self.rect.x + 10, self.rect.y + 8))


# --------------------------------------------------------------------------
# Trail overlay — a short fading tail behind the cursor for "fun" feedback.
# --------------------------------------------------------------------------
class Trail:
    def __init__(self, length=14):
        self.points = []
        self.length = length

    def push(self, pt):
        if pt is None:
            self.points.clear()
            return
        self.points.append(pt)
        if len(self.points) > self.length:
            self.points.pop(0)

    def draw(self, surf, color):
        n = len(self.points)
        for i in range(1, n):
            a = self.points[i - 1]
            b = self.points[i]
            alpha = int(255 * (i / n))
            w = max(2, int(8 * (i / n)))
            pygame.draw.line(surf, (*color, alpha) if len(color) == 4 else color,
                             a, b, w)


# --------------------------------------------------------------------------
# Screen renderers
# --------------------------------------------------------------------------
class UI:
    def __init__(self, screen, fonts):
        self.screen = screen
        self.f = fonts
        self.trail = Trail()

    # ---- shared chrome ----
    def background(self):
        self.screen.fill(config.COL_BG)

    # ---- MENU ----
    def draw_menu(self, names, difficulty, category, buttons, name_input):
        self.background()
        draw_text(self.screen, self.f.huge, "FingerDraw.io",
                  config.COL_ACCENT, (config.WINDOW_W // 2, 80), center=True)
        draw_text(self.screen, self.f.small,
                  "Draw in the air with your finger. Pinch (index+thumb) or "
                  "point your index finger to draw. Open palm to erase.",
                  config.COL_TEXT_DIM, (config.WINDOW_W // 2, 130), center=True)

        # Players list
        panel(self.screen, (340, 180, 600, 260))
        draw_text(self.screen, self.f.mid, "Players", config.COL_TEXT, (360, 195))
        for i, n in enumerate(names):
            draw_text(self.screen, self.f.small, f"{i + 1}. {n}",
                      config.COL_TEXT, (370, 235 + i * 26))
        name_input.draw(self.screen)

        draw_text(self.screen, self.f.small,
                  f"Difficulty: {difficulty or 'mixed'}   "
                  f"Category: {category or 'all'}",
                  config.COL_TEXT_DIM, (360, 410))

        for b in buttons.values():
            b.draw(self.screen)

    # ---- GET READY ----
    def draw_get_ready(self, state):
        self.background()
        d = state.drawer
        draw_text(self.screen, self.f.big, f"{d.name}, you're drawing!",
                  config.COL_TEXT, (config.WINDOW_W // 2, 240), center=True)
        draw_text(self.screen, self.f.huge, state.word.upper(),
                  config.COL_ACCENT, (config.WINDOW_W // 2, 330), center=True)
        draw_text(self.screen, self.f.small,
                  f"Category: {state.word_category}  •  {state.word_difficulty}",
                  config.COL_TEXT_DIM, (config.WINDOW_W // 2, 400), center=True)
        secs = max(0, int(state.get_ready_until - __import__("time").time()) + 1)
        draw_text(self.screen, self.f.mid, f"Starting in {secs}...",
                  config.COL_TEXT_DIM, (config.WINDOW_W // 2, 470), center=True)

    # ---- DRAWING HUD ----
    def draw_round(self, state, canvas_surf, cam_surf, cursor, gesture,
                   brush_color, brush_size, is_drawer_view, chat_input,
                   recording):
        self.background()

        # Canvas
        cx, cy, cw, ch = config.CANVAS_RECT
        panel(self.screen, (cx - 4, cy - 4, cw + 8, ch + 8),
              config.COL_PANEL_LIGHT, radius=8)
        self.screen.blit(pygame.transform.scale(canvas_surf, (cw, ch)), (cx, cy))

        # Live cursor + trail on top of canvas
        if cursor is not None:
            self.trail.push(cursor)
            self.trail.draw(self.screen, brush_color)
            ring = config.COL_RED if gesture == "erase" else brush_color
            r = (config.ERASER_SIZE if gesture == "erase" else brush_size) // 2 + 4
            pygame.draw.circle(self.screen, ring, (int(cursor[0]), int(cursor[1])), r, 2)
            pygame.draw.circle(self.screen, ring, (int(cursor[0]), int(cursor[1])), 3)
        else:
            self.trail.push(None)

        # Webcam PiP
        px, py, pw, ph = config.CAM_PIP_RECT
        panel(self.screen, (px - 4, py - 4, pw + 8, ph + 8),
              config.COL_PANEL_LIGHT, radius=8)
        if cam_surf is not None:
            self.screen.blit(pygame.transform.scale(cam_surf, (pw, ph)), (px, py))

        # Top bar: timer, drawer, scores
        self._draw_topbar(state, recording)

        # Word / hint area
        self._draw_word_area(state, is_drawer_view)

        # Brush info (drawer only)
        if is_drawer_view:
            self._draw_brush_info(brush_color, brush_size, gesture)

        # Chat
        self._draw_chat(state, chat_input)

    def _draw_topbar(self, state, recording):
        panel(self.screen, (20, 20, config.WINDOW_W - 40, 56))
        tl = int(state.time_left())
        tcol = config.COL_RED if tl <= 10 else config.COL_TEXT
        draw_text(self.screen, self.f.mid, f"⏱ {tl:>2}s", tcol, (40, 32))
        draw_text(self.screen, self.f.mid,
                  f"Turn {state.turn_number + 1}/{state.total_turns}",
                  config.COL_TEXT_DIM, (180, 32))
        # scores inline
        sx = 380
        for p in state.players:
            mark = "✏" if p is state.drawer else ""
            draw_text(self.screen, self.f.small, f"{mark}{p.name}: {p.score}",
                      config.COL_TEXT, (sx, 36))
            sx += 130
        if recording:
            pygame.draw.circle(self.screen, config.COL_RED,
                               (config.WINDOW_W - 60, 48), 8)
            draw_text(self.screen, self.f.small, "REC", config.COL_RED,
                      (config.WINDOW_W - 110, 38))

    def _draw_word_area(self, state, is_drawer_view):
        x, y, w, h = config.CANVAS_RECT
        bar = pygame.Rect(x, y + h + 10, w, 40)
        panel(self.screen, bar, config.COL_PANEL)
        if is_drawer_view:
            draw_text(self.screen, self.f.mid, f"Draw:  {state.word.upper()}",
                      config.COL_GREEN, (bar.x + 14, bar.y + 6))
        else:
            draw_text(self.screen, self.f.mono, state.hint_string(),
                      config.COL_TEXT, (bar.centerx, bar.centery), center=True)

    def _draw_brush_info(self, color, size, gesture):
        x = config.CAM_PIP_RECT[0]
        y = config.CAM_PIP_RECT[1] + config.CAM_PIP_RECT[3] + 14
        mode = "ERASE" if gesture == "erase" else "DRAW"
        draw_text(self.screen, self.f.small,
                  f"Mode: {mode}   keys: 1-8 color  [ ] size  Z undo  C clear  R rec  S save",
                  config.COL_TEXT_DIM, (20, config.WINDOW_H - 26))
        pygame.draw.circle(self.screen, color, (x + 16, y + 10), max(3, size // 2))

    def _draw_chat(self, state, chat_input):
        x, y, w, h = config.CHAT_RECT
        panel(self.screen, (x, y, w, h))
        draw_text(self.screen, self.f.small, "Guesses", config.COL_TEXT_DIM,
                  (x + 12, y + 8))
        # last N messages
        line_y = y + h - 70
        for name, text, kind in reversed(state.chat[-12:]):
            if line_y < y + 34:
                break
            if kind == "correct":
                col = config.COL_GREEN
                msg = f"✓ {name} {text}"
            elif kind == "system":
                col = config.COL_TEXT_DIM
                msg = text if not name else f"{name}: {text}"
            else:
                col = config.COL_TEXT
                msg = f"{name}: {text}"
            draw_text(self.screen, self.f.tiny, msg[:52], col, (x + 12, line_y))
            line_y -= 20
        chat_input.rect = pygame.Rect(x + 10, y + h - 44, w - 20, 34)
        chat_input.draw(self.screen)

    # ---- ROUND END ----
    def draw_round_end(self, state, button):
        self.background()
        draw_text(self.screen, self.f.big, "Round Over!",
                  config.COL_TEXT, (config.WINDOW_W // 2, 120), center=True)
        draw_text(self.screen, self.f.huge, state.word.upper(),
                  config.COL_ACCENT, (config.WINDOW_W // 2, 200), center=True)
        # standings
        y = 300
        for p in state.standings():
            draw_text(self.screen, self.f.mid, f"{p.name}",
                      config.COL_TEXT, (config.WINDOW_W // 2 - 150, y))
            draw_text(self.screen, self.f.mid, f"{p.score}",
                      config.COL_TEXT, (config.WINDOW_W // 2 + 120, y), right=True)
            y += 40
        button.draw(self.screen)

    # ---- GAME OVER ----
    def draw_game_over(self, state, button):
        self.background()
        champ = state.standings()[0]
        draw_text(self.screen, self.f.huge, "🏆 Game Over",
                  config.COL_ACCENT, (config.WINDOW_W // 2, 110), center=True)
        draw_text(self.screen, self.f.big, f"Winner: {champ.name}!",
                  config.COL_GREEN, (config.WINDOW_W // 2, 190), center=True)
        y = 270
        for i, p in enumerate(state.standings()):
            draw_text(self.screen, self.f.mid, f"{i + 1}. {p.name}",
                      config.COL_TEXT, (config.WINDOW_W // 2 - 150, y))
            draw_text(self.screen, self.f.mid, f"{p.score}",
                      config.COL_TEXT, (config.WINDOW_W // 2 + 120, y), right=True)
            y += 40
        button.draw(self.screen)
