"""
game/state.py
=============
The brain of the game — a small state machine independent of rendering and
vision so it's easy to test. The UI reads from it and sends it events
(guesses, timer ticks). Vision never touches it directly.

Phases:
    MENU       -> start screen / player setup
    GET_READY  -> show the drawer their word for a moment
    DRAWING    -> active round; timer counts down; guessers type
    ROUND_END  -> reveal word + per-round scores
    GAME_OVER  -> final standings

Turn order cycles through players; ROUNDS_PER_GAME full cycles = one game.
"""

import time
import config
from words import pick_word


class Player:
    def __init__(self, name):
        self.name = name
        self.score = 0
        self.guessed_this_round = False


class GameState:
    MENU = "menu"
    GET_READY = "get_ready"
    DRAWING = "drawing"
    ROUND_END = "round_end"
    GAME_OVER = "game_over"

    def __init__(self):
        self.phase = self.MENU
        self.players = []
        self.difficulty = None          # None = mixed
        self.category = None            # None = all
        self.drawer_idx = 0
        self.turn_number = 0            # increments every drawer change
        self.word = None
        self.word_category = None
        self.word_difficulty = None
        self._used_words = set()
        self.round_deadline = 0.0
        self.round_started_at = 0.0
        self.get_ready_until = 0.0
        self.chat = []                  # list of (name, text, kind)
        self.revealed_letters = 0
        self._correct_count = 0         # guessers correct this round

    # -- setup ---------------------------------------------------------------
    def set_players(self, names):
        names = [n.strip() for n in names if n.strip()]
        self.players = [Player(n) for n in names]

    def start_game(self):
        if len(self.players) < config.MIN_PLAYERS:
            return False
        for p in self.players:
            p.score = 0
        self.drawer_idx = 0
        self.turn_number = 0
        self._used_words.clear()
        self.chat.clear()
        self._begin_turn()
        return True

    @property
    def total_turns(self):
        return len(self.players) * config.ROUNDS_PER_GAME

    @property
    def drawer(self):
        return self.players[self.drawer_idx] if self.players else None

    # -- turn flow -----------------------------------------------------------
    def _begin_turn(self):
        self.word, self.word_category, self.word_difficulty = pick_word(
            self.difficulty, self.category, exclude=self._used_words
        )
        self._used_words.add(self.word)
        for p in self.players:
            p.guessed_this_round = False
        self.revealed_letters = 0
        self._correct_count = 0
        self.get_ready_until = time.time() + 3.0
        self.phase = self.GET_READY

    def update(self):
        """Call every frame to advance timers."""
        now = time.time()
        if self.phase == self.GET_READY and now >= self.get_ready_until:
            self.round_started_at = now
            self.round_deadline = now + config.ROUND_SECONDS
            self.phase = self.DRAWING
        elif self.phase == self.DRAWING:
            self._update_hints(now)
            if now >= self.round_deadline or self._all_guessed():
                self._end_round()

    def time_left(self):
        if self.phase != self.DRAWING:
            return config.ROUND_SECONDS
        return max(0.0, self.round_deadline - time.time())

    def time_fraction_left(self):
        return self.time_left() / config.ROUND_SECONDS

    def _update_hints(self, now):
        frac = self.time_fraction_left()
        want = 0
        if frac <= config.HINT_FIRST_LETTER_AT:
            want = 1
        if frac <= config.HINT_SECOND_LETTER_AT:
            want = 2
        self.revealed_letters = min(want, len(self.word))

    def hint_string(self):
        """Underscored word with the revealed prefix letters shown."""
        out = []
        for i, ch in enumerate(self.word):
            if ch == " ":
                out.append("  ")
            elif i < self.revealed_letters:
                out.append(ch.upper())
            else:
                out.append("_")
        return " ".join(out)

    def _all_guessed(self):
        guessers = [p for i, p in enumerate(self.players) if i != self.drawer_idx]
        return guessers and all(p.guessed_this_round for p in guessers)

    # -- guessing ------------------------------------------------------------
    def submit_guess(self, player_idx, text):
        """
        Returns "correct" | "close" | "normal". Correct guesses score points;
        the guess text is NOT echoed to chat if correct (so it isn't spoiled).
        """
        text = text.strip()
        if not text:
            return "normal"
        player = self.players[player_idx]

        # The drawer can't guess.
        if player_idx == self.drawer_idx:
            self.chat.append((player.name, "(can't guess while drawing)", "system"))
            return "normal"

        if player.guessed_this_round:
            self.chat.append((player.name, text, "normal"))
            return "normal"

        if text.lower() == self.word.lower():
            self._award_correct(player)
            self.chat.append((player.name, "guessed the word!", "correct"))
            return "correct"

        # "close" = off by a small edit distance (gives feedback without spoiling)
        if self._is_close(text.lower(), self.word.lower()):
            self.chat.append((player.name, text, "normal"))
            self.chat.append(("", f"'{text}' is close!", "system"))
            return "close"

        self.chat.append((player.name, text, "normal"))
        return "normal"

    def _award_correct(self, player):
        player.guessed_this_round = True
        frac = self.time_fraction_left()
        pts = config.GUESS_BASE_POINTS + int(config.GUESS_TIME_BONUS * frac)
        player.score += pts
        self._correct_count += 1
        self.drawer.score += config.DRAWER_POINTS_PER_CORRECT

    @staticmethod
    def _is_close(a, b):
        if abs(len(a) - len(b)) > 1:
            return False
        # Levenshtein <= 1
        if a == b:
            return True
        if len(a) > len(b):
            a, b = b, a
        if len(b) - len(a) == 1:          # one insertion
            for i in range(len(b)):
                if a == b[:i] + b[i + 1:]:
                    return True
            return False
        diff = sum(1 for x, y in zip(a, b) if x != y)  # equal length: one sub
        return diff == 1

    # -- round / game transitions -------------------------------------------
    def _end_round(self):
        self.phase = self.ROUND_END
        self.chat.append(("", f"The word was: {self.word.upper()}", "system"))

    def next_turn(self):
        self.turn_number += 1
        if self.turn_number >= self.total_turns:
            self.phase = self.GAME_OVER
            return
        self.drawer_idx = (self.drawer_idx + 1) % len(self.players)
        self.chat.clear()
        self._begin_turn()

    def standings(self):
        return sorted(self.players, key=lambda p: p.score, reverse=True)
