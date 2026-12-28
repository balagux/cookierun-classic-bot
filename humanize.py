"""Best-effort human-like timing and touch helpers.

IMPORTANT: No timing trick can guarantee that an account avoids a ban.
Server-side pattern detection, player reports and game integrity checks can
still act on automated play.  This module only softens the most obvious
machine-like tells:

* identical tap coordinates and zero press duration
* fixed reaction/poll intervals
* nonstop sessions with no breaks

It does NOT spoof device identifiers, IP addresses, or emulator fingerprints.
"""

import random
import time

# Disabled by default so unit tests and library callers keep deterministic
# timing.  bot.main()/main.py enable it for real runs unless --no-humanize.
ENABLED = False
_rng = random.Random()


def is_enabled():
    return ENABLED


def set_enabled(enabled):
    """Enable/disable human-like pacing. Returns the previous state."""
    global ENABLED
    previous = ENABLED
    ENABLED = bool(enabled)
    return previous


def tap_jitter(x, y, bounds=(1280, 720), rng=None):
    """Return a jittered tap coordinate (Gaussian near target, clipped)."""
    r = rng or _rng
    if not ENABLED:
        return (x + r.randint(-15, 15), y + r.randint(-15, 15))
    dx = int(round(r.gauss(0.0, 4.2)))
    dy = int(round(r.gauss(0.0, 4.2)))
    if r.random() < 0.14:  # occasional thumb drift, still near the target
        dx += r.choice((-1, 1)) * r.randint(3, 7)
        dy += r.choice((-1, 1)) * r.randint(2, 5)
    dx = max(-18, min(18, dx))
    dy = max(-18, min(18, dy))
    width, height = bounds
    return (
        max(0, min(width - 1, x + dx)),
        max(0, min(height - 1, y + dy)),
    )


def tap_hold_ms(rng=None):
    """Press duration for a human-like touch (most people tap 50-130 ms)."""
    r = rng or _rng
    return int(max(45, min(180, round(r.gauss(82.0, 22.0)))))


def pre_tap_delay(rng=None):
    """Tiny reaction pause before touching the screen (returns the delay)."""
    if not ENABLED:
        return 0.0
    r = rng or _rng
    delay = max(0.04, min(0.28, r.gauss(0.11, 0.045)))
    time.sleep(delay)
    return delay


def reaction_delay(rng=None):
    """Pause between noticing a screen and acting on it."""
    r = rng or _rng
    return max(0.12, min(0.42, r.gauss(0.22, 0.07)))


def poll_interval(base=0.25, rng=None):
    """Randomised main-loop polling interval around ``base``."""
    r = rng or _rng
    if not ENABLED:
        return base
    return max(0.05, base * r.uniform(0.7, 1.35))


def time_scale(rng=None):
    """Multiplier (0.8-1.25) for refresh/transition waits."""
    r = rng or _rng
    if not ENABLED:
        return 1.0
    return r.uniform(0.8, 1.25)


def between_run_delay(base_range=(0.5, 1.0), rng=None):
    """Delay before the next run, with occasional natural hesitations."""
    r = rng or _rng
    low, high = base_range
    delay = r.uniform(low, high)
    if not ENABLED:
        return delay
    roll = r.random()
    if roll < 0.10:
        delay += r.uniform(2.5, 7.0)  # "checking phone" pause
    elif roll < 0.35:
        delay += r.uniform(0.6, 1.8)  # small hesitation
    return delay


def anti_bot_think_delay(rng=None):
    """Pause before answering an Anti-Bot card puzzle."""
    r = rng or _rng
    return max(0.35, min(1.4, r.gauss(0.75, 0.22)))


def anti_bot_ack_delay(base=0.35, rng=None):
    """Wait after tapping an Anti-Bot card; returns base when disabled."""
    if not ENABLED:
        return base
    r = rng or _rng
    return max(0.25, min(0.65, base + r.uniform(-0.06, 0.22)))


def scaled_scroll(distance, duration, rng=None):
    """Slightly vary swipe length and speed for list scrolling."""
    r = rng or _rng
    if not ENABLED:
        return distance, duration
    scaled_distance = int(distance * r.uniform(0.9, 1.1))
    scaled_duration = int(max(120, duration * r.uniform(0.85, 1.3)))
    return scaled_distance, scaled_duration


class HumanPacer:
    """Schedules natural pauses between runs so sessions are not nonstop.

    Every 4-10 completed runs the bot takes a short rest (20-75 s); every
    3-5 short rests it takes a longer rest (3-8 min), similar to a person
    stepping away from the emulator.
    """

    def __init__(self, rng=None):
        self._rng = rng or random.Random()
        self.runs_since_break = 0
        self.breaks_taken = 0
        self._next_break_at = self._rng.randint(4, 10)
        self._breaks_until_long = self._rng.randint(3, 5)

    @property
    def next_break_at(self):
        return self._next_break_at

    def record_run(self):
        self.runs_since_break += 1

    def break_due(self):
        return self.runs_since_break >= self._next_break_at

    def take_break(self):
        """Consume a due break and return ``(seconds, kind)``."""
        r = self._rng
        self.runs_since_break = 0
        self.breaks_taken += 1
        self._next_break_at = r.randint(4, 10)
        self._breaks_until_long -= 1
        if self._breaks_until_long <= 0:
            self._breaks_until_long = r.randint(3, 5)
            return r.uniform(180.0, 480.0), "long"
        return r.uniform(20.0, 75.0), "short"
