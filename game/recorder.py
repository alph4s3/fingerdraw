"""
game/recorder.py
================
Save the drawing canvas as:
  * a PNG snapshot (instant), or
  * an MP4 video recorded over the course of a round.

Video uses OpenCV's VideoWriter. We accept pygame Surfaces and convert them
to BGR numpy frames. If OpenCV's mp4 codec is unavailable on a platform we
fall back to .avi (MJPG), which is near-universally writable.
"""

import os
import time
import numpy as np
import pygame
import config

try:
    import cv2
    _CV_OK = True
except Exception:
    _CV_OK = False


def _ensure_dir():
    os.makedirs(config.RECORDINGS_DIR, exist_ok=True)


def surface_to_bgr(surface):
    """pygame Surface (RGB) -> HxWx3 BGR uint8 array for OpenCV."""
    arr = pygame.surfarray.array3d(surface)      # (W, H, 3) RGB
    arr = np.transpose(arr, (1, 0, 2))           # -> (H, W, 3)
    return arr[:, :, ::-1].copy()                # RGB -> BGR


def save_png(surface, label="drawing"):
    _ensure_dir()
    ts = time.strftime("%Y%m%d_%H%M%S")
    path = os.path.join(config.RECORDINGS_DIR, f"{label}_{ts}.png")
    pygame.image.save(surface, path)
    return path


class VideoRecorder:
    """Records a sequence of canvas frames to a video file."""
    def __init__(self, width, height, label="round"):
        self.ok = _CV_OK
        self.writer = None
        self.path = None
        if not self.ok:
            return
        _ensure_dir()
        ts = time.strftime("%Y%m%d_%H%M%S")
        # Try mp4 first, fall back to avi.
        for ext, codec in (("mp4", "mp4v"), ("avi", "MJPG")):
            path = os.path.join(config.RECORDINGS_DIR, f"{label}_{ts}.{ext}")
            fourcc = cv2.VideoWriter_fourcc(*codec)
            w = cv2.VideoWriter(path, fourcc, config.RECORD_FPS, (width, height))
            if w.isOpened():
                self.writer = w
                self.path = path
                break

    @property
    def recording(self):
        return self.writer is not None

    def add(self, surface):
        if self.writer is not None:
            self.writer.write(surface_to_bgr(surface))

    def stop(self):
        if self.writer is not None:
            self.writer.release()
            self.writer = None
        return self.path
