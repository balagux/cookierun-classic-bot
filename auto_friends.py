"""CookieRun Classic auto add-friends worker (Thai client, 1280x720).

Opens the Friends popup (from the main menu), switches to the
"เพื่อนใหม่" (new friends / recommended players) tab and sends a friend
request ("คำขอเป็นเพื่อน") to every addable player in the list.  When the
whole list has been processed it taps "แนะนำอีกครั้ง" (refresh) to load a
new batch and keeps going.

Notes from live testing:
  * A successful request shows the toast "ส่งคำขอเป็นเพื่อนแล้ว!" for ~2.5s
    (the whole screen dims while it is visible) and the row button turns
    dark with a check mark afterwards.
  * Some recommended players already have 300/300 friends: the toast says
    "เพิ่มเพื่อนไม่ได้ เนื่องจากรายชื่อเพื่อนของผู้เล่นนี้เต็มแล้ว" and the
    button stays bright.  Those rows are skipped for the current list.
  * The worker stops when the player asks (STOP / Ctrl+C), when the
    configured request limit is reached, or when several refreshed lists
    in a row yield no new request (e.g. daily limit reached / no more
    candidates).  An unexpected modal popup is saved to friends_results/
    and stops the worker safely.
"""

import random
import time
from datetime import datetime
from pathlib import Path

import cv2

import adb
from config import TEMPLATE_DIR
from runtime_paths import APP_DIR

TEMPLATE_SUBDIR = "friends"

# Template match regions (x1, y1, x2, y2) at 1280x720.
REGION_ICON = (730, 250, 860, 360)         # "เพื่อน" icon on the main menu right column
REGION_REFRESH = (200, 100, 520, 200)      # "แนะนำอีกครั้ง" button (only on the new-friends tab)
REGION_CLOSE_X = (940, 20, 1070, 120)      # popup close X (present on every popup tab)
REGION_REQUESTS = (740, 190, 1035, 620)    # request-button column inside the list
REGION_TOAST = (250, 250, 1050, 460)       # toast text box
POPUP_AREA = (240, 40, 1040, 680)           # whole popup; toasts dim this area by ~45%
DIM_MEAN_THRESHOLD = 135.0

REQUEST_THRESHOLD = 0.82
TOAST_THRESHOLD = 0.80
DEFAULT_THRESHOLD = 0.85

# Fixed tap coordinates (x, y) at 1280x720
COORDS = {
    "tab_newfriends": (566, 78),   # "เพื่อนใหม่" tab header (inactive state cannot be template-matched)
}

# Fallback button centers when a screen has no template hit yet.
REQUEST_ROW_SPACING = 108
BLOCK_ROW_RADIUS = 40


class FriendsCancelled(RuntimeError):
    """Raised when the caller asks the worker to stop."""


def _now():
    return datetime.now().strftime("%H:%M:%S")


def log(message):
    print(f"[FRIENDS {_now()}] {message}", flush=True)


class FriendBank:
    """Loads friends templates and performs cached template matching."""

    def __init__(self, template_dir=None):
        base = Path(template_dir) if template_dir else Path(TEMPLATE_DIR)
        self.root = base / TEMPLATE_SUBDIR
        self._color = {}
        self._gray = {}

    def _load(self, name):
        if name not in self._color:
            path = self.root / f"{name}.png"
            image = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if image is None:
                raise FileNotFoundError(f"Missing friends template: {path}")
            self._color[name] = image
            self._gray[name] = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return self._color[name], self._gray[name]

    @staticmethod
    def _match(area, template):
        if area.size == 0 or area.shape[0] < template.shape[0] or area.shape[1] < template.shape[1]:
            return None
        result = cv2.matchTemplate(area, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        h, w = template.shape[:2]
        return float(max_val), (int(max_loc[0] + w // 2), int(max_loc[1] + h // 2))

    def _prepare(self, screen, name, region, gray):
        color_tpl, gray_tpl = self._load(name)
        ox, oy = 0, 0
        scr = screen
        if region is not None:
            x1, y1, x2, y2 = region
            scr = screen[max(0, y1):y2, max(0, x1):x2]
            ox, oy = x1, y1
        tpl = gray_tpl if gray else color_tpl
        if gray and scr.ndim == 3:
            scr = cv2.cvtColor(scr, cv2.COLOR_BGR2GRAY)
        return scr, tpl, ox, oy

    def find(self, screen, name, region=None, threshold=DEFAULT_THRESHOLD, gray=False):
        """Return (score, (cx, cy)) for the best match or None below threshold."""
        scr, tpl, ox, oy = self._prepare(screen, name, region, gray)
        hit = self._match(scr, tpl)
        if hit is None:
            return None
        score, (cx, cy) = hit
        if score >= threshold:
            return score, (cx + ox, cy + oy)
        return None

    def find_all(self, screen, name, region=None, threshold=REQUEST_THRESHOLD, gray=False):
        """Return every non-overlapping match above threshold as [(score, (cx, cy))]."""
        scr, tpl, ox, oy = self._prepare(screen, name, region, gray)
        if scr.size == 0 or scr.shape[0] < tpl.shape[0] or scr.shape[1] < tpl.shape[1]:
            return []
        result = cv2.matchTemplate(scr, tpl, cv2.TM_CCOEFF_NORMED)
        th, tw = tpl.shape[:2]
        found = []
        rr = result.copy()
        while True:
            _, max_val, _, max_loc = cv2.minMaxLoc(rr)
            if max_val < threshold:
                break
            cx = int(max_loc[0] + tw // 2 + ox)
            cy = int(max_loc[1] + th // 2 + oy)
            found.append((float(max_val), (cx, cy)))
            rx1, ry1 = max(0, max_loc[0] - tw // 2), max(0, max_loc[1] - th // 2)
            rx2, ry2 = min(rr.shape[1], max_loc[0] + tw // 2), min(rr.shape[0], max_loc[1] + th // 2)
            rr[ry1:ry2, rx1:rx2] = -1.0
        return found


class AutoFriendsBot:
    """Sends friend requests to recommended players until nothing is addable."""

    def __init__(self, device_ip="127.0.0.1", device_port=5555, *,
                 max_requests=0, max_refreshes=0, max_empty_refreshes=4,
                 bank=None, on_tick=None, stop_event=None):
        self.ip = str(device_ip)
        self.port = int(device_port)
        self.max_requests = max(0, int(max_requests))
        self.max_refreshes = max(0, int(max_refreshes))
        self.max_empty_refreshes = max(1, int(max_empty_refreshes))
        self.bank = bank or FriendBank()
        self.on_tick = on_tick
        self.stop_event = stop_event
        self.results_dir = Path(APP_DIR) / "friends_results"
        self.requested = 0
        self.failed_full = 0
        self.failed_unknown = 0
        self.refreshes = 0
        self.blocked = []  # (cx, cy) buttons that failed in the current list

    # ------------------------------------------------------------------ input
    def _stop_requested(self):
        return bool(self.stop_event is not None and self.stop_event.is_set())

    def _stop_check(self):
        if self._stop_requested():
            raise FriendsCancelled("stop requested")

    def _sleep(self, seconds):
        if self._stop_requested():
            raise FriendsCancelled("stop requested")
        time.sleep(seconds)

    def _pause(self, lo=0.28, hi=0.55):
        self._sleep(random.uniform(lo, hi))

    def _tap(self, x, y, after=0.45):
        log(f"tap ({int(x)}, {int(y)})")
        adb.device_tap(self.ip, self.port, int(x), int(y))
        self._sleep(after)

    def _capture(self):
        last_error = None
        for attempt in range(4):
            try:
                screen = adb.device_capture_screen(self.ip, self.port)
                if screen is not None and screen.shape[:2] == (720, 1280):
                    return screen
                last_error = f"unexpected screen shape {None if screen is None else screen.shape}"
            except Exception as exc:  # transient ADB hiccups
                last_error = str(exc)
            self._sleep(0.6 * (attempt + 1))
        raise RuntimeError(f"Screen capture failed: {last_error}")

    def _save_debug(self, screen, prefix):
        try:
            self.results_dir.mkdir(parents=True, exist_ok=True)
            path = self.results_dir / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            cv2.imwrite(str(path), screen)
            log(f"saved screenshot {path.name}")
        except Exception as exc:
            log(f"could not save screenshot: {exc}")

    # -------------------------------------------------------------- classify
    @staticmethod
    def _dimmed(screen):
        x1, y1, x2, y2 = POPUP_AREA
        patch = screen[y1:y2, x1:x2]
        if patch.size == 0:
            return False
        return float(cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY).mean()) < DIM_MEAN_THRESHOLD

    def classify(self, screen):
        # Templates still match while a toast dims the screen, so check the
        # popup layout first and use the dim signal only to flag a toast.
        hit = self.bank.find(screen, "newfriends_refresh", REGION_REFRESH, threshold=DEFAULT_THRESHOLD)
        if hit:
            if self._dimmed(screen):
                return "TOAST", None
            return "NEW_FRIENDS", hit
        hit = self.bank.find(screen, "popup_close_x", REGION_CLOSE_X, threshold=DEFAULT_THRESHOLD)
        if hit:
            if self._dimmed(screen):
                return "TOAST", None
            return "POPUP_OTHER", hit
        hit = self.bank.find(screen, "friends_icon", REGION_ICON, threshold=DEFAULT_THRESHOLD)
        if hit:
            return "MAINMENU", hit
        if self._dimmed(screen):
            return "TOAST", None
        return "UNKNOWN", None

    def _wait_undimmed(self, timeout=8.0):
        """Poll until a toast/modal stops dimming the screen. Returns screen or None."""
        deadline = time.monotonic() + timeout
        screen = None
        while time.monotonic() < deadline:
            self._sleep(0.25)
            screen = self._capture()
            if not self._dimmed(screen):
                return screen
        return None

    # --------------------------------------------------------------- phases
    def _ensure_new_friends_tab(self, screen):
        """Bring the game to the Friends popup on the 'เพื่อนใหม่' tab."""
        for _ in range(10):
            self._stop_check()
            state, hit = self.classify(screen)
            if state == "TOAST":
                log("toast is showing — waiting for it to close")
                screen = self._wait_undimmed(8.0)
                if screen is None:
                    self._save_debug(self._capture(), "blocking_popup_start")
                    raise RuntimeError(
                        "A modal message is blocking the screen; see the saved screenshot."
                    )
                continue
            if state == "NEW_FRIENDS":
                return screen
            if state == "POPUP_OTHER":
                log("switching to the new-friends tab (เพื่อนใหม่)")
                self._tap(*COORDS["tab_newfriends"], after=1.2)
                screen = self._capture()
                continue
            if state == "MAINMENU":
                log("opening the Friends popup from the main menu")
                self._tap(*hit[1], after=1.5)
                screen = self._capture()
                continue
            self._save_debug(screen, "start_unknown")
            raise RuntimeError(
                "Main Menu or Friends popup not detected. Open the game main menu "
                "(or the Friends popup) and press the auto add-friends button again."
            )
        raise RuntimeError("Could not open the new-friends tab (เพื่อนใหม่).")

    def _is_blocked(self, point):
        return any(abs(point[1] - by) <= BLOCK_ROW_RADIUS for _, by in self.blocked)

    def _addable_buttons(self, screen):
        matches = self.bank.find_all(
            screen, "request_btn", REGION_REQUESTS, threshold=REQUEST_THRESHOLD
        )
        matches.sort(key=lambda item: (item[1][1], item[1][0]))
        return [point for _, point in matches if not self._is_blocked(point)]

    def _tap_request(self, point):
        """Tap one bright request button. Returns (outcome, final_screen)."""
        cx, cy = point
        self._tap(cx, cy, after=0.25)
        toast_screen = None
        deadline = time.monotonic() + 3.5
        screen = None
        while time.monotonic() < deadline:
            self._sleep(0.15)
            screen = self._capture()
            if self._dimmed(screen):
                toast_screen = screen
                break
        if toast_screen is not None:
            self._pause()
            screen = self._wait_undimmed(8.0)
            if screen is None:
                self._save_debug(self._capture(), f"blocking_popup_req{self.requested + 1}")
                raise RuntimeError(
                    "A modal message is blocking the friend request flow; see the saved screenshot."
                )
        else:
            # No toast seen: maybe the tap was swallowed by an animation. Give
            # the server a moment, then check the row button again.
            self._sleep(0.5)
            screen = self._capture()

        row_region = (cx - 140, cy - 45, cx + 140, cy + 45)
        still_bright = self.bank.find(
            screen, "request_btn", row_region, threshold=REQUEST_THRESHOLD
        )
        if still_bright is None:
            self.requested += 1
            log(f"friend request sent #{self.requested}")
            return "sent", screen

        # Button is still active -> the request did not go through.
        if toast_screen is None:
            # One last chance: slow toast? wait a bit and re-check.
            self._sleep(0.6)
            screen = self._capture()
            still_bright = self.bank.find(
                screen, "request_btn", row_region, threshold=REQUEST_THRESHOLD
            )
            if still_bright is None:
                self.requested += 1
                log(f"friend request sent #{self.requested}")
                return "sent", screen

        self.blocked.append((cx, cy))
        friend_full = (
            toast_screen is not None
            and self.bank.find(
                toast_screen, "toast_friend_full", REGION_TOAST, threshold=TOAST_THRESHOLD
            )
            is not None
        )
        if friend_full:
            self.failed_full += 1
            log("request failed: this player's friend list is full — skipping row")
            return "full", screen
        self.failed_unknown += 1
        if toast_screen is not None:
            self._save_debug(toast_screen, f"unknown_toast_row{cy}")
            log("request failed with an unknown toast message — skipping row")
        else:
            log("request not confirmed (no toast, button still active) — skipping row")
        return "failed", screen

    def _refresh_list(self, screen, hit):
        log(f"refreshing recommendations (refresh #{self.refreshes + 1})")
        self._tap(*hit[1], after=0.4)
        self._sleep(0.5)
        fresh = self._wait_undimmed(4.0)
        if fresh is None:
            fresh = self._capture()
        self._pause()
        fresh = self._capture()
        self.refreshes += 1
        self.blocked = []
        return fresh

    def _close_popup(self, screen):
        if screen is None or self._dimmed(screen):
            return
        try:
            hit = self.bank.find(screen, "popup_close_x", REGION_CLOSE_X, threshold=DEFAULT_THRESHOLD)
            if hit:
                self._tap(*hit[1], after=0.8)
        except FriendsCancelled:
            pass
        except Exception as exc:
            log(f"could not close popup: {exc}")

    # ------------------------------------------------------------------- loop
    def run(self):
        log(f"starting auto add-friends on {self.ip}:{self.port} (Ctrl+C / STOP to end)")
        screen = self._capture()
        screen = self._ensure_new_friends_tab(screen)
        log("new-friends tab ready")
        sent_in_list = 0
        empty_lists = 0
        empty_list_pages = 0
        while True:
            self._stop_check()
            if self.on_tick:
                self.on_tick()
            if self.max_requests and self.requested >= self.max_requests:
                log(f"reached the request limit ({self.max_requests})")
                break
            state, hit = self.classify(screen)
            if state == "TOAST":
                screen = self._wait_undimmed(8.0)
                if screen is None:
                    self._save_debug(self._capture(), "blocking_popup")
                    raise RuntimeError(
                        "A modal message is blocking the add-friends flow; see the saved screenshot."
                    )
                continue
            if state != "NEW_FRIENDS":
                # Unexpected screen (e.g. popup closed by an accidental tap):
                # try to recover, but never loop forever.
                log(f"unexpected screen ({state}) — recovering")
                screen = self._ensure_new_friends_tab(screen)
                continue

            buttons = self._addable_buttons(screen)
            if buttons:
                outcome, screen = self._tap_request(buttons[0])
                if outcome == "sent":
                    sent_in_list += 1
                continue

            # No addable row left in the current list -> load a new list.
            dark_buttons = self.bank.find_all(
                screen, "requested_btn", REGION_REQUESTS, threshold=REQUEST_THRESHOLD
            )
            if dark_buttons:
                empty_list_pages = 0
                if sent_in_list == 0:
                    empty_lists += 1
                else:
                    empty_lists = 0
                if empty_lists >= self.max_empty_refreshes:
                    log(
                        "no addable players after several refreshed lists — "
                        "stopping (daily limit reached or no more candidates)"
                    )
                    break
            else:
                # Completely empty recommendation list: the usual cause is the
                # daily friend-request limit (or no candidates right now).
                empty_list_pages += 1
                if empty_list_pages >= 2:
                    log(
                        "recommendation list is empty — daily friend-request limit "
                        "reached or no more candidates right now"
                    )
                    break
                log("recommendation list is empty — refreshing once to confirm")
            if self.max_refreshes and self.refreshes >= self.max_refreshes:
                log(f"reached the refresh limit ({self.max_refreshes})")
                break
            screen = self._refresh_list(screen, hit)
            sent_in_list = 0

        screen = None
        try:
            screen = self._capture()
        except Exception:
            screen = None
        self._close_popup(screen)
        failed = self.failed_full + self.failed_unknown
        log(
            f"done: requests sent={self.requested}, failed={failed} "
            f"(friend list full={self.failed_full}, other={self.failed_unknown}), "
            f"refreshes={self.refreshes}"
        )
        print(f"[ADD_FRIENDS] requested={self.requested} failed={failed}", flush=True)
        return self.requested


def run_add_friends(device_ip="127.0.0.1", device_port=5555, **kwargs):
    bot = AutoFriendsBot(device_ip=device_ip, device_port=device_port, **kwargs)
    try:
        adb.device_connect(bot.ip, bot.port)
    except Exception as exc:
        log(f"warning: adb connect failed: {exc}")
    try:
        sent = bot.run()
    except KeyboardInterrupt:
        log("stopped by user")
        print(f"[ADD_FRIENDS] requested={bot.requested} failed={bot.failed_full + bot.failed_unknown}", flush=True)
        return bot.requested
    except FriendsCancelled as exc:
        log(f"stopped: {exc}")
        print(f"[ADD_FRIENDS] requested={bot.requested} failed={bot.failed_full + bot.failed_unknown}", flush=True)
        return bot.requested
    return sent
