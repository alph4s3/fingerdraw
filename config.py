"""
config.py
=========
Central place for every tunable in FingerDraw.io. Tweak here instead of
hunting through the codebase. Values are grouped by subsystem.
"""

# ----------------------------------------------------------------------------
# Window / rendering
# ----------------------------------------------------------------------------
WINDOW_W = 1280
WINDOW_H = 720
FPS = 60

# Layout: the canvas is the big drawing area; the webcam feed is a small PiP.
CANVAS_RECT = (20, 90, 820, 560)        # x, y, w, h  (left, large)
CAM_PIP_RECT = (860, 90, 400, 225)      # x, y, w, h  (top-right, small)
CHAT_RECT = (860, 335, 400, 315)        # x, y, w, h  (below cam)

# Colors (R, G, B)
COL_BG = (18, 18, 24)
COL_PANEL = (30, 30, 40)
COL_PANEL_LIGHT = (44, 44, 58)
COL_TEXT = (235, 235, 240)
COL_TEXT_DIM = (150, 150, 165)
COL_ACCENT = (94, 169, 255)
COL_GREEN = (76, 209, 132)
COL_RED = (235, 96, 96)
COL_CANVAS_BG = (252, 252, 250)

# Brush palette the drawer can cycle through (keyboard 1-8 or on-screen).
BRUSH_PALETTE = [
    (20, 20, 20),     # black
    (235, 96, 96),    # red
    (76, 209, 132),   # green
    (94, 169, 255),   # blue
    (255, 193, 64),   # yellow
    (190, 120, 255),  # purple
    (255, 140, 70),   # orange
    (252, 252, 250),  # white (acts like eraser on white bg too)
]
BRUSH_SIZES = [4, 8, 14, 22]            # cycle with [ and ]
DEFAULT_BRUSH_SIZE_IDX = 1
ERASER_SIZE = 40

# ----------------------------------------------------------------------------
# Camera
# ----------------------------------------------------------------------------
CAM_INDEX = 0
CAM_W = 640
CAM_H = 480
FLIP_HORIZONTAL = True                  # mirror so movement feels natural

# ----------------------------------------------------------------------------
# Hand tracking / MediaPipe
# ----------------------------------------------------------------------------
MAX_HANDS = 1
DETECTION_CONFIDENCE = 0.6
TRACKING_CONFIDENCE = 0.6

# Gesture thresholds -----------------------------------------------------------
# "Pinch" = index tip and thumb tip close together (normalized distance).
PINCH_ON_THRESHOLD = 0.055              # below this -> pinch engaged (draw)
PINCH_OFF_THRESHOLD = 0.075             # hysteresis so it doesn't flicker
# "Open palm" (all fingers extended) toggles ERASE mode.
ERASE_GESTURE_MIN_EXTENDED = 4          # >= this many extended fingers -> erase

# Which finger to track for the cursor (8 = index fingertip landmark).
CURSOR_LANDMARK = 8

# ----------------------------------------------------------------------------
# Smoothing (One-Euro filter) — kills jitter while staying responsive.
# ----------------------------------------------------------------------------
OEF_MIN_CUTOFF = 1.2     # lower = smoother but laggier
OEF_BETA = 0.012         # higher = more responsive to fast motion
OEF_D_CUTOFF = 1.0

# Tracking-loss grace: keep last cursor for N frames before "lifting the pen".
TRACKING_LOST_GRACE_FRAMES = 5
# Reject teleport jumps larger than this fraction of canvas diagonal.
MAX_JUMP_FRAC = 0.35

# ----------------------------------------------------------------------------
# Game rules
# ----------------------------------------------------------------------------
MIN_PLAYERS = 2
MAX_PLAYERS = 8
ROUND_SECONDS = 80
ROUNDS_PER_GAME = 3                      # full cycles through all players
HINT_FIRST_LETTER_AT = 0.66             # reveal 1st letter after 66% time gone
HINT_SECOND_LETTER_AT = 0.40            # reveal 2nd letter after 60% gone

# Scoring: drawer + guessers both earn; faster guess = more points.
GUESS_BASE_POINTS = 100
GUESS_TIME_BONUS = 200                  # scaled by fraction of time remaining
DRAWER_POINTS_PER_CORRECT = 50

# ----------------------------------------------------------------------------
# Audio (files optional; missing files just disable that sound)
# ----------------------------------------------------------------------------
SOUND_FILES = {
    "draw": "assets/sounds/draw.wav",
    "correct": "assets/sounds/correct.wav",
    "tick": "assets/sounds/tick.wav",
    "round_end": "assets/sounds/round_end.wav",
}

# ----------------------------------------------------------------------------
# Recording
# ----------------------------------------------------------------------------
RECORDINGS_DIR = "recordings"
RECORD_FPS = 20
