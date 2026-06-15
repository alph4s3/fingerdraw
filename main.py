"""
main.py — FingerDraw.io
=======================
Run with:  python main.py

A camera-based Skribbl.io. One player draws a word using their finger in front
of the webcam; the others guess in the chat box. This file owns the main loop,
the camera capture, event handling, and the mapping from camera-space finger
position into canvas-space drawing coordinates.

Controls (drawer):
    Pinch index+thumb, OR point index finger ........ draw
    Open palm ....................................... erase
    1-8 ............................................. pick brush color
    [  ] ............................................ brush size down / up
    Z ............................................... undo last stroke
    C ............................................... clear canvas
    R ............................................... toggle video recording
    S ............................................... save canvas as PNG

Anyone:
    Type in the chat box + Enter .................... submit a guess
    TAB ............................................. switch which player is typing
    ESC ............................................. quit
"""

import sys
import time

import numpy as np
import pygame

import config
from words import CATEGORIES, DIFFICULTIES
from game.state import GameState
from game.canvas import Canvas
from game.ui import UI, Fonts, Button, TextInput
from game.effects import SoundManager, Confetti
from game.recorder import VideoRecorder, save_png

# OpenCV + the tracker are imported lazily so the menu can still show a helpful
# message if the camera / mediapipe aren't available.
try:
    import cv2
    _CV_OK = True
except Exception:
    _CV_OK = False


class FingerDraw:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((config.WINDOW_W, config.WINDOW_H))
        pygame.display.set_caption("FingerDraw.io")
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.ui = UI(self.screen, self.fonts)

        self.state = GameState()
        self.canvas = Canvas(*config.CANVAS_RECT[2:])
        self.sound = SoundManager()
        self.confetti = Confetti()

        # Brush
        self.brush_color_idx = 0
        self.brush_size_idx = config.DEFAULT_BRUSH_SIZE_IDX

        # Camera + vision (initialized when a game starts)
        self.cap = None
        self.tracker = None
        self.cam_surface = None
        self.last_cursor_canvas = None

        # Recording
        self.recorder = None
        self._last_rec_frame = 0.0

        # Whose turn it is to TYPE a guess (cycles with TAB among guessers)
        self.typing_player_idx = 0

        # Menu widgets
        self.menu_names = ["Alice", "Bob"]
        self.menu_diff_idx = 0      # 0 = mixed
        self.menu_cat_idx = 0       # 0 = all
        self._build_menu_widgets()

        # Drawing-screen widgets
        self.chat_input = TextInput((0, 0, 10, 10), self.fonts.small,
                                    "type your guess + Enter")
        self.round_end_btn = Button(
            (config.WINDOW_W // 2 - 100, 540, 200, 50), "Next Turn", self.fonts.mid)
        self.game_over_btn = Button(
            (config.WINDOW_W // 2 - 100, 560, 200, 50), "Back to Menu", self.fonts.mid)

        self._tick_played_at = -1

    # ---------------------------------------------------------------- menu --
    def _build_menu_widgets(self):
        cx = config.WINDOW_W // 2
        self.menu_name_input = TextInput((360, 370, 320, 34), self.fonts.small,
                                         "type a name + Enter to add")
        self.menu_buttons = {
            "diff": Button((360, 450, 180, 44), "Difficulty: mixed", self.fonts.small),
            "cat": Button((560, 450, 180, 44), "Category: all", self.fonts.small),
            "remove": Button((760, 450, 180, 44), "Remove last", self.fonts.small),
            "start": Button((cx - 110, 520, 220, 56), "Start Game", self.fonts.mid),
        }

    def _refresh_menu_labels(self):
        diff = (["mixed"] + list(DIFFICULTIES))[self.menu_diff_idx]
        cat = (["all"] + CATEGORIES)[self.menu_cat_idx]
        self.menu_buttons["diff"].label = f"Difficulty: {diff}"
        self.menu_buttons["cat"].label = f"Category: {cat}"

    # ------------------------------------------------------------- camera --
    def _open_camera(self):
        if not _CV_OK:
            return False
        self.cap = cv2.VideoCapture(config.CAM_INDEX)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.CAM_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.CAM_H)
        if not self.cap.isOpened():
            self.cap = None
            return False
        try:
            from vision.hand_tracker import HandTracker
            self.tracker = HandTracker()
        except Exception as e:
            print(f"[FingerDraw] Hand tracking unavailable: {e}")
            self.tracker = None
        return True

    def _close_camera(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None
        if self.tracker is not None:
            self.tracker.close()
            self.tracker = None

    def _read_hand(self):
        """Grab a frame, run tracking, build the cam PiP surface.
        Returns (cursor_canvas | None, gesture)."""
        if self.cap is None:
            return None, "idle"
        ok, frame = self.cap.read()
        if not ok:
            return None, "idle"
        if config.FLIP_HORIZONTAL:
            frame = cv2.flip(frame, 1)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        cursor_cam, gesture = None, "idle"
        if self.tracker is not None:
            res = self.tracker.process(rgb)
            gesture = res.gesture
            if res.found and res.cursor is not None:
                cursor_cam = res.cursor
                # draw skeleton dot on the preview
                import mediapipe as mp
                if res.raw_landmarks is not None:
                    mp.solutions.drawing_utils.draw_landmarks(
                        frame, res.raw_landmarks,
                        mp.solutions.hands.HAND_CONNECTIONS)

        # Build pygame surface for PiP (convert BGR->RGB, transpose)
        disp = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        disp = np.transpose(disp, (1, 0, 2))
        self.cam_surface = pygame.surfarray.make_surface(disp)

        # Map camera coords -> canvas coords
        cursor_canvas = None
        if cursor_cam is not None:
            h, w = frame.shape[:2]
            nx = cursor_cam[0] / w
            ny = cursor_cam[1] / h
            cx, cy, cw, ch = config.CANVAS_RECT
            cursor_canvas = (cx + nx * cw, cy + ny * ch)
        return cursor_canvas, gesture

    # ------------------------------------------------------- drawing logic --
    def _apply_drawing(self, cursor_canvas, gesture):
        """Translate cursor + gesture into canvas strokes (drawer only)."""
        if self.state.phase != GameState.DRAWING:
            return
        cx, cy, cw, ch = config.CANVAS_RECT

        # Convert from screen-space canvas coords to canvas-surface-local coords.
        local = None
        if cursor_canvas is not None:
            lx = (cursor_canvas[0] - cx) / cw * self.canvas.width
            ly = (cursor_canvas[1] - cy) / ch * self.canvas.height
            if 0 <= lx <= self.canvas.width and 0 <= ly <= self.canvas.height:
                local = (lx, ly)

        drawing_now = gesture in ("draw", "erase") and local is not None
        is_eraser = gesture == "erase"

        if drawing_now:
            if not self.canvas.drawing:
                self.canvas.begin_stroke(self.brush_color(),
                                         self.brush_size(), is_eraser)
                self.sound.play("draw")
            self.canvas.extend_stroke(local)
        else:
            if self.canvas.drawing:
                self.canvas.end_stroke()

    def brush_color(self):
        return config.BRUSH_PALETTE[self.brush_color_idx]

    def brush_size(self):
        return config.BRUSH_SIZES[self.brush_size_idx]

    # --------------------------------------------------------- input events --
    def _handle_menu_event(self, e):
        added = self.menu_name_input.handle(e)
        if added:
            if len(self.menu_names) < config.MAX_PLAYERS:
                self.menu_names.append(added)
        for key, btn in self.menu_buttons.items():
            if btn.handle(e):
                if key == "start":
                    self._try_start()
                elif key == "diff":
                    self.menu_diff_idx = (self.menu_diff_idx + 1) % (len(DIFFICULTIES) + 1)
                    self._refresh_menu_labels()
                elif key == "cat":
                    self.menu_cat_idx = (self.menu_cat_idx + 1) % (len(CATEGORIES) + 1)
                    self._refresh_menu_labels()
                elif key == "remove" and len(self.menu_names) > 0:
                    self.menu_names.pop()

    def _try_start(self):
        if len(self.menu_names) < config.MIN_PLAYERS:
            return
        self.state.set_players(self.menu_names)
        self.state.difficulty = (None,) + DIFFICULTIES
        self.state.difficulty = ([None] + list(DIFFICULTIES))[self.menu_diff_idx]
        self.state.category = ([None] + CATEGORIES)[self.menu_cat_idx]
        if not self._open_camera():
            print("[FingerDraw] WARNING: no camera/tracking. "
                  "You can still test the UI, but drawing won't work.")
        self.state.start_game()
        self.typing_player_idx = self._first_guesser()

    def _first_guesser(self):
        for i in range(len(self.state.players)):
            if i != self.state.drawer_idx:
                return i
        return 0

    def _handle_round_event(self, e):
        # Chat typing
        guess = self.chat_input.handle(e)
        if guess is not None:
            result = self.state.submit_guess(self.typing_player_idx, guess)
            if result == "correct":
                self.sound.play("correct")
                self.confetti.burst(config.WINDOW_W // 2, 200)

        if e.type == pygame.KEYDOWN:
            # If actively typing a guess, don't hijack letter keys for brush.
            typing = self.chat_input.active
            if e.key == pygame.K_TAB:
                self._cycle_typing_player()
                return
            if typing:
                return
            self._handle_drawer_keys(e)

    def _cycle_typing_player(self):
        n = len(self.state.players)
        for step in range(1, n + 1):
            idx = (self.typing_player_idx + step) % n
            if idx != self.state.drawer_idx:
                self.typing_player_idx = idx
                return

    def _handle_drawer_keys(self, e):
        if pygame.K_1 <= e.key <= pygame.K_8:
            self.brush_color_idx = e.key - pygame.K_1
        elif e.key == pygame.K_LEFTBRACKET:
            self.brush_size_idx = max(0, self.brush_size_idx - 1)
        elif e.key == pygame.K_RIGHTBRACKET:
            self.brush_size_idx = min(len(config.BRUSH_SIZES) - 1,
                                      self.brush_size_idx + 1)
        elif e.key == pygame.K_z:
            self.canvas.undo()
        elif e.key == pygame.K_c:
            self.canvas.clear()
        elif e.key == pygame.K_s:
            path = save_png(self.canvas.get_surface(), label=self.state.word)
            self.state.chat.append(("", f"saved {path}", "system"))
        elif e.key == pygame.K_r:
            self._toggle_recording()

    def _toggle_recording(self):
        if self.recorder and self.recorder.recording:
            path = self.recorder.stop()
            self.recorder = None
            self.state.chat.append(("", f"saved video {path}", "system"))
        else:
            self.recorder = VideoRecorder(self.canvas.width, self.canvas.height,
                                          label=self.state.word)
            if not self.recorder.recording:
                self.recorder = None
                self.state.chat.append(("", "video recording unavailable", "system"))

    # --------------------------------------------------------------- loop ---
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(config.FPS) / 1000.0

            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    running = False
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                    running = False
                else:
                    self._route_event(e)

            self._update(dt)
            self._render(dt)
            pygame.display.flip()

        self._cleanup()

    def _route_event(self, e):
        ph = self.state.phase
        if ph == GameState.MENU:
            self._handle_menu_event(e)
        elif ph == GameState.DRAWING:
            self._handle_round_event(e)
        elif ph == GameState.ROUND_END:
            if self.round_end_btn.handle(e):
                self._advance_turn()
        elif ph == GameState.GAME_OVER:
            if self.game_over_btn.handle(e):
                self._close_camera()
                self.state.phase = GameState.MENU

    def _advance_turn(self):
        if self.recorder and self.recorder.recording:
            self._toggle_recording()
        self.canvas.clear()
        self.state.next_turn()
        if self.state.phase != GameState.GAME_OVER:
            self.typing_player_idx = self._first_guesser()

    def _update(self, dt):
        prev_phase = self.state.phase
        self.state.update()

        # Round just ended -> sound
        if prev_phase == GameState.DRAWING and self.state.phase == GameState.ROUND_END:
            self.sound.play("round_end")

        # Timer tick sound in last 10 seconds
        if self.state.phase == GameState.DRAWING:
            tl = int(self.state.time_left())
            if tl <= 10 and tl != self._tick_played_at:
                self.sound.play("tick")
                self._tick_played_at = tl

        # Vision + drawing
        if self.state.phase == GameState.DRAWING:
            cursor_canvas, gesture = self._read_hand()
            self.last_cursor_canvas = cursor_canvas
            self.last_gesture = gesture
            self._apply_drawing(cursor_canvas, gesture)
            # video frames
            if self.recorder and self.recorder.recording:
                now = time.time()
                if now - self._last_rec_frame >= 1.0 / config.RECORD_FPS:
                    self.recorder.add(self.canvas.get_surface())
                    self._last_rec_frame = now
        else:
            self.last_cursor_canvas = None
            self.last_gesture = "idle"

        if self.confetti.active:
            self.confetti.update(dt)

    def _render(self, dt):
        ph = self.state.phase
        if ph == GameState.MENU:
            self._refresh_menu_labels()
            diff = ([None] + list(DIFFICULTIES))[self.menu_diff_idx]
            cat = ([None] + CATEGORIES)[self.menu_cat_idx]
            self.ui.draw_menu(self.menu_names, diff, cat,
                              self.menu_buttons, self.menu_name_input)
        elif ph == GameState.GET_READY:
            self.ui.draw_get_ready(self.state)
        elif ph == GameState.DRAWING:
            self.ui.draw_round(
                self.state, self.canvas.get_surface(), self.cam_surface,
                self.last_cursor_canvas, self.last_gesture,
                self.brush_color(), self.brush_size(),
                is_drawer_view=True,  # local multiplayer: drawer & guessers share screen
                chat_input=self.chat_input,
                recording=bool(self.recorder and self.recorder.recording),
            )
            # whose turn to type
            p = self.state.players[self.typing_player_idx]
            self.chat_input.placeholder = f"{p.name}, type guess + Enter (TAB to switch)"
        elif ph == GameState.ROUND_END:
            self.ui.draw_round_end(self.state, self.round_end_btn)
        elif ph == GameState.GAME_OVER:
            self.ui.draw_game_over(self.state, self.game_over_btn)

        if self.confetti.active:
            self.confetti.draw(self.screen)

    def _cleanup(self):
        if self.recorder and self.recorder.recording:
            self.recorder.stop()
        self._close_camera()
        pygame.quit()


def main():
    # In local multiplayer the drawer's word is visible on the shared screen.
    # Guessers are on their honor not to peek — same as passing a phone around.
    game = FingerDraw()
    game.run()


if __name__ == "__main__":
    main()
