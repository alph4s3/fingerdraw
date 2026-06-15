# 🎨 FingerDraw.io

## Please create your own venv as it is recommended 
A camera-based take on Skribbl.io. Draw in the **air** with your finger in
front of a webcam — one player draws a secret word, everyone else guesses it
in the chat box. Real-time finger tracking with OpenCV + MediaPipe, a smooth
Pygame game feel, scoring, timers, hints, confetti, and recording.

```
        webcam  ──►  MediaPipe Hands  ──►  gesture + smoothed fingertip
                                              │
                                              ▼
                                       virtual canvas  ──►  Pygame UI + game loop
```

---

## ✨ Features

- **Air drawing** — track your index fingertip; **pinch** (index+thumb) or
  point your **index finger** to draw, **open palm** to erase.
- **Smooth & responsive** — One-Euro filter kills hand jitter without adding
  lag; teleport rejection and a tracking-loss grace period keep strokes clean
  under bad lighting or brief dropouts.
- **Full game loop** — lobby → get-ready → timed drawing round → results →
  next turn → final standings. 2–8 local players, turn-based.
- **Brush controls** — 8 colors, 4 sizes, undo, clear, eraser.
- **Word system** — 200+ words across 8 categories with easy/medium/hard
  difficulty; pick a category and difficulty in the menu.
- **Scoring + hints** — faster guesses score more; first/second letters get
  revealed as time runs low.
- **Polish** — confetti on a correct guess, optional sound effects, live
  finger trail and cursor ring.
- **Recording** — save the canvas as a **PNG** (`S`) or record the round to
  **MP4/AVI** (`R`). Files land in `recordings/`.

---

## 🚀 Quick start

```bash
# 1. (recommended) create a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. install dependencies
pip install -r requirements.txt

# 3. run — that's it
python main.py
```

> **Python version:** MediaPipe currently supports CPython **3.9–3.11**.
> If `pip install mediapipe` fails, check your Python version with
> `python --version`.

On first launch you'll see the **menu**: add player names (type + Enter),
choose difficulty/category, then **Start Game**. Grant camera permission when
prompted.

---

## 🎮 Controls

**Drawer (active player):**

| Action | How |
|---|---|
| Draw | Pinch index + thumb, **or** point your index finger |
| Erase | Open palm (4–5 fingers extended) |
| Pick color | Keys `1`–`8` |
| Brush size | `[` smaller · `]` bigger |
| Undo stroke | `Z` |
| Clear canvas | `C` |
| Save PNG | `S` |
| Record video on/off | `R` |

**Guessers:**

| Action | How |
|---|---|
| Type a guess | Click the chat box, type, press **Enter** |
| Switch who's typing | `TAB` (cycles through guessers) |

**Anywhere:** `ESC` to quit.

Local multiplayer shares one screen, so the word is visible — pass-the-keyboard
style, on the honor system (just like passing a phone around the table).

---

## 🗂 Project structure

```
fingerdraw/
├── main.py              # Entry point + main loop, camera, event routing
├── config.py            # Every tunable: gestures, smoothing, layout, timing
├── words.py             # 200+ categorized words by difficulty
├── requirements.txt
├── README.md
├── vision/
│   ├── hand_tracker.py  # MediaPipe wrapper → cursor + gesture (robust)
│   └── smoothing.py     # One-Euro filter (jitter reduction)
├── game/
│   ├── canvas.py        # Strokes, undo, clear, erase, image export
│   ├── state.py         # Turn/round/score state machine, guessing, hints
│   ├── ui.py            # All Pygame rendering + widgets (chat, buttons)
│   ├── effects.py       # Confetti particles + sound manager
│   └── recorder.py      # PNG snapshot + MP4/AVI video recorder
├── assets/sounds/       # Optional .wav files (draw/correct/tick/round_end)
└── recordings/          # Saved images & videos appear here
```

---

## 🔧 Tuning the experience

Open **`config.py`**. Common tweaks:

- Tracking feels **laggy** → lower `OEF_MIN_CUTOFF` slightly, raise `OEF_BETA`.
- Tracking feels **jittery** → raise `OEF_MIN_CUTOFF`.
- Pinch triggers too easily / not enough → adjust `PINCH_ON_THRESHOLD` and
  `PINCH_OFF_THRESHOLD` (keep ON < OFF for hysteresis).
- Strokes break up in poor light → raise `TRACKING_LOST_GRACE_FRAMES`.
- Round length / scoring → `ROUND_SECONDS`, `GUESS_BASE_POINTS`, etc.

---

## 🔊 Sound effects (optional)

Drop these `.wav` files in `assets/sounds/` to enable audio. The game runs
silently (no crash) if they're missing:

- `draw.wav` · `correct.wav` · `tick.wav` · `round_end.wav`

---

## 🧩 Troubleshooting

- **"mediapipe is not installed"** — `pip install -r requirements.txt`; ensure
  Python 3.9–3.11.
- **Black / no camera feed** — close other apps using the webcam; try changing
  `CAM_INDEX` in `config.py` (0, 1, 2…).
- **Drawing is laggy** — close heavy background apps; MediaPipe is CPU-bound.
  Reduce `CAM_W`/`CAM_H` in `config.py`.
- **Hand not detected** — improve lighting, keep your whole hand in frame, and
  face your palm toward the camera.

---

## 🛣 Roadmap (online multiplayer)

The architecture is already split so networking can be added cleanly:
`GameState` is transport-agnostic, and the canvas serializes to strokes. A
future `net/` module could sync stroke points + chat over WebSockets while each
client renders locally with the existing `ui.py`.

---

Made for fun. Wave at your webcam and start scribbling. ✏️
