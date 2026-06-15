"""
vision/hand_tracker.py
======================
Wraps MediaPipe Hands and turns raw landmarks into a clean, game-ready signal:

    HandResult(
        found:        bool          # is a hand visible this frame?
        cursor:       (x, y) | None # smoothed fingertip in CAMERA pixel coords
        gesture:      "draw" | "erase" | "idle"
        raw_landmarks: list | None  # for drawing the skeleton overlay
    )

Robustness features for the "handle common issues" requirement:
  * One-Euro smoothing on the cursor (see smoothing.py).
  * Pinch detection uses hysteresis (separate on/off thresholds) so the pen
    doesn't flicker on/off at the boundary.
  * Teleport rejection: implausible jumps (tracking glitches) are ignored.
  * Tracking-loss grace: a few dropped frames don't immediately lift the pen.
  * If MediaPipe isn't installed, a clear error explains how to fix it.
"""

import time
import math

import config
from vision.smoothing import Vec2OneEuro

try:
    import mediapipe as mp
    _MP_OK = True
except Exception:  # pragma: no cover
    _MP_OK = False


# MediaPipe hand landmark indices we care about.
WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
INDEX_PIP = 6
MIDDLE_TIP = 12
MIDDLE_PIP = 10
RING_TIP = 16
RING_PIP = 14
PINKY_TIP = 20
PINKY_PIP = 18
FINGER_TIPS = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
FINGER_PIPS = [INDEX_PIP, MIDDLE_PIP, RING_PIP, PINKY_PIP]


class HandResult:
    __slots__ = ("found", "cursor", "gesture", "raw_landmarks")

    def __init__(self, found, cursor, gesture, raw_landmarks):
        self.found = found
        self.cursor = cursor
        self.gesture = gesture
        self.raw_landmarks = raw_landmarks


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


class HandTracker:
    def __init__(self):
        if not _MP_OK:
            raise RuntimeError(
                "mediapipe is not installed. Run:  pip install -r requirements.txt"
            )
        self._hands = mp.solutions.hands.Hands(
            static_image_mode=False,
            max_num_hands=config.MAX_HANDS,
            min_detection_confidence=config.DETECTION_CONFIDENCE,
            min_tracking_confidence=config.TRACKING_CONFIDENCE,
        )
        self._smoother = Vec2OneEuro(
            config.OEF_MIN_CUTOFF, config.OEF_BETA, config.OEF_D_CUTOFF
        )
        self._pinch_engaged = False
        self._lost_frames = 0
        self._last_cursor = None
        # canvas diagonal proxy for jump rejection (camera resolution)
        self._diag = math.hypot(config.CAM_W, config.CAM_H)

    # -- gesture helpers -----------------------------------------------------
    def _extended_fingers(self, lms):
        """Count non-thumb fingers whose tip is above (smaller y) its PIP."""
        count = 0
        for tip, pip in zip(FINGER_TIPS, FINGER_PIPS):
            if lms[tip].y < lms[pip].y:   # image y grows downward
                count += 1
        return count

    def _pinch_distance(self, lms):
        """Normalized distance between index tip and thumb tip."""
        return math.hypot(
            lms[INDEX_TIP].x - lms[THUMB_TIP].x,
            lms[INDEX_TIP].y - lms[THUMB_TIP].y,
        )

    def _classify(self, lms):
        """Return one of 'draw', 'erase', 'idle' with hysteresis on pinch."""
        extended = self._extended_fingers(lms)

        # Open palm -> erase mode (takes priority).
        if extended >= config.ERASE_GESTURE_MIN_EXTENDED:
            self._pinch_engaged = False
            return "erase"

        # Pinch (index+thumb) OR a lone extended index both mean "draw".
        pinch = self._pinch_distance(lms)
        index_up = lms[INDEX_TIP].y < lms[INDEX_PIP].y
        others_down = extended <= 1  # only index (or none) extended

        if self._pinch_engaged:
            # stay engaged until we clearly release (hysteresis)
            if pinch > config.PINCH_OFF_THRESHOLD and not (index_up and others_down):
                self._pinch_engaged = False
        else:
            if pinch < config.PINCH_ON_THRESHOLD:
                self._pinch_engaged = True

        if self._pinch_engaged or (index_up and others_down):
            return "draw"
        return "idle"

    # -- main entry ----------------------------------------------------------
    def process(self, frame_rgb):
        """
        frame_rgb: HxWx3 RGB numpy array (already flipped if desired).
        Returns a HandResult.
        """
        h, w = frame_rgb.shape[:2]
        res = self._hands.process(frame_rgb)
        now = time.time()

        if not res.multi_hand_landmarks:
            # Tracking loss: hold the last cursor briefly so short dropouts
            # don't chop strokes into pieces.
            self._lost_frames += 1
            if self._lost_frames <= config.TRACKING_LOST_GRACE_FRAMES and self._last_cursor:
                return HandResult(True, self._last_cursor, "idle", None)
            self._smoother.reset()
            self._last_cursor = None
            return HandResult(False, None, "idle", None)

        self._lost_frames = 0
        lms = res.multi_hand_landmarks[0].landmark

        # Raw cursor in pixels.
        tip = lms[config.CURSOR_LANDMARK]
        raw = (tip.x * w, tip.y * h)

        # Teleport rejection: ignore physically implausible jumps.
        if self._last_cursor is not None:
            if _dist(raw, self._last_cursor) > config.MAX_JUMP_FRAC * self._diag:
                # treat as a glitch; reuse last good point this frame
                raw = self._last_cursor

        smooth = self._smoother(raw, now)
        self._last_cursor = smooth

        gesture = self._classify(lms)
        return HandResult(True, smooth, gesture, res.multi_hand_landmarks[0])

    def close(self):
        self._hands.close()
