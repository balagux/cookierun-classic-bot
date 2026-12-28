import builtins
import contextlib
import importlib
import io
import queue
import unittest
from unittest import mock

import auto_friends
from auto_friends import AutoFriendsBot, FriendBank


class _FakeBank:
    """FriendBank double keyed by (id(screen), template name)."""

    def __init__(self):
        self.find_hits = {}
        self.find_all_hits = {}

    def set_find(self, screen, name, hit):
        self.find_hits[(id(screen), name)] = hit

    def set_all(self, screen, name, hits):
        self.find_all_hits[(id(screen), name)] = list(hits)

    def find(self, screen, name, region=None, threshold=None, gray=False):
        return self.find_hits.get((id(screen), name))

    def find_all(self, screen, name, region=None, threshold=None, gray=False):
        return list(self.find_all_hits.get((id(screen), name), []))


def _make_bot(bank=None, **kwargs):
    bot = AutoFriendsBot(bank=bank or _FakeBank(), **kwargs)
    bot._taps = []
    bot._sleeps = []
    bot._captures = []
    bot._dim_ids = set()
    bot._debug_saves = []

    def fake_tap(x, y, after=0.45):
        bot._taps.append((int(x), int(y)))

    def fake_sleep(seconds):
        bot._sleeps.append(seconds)

    def fake_capture():
        assert bot._captures, "unexpected extra capture"
        if len(bot._captures) > 1:
            return bot._captures.pop(0)
        return bot._captures[0]

    def fake_dimmed(screen):
        return id(screen) in bot._dim_ids

    def fake_save_debug(screen, prefix):
        bot._debug_saves.append((screen, prefix))

    bot._tap = fake_tap
    bot._sleep = fake_sleep
    bot._capture = fake_capture
    bot._dimmed = fake_dimmed
    bot._save_debug = fake_save_debug
    return bot


class AddFriendsTemplateTests(unittest.TestCase):
    def test_all_friends_templates_exist(self):
        bank = FriendBank()
        for name in (
            "friends_icon",
            "newfriends_refresh",
            "popup_close_x",
            "request_btn",
            "requested_btn",
            "toast_sent",
            "toast_friend_full",
        ):
            color, gray = bank._load(name)
            self.assertIsNotNone(color, name)
            self.assertEqual(color.shape[:2], gray.shape[:2])


class AddFriendsNavigationTests(unittest.TestCase):
    def test_opens_popup_from_main_menu_then_switches_tab(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        mainmenu, popup_other, newfriends = object(), object(), object()
        bank.set_find(mainmenu, "friends_icon", (1.0, (793, 301)))
        bank.set_find(popup_other, "popup_close_x", (1.0, (1003, 69)))
        bank.set_find(newfriends, "newfriends_refresh", (1.0, (360, 150)))
        bot._captures = [popup_other, newfriends]

        result = bot._ensure_new_friends_tab(mainmenu)

        self.assertIs(result, newfriends)
        self.assertEqual(bot._taps, [(793, 301), (566, 78)])

    def test_rejects_unknown_start_screen(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        screen = object()

        with self.assertRaisesRegex(RuntimeError, "Main Menu or Friends popup not detected"):
            bot._ensure_new_friends_tab(screen)
        self.assertEqual(bot._debug_saves[0][1], "start_unknown")

    def test_does_nothing_when_already_on_new_friends_tab(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        screen = object()
        bank.set_find(screen, "newfriends_refresh", (1.0, (360, 150)))

        self.assertIs(bot._ensure_new_friends_tab(screen), screen)
        self.assertEqual(bot._taps, [])


class AddFriendsRequestTests(unittest.TestCase):
    def test_successful_request_waits_for_toast_then_confirms_dark_row(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        dim, undim = object(), object()
        bot._dim_ids = {id(dim)}
        bot._captures = [dim, undim]
        # Row is no longer bright after the toast closes -> confirmed.
        bank.set_find(undim, "request_btn", None)

        outcome, final = bot._tap_request((887, 244))

        self.assertEqual(outcome, "sent")
        self.assertIs(final, undim)
        self.assertEqual(bot.requested, 1)
        self.assertEqual(bot._taps, [(887, 244)])
        self.assertEqual(bot.blocked, [])

    def test_player_with_full_friend_list_is_skipped(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        dim, undim = object(), object()
        bot._dim_ids = {id(dim)}
        bot._captures = [dim, undim]
        bank.set_find(undim, "request_btn", (0.97, (887, 244)))  # still bright
        bank.set_find(dim, "toast_friend_full", (1.0, (642, 355)))

        outcome, _ = bot._tap_request((887, 244))

        self.assertEqual(outcome, "full")
        self.assertEqual(bot.requested, 0)
        self.assertEqual(bot.failed_full, 1)
        self.assertEqual(bot.failed_unknown, 0)
        self.assertEqual(bot.blocked, [(887, 244)])
        self.assertTrue(bot._is_blocked((887, 250)))
        self.assertFalse(bot._is_blocked((887, 352)))
        self.assertFalse(bot._is_blocked((887, 460)))

    def test_unknown_toast_failure_saves_debug_screenshot(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        dim, undim = object(), object()
        bot._dim_ids = {id(dim)}
        bot._captures = [dim, undim]
        bank.set_find(undim, "request_btn", (0.97, (887, 244)))
        bank.set_find(dim, "toast_friend_full", None)

        outcome, _ = bot._tap_request((887, 244))

        self.assertEqual(outcome, "failed")
        self.assertEqual(bot.failed_unknown, 1)
        self.assertEqual(bot.failed_full, 0)
        self.assertEqual(bot.blocked, [(887, 244)])
        self.assertEqual(bot._debug_saves[0][0], dim)
        self.assertIn("unknown_toast_row244", bot._debug_saves[0][1])

    def test_slow_row_that_turns_dark_without_toast_counts_as_sent(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        undim_bright, undim_dark = object(), object()
        # No dim toast seen: the poll loop times out, then the row is dark.
        bot._captures = [undim_bright, undim_dark]
        bank.set_find(undim_bright, "request_btn", (0.97, (887, 244)))
        bank.set_find(undim_dark, "request_btn", None)
        clock = iter(range(100))
        with mock.patch.object(auto_friends.time, "monotonic", lambda: float(next(clock))):
            outcome, final = bot._tap_request((887, 244))

        self.assertEqual(outcome, "sent")
        self.assertIs(final, undim_dark)
        self.assertEqual(bot.requested, 1)
        self.assertEqual(bot.blocked, [])


class AddFriendsLoopTests(unittest.TestCase):
    def test_loop_sends_until_request_limit_and_closes_popup(self):
        bank = _FakeBank()
        bot = _make_bot(bank, max_requests=2)
        s0, s1, s2, s3, s4, s5, s6, s7 = (object() for _ in range(8))
        bot._captures = [s0, s1, s2, s3, s4, s5, s6, s7]
        bot._dim_ids = {id(s3), id(s5)}
        bank.set_find(s0, "friends_icon", (1.0, (793, 301)))
        bank.set_find(s1, "popup_close_x", (1.0, (1003, 69)))
        bank.set_find(s2, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_all(s2, "request_btn", [(1.0, (887, 244)), (1.0, (887, 352))])
        bank.set_find(s4, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_all(s4, "request_btn", [(1.0, (887, 352))])
        # Row confirmations after the toasts
        bank.set_find(s4, "request_btn", None)  # never used for s4 in loop top (find_all only)
        bank.set_find(s7, "popup_close_x", (1.0, (1003, 69)))

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sent = bot.run()

        self.assertEqual(sent, 2)
        self.assertEqual(bot.requested, 2)
        self.assertEqual(
            bot._taps, [(793, 301), (566, 78), (887, 244), (887, 352), (1003, 69)]
        )
        self.assertIn("[ADD_FRIENDS] requested=2 failed=0", out.getvalue())

    def test_refreshes_when_current_list_has_only_dark_buttons_then_sends(self):
        bank = _FakeBank()
        bot = _make_bot(bank, max_requests=1)
        s0, s1, s2, s3, s4, s5 = (object() for _ in range(6))
        bot._captures = [s0, s1, s2, s3, s4, s5]
        bot._dim_ids = {id(s3)}
        bank.set_find(s0, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_all(s0, "requested_btn", [(1.0, (887, 244))])
        bank.set_find(s2, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_all(s2, "request_btn", [(1.0, (887, 244))])
        bank.set_find(s5, "popup_close_x", (1.0, (1003, 69)))

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sent = bot.run()

        self.assertEqual(sent, 1)
        self.assertEqual(bot.refreshes, 1)
        self.assertEqual(bot.requested, 1)
        self.assertEqual(bot._taps, [(360, 150), (887, 244), (1003, 69)])
        self.assertIn("[ADD_FRIENDS] requested=1 failed=0", out.getvalue())

    def test_empty_recommendation_list_stops_after_confirmation_refresh(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        s0, s1, s2, s3 = object(), object(), object(), object()
        bot._captures = [s0, s1, s2, s3]
        bank.set_find(s0, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_find(s1, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_find(s2, "newfriends_refresh", (1.0, (360, 150)))
        bank.set_find(s3, "popup_close_x", (1.0, (1003, 69)))

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sent = bot.run()

        self.assertEqual(sent, 0)
        self.assertEqual(bot.refreshes, 1)
        self.assertEqual(bot._taps, [(360, 150), (1003, 69)])
        self.assertIn("recommendation list is empty", out.getvalue())
        self.assertIn("[ADD_FRIENDS] requested=0 failed=0", out.getvalue())

    def test_toast_still_blocking_raises_safely(self):
        bank = _FakeBank()
        bot = _make_bot(bank)
        dim = object()
        # Start on the new-friends tab but the screen stays dimmed (modal popup).
        bot._captures = [dim]
        bot._dim_ids = {id(dim)}
        bank.set_find(dim, "newfriends_refresh", (1.0, (360, 150)))
        clock = iter(range(1000))

        with contextlib.redirect_stdout(io.StringIO()):
            with mock.patch.object(auto_friends.time, "monotonic", lambda: float(next(clock))):
                with self.assertRaisesRegex(RuntimeError, "modal"):
                    bot.run()
        self.assertEqual(bot._debug_saves[0][1], "blocking_popup_start")


class AddFriendsCliGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original_print = builtins.print
        cls.main_module = importlib.import_module("main")
        builtins.print = original_print

    def test_cli_parser_accepts_add_friends_mode(self):
        args = self.main_module.build_parser().parse_args(
            ["--add-friends", "--friend-max-requests", "12", "--device-port", "5555"]
        )
        self.assertTrue(args.add_friends)
        self.assertEqual(args.friend_max_requests, 12)
        self.assertEqual(args.device_port, 5555)

    def test_add_friends_cli_calls_worker(self):
        fake_module = mock.Mock()
        fake_module.run_add_friends.return_value = 6
        with mock.patch.dict("sys.modules", {"auto_friends": fake_module}):
            exit_code = self.main_module.main(
                [
                    "--add-friends",
                    "--device-ip",
                    "127.0.0.9",
                    "--device-port",
                    "5566",
                    "--friend-max-requests",
                    "10",
                ]
            )
        self.assertEqual(exit_code, 0)
        fake_module.run_add_friends.assert_called_once_with(
            device_ip="127.0.0.9", device_port=5566, max_requests=10
        )

    def test_add_friends_cli_exception_returns_error(self):
        fake_module = mock.Mock()
        fake_module.run_add_friends.side_effect = RuntimeError("adb offline")
        with mock.patch.dict("sys.modules", {"auto_friends": fake_module}):
            with mock.patch("builtins.print") as output:
                exit_code = self.main_module.main(["--add-friends"])
        self.assertEqual(exit_code, 1)
        self.assertTrue(
            any("Auto add-friends stopped safely" in str(call.args[0]) for call in output.call_args_list)
        )

    def test_gui_start_add_friends_launches_worker_without_play_options(self):
        from gui import CookieRunBotGUI

        gui = object.__new__(CookieRunBotGUI)
        gui.process = None
        gui._base_command = lambda mode: ["worker", mode]
        gui._append_log = lambda _line: None
        launched = []
        gui._launch_process = lambda command, mode: launched.append((command, mode))

        gui._start_add_friends()

        self.assertEqual(launched, [(["worker", "--add-friends"], "friends")])
        self.assertTrue(CookieRunBotGUI._is_friends_mode("friends"))
        self.assertFalse(CookieRunBotGUI._is_hearts_mode("friends"))
        self.assertFalse(CookieRunBotGUI._is_reroll_mode("friends"))

    def test_friends_log_sets_request_count_without_touching_play_stats(self):
        from gui import CookieRunBotGUI

        gui = object.__new__(CookieRunBotGUI)
        gui.events = queue.Queue()
        gui.events.put(("log", "[STATS] attempts=9 completed=9 [ADD_FRIENDS] requested=7 failed=2\n"))
        gui.process_mode = "friends"
        gui._heart_sent_count = None
        gui.root = mock.Mock()
        gui._append_log = mock.Mock()
        gui._update_session_stats = mock.Mock()
        gui._update_box_stats = mock.Mock()
        gui._set_game_stage = mock.Mock()

        gui._poll_events()

        gui._update_session_stats.assert_not_called()
        gui._update_box_stats.assert_not_called()
        self.assertEqual(gui._heart_sent_count, 7)

    def test_friends_log_updates_game_stage(self):
        from gui import CookieRunBotGUI

        gui = object.__new__(CookieRunBotGUI)
        gui.events = queue.Queue()
        gui.events.put(("log", "[FRIENDS 20:00:00] friend request sent #3\n"))
        gui.process_mode = "friends"
        gui.root = mock.Mock()
        gui._append_log = mock.Mock()
        gui._set_game_stage = mock.Mock()

        gui._poll_events()

        gui._set_game_stage.assert_called_once_with("กำลังส่งคำขอเป็นเพื่อน...")

    def test_friends_worker_exit_reports_counts_success_error_and_stop(self):
        from gui import CookieRunBotGUI

        cases = (
            (0, False, 4, "เพิ่มเพื่อนแล้ว 4 คน", "success"),
            (0, False, 0, "เพิ่มเพื่อนแล้ว 0 คน (ไม่มีรายชื่อให้เพิ่ม/ถึงลิมิต)", "success"),
            (0, False, None, "เพิ่มเพื่อนแล้ว 0 คน (ไม่มีรายชื่อให้เพิ่ม/ถึงลิมิต)", "success"),
            (1, False, None, "เพิ่มเพื่อนออโต้หยุดด้วยข้อผิดพลาด", "error"),
            (1, True, None, "หยุดเพิ่มเพื่อนออโต้แล้ว", "idle"),
        )
        for return_code, stop_requested, count, expected_text, expected_kind in cases:
            with self.subTest(return_code=return_code, stop_requested=stop_requested, count=count):
                gui = object.__new__(CookieRunBotGUI)
                process = object()
                gui.events = queue.Queue()
                gui.events.put(("bot_exit", (process, return_code)))
                gui.process = process
                gui.process_mode = "friends"
                gui._heart_sent_count = count
                gui.stop_requested = stop_requested
                gui.root = mock.Mock()
                gui._set_running_controls = mock.Mock()
                gui._set_status = mock.Mock()
                gui._append_log = mock.Mock()

                gui._poll_events()

                self.assertIsNone(gui.process)
                gui._set_running_controls.assert_called_once_with(False)
                gui._set_status.assert_called_once_with(expected_text, expected_kind)


if __name__ == "__main__":
    unittest.main()
