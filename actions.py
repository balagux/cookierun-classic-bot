import random
import time

import cv2

from adb import (
    device_back,
    device_capture_screen,
    device_scroll,
    device_tap,
    safe_device_tap,
)
from config import (
    ACCEPT_ALL_LIVES_RECEIVED_AND_SENT_BUTTON,
    ACCEPT_CONGRATULATIONS_BUTTON,
    ACCEPT_DAILY_CHECKIN_BOOST_SET_BUTTON,
    ACCEPT_DAILY_CHECKIN_BUTTON,
    ACCEPT_DAILY_TREASURE_BUTTON,
    ACCEPT_DAILY_NEW_BUTTON,
    ACCEPT_ENTER_LEAGUE_BUTTON,
    ACCEPT_LEAGUE_RESULTS_BUTTON,
    ACCEPT_LEVEL_UP_BUTTON,
    ACCEPT_MYSTERY_BOX_BUTTON,
    ACCEPT_OVERTAKE_BREAK_SCORE_BUTTON,
    ACCEPT_PREVIOUS_RANK_RESULTS_BUTTON,
    ACCEPT_TOO_MANY_TREASURES_BUTTON,
    ALL_LIVES_RECEIVED_AND_SENT_REGION,
    ALL_LIVES_RECEIVED_AND_SENT_TEMPLATE,
    CLOSE_ANNOUNCEMENT_DIALOG_BUTTON,
    COMPLETE_FINISH_BUTTON,
    CONFIRM_SEND_LIFE_BUTTON,
    CONFIRM_SEND_LIFE_REGION,
    CONFIRM_SEND_LIFE_TEMPLATE,
    CONFIRM_QUIT_BUTTON,
    CONFIRM_QUIT_BUTTON_REGION,
    COOKIE_RELAY_ITEM,
    COOKIE_RELAY_STOCK_REGION,
    COOKIE_RELAY_USE_BUTTON,
    DEVICE_IP,
    DEVICE_PORT,
    EXIT_PARTY_RUN_MODE_BUTTON,
    FAST_START_ITEM,
    FAST_START_USE_BUTTON,
    FRIEND_ACKNOWLEDGEMENT_REGION,
    FRIEND_BOTTOM_LEADERBOARD_REGION,
    FRIEND_BOTTOM_LEADERBOARD_TEMPLATE,
    FRIEND_SEND_LIFE_REGION,
    FRIEND_SEND_LIFE_TEMPLATE,
    FRIEND_TOP_LEADERBOARD_REGION,
    FRIEND_TOP_LEADERBOARD_TEMPLATE,
    INACTIVE_RELOAD_BUTTON,
    LEADERBOARD_TOP_POSITION,
    MAIL_BOX_BUTTON,
    MAIL_BOX_LIVES_TAB_BUTTON,
    MAIL_BOX_CLOSE_BUTTON,
    MAIN_MENU_START_MIN_BRIGHTNESS,
    MAIN_MENU_START_REGION,
    MULTI_BUY_BUTTON,
    MULTI_PURCHASE_BUTTON,
    NEWS_CLOSE_BUTTON,
    NEWS_CLOSE_REGION,
    NO_LIVES_TO_RECEIVE_REGION,
    NO_LIVES_TO_RECEIVE_TEMPLATE,
    PLAY_BUTTON,
    PAUSE_GAME_BUTTON,
    PAUSE_QUIT_BUTTON_REGION,
    POPUP_CLOSE_VERIFY_STAGES,
    POPUP_CLOSE_X_CANDIDATES,
    PURCHASE_BUTTON,
    QUIT_GAME_BUTTON,
    QUIT_BUTTON_COLOR_RATIO,
    QUIT_BUTTON_WAIT_TIMEOUT,
    QUICK_RECEIVE_AND_SEND_LIVES_BUTTON,
    RANDOM_BOOST_ITEM,
    RANDOM_BOOST_REGION,
    RANDOM_BOOST_DIALOG_CLOSE_BUTTON,
    RANDOM_BOOST_SELECTION_BUTTONS,
    RELIC_CLAIM_BUTTON,
    RELIC_CLOSE_BUTTON,
    RELIC_COMPLETE_BUTTON,
    RELAY_QUICK_EXIT_MIN_WAIT,
    RELAY_QUICK_EXIT_RUNOUT_BUFFER,
    RELAY_QUICK_EXIT_TIMEOUT,
    RELAY_QUICK_EXIT_CONFIRM_FRAMES,
    START_BUTTON,
    CONNECTION_LOST_RELOAD_BUTTON,
    STAGE_GAME_RELAY_REGION,
    STAGE_GAME_RELAY_TEMPLATE,
    STAGE_MAINMENU_REGION,
    STAGE_MAINMENU_TEMPLATE,
    STAGE_NEWS_CLOSE_TEMPLATE,
)
from detection import (
    detect_all_template_matches,
    detect_templates,
    detect_anti_bot_card_candidates,
    detect_anti_bot_instruction,
    detect_stage,
)
import humanize
from debug import save_debug_screen
from config import (
    ANTI_BOT_CARD_POS_1, ANTI_BOT_CARD_POS_2, ANTI_BOT_CARD_POS_3,
    ANTI_BOT_CARD_POS_4, ANTI_BOT_CARD_POS_5, ANTI_BOT_CARD_POS_6,
    ANTI_BOT_CARD_WIDTH, ANTI_BOT_CARD_HEIGHT,
)

def start_game():
    print("🏁 Starting the game...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, START_BUTTON[0], START_BUTTON[1])
    time.sleep(random.uniform(0.45, 0.65))


def play_game():
    print("🎮 Playing the game...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, PLAY_BUTTON[0], PLAY_BUTTON[1])
    time.sleep(0.15)


def purchase_fast_start():
    print("🛒 Purchasing Fast Start...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, FAST_START_ITEM[0], FAST_START_ITEM[1])
    time.sleep(random.uniform(0.8, 1.4))
    safe_device_tap(DEVICE_IP, DEVICE_PORT, PURCHASE_BUTTON[0], PURCHASE_BUTTON[1])
    time.sleep(random.uniform(1, 2))


def purchase_cookie_relay():
    print("🔎 Checking Cookie Relay stock...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, COOKIE_RELAY_ITEM[0], COOKIE_RELAY_ITEM[1])
    time.sleep(random.uniform(0.8, 1.4))
    screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
    has_stock = cookie_relay_has_stock(screen)
    if not has_stock:
        print("🛒 Cookie Relay stock is 0 — purchasing one...")
        safe_device_tap(DEVICE_IP, DEVICE_PORT, PURCHASE_BUTTON[0], PURCHASE_BUTTON[1])
        time.sleep(random.uniform(1, 2))
        # After buying, one relay is available again (until the run consumes it).
        return 1
    print("✅ Cookie Relay is already in stock — skipping purchase.")
    return 1


def cookie_relay_has_stock(screen):
    """Return True when the shop tile shows a white stock quantity digit."""
    if screen is None or not hasattr(screen, "shape"):
        return False
    x1, y1, x2, y2 = COOKIE_RELAY_STOCK_REGION
    roi = screen[y1:y2, x1:x2]
    if roi.size == 0:
        return False
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    # Stock digits are bright white with a dark outline.  The zero-stock badge
    # is grey, so its value stays below this threshold.
    white = cv2.inRange(hsv, (0, 0, 180), (179, 105, 255))
    component_count, _, stats, _ = cv2.connectedComponentsWithStats(white)
    for index in range(1, component_count):
        _, _, width, height, area = (int(value) for value in stats[index])
        if 5 <= width <= 24 and 12 <= height <= 30 and 35 <= area <= 400:
            return True
    return False


def purchase_random_boost():
    print("🛒 Purchasing Random Boost...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, RANDOM_BOOST_ITEM[0], RANDOM_BOOST_ITEM[1])
    time.sleep(random.uniform(0.8, 1.4))
    safe_device_tap(DEVICE_IP, DEVICE_PORT, PURCHASE_BUTTON[0], PURCHASE_BUTTON[1])
    time.sleep(random.uniform(1, 2))


def is_boost_selection_checked(screen, selection_button):
    """Detect the green check mark shown beside a selected Multi-Buy boost."""
    if screen is None or not hasattr(screen, "shape"):
        return False
    x, y = selection_button
    height, width = screen.shape[:2]
    x1, x2 = max(0, x - 28), min(width, x + 29)
    y1, y2 = max(0, y - 28), min(height, y + 29)
    roi = screen[y1:y2, x1:x2]
    if roi.size == 0:
        return False
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    green_mask = cv2.inRange(hsv, (35, 80, 80), (95, 255, 255))
    return cv2.countNonZero(green_mask) >= 80


def checked_boost_selection_names(screen):
    """Return every boost currently carrying a green check mark."""
    return {
        name
        for name, button in RANDOM_BOOST_SELECTION_BUTTONS.items()
        if is_boost_selection_checked(screen, button)
    }


def _set_boost_selection_state(
    boost_name,
    checked,
    *,
    capture_func=None,
    tap_func=None,
    sleep_func=None,
    max_attempts=3,
):
    """Toggle one Multi-Buy row until its visual check state matches."""
    selection_button = RANDOM_BOOST_SELECTION_BUTTONS.get(boost_name)
    if selection_button is None:
        return False
    capture_func = capture_func or (
        lambda: device_capture_screen(DEVICE_IP, DEVICE_PORT)
    )
    tap_func = tap_func or (
        lambda x, y: device_tap(DEVICE_IP, DEVICE_PORT, x, y)
    )
    sleep_func = sleep_func or time.sleep

    for attempt in range(1, max(1, int(max_attempts)) + 1):
        screen = capture_func()
        if is_boost_selection_checked(screen, selection_button) is checked:
            return True
        action = "check" if checked else "uncheck"
        print(f"🎯 Tapping {boost_name} to {action} it ({attempt}/{max_attempts})...")
        tap_func(selection_button[0], selection_button[1])
        # Wait for the visual state to settle before another tap. Retapping too
        # early can undo the first toggle on a laggy LDPlayer instance.
        for _ in range(4):
            sleep_func(0.2)
            screen = capture_func()
            if is_boost_selection_checked(screen, selection_button) is checked:
                return True

    screen = capture_func()
    return is_boost_selection_checked(screen, selection_button) is checked


def sync_desired_boost_selection(
    desired_name,
    *,
    capture_func=None,
    tap_func=None,
    sleep_func=None,
):
    """Leave exactly the GUI-selected boost checked in the Multi-Buy dialog."""
    if desired_name not in RANDOM_BOOST_SELECTION_BUTTONS:
        print(f"❌ No selection coordinate configured for boost: {desired_name}")
        return False
    capture_func = capture_func or (
        lambda: device_capture_screen(DEVICE_IP, DEVICE_PORT)
    )
    tap_func = tap_func or (
        lambda x, y: device_tap(DEVICE_IP, DEVICE_PORT, x, y)
    )
    sleep_func = sleep_func or time.sleep

    checked_names = checked_boost_selection_names(capture_func())
    stale_names = [
        name
        for name in RANDOM_BOOST_SELECTION_BUTTONS
        if name != desired_name and name in checked_names
    ]
    for stale_name in stale_names:
        print(f"🔄 Unchecking previous boost: {stale_name}...")
        if not _set_boost_selection_state(
            stale_name,
            False,
            capture_func=capture_func,
            tap_func=tap_func,
            sleep_func=sleep_func,
        ):
            print(f"❌ Could not remove the old check mark: {stale_name}")
            return False

    if not _set_boost_selection_state(
        desired_name,
        True,
        capture_func=capture_func,
        tap_func=tap_func,
        sleep_func=sleep_func,
    ):
        print(f"❌ Could not confirm the check mark for boost: {desired_name}")
        return False

    final_checked_names = checked_boost_selection_names(capture_func())
    if final_checked_names != {desired_name}:
        print(
            "❌ Boost selection did not settle to exactly one option: "
            f"{sorted(final_checked_names)}"
        )
        return False
    return True


def purchase_desired_random_boost(desired_template, desired_name):
    print("🛒 Purchasing Desired Random Boost...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, RANDOM_BOOST_ITEM[0], RANDOM_BOOST_ITEM[1])
    time.sleep(random.uniform(0.8, 1.4))
    safe_device_tap(DEVICE_IP, DEVICE_PORT, MULTI_PURCHASE_BUTTON[0], MULTI_PURCHASE_BUTTON[1])
    time.sleep(random.uniform(1, 2))
    print(f"🎯 Syncing desired boost: {desired_name}...")
    if not sync_desired_boost_selection(desired_name):
        print("⚠️ Multi-Buy was not pressed, so no Coins were spent accidentally.")
        safe_device_tap(
            DEVICE_IP,
            DEVICE_PORT,
            RANDOM_BOOST_DIALOG_CLOSE_BUTTON[0],
            RANDOM_BOOST_DIALOG_CLOSE_BUTTON[1],
        )
        time.sleep(0.8)
        return
    print(f"✅ Only the selected boost is checked: {desired_name}")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, MULTI_BUY_BUTTON[0], MULTI_BUY_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))
    print(f"🔍 Waiting for desired boost to be detected: {desired_name}...")
    timeout = 30
    start_time = time.time()
    while True:
        if time.time() - start_time > timeout:
            print(f"⏰ Timeout: Could not detect desired boost '{desired_name}' within {timeout} seconds.")
            print("⚠️ Skipping Desired Random Boost. Please verify your in-game boost config is correct.")
            return
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if detect_templates(screen, desired_template, RANDOM_BOOST_REGION):
            print(f"✅ Desired Boost detected: {desired_name}!")
            break
        time.sleep(0.5)


def using_fast_start():
    print("⚡ Using Fast Start...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, FAST_START_USE_BUTTON[0], FAST_START_USE_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.2))


def using_cookie_relay(wait_after=True):
    print("🍪 Using Cookie Relay...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, COOKIE_RELAY_USE_BUTTON[0], COOKIE_RELAY_USE_BUTTON[1])
    if wait_after:
        time.sleep(random.uniform(0.8, 1.2))


def _is_cyan_quit_button_visible(screen, region):
    if screen is None or not hasattr(screen, "shape"):
        return False
    x1, y1, x2, y2 = region
    roi = screen[y1:y2, x1:x2]
    if roi.size == 0:
        return False
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    cyan_mask = cv2.inRange(hsv, (80, 100, 70), (105, 255, 255))
    cyan_ratio = cv2.countNonZero(cyan_mask) / cyan_mask.size
    return cyan_ratio >= QUIT_BUTTON_COLOR_RATIO


def _wait_for_quit_button(region, timeout=QUIT_BUTTON_WAIT_TIMEOUT):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if _is_cyan_quit_button_visible(screen, region):
            return True
        time.sleep(0.08)
    return False


def _banner_is_bright(screen):
    """Return True if the GAME_START/GAME_RELAY banner region is bright.

    The GAME_START banner is bright (center mean ~184) while the GAME_RELAY
    banner is dark (center mean ~110).  Because the two templates share the
    same detection region and the relay template can falsely match the start
    screen, we use brightness to tell them apart.  A bright banner means the
    run has not started yet, so the quick-exit must be cancelled.
    """
    if screen is None or not hasattr(screen, "shape") or len(screen.shape) < 2:
        return False
    x1, y1, x2, y2 = STAGE_GAME_RELAY_REGION
    if screen.shape[0] < y2 or screen.shape[1] < x2:
        return False
    banner = screen[y1:y2, x1:x2]
    if banner.size == 0:
        return False
    gray = cv2.cvtColor(banner, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    # Center 60x60 region (the most distinguishing part).
    cy, cx = h // 2, w // 2
    center = gray[max(0, cy - 30):cy + 30, max(0, cx - 30):cx + 30]
    mean = float(center.mean())
    # Bright (>150) = still on the start screen; dark (<130) = relay running.
    return mean > 150


def quick_exit_after_cookie_relay():
    """Wait for cookie two to start running, then leave through Pause -> Quit.

    Guards against a false GAME_RELAY detection on the GAME_START screen: the
    two stages share the same detection region, so the relay template can match
    before the run actually begins.  We only proceed to quit once the game is
    genuinely in the running phase (the start banner is gone and we are not on
    the main menu).
    """
    print("🏃 Waiting for the second cookie to start running...")
    started_at = time.monotonic()
    time.sleep(RELAY_QUICK_EXIT_MIN_WAIT)
    while time.monotonic() - started_at < RELAY_QUICK_EXIT_TIMEOUT:
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if not detect_templates(screen, STAGE_GAME_RELAY_TEMPLATE, STAGE_GAME_RELAY_REGION):
            break
        time.sleep(0.12)
    time.sleep(RELAY_QUICK_EXIT_RUNOUT_BUFFER)
    # Safety guard: if the run has not actually started (still on the start
    # banner or back on the main menu), do NOT press Quit.  This prevents the
    # bot from quitting the game immediately after pressing Start when the
    # GAME_RELAY template falsely matches the GAME_START screen.
    #
    # The GAME_START and GAME_RELAY templates share the same detection region
    # and the GAME_RELAY template can falsely match the start screen, so we
    # cannot rely on template matching alone.  Instead we use the banner
    # brightness: the GAME_START banner is BRIGHT (center ~184) while the
    # GAME_RELAY banner is DARK (center ~110).  If the banner is still bright,
    # the run has not started yet, so we cancel the quick-exit.
    # A single frame can be stale or can make GAME_RELAY match the GAME_START
    # banner. Require several consecutive, valid running frames before sending
    # any Pause/Quit input. This is intentionally fail-safe: an invalid or
    # ambiguous frame cancels quick-exit rather than risking closing the game.
    running_frames = 0
    for _ in range(RELAY_QUICK_EXIT_CONFIRM_FRAMES):
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if screen is None or not hasattr(screen, "shape") or len(screen.shape) < 2:
            print("⚠️ Invalid screen during relay confirmation — quick-exit cancelled safely.")
            return False
        if detect_templates(screen, STAGE_MAINMENU_TEMPLATE, STAGE_MAINMENU_REGION):
            print("⚠️ Back on the main menu — relay quick-exit cancelled safely.")
            return False
        if _banner_is_bright(screen):
            print("⚠️ Run has not started yet (banner still bright) — relay quick-exit cancelled safely.")
            return False
        running_frames += 1
        if running_frames < RELAY_QUICK_EXIT_CONFIRM_FRAMES:
            time.sleep(0.12)
    print("⏸️ Second cookie is running — opening Pause and quitting to Main Menu...")
    device_tap(DEVICE_IP, DEVICE_PORT, PAUSE_GAME_BUTTON[0], PAUSE_GAME_BUTTON[1])
    if not _wait_for_quit_button(PAUSE_QUIT_BUTTON_REGION):
        print("⚠️ Pause menu was not ready — retrying Pause once.")
        device_tap(DEVICE_IP, DEVICE_PORT, PAUSE_GAME_BUTTON[0], PAUSE_GAME_BUTTON[1])
        if not _wait_for_quit_button(PAUSE_QUIT_BUTTON_REGION):
            print("❌ Pause menu did not appear; quick-exit was cancelled safely.")
            return False
    device_tap(DEVICE_IP, DEVICE_PORT, QUIT_GAME_BUTTON[0], QUIT_GAME_BUTTON[1])
    if not _wait_for_quit_button(CONFIRM_QUIT_BUTTON_REGION):
        print("⚠️ Quit confirmation was not ready — retrying Quit once.")
        device_tap(DEVICE_IP, DEVICE_PORT, QUIT_GAME_BUTTON[0], QUIT_GAME_BUTTON[1])
        if not _wait_for_quit_button(CONFIRM_QUIT_BUTTON_REGION):
            print("❌ Quit confirmation did not appear; quick-exit was cancelled safely.")
            return False
    device_tap(DEVICE_IP, DEVICE_PORT, CONFIRM_QUIT_BUTTON[0], CONFIRM_QUIT_BUTTON[1])
    time.sleep(0.5)
    return True


def complete_finish(wait_after=True):
    print("🏆 Completing the game...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, COMPLETE_FINISH_BUTTON[0], COMPLETE_FINISH_BUTTON[1])
    if wait_after:
        time.sleep(random.uniform(0.8, 1.4))


def accept_mystery_box():
    print("🎁 Accepting Mystery Box...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_MYSTERY_BOX_BUTTON[0], ACCEPT_MYSTERY_BOX_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_congratulations():
    print("🎉 Accepting Congratulations...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_CONGRATULATIONS_BUTTON[0], ACCEPT_CONGRATULATIONS_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_level_up():
    print("⬆️ Accepting Level Up...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_LEVEL_UP_BUTTON[0], ACCEPT_LEVEL_UP_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_daily_checkin():
    print("📅 Accepting Daily Check-in...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_DAILY_CHECKIN_BUTTON[0], ACCEPT_DAILY_CHECKIN_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_daily_checkin_boost_set():
    print("📅 Accepting Daily Check-in Boost Set...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_DAILY_CHECKIN_BOOST_SET_BUTTON[0], ACCEPT_DAILY_CHECKIN_BOOST_SET_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_daily_treasure():
    print("💎 Accepting Daily Treasure...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_DAILY_TREASURE_BUTTON[0], ACCEPT_DAILY_TREASURE_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_daily_new():
    print("📰 Accepting Daily New...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_DAILY_NEW_BUTTON[0], ACCEPT_DAILY_NEW_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_enter_league():
    print("🏆 Accepting Enter League...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_ENTER_LEAGUE_BUTTON[0], ACCEPT_ENTER_LEAGUE_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_league_results():
    print("🏆 Accepting League Results...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_LEAGUE_RESULTS_BUTTON[0], ACCEPT_LEAGUE_RESULTS_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_previous_rank_results():
    print("🏆 Accepting Previous Rank Results...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_PREVIOUS_RANK_RESULTS_BUTTON[0], ACCEPT_PREVIOUS_RANK_RESULTS_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))

def accept_too_many_treasures():
    print("💎 Accepting Too Many Treasures...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_TOO_MANY_TREASURES_BUTTON[0], ACCEPT_TOO_MANY_TREASURES_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))

def accept_overtake_break_score():
    print("🏆 Accepting Overtake Break Score...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, ACCEPT_OVERTAKE_BREAK_SCORE_BUTTON[0], ACCEPT_OVERTAKE_BREAK_SCORE_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))

def open_relic_complete():
    print("🏺 Opening Relic Complete...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, RELIC_COMPLETE_BUTTON[0], RELIC_COMPLETE_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def accept_relic_claim():
    print("🏺 Accepting Relic Claim...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, RELIC_CLAIM_BUTTON[0], RELIC_CLAIM_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))
    safe_device_tap(DEVICE_IP, DEVICE_PORT, RELIC_CLOSE_BUTTON[0], RELIC_CLOSE_BUTTON[1])
    time.sleep(1.0)


def close_relic_claim_without_reward():
    """Close an already-open Relic dialog without consuming completed parts."""
    print("🏺 Keeping completed Relic parts — closing without claiming...")
    safe_device_tap(
        DEVICE_IP,
        DEVICE_PORT,
        RELIC_CLOSE_BUTTON[0],
        RELIC_CLOSE_BUTTON[1],
    )
    time.sleep(0.8)


def handle_anti_bot(screen):
    print("?? Solving Anti-Bot captcha...")
    card_coords = [
        ANTI_BOT_CARD_POS_1, ANTI_BOT_CARD_POS_2, ANTI_BOT_CARD_POS_3,
        ANTI_BOT_CARD_POS_4, ANTI_BOT_CARD_POS_5, ANTI_BOT_CARD_POS_6,
    ]

    current_screen = screen
    attempted_cards = set()
    for attempt in range(1, 4):
        instruction = detect_anti_bot_instruction(current_screen)
        if instruction is None:
            print("? Could not determine the Anti-Bot instruction.")
            return False
        candidates = detect_anti_bot_card_candidates(current_screen, instruction)
        candidates = [index for index in candidates if index not in attempted_cards]
        if not candidates:
            print("? Could not identify another Anti-Bot card candidate.")
            return False

        idx = candidates[0]
        attempted_cards.add(idx)
        cx, cy = card_coords[idx]
        tx = cx + ANTI_BOT_CARD_WIDTH // 2
        ty = cy + ANTI_BOT_CARD_HEIGHT // 2
        print(
            f"  ?? Attempt {attempt}/3 ({instruction}): "
            f"tapping Card {idx + 1} at ({tx}, {ty})"
        )
        if humanize.is_enabled():
            # Pause briefly as if reading the cards before answering.
            time.sleep(humanize.anti_bot_think_delay())
        device_tap(DEVICE_IP, DEVICE_PORT, tx, ty)
        time.sleep(humanize.anti_bot_ack_delay(0.35))
        current_screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if detect_stage(current_screen, ("ANTI_BOT",)) != "ANTI_BOT":
            print("? Anti-Bot captcha solved!")
            return True
        print("?? Anti-Bot is still visible ? trying the next ranked candidate.")

    print("? Anti-Bot was not solved after 3 distinct candidates.")
    return False

def handle_connection_lost():
    print("🔌 Handling Connection Lost...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, CONNECTION_LOST_RELOAD_BUTTON[0], CONNECTION_LOST_RELOAD_BUTTON[1])
    time.sleep(3.0)


def handle_inactive():
    print("💤 Handling Inactive state...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, INACTIVE_RELOAD_BUTTON[0], INACTIVE_RELOAD_BUTTON[1])
    time.sleep(3.0)


def _is_active_friend_life_button(screen, match):
    """Reject grey/disabled envelopes that still resemble the active template."""
    if screen is None or not hasattr(screen, "shape") or len(match) != 4:
        return False
    x, y, width, height = (int(value) for value in match)
    screen_height, screen_width = screen.shape[:2]
    x1, x2 = max(0, x), min(screen_width, x + width)
    y1, y2 = max(0, y), min(screen_height, y + height)
    roi = screen[y1:y2, x1:x2]
    if roi.size == 0:
        return False
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    active_green = cv2.inRange(hsv, (34, 90, 70), (50, 255, 255))
    return cv2.countNonZero(active_green) / active_green.size >= 0.25


def _same_friend_button(match, target_match, tolerance=28):
    x, y, width, height = match
    target_x, target_y, target_width, target_height = target_match
    center = (x + width // 2, y + height // 2)
    target_center = (
        target_x + target_width // 2,
        target_y + target_height // 2,
    )
    return (
        abs(center[0] - target_center[0]) <= tolerance
        and abs(center[1] - target_center[1]) <= tolerance
    )


def _friend_match_mean_brightness(screen, match):
    if screen is None or not hasattr(screen, "shape") or len(match) != 4:
        return 0.0
    x, y, width, height = (int(value) for value in match)
    screen_height, screen_width = screen.shape[:2]
    roi = screen[
        max(0, y):min(screen_height, y + height),
        max(0, x):min(screen_width, x + width),
    ]
    if roi.size == 0:
        return 0.0
    return float(cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)[:, :, 2].mean())


def _friend_list_change_ratio(before_screen, after_screen):
    """Measure visual change in static rank/name/score bands.

    The two narrow bands deliberately exclude the animated cookie/pet artwork
    and the green send buttons. That keeps idle character animation from
    looking like list motion while preserving enough text to detect a swipe.
    """
    if (
        before_screen is None
        or after_screen is None
        or not hasattr(before_screen, "shape")
        or not hasattr(after_screen, "shape")
        or before_screen.shape != after_screen.shape
    ):
        return 1.0

    screen_height, screen_width = before_screen.shape[:2]
    y1 = max(0, FRIEND_SEND_LIFE_REGION[1] + 30)
    y2 = min(screen_height, FRIEND_SEND_LIFE_REGION[3] - 35)
    rank_x1 = max(0, FRIEND_TOP_LEADERBOARD_REGION[0] + 20)
    rank_x2 = min(screen_width, FRIEND_TOP_LEADERBOARD_REGION[0] + 85)
    text_x1 = max(0, FRIEND_TOP_LEADERBOARD_REGION[0] + 270)
    text_x2 = min(screen_width, FRIEND_SEND_LIFE_REGION[0] - 10)
    if (
        rank_x2 <= rank_x1
        or text_x2 <= text_x1
        or y2 <= y1
    ):
        return 1.0

    before_roi = cv2.hconcat(
        [
            before_screen[y1:y2, rank_x1:rank_x2],
            before_screen[y1:y2, text_x1:text_x2],
        ]
    )
    after_roi = cv2.hconcat(
        [
            after_screen[y1:y2, rank_x1:rank_x2],
            after_screen[y1:y2, text_x1:text_x2],
        ]
    )
    if before_roi.size == 0 or after_roi.size == 0:
        return 1.0

    before_gray = cv2.cvtColor(before_roi, cv2.COLOR_BGR2GRAY)
    after_gray = cv2.cvtColor(after_roi, cv2.COLOR_BGR2GRAY)
    before_gray = cv2.GaussianBlur(before_gray, (5, 5), 0)
    after_gray = cv2.GaussianBlur(after_gray, (5, 5), 0)
    changed = cv2.absdiff(before_gray, after_gray) >= 18
    return float(changed.mean())


def _friend_list_has_moved(before_screen, after_screen):
    """Return whether friend names/scores visibly moved after a swipe."""
    return _friend_list_change_ratio(before_screen, after_screen) >= 0.06


def _friend_list_is_stable(before_screen, after_screen):
    """Return whether consecutive friend-list captures have stopped moving."""
    return _friend_list_change_ratio(before_screen, after_screen) <= 0.015


def _is_undimmed_friend_leaderboard(
    screen,
    header_matches,
    top_matches,
    heart_matches,
    bottom_matches,
):
    """Distinguish the live list from grayscale matches behind a dark modal."""
    # The Friends tab header is fixed outside the scrolling rows and remains
    # visible at ranks 1 through 202. Requiring that specific area to be bright
    # prevents a green modal button from brightening a row crop underneath it.
    return bool(header_matches) and any(
        _friend_match_mean_brightness(screen, match) >= 175.0
        for match in header_matches
    )


def _detect_friend_acknowledgement_button(screen):
    """Return a large green post-send acknowledgement button, if visible.

    The leaderboard's normal green row buttons are only about 111px wide and
    must never qualify. The post-send button uses the game's large dialog
    shape (roughly 290x101px).
    """
    if screen is None or not hasattr(screen, "shape"):
        return None
    x1, y1, x2, y2 = FRIEND_ACKNOWLEDGEMENT_REGION
    roi = screen[y1:y2, x1:x2]
    if roi.size == 0:
        return None
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    green = cv2.inRange(hsv, (32, 80, 75), (52, 255, 255))
    green = cv2.morphologyEx(
        green,
        cv2.MORPH_CLOSE,
        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)),
    )
    contours, _ = cv2.findContours(
        green,
        cv2.RETR_EXTERNAL,
        cv2.CHAIN_APPROX_SIMPLE,
    )
    candidates = []
    for contour in contours:
        x, y, width, height = cv2.boundingRect(contour)
        contour_area = float(cv2.contourArea(contour))
        bounding_area = width * height
        fill_ratio = contour_area / bounding_area if bounding_area else 0.0
        if (
            180 <= width <= 430
            and 55 <= height <= 140
            and contour_area >= 6000
            and fill_ratio >= 0.30
        ):
            candidates.append(
                (contour_area, (x + x1, y + y1, width, height))
            )
    if not candidates:
        return None
    return max(candidates, key=lambda candidate: candidate[0])[1]


def handle_send_friend_life(
    *,
    capture_func=None,
    detect_func=None,
    tap_func=None,
    scroll_func=None,
    sleep_func=None,
    active_button_func=None,
    acknowledgement_detector_func=None,
    movement_detector_func=None,
    stability_detector_func=None,
    max_top_scrolls=96,
    max_list_scrolls=160,
    max_heart_sends=250,
    max_total_iterations=600,
    heart_tap_attempts=2,
    confirm_poll_attempts=8,
    confirm_tap_attempts=2,
    list_return_poll_attempts=4,
    acknowledgement_poll_attempts=8,
    settle_poll_attempts=8,
    scroll_attempts=2,
    scroll_settle_poll_attempts=6,
    recovery_capture_attempts=12,
    recovery_sleep=0.25,
):
    """Send each visible active friend heart once, recapturing after every tap.

    The caller must already have the Friends leaderboard open.  Every loop is
    deliberately bounded so pressing the GUI action on another screen cannot
    leave an endless scroll or click worker running.
    """
    capture_func = capture_func or (
        lambda: device_capture_screen(DEVICE_IP, DEVICE_PORT)
    )
    detect_func = detect_func or detect_all_template_matches
    tap_func = tap_func or (
        lambda x, y: device_tap(DEVICE_IP, DEVICE_PORT, x, y)
    )
    scroll_func = scroll_func or (
        lambda x, y, direction, distance, duration: device_scroll(
            DEVICE_IP,
            DEVICE_PORT,
            x,
            y,
            direction=direction,
            distance=distance,
            duration=duration,
        )
    )
    sleep_func = sleep_func or time.sleep
    active_button_func = active_button_func or _is_active_friend_life_button
    acknowledgement_detector_func = (
        acknowledgement_detector_func
        or _detect_friend_acknowledgement_button
    )
    movement_detector_func = movement_detector_func or _friend_list_has_moved
    stability_detector_func = stability_detector_func or _friend_list_is_stable

    def capture_or_raise():
        current_screen = capture_func()
        if current_screen is None:
            raise RuntimeError("Could not capture the LDPlayer screen.")
        return current_screen

    def matches(current_screen, template_files, region):
        return list(detect_func(current_screen, template_files, region) or [])

    def active_hearts(current_screen):
        candidates = matches(
            current_screen,
            FRIEND_SEND_LIFE_TEMPLATE,
            FRIEND_SEND_LIFE_REGION,
        )
        return sorted(
            (
                match
                for match in candidates
                if active_button_func(current_screen, match)
            ),
            key=lambda match: (match[1], match[0]),
        )

    def leaderboard_evidence(current_screen):
        """Return list matches without relying on one specific scroll offset."""
        return (
            matches(
                current_screen,
                STAGE_MAINMENU_TEMPLATE,
                STAGE_MAINMENU_REGION,
            ),
            matches(
                current_screen,
                FRIEND_TOP_LEADERBOARD_TEMPLATE,
                FRIEND_TOP_LEADERBOARD_REGION,
            ),
            matches(
                current_screen,
                FRIEND_SEND_LIFE_TEMPLATE,
                FRIEND_SEND_LIFE_REGION,
            ),
            matches(
                current_screen,
                FRIEND_BOTTOM_LEADERBOARD_TEMPLATE,
                FRIEND_BOTTOM_LEADERBOARD_REGION,
            ),
        )

    def has_ready_leaderboard(current_screen):
        evidence = leaderboard_evidence(current_screen)
        return any(evidence) and _is_undimmed_friend_leaderboard(
            current_screen,
            *evidence,
        )

    print("💌 Sending hearts from the current Friends leaderboard position...")
    screen = capture_or_raise()
    if not has_ready_leaderboard(screen):
        raise RuntimeError(
            "Friends leaderboard not detected. Open the leaderboard screen "
            "with the green heart envelopes, then press Send Hearts again."
        )

    # Start exactly where the user opened the list. Rewinding to rank 1 first
    # caused many visually confusing swipes (especially when the list resumed
    # near rank 100). From here onward the only gesture is upward, toward lower
    # ranks. ``max_top_scrolls`` remains accepted for launcher compatibility.
    del max_top_scrolls

    sent_count = 0
    list_scroll_count = 0
    total_iteration_count = 0
    sent_centers_since_scroll = []
    while True:
        total_iteration_count += 1
        if total_iteration_count > max(1, int(max_total_iterations)):
            raise RuntimeError(
                "The Friends leaderboard safety limit was reached after "
                f"{sent_count} confirmed heart(s)."
            )
        # The success acknowledgement can appear a frame *after* the Friends
        # list briefly becomes bright again.  In that case the previous send is
        # already counted, but the next loop sees only the modal and used to
        # abort after recovery retries.  Always clear a detected large success
        # button before deciding that the leaderboard was lost.
        delayed_acknowledgement = acknowledgement_detector_func(screen)
        if delayed_acknowledgement is not None:
            ack_x, ack_y, ack_width, ack_height = delayed_acknowledgement
            print("💌 Closing delayed heart-sent acknowledgement...")
            tap_func(
                ack_x + ack_width // 2,
                ack_y + ack_height // 2,
            )
            acknowledgement_closed = False
            for _ in range(max(1, int(list_return_poll_attempts))):
                sleep_func(0.15)
                screen = capture_or_raise()
                if (
                    acknowledgement_detector_func(screen) is None
                    and has_ready_leaderboard(screen)
                ):
                    acknowledgement_closed = True
                    break
            if not acknowledgement_closed:
                raise RuntimeError(
                    "The delayed heart-sent acknowledgement did not close. "
                    f"Stopped safely after {sent_count} confirmed heart(s)."
                )
            continue

        if not has_ready_leaderboard(screen):
            # A successful send can briefly return to the list, then dim again
            # while the acknowledgement animates in.  Older builds treated that
            # short transition as a lost leaderboard and aborted the whole batch.
            recovered = False
            for _ in range(max(1, int(recovery_capture_attempts))):
                sleep_func(max(0.0, float(recovery_sleep)))
                screen = capture_or_raise()
                delayed_acknowledgement = acknowledgement_detector_func(screen)
                if delayed_acknowledgement is not None:
                    ack_x, ack_y, ack_width, ack_height = delayed_acknowledgement
                    print("💌 Closing late heart-sent acknowledgement during recovery...")
                    tap_func(
                        ack_x + ack_width // 2,
                        ack_y + ack_height // 2,
                    )
                    sleep_func(0.15)
                    screen = capture_or_raise()
                if has_ready_leaderboard(screen):
                    recovered = True
                    break
            if not recovered:
                raise RuntimeError(
                    "The Friends leaderboard could not be recovered after "
                    f"{max(1, int(recovery_capture_attempts))} screen checks. "
                    f"Stopped safely after {sent_count} confirmed heart(s)."
                )
        heart_matches = active_hearts(screen)
        if heart_matches:
            if sent_count >= max(0, int(max_heart_sends)):
                raise RuntimeError(
                    "The maximum heart-send safety limit was reached "
                    f"({max(0, int(max_heart_sends))})."
                )
            # Only use one coordinate from this screenshot. The UI is captured
            # again before selecting the next friend so stale rows are never used.
            target = heart_matches[0]
            target_x, target_y, target_width, target_height = target
            target_center = (
                target_x + target_width // 2,
                target_y + target_height // 2,
            )
            if any(
                abs(target_center[0] - old_center[0]) <= 28
                and abs(target_center[1] - old_center[1]) <= 28
                for old_center in sent_centers_since_scroll
            ):
                raise RuntimeError(
                    "A previously sent heart button reappeared before the "
                    f"list moved. Stopped safely after {sent_count} heart(s)."
                )
            confirm_matches = []
            for heart_attempt in range(1, max(1, int(heart_tap_attempts)) + 1):
                print(
                    f"💌 Opening heart #{sent_count + 1} "
                    f"(attempt {heart_attempt}/{max(1, int(heart_tap_attempts))})..."
                )
                tap_func(*target_center)
                for _ in range(max(1, int(confirm_poll_attempts))):
                    sleep_func(0.15)
                    screen = capture_or_raise()
                    confirm_matches = matches(
                        screen,
                        CONFIRM_SEND_LIFE_TEMPLATE,
                        CONFIRM_SEND_LIFE_REGION,
                    )
                    if confirm_matches:
                        break
                if confirm_matches:
                    break

            if not confirm_matches:
                raise RuntimeError(
                    "The Send Heart confirmation did not appear. Stopped "
                    f"safely after {sent_count} confirmed heart(s)."
                )

            confirmation_cleared = False
            for confirm_attempt in range(
                1,
                max(1, int(confirm_tap_attempts)) + 1,
            ):
                # Tap the center of the button that was actually detected, not
                # the old fixed coordinate. Re-detection is required per retry.
                confirm_x, confirm_y, confirm_width, confirm_height = sorted(
                    confirm_matches,
                    key=lambda match: (match[1], match[0]),
                )[0]
                print(
                    f"💌 Confirming heart "
                    f"({confirm_attempt}/{max(1, int(confirm_tap_attempts))})..."
                )
                tap_func(
                    confirm_x + confirm_width // 2,
                    confirm_y + confirm_height // 2,
                )
                for _ in range(max(1, int(confirm_poll_attempts))):
                    sleep_func(0.15)
                    screen = capture_or_raise()
                    confirm_matches = matches(
                        screen,
                        CONFIRM_SEND_LIFE_TEMPLATE,
                        CONFIRM_SEND_LIFE_REGION,
                    )
                    if not confirm_matches:
                        confirmation_cleared = True
                        break
                if confirmation_cleared:
                    break

            if not confirmation_cleared:
                raise RuntimeError(
                    "The Send Heart confirmation did not close. Stopped "
                    f"after {sent_count} confirmed heart(s)."
                )

            # Some game versions show a large success acknowledgement after
            # confirmation. Never tap a guessed coordinate: wait until either
            # the bright list returns or a large dialog button is detected.
            leaderboard_returned = False
            for list_return_attempt in range(
                max(1, int(list_return_poll_attempts))
            ):
                if has_ready_leaderboard(screen):
                    leaderboard_returned = True
                    break
                if list_return_attempt + 1 < max(1, int(list_return_poll_attempts)):
                    sleep_func(0.15)
                    screen = capture_or_raise()

            if not leaderboard_returned:
                acknowledgement_match = None
                for acknowledgement_attempt in range(
                    max(1, int(acknowledgement_poll_attempts))
                ):
                    acknowledgement_match = acknowledgement_detector_func(screen)
                    if acknowledgement_match is not None:
                        break
                    if acknowledgement_attempt + 1 < max(
                        1,
                        int(acknowledgement_poll_attempts),
                    ):
                        sleep_func(0.15)
                        screen = capture_or_raise()
                if acknowledgement_match is None:
                    raise RuntimeError(
                        "The Friends leaderboard stayed dim and no large "
                        "heart-sent acknowledgement button was detected. "
                        f"Stopped safely after {sent_count} completed heart(s)."
                    )

                ack_x, ack_y, ack_width, ack_height = acknowledgement_match
                print("💌 Closing the detected heart-sent acknowledgement...")
                tap_func(
                    ack_x + ack_width // 2,
                    ack_y + ack_height // 2,
                )
                for _ in range(max(1, int(list_return_poll_attempts))):
                    sleep_func(0.15)
                    screen = capture_or_raise()
                    if has_ready_leaderboard(screen):
                        leaderboard_returned = True
                        break

            if not leaderboard_returned:
                raise RuntimeError(
                    "The Friends leaderboard did not return after confirming "
                    f"a heart. Stopped safely after {sent_count} completed "
                    "heart(s)."
                )

            # A successful send changes/disables that exact envelope. Wait for
            # the list to settle before counting it or touching another row.
            target_still_active = True
            for settle_attempt in range(max(1, int(settle_poll_attempts))):
                current_hearts = active_hearts(screen)
                target_still_active = any(
                    _same_friend_button(match, target) for match in current_hearts
                )
                if not target_still_active:
                    break
                if settle_attempt + 1 < max(1, int(settle_poll_attempts)):
                    sleep_func(0.15)
                    screen = capture_or_raise()
            if target_still_active:
                raise RuntimeError(
                    "The heart button did not change after confirmation. "
                    f"Stopped safely after {sent_count} confirmed heart(s)."
                )

            sent_count += 1
            sent_centers_since_scroll.append(target_center)
            print(f"✅ Heart sent ({sent_count}).")
            screen = capture_or_raise()
            continue

        # Process an active heart on the last row before honoring the bottom
        # marker. This fixes the previous flow that skipped the final friend.
        if matches(
            screen,
            FRIEND_BOTTOM_LEADERBOARD_TEMPLATE,
            FRIEND_BOTTOM_LEADERBOARD_REGION,
        ):
            print(f"✅ Finished sending hearts. Total sent: {sent_count}")
            return sent_count

        if list_scroll_count >= max(0, int(max_list_scrolls)):
            raise RuntimeError(
                "The bottom of the Friends leaderboard was not found after "
                f"{list_scroll_count} scrolls. Stopped safely after "
                f"{sent_count} confirmed heart(s)."
            )
        before_scroll_screen = screen
        list_moved = False
        for scroll_attempt in range(max(1, min(2, int(scroll_attempts)))):
            if list_scroll_count >= max(0, int(max_list_scrolls)):
                raise RuntimeError(
                    "The bottom of the Friends leaderboard was not found after "
                    f"{list_scroll_count} scrolls. Stopped safely after "
                    f"{sent_count} confirmed heart(s)."
                )
            list_scroll_count += 1
            print(
                "🔄 Scanning the next Friends leaderboard rows "
                f"({list_scroll_count}/{max(0, int(max_list_scrolls))})..."
            )
            # ``device_scroll`` measures distance from the center to each end,
            # so 90px here is an exact 180px gesture. The slower 400ms swipe
            # avoids inertia that previously caused stacked, erratic scrolling.
            scroll_func(
                LEADERBOARD_TOP_POSITION[0],
                LEADERBOARD_TOP_POSITION[1],
                "up",
                90,
                400,
            )
            sleep_func(0.15)
            previous_settle_screen = capture_or_raise()
            if not has_ready_leaderboard(previous_settle_screen):
                raise RuntimeError(
                    "The screen left the Friends leaderboard after scrolling. "
                    f"Stopped safely after {sent_count} confirmed heart(s)."
                )

            candidate_screen = previous_settle_screen
            list_settled = False
            for _ in range(max(1, int(scroll_settle_poll_attempts))):
                sleep_func(0.12)
                candidate_screen = capture_or_raise()
                if not has_ready_leaderboard(candidate_screen):
                    raise RuntimeError(
                        "The screen left the Friends leaderboard while the "
                        "list was settling. Stopped safely after "
                        f"{sent_count} confirmed heart(s)."
                    )
                if stability_detector_func(
                    previous_settle_screen,
                    candidate_screen,
                ):
                    list_settled = True
                    break
                previous_settle_screen = candidate_screen

            if not list_settled:
                raise RuntimeError(
                    "The Friends list did not settle after scrolling. Stopped "
                    "before tapping a moving row, after "
                    f"{sent_count} confirmed heart(s)."
                )
            semantic_progress = bool(active_hearts(candidate_screen)) or bool(
                matches(
                    candidate_screen,
                    FRIEND_BOTTOM_LEADERBOARD_TEMPLATE,
                    FRIEND_BOTTOM_LEADERBOARD_REGION,
                )
            )
            if semantic_progress or movement_detector_func(
                before_scroll_screen,
                candidate_screen,
            ):
                screen = candidate_screen
                list_moved = True
                break
            screen = candidate_screen
            if scroll_attempt == 0 and max(1, min(2, int(scroll_attempts))) > 1:
                print("⚠️ Friends list did not move; retrying once...")

        if not list_moved:
            raise RuntimeError(
                "The Friends list did not move after one controlled retry, "
                "and the bottom marker was not detected. Stopped safely after "
                f"{sent_count} confirmed heart(s)."
            )
        sent_centers_since_scroll.clear()


def _mailbox_entry_visible(screen, detect_func=detect_all_template_matches):
    """Return True when the Friends leaderboard (with its mailbox icon) is open.

    This mirrors ``has_ready_leaderboard``: any leaderboard evidence (top
    header, send-life envelope, or bottom marker) means the Friends list is
    open.  Requiring the top header alone rejected versions of the game whose
    header template did not match, so the send-hearts button worked while the
    mailbox worker failed immediately.
    """
    if screen is None:
        return False
    evidence = (
        detect_func(screen, FRIEND_TOP_LEADERBOARD_TEMPLATE, FRIEND_TOP_LEADERBOARD_REGION),
        detect_func(screen, FRIEND_SEND_LIFE_TEMPLATE, FRIEND_SEND_LIFE_REGION),
        detect_func(screen, FRIEND_BOTTOM_LEADERBOARD_TEMPLATE, FRIEND_BOTTOM_LEADERBOARD_REGION),
    )
    if not any(evidence):
        return False
    # A fully dark screen (device off / app closed) must never count.
    for match in (evidence[0] or evidence[1] or evidence[2]):
        if _friend_match_mean_brightness(screen, match) > 70.0:
            return True
    return False


def handle_mailbox_receive_and_send_lives(
    *,
    capture_func=None,
    detect_func=None,
    tap_func=None,
    sleep_func=None,
    max_open_attempts=6,
    # A full mailbox can hold 100-200 hearts, so allow a generous iteration
    # budget before declaring the safety limit reached.
    max_total_iterations=300,
    confirm_poll_attempts=6,
    confirm_tap_attempts=4,
    progress_poll_attempts=12,
    panel_recovery_attempts=10,
    tap_interval=0.55,
):
    """Receive mailbox hearts and send lives back, one green Confirm at a time.

    The caller must already have the Friends leaderboard open so the mailbox
    icon is visible.  Every loop is bounded and re-verifies each tap so an
    unexpected screen cannot leave an endless click worker running.
    """
    capture_func = capture_func or (
        lambda: device_capture_screen(DEVICE_IP, DEVICE_PORT)
    )
    detect_func = detect_func or detect_all_template_matches
    tap_func = tap_func or (
        lambda x, y: device_tap(DEVICE_IP, DEVICE_PORT, x, y)
    )
    sleep_func = sleep_func or time.sleep

    def capture_or_raise():
        current_screen = capture_func()
        if current_screen is None:
            raise RuntimeError("Could not capture the LDPlayer screen.")
        return current_screen

    def matches(current_screen, template_files, region):
        return list(detect_func(current_screen, template_files, region) or [])

    screen = capture_or_raise()
    if not _mailbox_entry_visible(screen, detect_func):
        raise RuntimeError(
            "Friends leaderboard not detected. Open the Friends leaderboard "
            "from the main screen, then press Receive Mailbox Hearts again."
        )

    def leaderboard_returned(current_screen):
        return _mailbox_entry_visible(current_screen, detect_func)

    def mailbox_marker_visible(current_screen):
        """Return True when a lives-state marker of the mailbox is visible."""
        return bool(
            matches(
                current_screen,
                NO_LIVES_TO_RECEIVE_TEMPLATE,
                NO_LIVES_TO_RECEIVE_REGION,
            )
            or matches(
                current_screen,
                ALL_LIVES_RECEIVED_AND_SENT_TEMPLATE,
                ALL_LIVES_RECEIVED_AND_SENT_REGION,
            )
            or matches(
                current_screen,
                CONFIRM_SEND_LIFE_TEMPLATE,
                CONFIRM_SEND_LIFE_REGION,
            )
        )

    print("📮 Opening the mailbox...")
    mail_x, mail_y = MAIL_BOX_BUTTON
    tap_func(mail_x, mail_y)
    # The mailbox window covers the leaderboard (dimming it) or shows a lives
    # marker right away.  Tap the icon a few times for slow animations before
    # giving up, so a one-frame lag never taps the Lives tab on the leaderboard.
    mailbox_open = False
    for _ in range(max(0, int(max_open_attempts))):
        sleep_func(0.4)
        screen = capture_or_raise()
        if mailbox_marker_visible(screen) or not leaderboard_returned(screen):
            mailbox_open = True
            break
        tap_func(mail_x, mail_y)
    if not mailbox_open:
        raise RuntimeError(
            "The mailbox window did not open. Stopped safely before tapping "
            "any tab or Confirm button."
        )

    # Some builds land on the "Lives" tab directly, others open on Mail. The
    # Lives tab header is fixed and tapping it again on the correct tab is safe.
    tab_x, tab_y = MAIL_BOX_LIVES_TAB_BUTTON
    tap_func(tab_x, tab_y)
    sleep_func(0.4)

    no_lives_matches = matches(
        screen,
        NO_LIVES_TO_RECEIVE_TEMPLATE,
        NO_LIVES_TO_RECEIVE_REGION,
    )
    if not no_lives_matches:
        for _ in range(max(0, int(progress_poll_attempts))):
            sleep_func(0.3)
            screen = capture_or_raise()
            no_lives_matches = matches(
                screen,
                NO_LIVES_TO_RECEIVE_TEMPLATE,
                NO_LIVES_TO_RECEIVE_REGION,
            )
            if no_lives_matches:
                break

    processed_count = 0
    if no_lives_matches:
        print("✉️ No mailbox lives to receive — closing the mailbox.")
    else:
        print("✉️ Receiving all mailbox lives...")
        receive_x, receive_y = QUICK_RECEIVE_AND_SEND_LIVES_BUTTON
        tap_func(receive_x, receive_y)
        sleep_func(0.4)
        total_iterations = 0
        stalled_frames = 0
        missing_panel_frames = 0
        while total_iterations < max(0, int(max_total_iterations)):
            total_iterations += 1
            screen = capture_or_raise()

            # Completion is verified below from semantic mailbox states.
            all_done = matches(
                screen,
                ALL_LIVES_RECEIVED_AND_SENT_TEMPLATE,
                ALL_LIVES_RECEIVED_AND_SENT_REGION,
            )
            if all_done:
                # "All Lives received and sent!" uses a large green Confirm in
                # the middle of the dialog. Detect that live button first: the
                # game's current layout places it around y=460, while the old
                # fixed coordinate (y=520) landed below the button. Never report
                # completion until the final modal is actually gone.
                print("✉️ All mailbox lives received and sent. Confirming...")
                final_confirm_closed = False
                for final_attempt in range(1, 4):
                    detected_button = _detect_friend_acknowledgement_button(screen)
                    if detected_button:
                        button_x, button_y, button_width, button_height = detected_button
                        accept_x = button_x + button_width // 2
                        accept_y = button_y + button_height // 2
                    else:
                        accept_x, accept_y = ACCEPT_ALL_LIVES_RECEIVED_AND_SENT_BUTTON[:2]
                    tap_func(accept_x, accept_y)
                    sleep_func(0.35)
                    screen = capture_or_raise()
                    remaining_done = matches(
                        screen,
                        ALL_LIVES_RECEIVED_AND_SENT_TEMPLATE,
                        ALL_LIVES_RECEIVED_AND_SENT_REGION,
                    )
                    if not remaining_done:
                        final_confirm_closed = True
                        break
                    print(
                        f"✉️ Final mailbox Confirm is still visible "
                        f"({final_attempt}/3); retrying..."
                    )
                if not final_confirm_closed:
                    raise RuntimeError(
                        "The final mailbox Confirm did not close after 3 attempts."
                    )
                break

            confirm_matches = matches(
                screen,
                CONFIRM_SEND_LIFE_TEMPLATE,
                CONFIRM_SEND_LIFE_REGION,
            )
            if confirm_matches:
                before_confirm_screen = screen
                confirm_x, confirm_y, confirm_width, confirm_height = sorted(
                    confirm_matches,
                    key=lambda match: (match[1], match[0]),
                )[0]
                print(f"✉️ Confirming mailbox heart #{processed_count + 1}...")
                # CookieRun can replace one Confirm dialog directly with the
                # next one, so button disappearance alone is not a reliable
                # progress signal for large mailboxes.
                confirmation_advanced = False
                for tap_attempt in range(
                    1,
                    max(1, int(confirm_tap_attempts)) + 1,
                ):
                    tap_func(
                        confirm_x + confirm_width // 2,
                        confirm_y + confirm_height // 2,
                    )
                    for _ in range(max(1, int(confirm_poll_attempts))):
                        sleep_func(0.15)
                        screen = capture_or_raise()
                        remaining = matches(
                            screen,
                            CONFIRM_SEND_LIFE_TEMPLATE,
                            CONFIRM_SEND_LIFE_REGION,
                        )
                        finished_after_tap = matches(
                            screen,
                            ALL_LIVES_RECEIVED_AND_SENT_TEMPLATE,
                            ALL_LIVES_RECEIVED_AND_SENT_REGION,
                        )
                        no_lives_after_tap = matches(
                            screen,
                            NO_LIVES_TO_RECEIVE_TEMPLATE,
                            NO_LIVES_TO_RECEIVE_REGION,
                        )
                        if (
                            not remaining
                            or finished_after_tap
                            or no_lives_after_tap
                            or _mailbox_dialog_has_progressed(
                                before_confirm_screen,
                                screen,
                            )
                        ):
                            confirmation_advanced = True
                            break
                    if confirmation_advanced:
                        break
                    print(
                        "✉️ Confirm did not advance "
                        f"(tap {tap_attempt}/{max(1, int(confirm_tap_attempts))}); "
                        "retrying..."
                    )
                    sleep_func(0.4)
                # Keep a gentle cadence so 100-200 heart batches do not overload
                # the game's UI thread.
                sleep_func(float(tap_interval))
                if not confirmation_advanced:
                    try:
                        save_debug_screen(screen)
                    except Exception as exc:
                        print(f"⚠️ Could not save mailbox screenshot: {exc}")
                    raise RuntimeError(
                        "The mailbox Confirm did not advance after "
                        f"{max(1, int(confirm_tap_attempts))} verified taps. "
                        "Stopped instead of reporting a partial batch as "
                        f"complete ({processed_count} heart(s) processed)."
                    )
                processed_count += 1
                stalled_frames = 0
                missing_panel_frames = 0
                continue

            if matches(
                screen,
                NO_LIVES_TO_RECEIVE_TEMPLATE,
                NO_LIVES_TO_RECEIVE_REGION,
            ):
                print("✉️ Mailbox lives ran out — finishing.")
                break

            # Transient animation frames can dim this region.  The previous
            # one-frame check reported success halfway through a large batch.
            if not _mailbox_window_open(screen):
                missing_panel_frames += 1
                if missing_panel_frames < max(1, int(panel_recovery_attempts)):
                    print(
                        "✉️ Mailbox panel temporarily not visible; "
                        f"re-checking ({missing_panel_frames}/"
                        f"{max(1, int(panel_recovery_attempts))})..."
                    )
                    sleep_func(0.3)
                    continue
                try:
                    save_debug_screen(screen)
                except Exception as exc:
                    print(f"⚠️ Could not save mailbox screenshot: {exc}")
                raise RuntimeError(
                    "The mailbox Lives panel disappeared before an explicit "
                    "finished state. Stopped safely after "
                    f"{processed_count} mailbox heart(s)."
                )
            missing_panel_frames = 0

            stalled_frames += 1
            if stalled_frames >= max(1, int(progress_poll_attempts)):
                try:
                    save_debug_screen(screen)
                except Exception as exc:
                    print(f"⚠️ Could not save mailbox screenshot: {exc}")
                raise RuntimeError(
                    "The mailbox stopped showing Confirm buttons or a "
                    "finished message. Stopped safely after "
                    f"{processed_count} mailbox heart(s)."
                )
            sleep_func(0.25)
        else:
            try:
                save_debug_screen(screen)
            except Exception as exc:
                print(f"⚠️ Could not save mailbox screenshot: {exc}")
            raise RuntimeError(
                "The mailbox receive/send safety limit was reached after "
                f"{processed_count} mailbox heart(s)."
            )

    # Close the mailbox and confirm the leaderboard is back.
    close_x, close_y = MAIL_BOX_CLOSE_BUTTON
    tap_func(close_x, close_y)
    for _ in range(max(0, int(max_open_attempts))):
        sleep_func(0.4)
        screen = capture_or_raise()
        if leaderboard_returned(screen):
            break
    print(f"✅ Mailbox hearts finished. Processed: {processed_count}")
    return processed_count


def handle_quick_receive_and_send_lives():
    """Legacy alias kept for launcher compatibility."""
    return handle_mailbox_receive_and_send_lives()


def _popup_still_visible(screen):
    """Return True while an announcement/event popup covers the screen."""
    if screen is None:
        return False
    if detect_stage(screen, list(POPUP_CLOSE_VERIFY_STAGES)) is not None:
        return True
    # If the normal START area is bright again, the overlay is already gone and
    # no second stage-detection pass is needed.
    if main_menu_start_area_clear(screen):
        return False
    # New event popups do not always have a template yet.  When the Main Menu
    # is still detectable underneath a dark modal, keep treating the overlay as
    # open instead of accepting the first wrong X tap as success.
    return detect_stage(screen, ("MAINMENU",)) == "MAINMENU"


def close_news_dialog():
    """Close the News popup using the detected X, then bounded fallbacks."""
    print("📰 Closing News popup...")
    try:
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
    except Exception:
        screen = None
    if detect_stage(screen, ("NEWS",)) != "NEWS":
        print("📰 News popup not detected — nothing to close.")
        return True

    close_points = []
    close_matches = detect_all_template_matches(
        screen,
        STAGE_NEWS_CLOSE_TEMPLATE,
        NEWS_CLOSE_REGION,
    )
    if close_matches:
        close_x, close_y, close_width, close_height = sorted(
            close_matches,
            key=lambda match: (match[1], match[0]),
        )[0]
        close_points.append(
            (close_x + close_width // 2, close_y + close_height // 2)
        )

    # Keep the historical coordinate as a fallback for clients where the X
    # template is temporarily obscured by animation/compression.
    if NEWS_CLOSE_BUTTON not in close_points:
        close_points.append(NEWS_CLOSE_BUTTON)

    for close_x, close_y in close_points:
        safe_device_tap(DEVICE_IP, DEVICE_PORT, close_x, close_y)
        time.sleep(random.uniform(0.8, 1.4))
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if not _popup_still_visible(screen):
            print("✅ News popup closed.")
            return True

    # Fall back to the generic announcement sweep if dedicated X attempts fail.
    return close_announcement_dialog()


def close_announcement_dialog():
    """Close the event/announcement popup, trying every known X location.

    Different popup widths place the X glyph at different offsets, so the old
    single fixed coordinate could tap beside the button and leave the modal
    open forever.  Returns True when the popup is gone, False when it could
    not be dismissed (the caller should then restart the game).
    """
    print("🖱️ Closing announcement dialog...")
    candidates = list(POPUP_CLOSE_X_CANDIDATES)
    if CLOSE_ANNOUNCEMENT_DIALOG_BUTTON not in candidates:
        candidates.append(CLOSE_ANNOUNCEMENT_DIALOG_BUTTON)
    if NEWS_CLOSE_BUTTON not in candidates:
        candidates.append(NEWS_CLOSE_BUTTON)
    for attempt, (x, y) in enumerate(candidates, 1):
        print(f"🖱️ Trying X close candidate {attempt}/{len(candidates)} at ({x}, {y})")
        safe_device_tap(DEVICE_IP, DEVICE_PORT, x, y)
        time.sleep(random.uniform(0.8, 1.4))
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if not _popup_still_visible(screen):
            print("✅ Announcement dialog closed successfully.")
            if detect_stage(screen, ["PARTY_RUN"]) == "PARTY_RUN":
                close_party_run_mode()
            return True
    # Fallback: Android BACK often closes a full-screen modal.
    if _popup_still_visible(device_capture_screen(DEVICE_IP, DEVICE_PORT)):
        print("↩️ X candidates failed — pressing BACK to dismiss the popup...")
        device_back(DEVICE_IP, DEVICE_PORT)
        time.sleep(random.uniform(0.8, 1.4))
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if not _popup_still_visible(screen):
            print("✅ Announcement dialog closed with BACK.")
            return True
        # Persist the unknown popup so a future build can add its template/X.
        try:
            save_debug_screen(screen)
        except Exception as exc:
            print(f"⚠️ Could not save popup screenshot: {exc}")
        print("❌ Announcement dialog could not be closed.")
        return False
    return True


def close_party_run_mode():
    print("🖱️ Closing Party Run mode...")
    safe_device_tap(DEVICE_IP, DEVICE_PORT, EXIT_PARTY_RUN_MODE_BUTTON[0], EXIT_PARTY_RUN_MODE_BUTTON[1])
    time.sleep(random.uniform(0.8, 1.4))


def _region_mean_brightness(screen, region):
    """Return the mean HSV value (brightness) of an (x1, y1, x2, y2) region."""
    if screen is None or not hasattr(screen, "shape"):
        return 0.0
    x1, y1, x2, y2 = region
    screen_height, screen_width = screen.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(screen_width, x2), min(screen_height, y2)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    roi = screen[y1:y2, x1:x2]
    if roi.size == 0:
        return 0.0
    return float(cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)[:, :, 2].mean())


def _mailbox_window_open(screen):
    """Return True when the in-game Mailbox dialog (Lives tab) is on screen.

    The Lives tab shows rows of green "Receive & Send" buttons over a bright
    beige panel, with a teal header.  When the mailbox runs dry or the game
    freezes back to a dark/home screen this panel dims, so requiring a minimum
    brightness of the send region lets the worker stop instead of looping.
    """
    if screen is None or not hasattr(screen, "shape"):
        return False
    return _region_mean_brightness(screen, FRIEND_SEND_LIFE_REGION) >= 70.0


def _mailbox_dialog_has_progressed(before_screen, after_screen):
    """Return True when a Confirm tap visibly advanced to another mailbox item.

    CookieRun can replace one per-friend Confirm dialog directly with the next
    one, so the Confirm template may remain continuously visible. Compare only
    the sender/message area above the button so press/glow animation cannot be
    mistaken for progress.
    """
    if (
        before_screen is None
        or after_screen is None
        or not hasattr(before_screen, "shape")
        or not hasattr(after_screen, "shape")
        or before_screen.shape[:2] != after_screen.shape[:2]
    ):
        return False

    x1, y1, x2, y2 = (360, 190, 1000, 355)
    before_roi = before_screen[y1:y2, x1:x2]
    after_roi = after_screen[y1:y2, x1:x2]
    if before_roi.size == 0 or after_roi.size == 0:
        return False

    before_gray = cv2.cvtColor(before_roi, cv2.COLOR_BGR2GRAY)
    after_gray = cv2.cvtColor(after_roi, cv2.COLOR_BGR2GRAY)
    diff = cv2.absdiff(before_gray, after_gray)
    _, changed = cv2.threshold(diff, 18, 255, cv2.THRESH_BINARY)
    changed_ratio = cv2.countNonZero(changed) / float(changed.size)
    mean_delta = float(diff.mean())
    return changed_ratio >= 0.025 and mean_delta >= 2.0


def main_menu_start_area_clear(screen):
    """Return True when the START/Play button area is bright and unobstructed.

    A modal popup dims everything behind it, so this bottom-right region being
    dark means an overlay is still covering the menu.  Templates cannot catch
    every new event popup, so brightness is used as the generic signal.
    """
    return _region_mean_brightness(screen, MAIN_MENU_START_REGION) >= MAIN_MENU_START_MIN_BRIGHTNESS


def dismiss_overlay_over_main_menu():
    """Try to close an unrecognised popup covering the main-menu START button.

    Sweeps the known X positions and finishes with BACK, re-checking after each
    tap whether the bright START area is visible again.  Returns True when the
    menu cleared, False when the overlay survived every attempt (the bot should
    then restart the game).  Saves a debug screenshot on failure.
    """
    print("🖱️ Dismissing overlay over the main menu...")
    screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
    if screen is not None and main_menu_start_area_clear(screen):
        print("✅ Main menu START area is already clear.")
        return True
    candidates = list(POPUP_CLOSE_X_CANDIDATES)
    if CLOSE_ANNOUNCEMENT_DIALOG_BUTTON not in candidates:
        candidates.append(CLOSE_ANNOUNCEMENT_DIALOG_BUTTON)
    if NEWS_CLOSE_BUTTON not in candidates:
        candidates.append(NEWS_CLOSE_BUTTON)
    for attempt, (x, y) in enumerate(candidates, 1):
        safe_device_tap(DEVICE_IP, DEVICE_PORT, x, y)
        time.sleep(random.uniform(0.8, 1.4))
        screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
        if screen is None:
            continue
        if main_menu_start_area_clear(screen):
            print(f"✅ Overlay dismissed with X candidate {attempt} ({x}, {y}).")
            return True
    print("↩️ X candidates failed — pressing BACK to clear the main menu...")
    device_back(DEVICE_IP, DEVICE_PORT)
    time.sleep(random.uniform(0.8, 1.4))
    screen = device_capture_screen(DEVICE_IP, DEVICE_PORT)
    if screen is not None and main_menu_start_area_clear(screen):
        print("✅ Overlay dismissed with BACK.")
        return True
    try:
        if screen is not None:
            save_debug_screen(screen)
    except Exception as exc:
        print(f"⚠️ Could not save overlay screenshot: {exc}")
    print("❌ Overlay over the main menu could not be dismissed.")
    return False
