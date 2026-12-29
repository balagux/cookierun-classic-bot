"""CookieRun Classic reroll bot (Thai client, 1280x720).

One cycle:
  1. Fresh Google login (account slot on the emulator) -> onboarding:
     welcome popup -> quit tutorial via pause -> nickname -> all popups/OK.
  2. Pet phase: hatch the 20-crystal S egg up to 4 times (80 crystals max).
     Stop the phase only if the target pet (Tater Trader / "ขนมปังเหมาเหมด") appears.
  3. Treasure phase (only after the target pet was found):
     5 free tickets -> 6+1 bundles (119, then 108 via the 10% redraw
     discount: 119 + 108 = 227 fits the 240 crystals left after 4 pet pulls)
     -> 25-crystal single -> 20-crystal singles until broke.
     Need both target treasures: Wreath ("มงกุฎขนนกลอเรลแห่งชัยชนะ") and
     Sour Soda ("กระป๋องเปรี้ยว").
  4. Success -> stop and keep the account logged in.  Otherwise delete the
     account (Settings -> Game info -> Delete account) and start a new cycle.

This automates UI with template matching; it is best-effort and, like any
automation, carries a ToS / ban risk that cannot be eliminated.
"""

import random
import time
from datetime import datetime
from pathlib import Path

import cv2

import adb
from config import TEMPLATE_DIR
from runtime_paths import APP_DIR

# ---------------------------------------------------------------------------
# Tunables
# ---------------------------------------------------------------------------
START_CRYSTALS = 320          # 300 login crystals + 20 from the day-1 bonus
PET_EGG_COST = 20             # S-grade pet egg (20 crystals)
PET_MAX_PULLS = 4             # 80 crystals budget on the pet (4 x 20)
FREE_TREASURE_TICKETS = 5     # from the welcome gift
FIRST_SINGLE_COST = 25        # first Supreme single draw costs 25
SINGLE_COST = 20              # discounted single after the first draw
BUNDLE_COST = 119             # 6+1 bundle from the draw screen
BUNDLE_REDRAW_COST = 108      # 10% discount offer on the bundle summary
BUNDLE_SIZE = 7

PET_TARGET_NAME = "Tater Trader (ขนมปังเหมาเหมด)"
TREASURE_TARGETS = {"wreath": "Wreath (มงกุฎขนนกลอเรลแห่งชัยชนะ)",
                    "sour_soda": "Sour Soda (กระป๋องเปรี้ยว)"}

TEMPLATE_SUBDIR = "reroll"

# Match settings: template name -> (region or None, threshold, color)
# Regions are (x1, y1, x2, y2) at 1280x720.
TEMPLATES = {
    "title_btn":            ((350, 560, 940, 710), 0.85, False),
    "login_google":         ((600, 150, 1120, 330), 0.85, False),
    "google_row":           ((180, 300, 820, 520), 0.85, False),
    "welcome_new":          ((250, 200, 1000, 420), 0.85, False),
    "tutorial_pause":       ((1120, 0, 1280, 90), 0.82, False),
    "pause_resume":         (None, 0.85, False),
    "tutorial_quit_confirm": (None, 0.85, False),
    "nickname_title":       ((380, 140, 900, 320), 0.85, False),
    "new_cookie_pet":       (None, 0.85, False),
    "ep8_title":            (None, 0.85, False),
    "notice_title":         ((350, 0, 720, 120), 0.85, False),
    "daily_bonus_title":    ((380, 0, 920, 140), 0.85, False),
    "green_ok":             (None, 0.82, False),
    "green_ok_small":       (None, 0.82, False),
    "x_circle":             ((1000, 0, 1250, 150), 0.85, False),
    "x_notice":             ((1000, 20, 1250, 160), 0.85, False),
    "pet_result_x":         ((900, 40, 1140, 200), 0.85, False),
    "hatch_x":              ((1020, 30, 1240, 200), 0.85, False),
    "pet_screen_card":      ((20, 160, 380, 380), 0.85, False),
    "pet_screen_x":         ((1130, 50, 1280, 200), 0.85, False),
    "hatch_title":          ((360, 0, 920, 190), 0.85, False),
    "mainmenu_start":       ((720, 560, 1220, 710), 0.85, False),
    "mode_select_title":    ((350, 30, 950, 170), 0.85, False),
    "settings_title":       ((300, 20, 980, 160), 0.85, False),
    "gameinfo_playerid":    ((100, 170, 520, 340), 0.85, False),
    "delete_warning":       (None, 0.85, False),
    "deleted_notice":       (None, 0.85, False),
    "treasure_draw_title":  ((420, 10, 860, 140), 0.85, False),
    "treasure_manage_tab":  ((80, 40, 460, 170), 0.85, False),
    "bundle_summary":       ((300, 240, 1000, 420), 0.85, False),
}
TARGET_REGION = (540, 150, 740, 340)     # treasure icon box inside the result dialog
TARGET_THRESHOLD = 0.78                  # color matching
PET_ART_REGION = (500, 200, 790, 440)    # pet artwork inside the pet result dialog
PET_SCALES = (0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4)
PET_THRESHOLD = 0.66

# Fixed tap coordinates (x, y) at 1280x720
COORDS = {
    "welcome_ok": (640, 460),
    "tutorial_advance": (640, 420),
    "tutorial_pause": (1206, 26),
    "pause_quit": (630, 428),
    "confirm_quit": (630, 383),
    "nickname_field": (640, 380),
    "nickname_ok": (640, 491),
    "daily_ok": (640, 657),
    "mode_close": (1214, 89),
    "main_pet_btn": (790, 545),
    "main_treasure_btn": (1065, 545),
    "main_gear": (1125, 32),
    "pet_hatch_btn": (182, 636),
    "hatch_s_egg_btn": (960, 584),
    "settings_gameinfo_tab": (1040, 155),
    "delete_account_btn": (1040, 613),
    "delete_confirm_btn": (790, 491),
    "deleted_ok_btn": (640, 461),
    "treasure_draw_tab": (272, 640),
    "treasure_draw_single": (760, 555),
    "treasure_draw_bundle": (975, 555),
    "treasure_summary_redraw": (640, 404),
    "treasure_summary_x": (1036, 122),
    "treasure_close_x": (1125, 99),
    "draw_skip_tap": (640, 500),
}


class RerollCancelled(RuntimeError):
    """Raised when the caller asks the worker to stop."""


def _now():
    return datetime.now().strftime("%H:%M:%S")


def log(message):
    print(f"[REROLL {_now()}] {message}", flush=True)


class TemplateBank:
    """Loads reroll templates and performs cached template matching."""

    def __init__(self, template_dir=None):
        base = Path(template_dir) if template_dir else Path(TEMPLATE_DIR)
        self.root = base / TEMPLATE_SUBDIR
        self._gray = {}
        self._color = {}

    def _load(self, name):
        if name not in self._color:
            path = self.root / f"{name}.png"
            image = cv2.imread(str(path), cv2.IMREAD_COLOR)
            if image is None:
                raise FileNotFoundError(f"Missing reroll template: {path}")
            self._color[name] = image
            self._gray[name] = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return self._color[name], self._gray[name]

    @staticmethod
    def _match(area, template):
        if area.shape[0] < template.shape[0] or area.shape[1] < template.shape[1]:
            return None
        result = cv2.matchTemplate(area, template, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(result)
        h, w = template.shape[:2]
        return float(max_val), (int(max_loc[0] + w // 2), int(max_loc[1] + h // 2))

    def find(self, screen, name, region=None, threshold=None, color=False):
        """Return (score, (cx, cy)) for the best match or None below threshold."""
        cfg_region, cfg_threshold, cfg_color = TEMPLATES.get(name, (None, 0.82, False))
        region = region if region is not None else cfg_region
        threshold = cfg_threshold if threshold is None else threshold
        color = bool(color or cfg_color)
        color_tpl, gray_tpl = self._load(name)
        if region is not None:
            x1, y1, x2, y2 = region
            scr = screen[y1:y2, x1:x2]
            ox, oy = x1, y1
        else:
            scr = screen
            ox, oy = 0, 0
        if scr.size == 0:
            return None
        if color:
            tpl = color_tpl
        else:
            tpl = gray_tpl
            if scr.ndim == 3:
                scr = cv2.cvtColor(scr, cv2.COLOR_BGR2GRAY)
        hit = self._match(scr, tpl)
        if hit is None:
            return None
        score, (cx, cy) = hit
        if score >= threshold:
            return score, (cx + ox, cy + oy)
        return None

    def best_score(self, screen, name, region=None, color=True):
        cfg_region, _, cfg_color = TEMPLATES.get(name, (None, 0.82, False))
        region = region if region is not None else cfg_region
        tpl = self._load(name)[0 if color else 1]
        scr = screen
        ox, oy = 0, 0
        if region is not None:
            x1, y1, x2, y2 = region
            scr = screen[y1:y2, x1:x2]
            ox, oy = x1, y1
        if scr.size == 0:
            return 0.0, None
        if not color and scr.ndim == 3:
            scr = cv2.cvtColor(scr, cv2.COLOR_BGR2GRAY)
        hit = self._match(scr, tpl)
        if hit is None:
            return 0.0, None
        score, (cx, cy) = hit
        return score, (cx + ox, cy + oy)

    def match_pet_art(self, screen, name="target_pet_tater"):
        """Multi-scale colour match for the target pet artwork."""
        base = self._load(name)[0]
        best_score, best_point = 0.0, None
        x1, y1, x2, y2 = PET_ART_REGION
        area = screen[y1:y2, x1:x2]
        for scale in PET_SCALES:
            w = max(1, int(round(base.shape[1] * scale)))
            h = max(1, int(round(base.shape[0] * scale)))
            tpl = cv2.resize(base, (w, h), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC)
            hit = self._match(area, tpl)
            if hit is None:
                continue
            score, (cx, cy) = hit
            if score > best_score:
                best_score, best_point = score, (cx + x1, cy + y1)
        return best_score, best_point


class RerollBot:
    """Runs the delete -> relogin -> harvest -> evaluate loop until success."""

    def __init__(self, device_ip="127.0.0.1", device_port=5556, *,
                 max_cycles=0, bank=None, on_tick=None, stop_event=None):
        self.ip = str(device_ip)
        self.port = int(device_port)
        self.max_cycles = max(0, int(max_cycles))
        self.bank = bank or TemplateBank()
        self.on_tick = on_tick
        self.stop_event = stop_event
        self.results_dir = Path(APP_DIR) / "reroll_results"
        self.cycle = 0
        self._reset_cycle_state()
        self.phase = "boot"
        self.success = False
        self.mainmenu_streak = 0
        self.mainmenu_since = None
        self.delete_confirm_taps = 0

    # ------------------------------------------------------------------ state
    def _reset_cycle_state(self):
        self.pet_pulls = 0
        self.pet_found = False
        self.awaiting_pet_result = False
        self.tickets_left = FREE_TREASURE_TICKETS
        self.first_single_done = False
        self.crystal_spent = 0
        self.awaiting_draw = None          # "single" | "bundle" | None
        self.awaiting_draw_result = False
        self.wreath_found = False
        self.sour_found = False
        self.nickname_done = False
        self.unknown_streak = 0
        self.login_failures = 0
        self.hatch_wait_frames = 0

    @property
    def crystals_left(self):
        return START_CRYSTALS - PET_EGG_COST * self.pet_pulls - self.crystal_spent

    def _stop_requested(self):
        return bool(self.stop_event is not None and self.stop_event.is_set())

    # ------------------------------------------------------------------- input
    def _sleep(self, seconds):
        if self._stop_requested():
            raise RerollCancelled("stop requested")
        time.sleep(seconds)

    def _pause(self, lo=0.32, hi=0.6):
        self._sleep(random.uniform(lo, hi))

    def _tap(self, x, y, after=0.45, quiet=False):
        if not quiet:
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

    def _input_text(self, text):
        log(f"input text: {text}")
        adb.device_input_text(self.ip, self.port, text)

    def _keyevent(self, keycode):
        adb.device_keyevent(self.ip, self.port, keycode)

    @staticmethod
    def _make_nickname():
        # The nickname field accepts at most 10 characters.
        return f"Ck{random.randint(100000, 999999)}"

    def _save_debug(self, screen, prefix):
        try:
            self.results_dir.mkdir(parents=True, exist_ok=True)
            path = self.results_dir / f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            cv2.imwrite(str(path), screen)
            log(f"saved screenshot {path.name}")
        except Exception as exc:
            log(f"could not save screenshot: {exc}")

    # -------------------------------------------------------------- classify
    def classify(self, screen):
        bank = self.bank
        hit = bank.find(screen, "welcome_new")
        if hit:
            return "WELCOME_NEW", hit
        hit = bank.find(screen, "delete_warning")
        if hit:
            return "DELETE_CONFIRM", hit
        hit = bank.find(screen, "deleted_notice")
        if hit:
            return "DELETED_NOTICE", hit
        hit = bank.find(screen, "bundle_summary")
        if hit:
            return "BUNDLE_SUMMARY", hit
        hit = bank.find(screen, "pet_result_x")
        if hit:
            return "PET_RESULT", hit
        hit = bank.find(screen, "green_ok_small")
        if hit:
            return "POPUP_OK_SMALL", hit
        hit = bank.find(screen, "green_ok")
        if hit:
            return "POPUP_OK", hit
        hit = bank.find(screen, "x_circle")
        if hit:
            return "POPUP_X", hit
        hit = bank.find(screen, "notice_title")
        if hit:
            return "NOTICE_POPUP", hit
        hit = bank.find(screen, "gameinfo_playerid")
        if hit:
            return "GAMEINFO", hit
        hit = bank.find(screen, "settings_title")
        if hit:
            return "SETTINGS", hit
        hit = bank.find(screen, "daily_bonus_title")
        if hit:
            return "DAILY_BONUS", hit
        hit = bank.find(screen, "hatch_title")
        if hit:
            return "HATCH_OVERLAY", hit
        hit = bank.find(screen, "treasure_draw_title")
        if hit:
            return "TREASURE_DRAW", hit
        hit = bank.find(screen, "treasure_manage_tab")
        if hit:
            return "TREASURE_MANAGE", hit
        hit = bank.find(screen, "mode_select_title")
        if hit:
            return "MODE_SELECT", hit
        hit = bank.find(screen, "pause_resume")
        if hit:
            return "PAUSE_MENU", hit
        hit = bank.find(screen, "tutorial_quit_confirm")
        if hit:
            return "TUTORIAL_CONFIRM", hit
        hit = bank.find(screen, "tutorial_pause")
        if hit:
            return "TUTORIAL_RUNNING", hit
        hit = bank.find(screen, "nickname_title")
        if hit:
            return "NICKNAME", hit
        hit = bank.find(screen, "pet_screen_card")
        if hit:
            return "PET_SCREEN", hit
        hit = bank.find(screen, "hatch_x")
        if hit:
            return "HATCH_OVERLAY", hit
        hit = bank.find(screen, "pet_screen_x")
        if hit:
            return "PET_SCREEN", hit
        hit = bank.find(screen, "mainmenu_start")
        if hit:
            return "MAINMENU", hit
        hit = bank.find(screen, "title_btn")
        if hit:
            return "TITLE", hit
        hit = bank.find(screen, "login_google")
        if hit:
            return "LOGIN_SELECT", hit
        hit = bank.find(screen, "google_row")
        if hit:
            return "GOOGLE_ROW", hit
        for ignored in ("new_cookie_pet", "ep8_title"):
            hit = self.bank.find(screen, ignored)
            if hit:
                return "CLOSE_X_POPUP", hit
        return "UNKNOWN", None

    # ------------------------------------------------------------- treasure io
    def _read_targets(self, screen):
        bank = self.bank
        for key, tpl in (("wreath", "target_wreath"), ("sour_soda", "target_sour_soda")):
            score, _ = bank.best_score(screen, tpl, region=TARGET_REGION, color=True)
            found = score >= TARGET_THRESHOLD
            if found and not (self.wreath_found if key == "wreath" else self.sour_found):
                log(f"TARGET TREASURE FOUND: {TREASURE_TARGETS[key]} (score={score:.3f})")
            if found:
                if key == "wreath":
                    self.wreath_found = True
                else:
                    self.sour_found = True
        log(f"treasure status: wreath={self.wreath_found} sour_soda={self.sour_found}")

    def _finish_or_cleanup(self):
        if self.pet_found and self.wreath_found and self.sour_found:
            return True
        self.phase = "treasure_cleanup"
        return False

    # ------------------------------------------------------------------- loop
    def run(self):
        log(f"starting reroll on {self.ip}:{self.port} (Ctrl+C / STOP to end)")
        while True:
            if self._stop_requested():
                raise RerollCancelled("stop requested")
            if self.max_cycles and self.cycle > self.max_cycles:
                log(f"max cycles reached ({self.max_cycles}) without success")
                return False
            if self.on_tick:
                self.on_tick()
            screen = self._capture()
            state, hit = self.classify(screen)
            if state == "UNKNOWN":
                self.mainmenu_streak = 0
                self.mainmenu_since = None
                self._handle_unknown(screen)
                continue
            self.unknown_streak = 0
            if state != "MAINMENU":
                self.mainmenu_streak = 0
                self.mainmenu_since = None
            if state == "PET_RESULT":
                self._handle_pet_result(screen, hit)
            elif state == "WELCOME_NEW":
                self._handle_welcome_new(hit)
            elif state == "DELETE_CONFIRM":
                # The confirm button has a real-time countdown (~59 "days",
                # one tick per second) before it accepts the tap. Keep tapping
                # quietly until the "left membership" notice appears.
                self.delete_confirm_taps += 1
                if self.delete_confirm_taps == 1:
                    log("delete confirm countdown running (~60s)")
                elif self.delete_confirm_taps % 15 == 0:
                    log(f"still waiting for delete countdown ({self.delete_confirm_taps} taps)")
                self._tap(*COORDS["delete_confirm_btn"], after=0.7, quiet=True)
            elif state == "DELETED_NOTICE":
                self._tap(*COORDS["deleted_ok_btn"], after=1.6)
                if self.phase == "deleting":
                    self.phase = "login"
            elif state == "BUNDLE_SUMMARY":
                self._handle_bundle_summary()
            elif state in ("POPUP_OK", "POPUP_OK_SMALL"):
                self._handle_green_ok(screen, hit)
            elif state in ("POPUP_X", "CLOSE_X_POPUP"):
                self._tap(*hit[1], after=0.55)
            elif state == "NOTICE_POPUP":
                x_hit = self.bank.find(screen, "x_notice", region=(1060, 30, 1180, 125))
                target = x_hit[1] if x_hit else (1124, 75)
                self._tap(*target, after=0.55)
            elif state == "DAILY_BONUS":
                self._tap(*COORDS["daily_ok"], after=0.7)
            elif state == "PAUSE_MENU":
                self._tap(*COORDS["pause_quit"], after=0.8)
            elif state == "TUTORIAL_CONFIRM":
                self._tap(*COORDS["confirm_quit"], after=1.2)
            elif state == "TUTORIAL_RUNNING":
                self._tap(*COORDS["tutorial_pause"], after=1.0)
            elif state == "NICKNAME":
                self._handle_nickname()
            elif state == "MODE_SELECT":
                self._tap(*COORDS["mode_close"], after=0.6)
            elif state == "TITLE":
                self._tap(*hit[1], after=1.8)
                self.phase = "login"
            elif state == "LOGIN_SELECT":
                self._tap(*hit[1], after=2.5)
                self.phase = "waiting_login"
            elif state == "GOOGLE_ROW":
                self._tap(*hit[1], after=3.5)
                self.phase = "waiting_login"
            elif state == "MAINMENU":
                self.mainmenu_streak += 1
                if self.mainmenu_since is None:
                    self.mainmenu_since = time.monotonic()
                stopped = self._handle_main_menu()
                if stopped:
                    return True
            elif state == "PET_SCREEN":
                self._handle_pet_screen(screen, hit)
            elif state == "HATCH_OVERLAY":
                self._handle_hatch_overlay(screen, hit)
            elif state == "SETTINGS":
                self._tap(*COORDS["settings_gameinfo_tab"], after=0.8)
            elif state == "GAMEINFO":
                self._tap(*COORDS["delete_account_btn"], after=0.9)
            elif state == "TREASURE_MANAGE":
                self._handle_treasure_manage()
            elif state == "TREASURE_DRAW":
                result = self._handle_treasure_draw(screen)
                if result:
                    return True

    # -------------------------------------------------------------- handlers
    def _handle_unknown(self, screen):
        self.unknown_streak += 1
        if self.phase == "onboarding" and not self.nickname_done:
            # Tutorial cutscene / transition -> tap to advance.
            self._tap(*COORDS["tutorial_advance"], after=0.45)
        elif self.awaiting_draw_result or self.awaiting_pet_result:
            # Draw / hatch animation -> tap to skip.
            self._tap(*COORDS["draw_skip_tap"], after=0.35)
        else:
            self._sleep(0.35)
        if self.unknown_streak in (25, 50, 80):
            self._save_debug(screen, "unknown")
        limit = 70 if (self.awaiting_draw_result or self.awaiting_pet_result) else 55
        if self.unknown_streak > limit:
            self._save_debug(screen, f"stuck_{self.phase}")
            raise RuntimeError(f"stuck on an unknown screen during phase '{self.phase}'")

    def _handle_welcome_new(self, hit):
        self.cycle += 1
        if self.max_cycles and self.cycle > self.max_cycles:
            raise RerollCancelled("max cycles reached")
        self._reset_cycle_state()
        self.phase = "onboarding"
        log(f"=== cycle {self.cycle} started: fresh account welcome popup ===")
        self._tap(*COORDS["welcome_ok"], after=1.6)

    def _handle_nickname(self):
        log("entering nickname")
        self._tap(*COORDS["nickname_field"], after=0.8)
        self._input_text(self._make_nickname())
        self._sleep(0.5)
        self._keyevent(66)  # ENTER commits the in-game text bar
        self._sleep(0.6)
        self._tap(*COORDS["nickname_ok"], after=1.1)
        self.nickname_done = True

    def _handle_green_ok(self, screen, hit):
        if self.phase == "treasure" and self.awaiting_draw_result:
            self._read_targets(screen)
            self._tap(*hit[1], after=0.6)
            if self.awaiting_draw == "single":
                self.awaiting_draw_result = False
            return
        if self.phase == "deleting":
            # "Left membership" popup uses the same big green OK button.
            self._tap(*hit[1], after=1.6)
            return
        if self.phase in ("login", "waiting_login"):
            # Login failed popup ("ล็อกอินล้มเหลว กรุณาลองใหม่อีกครั้งในอีกสักครู่")
            # Usually a temporary server-side cooldown after several account
            # deletions in a row: dismiss it and retry with growing backoff.
            self.login_failures += 1
            delay = min(180.0, 10.0 + 20.0 * self.login_failures)
            log(f"login failed popup #{self.login_failures}; backing off {delay:.0f}s before retrying")
            self._tap(*hit[1], after=0.7)
            self._sleep(delay)
            self.phase = "login"
            return
        # Onboarding reward popups / daily bonus rewards / etc.
        self._tap(*hit[1], after=0.55)

    def _handle_pet_result(self, screen, hit):
        self.pet_pulls += 1
        score, point = self.bank.match_pet_art(screen)
        label = "TARGET PET FOUND (Tater Trader)" if score >= PET_THRESHOLD else "not target"
        log(f"pet hatch {self.pet_pulls}/{PET_MAX_PULLS}: {label} (score={score:.3f})")
        if score >= PET_THRESHOLD and not self.pet_found:
            self.pet_found = True
            log(f"=== TARGET PET FOUND: {PET_TARGET_NAME} ===")
            self._save_debug(screen, f"cycle{self.cycle}_tater_pet")
        elif 0.45 <= score < PET_THRESHOLD:
            # Keep evidence for threshold tuning.
            self._save_debug(screen, f"cycle{self.cycle}_pet_score_{score:.2f}")
        self.awaiting_pet_result = False
        self.hatch_wait_frames = 0
        self._tap(*hit[1], after=1.1)

    def _handle_pet_screen(self, screen, hit):
        x_hit = self.bank.find(screen, "pet_screen_x")
        close_point = x_hit[1] if x_hit else (1218, 123)
        if self.phase == "pet":
            if not self.pet_found and self.pet_pulls < PET_MAX_PULLS:
                self._tap(*COORDS["pet_hatch_btn"], after=1.1)
            else:
                log(
                    f"pet phase finished: found={self.pet_found} pulls={self.pet_pulls} "
                    f"crystals_left={self.crystals_left}"
                )
                self._tap(*close_point, after=0.9)
                self.phase = "pet_done"
        else:
            self._tap(*close_point, after=0.8)

    def _handle_hatch_overlay(self, screen, hit):
        if self.awaiting_pet_result:
            # The screen can still show the overlay for a frame or two right
            # after the egg tap (animation start latency). Only treat the tap
            # as swallowed after two consecutive overlay frames, otherwise a
            # hasty retry queues a second paid hatch.
            self.hatch_wait_frames += 1
            if self.hatch_wait_frames < 2:
                self._sleep(0.4)
                return
            self.hatch_wait_frames = 0
            self._tap(*COORDS["hatch_s_egg_btn"], after=1.0)
            return
        if self.phase == "pet" and not self.pet_found and self.pet_pulls < PET_MAX_PULLS:
            self.awaiting_pet_result = True
            self.hatch_wait_frames = 0
            self._tap(*COORDS["hatch_s_egg_btn"], after=1.0)
            return
        # Done with pets for this cycle -> close the hatch overlay.
        x_hit = self.bank.find(screen, "hatch_x")
        close_point = x_hit[1] if x_hit else (1124, 111)
        self._tap(*close_point, after=0.85)

    def _main_menu_ready(self, min_streak=2, min_seconds=0.0):
        if self.mainmenu_streak < min_streak:
            return False
        if min_seconds <= 0.0:
            return True
        since = self.mainmenu_since
        if since is None:
            return False
        return (time.monotonic() - since) >= min_seconds

    def _handle_main_menu(self):
        ready = self._main_menu_ready()
        if self.phase == "onboarding":
            # Popups on a fresh account can be separated by a 2-3 second gap
            # of clean main menu (e.g. after the daily bonus). Only leave
            # onboarding once the menu has been stable for a while.
            if not self.nickname_done or not self._main_menu_ready(
                min_streak=2, min_seconds=4.5
            ):
                self._sleep(0.3)
                return False
            self.phase = "pet"
            self._tap(*COORDS["main_pet_btn"], after=1.0)
        elif self.phase == "pet":
            # The pet button tap was swallowed (e.g. a popup closed over it):
            # we are back on the clean menu while still in the pet phase.
            if not ready:
                self._sleep(0.3)
                return False
            self._tap(*COORDS["main_pet_btn"], after=1.0)
        elif self.phase == "treasure_to_draw":
            if not ready:
                self._sleep(0.3)
                return False
            self.phase = "treasure"
            self._tap(*COORDS["main_treasure_btn"], after=1.0)
        elif self.phase in ("boot", "waiting_login", "login"):
            if not ready:
                self._sleep(0.3)
                return False
            # Landed on the clean main menu without seeing the welcome popup
            # (e.g. the worker was restarted mid-account): start a new cycle
            # from the pet phase using this account.
            self.cycle += 1
            if self.max_cycles and self.cycle > self.max_cycles:
                raise RerollCancelled("max cycles reached")
            self._reset_cycle_state()
            self.nickname_done = True
            self.phase = "pet"
            log(f"=== cycle {self.cycle}: main menu ready (no welcome popup seen) ===")
            self._tap(*COORDS["main_pet_btn"], after=1.0)
        elif self.phase == "pet_done":
            if not ready:
                self._sleep(0.3)
                return False
            if self.pet_found:
                log("target pet is owned -> moving to treasures")
                self.phase = "treasure_to_draw"
                self._tap(*COORDS["main_treasure_btn"], after=1.0)
            else:
                log("target pet missing -> deleting account")
                self.delete_confirm_taps = 0
                self.phase = "deleting"
                self._tap(*COORDS["main_gear"], after=1.1)
        elif self.phase == "treasure_cleanup":
            if not ready:
                self._sleep(0.3)
                return False
            self.delete_confirm_taps = 0
            self.phase = "deleting"
            self._tap(*COORDS["main_gear"], after=1.1)
        elif self.phase == "deleting":
            self._tap(*COORDS["main_gear"], after=1.1)
        else:
            self._sleep(0.3)
        return False

    def _handle_treasure_manage(self):
        if self.phase == "treasure_cleanup":
            self._tap(*COORDS["treasure_close_x"], after=0.8)
            return
        self.phase = "treasure"
        self._tap(*COORDS["treasure_draw_tab"], after=1.0)

    def _finish_treasure_if_done(self):
        if self.pet_found and self.wreath_found and self.sour_found:
            log("=== ALL TARGETS OBTAINED — keeping this account ===")
            self._sleep(0.8)
            return "success"
        log(
            f"treasure phase exhausted: wreath={self.wreath_found} sour_soda={self.sour_found} "
            f"pet={self.pet_found} -> deleting account"
        )
        self._finish_or_cleanup()
        return None

    def _handle_treasure_draw(self, screen):
        if self.phase == "treasure_cleanup":
            self._tap(*COORDS["treasure_close_x"], after=0.8)
            return None
        self.phase = "treasure"
        if not self.awaiting_draw_result and self.pet_found and self.wreath_found and self.sour_found:
            return self._finish_treasure_if_done()
        crystals = self.crystals_left
        if self.tickets_left > 0:
            self.tickets_left -= 1
            self.awaiting_draw = "single"
            self.awaiting_draw_result = True
            log(f"treasure draw: free ticket ({self.tickets_left} tickets left)")
            self._tap(*COORDS["treasure_draw_single"], after=0.95)
        elif crystals >= BUNDLE_COST:
            # Crystals go to the 6+1 bundle first (119, then the 108 redraw on
            # its summary): 119 + 108 = 227 fits the 240 left after 4 pet pulls.
            self.crystal_spent += BUNDLE_COST
            self.awaiting_draw = "bundle"
            self.awaiting_draw_result = True
            log(f"treasure draw: 6+1 bundle (-{BUNDLE_COST}, left={self.crystals_left})")
            self._tap(*COORDS["treasure_draw_bundle"], after=1.2)
        elif not self.first_single_done and crystals >= FIRST_SINGLE_COST:
            self.first_single_done = True
            self.crystal_spent += FIRST_SINGLE_COST
            self.awaiting_draw = "single"
            self.awaiting_draw_result = True
            log(f"treasure draw: first crystal single (-{FIRST_SINGLE_COST}, left={self.crystals_left})")
            self._tap(*COORDS["treasure_draw_single"], after=0.95)
        elif crystals >= SINGLE_COST:
            self.crystal_spent += SINGLE_COST
            self.awaiting_draw = "single"
            self.awaiting_draw_result = True
            log(f"treasure draw: single (-{SINGLE_COST}, left={self.crystals_left})")
            self._tap(*COORDS["treasure_draw_single"], after=0.95)
        else:
            return self._finish_treasure_if_done()
        return None

    def _handle_bundle_summary(self):
        remaining = self.crystals_left
        both_found = self.wreath_found and self.sour_found
        if self.phase == "treasure" and not both_found and remaining >= BUNDLE_REDRAW_COST:
            self.crystal_spent += BUNDLE_REDRAW_COST
            self.awaiting_draw = "bundle"
            self.awaiting_draw_result = True
            log(f"bundle summary: redraw 6+1 at 10% off (-{BUNDLE_REDRAW_COST}, left={self.crystals_left})")
            self._tap(*COORDS["treasure_summary_redraw"], after=1.2)
            return
        self.awaiting_draw_result = False
        self.awaiting_draw = None
        self._tap(*COORDS["treasure_summary_x"], after=0.8)


def run_reroll(device_ip="127.0.0.1", device_port=5556, **kwargs):
    bot = RerollBot(device_ip=device_ip, device_port=device_port, **kwargs)
    try:
        adb.device_connect(bot.ip, bot.port)
    except Exception as exc:
        log(f"warning: adb connect failed: {exc}")
    try:
        success = bot.run()
    except KeyboardInterrupt:
        log("stopped by user")
        return False
    except RerollCancelled as exc:
        log(f"stopped: {exc}")
        return False
    if success:
        log(
            f"[REROLL_SUCCESS] cycle={bot.cycle} pet_tater={bot.pet_found} "
            f"wreath={bot.wreath_found} sour_soda={bot.sour_found}"
        )
    return bool(success)
