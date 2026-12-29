import builtins
import importlib
import random
import unittest
from unittest import mock

import numpy as np

import reroll
from gui import CookieRunBotGUI


class _FakeBank:
    """TemplateBank double: no screen templates match unless configured."""

    def __init__(self, pet_score=0.2, target_scores=None):
        self.pet_score = pet_score
        self.target_scores = target_scores or {"target_wreath": 0.1, "target_sour_soda": 0.1}

    def find(self, screen, name, region=None, threshold=None, color=False):
        return None

    def best_score(self, screen, name, region=None, color=True):
        return self.target_scores.get(name, 0.1), None

    def match_pet_art(self, screen, name="target_pet_tater"):
        return self.pet_score, None


def _make_bot(**kwargs):
    bank = kwargs.pop("bank", None) or _FakeBank()
    bot = reroll.RerollBot(bank=bank, **kwargs)
    bot._taps = []
    bot._sleeps = []

    def fake_tap(x, y, after=0.45, quiet=False):
        bot._taps.append((int(x), int(y)))

    def fake_sleep(seconds):
        bot._sleeps.append(seconds)

    bot._tap = fake_tap
    bot._sleep = fake_sleep
    return bot


class RerollTemplateTests(unittest.TestCase):
    def test_all_configured_templates_and_targets_exist(self):
        bank = reroll.TemplateBank()
        for name in reroll.TEMPLATES:
            color, gray = bank._load(name)
            self.assertIsNotNone(color, name)
            self.assertEqual(color.shape[:2], gray.shape[:2])
        for name in ("target_wreath", "target_sour_soda", "target_pet_tater"):
            self.assertIsNotNone(bank._load(name)[0])


class RerollBudgetTests(unittest.TestCase):
    def test_crystals_left_tracks_pet_and_treasure_spend(self):
        bot = _make_bot()
        self.assertEqual(bot.crystals_left, 320)
        bot.pet_pulls = 2
        self.assertEqual(bot.crystals_left, 280)
        bot.crystal_spent = 25
        self.assertEqual(bot.crystals_left, 255)
        bot.pet_pulls = 5
        self.assertEqual(bot.crystals_left, 195)

    def test_pet_budget_is_80_crystals(self):
        self.assertEqual(reroll.PET_MAX_PULLS, 4)
        self.assertEqual(reroll.PET_EGG_COST * reroll.PET_MAX_PULLS, 80)
        bot = _make_bot()
        bot.pet_pulls = reroll.PET_MAX_PULLS
        self.assertEqual(bot.crystals_left, 320 - 80)

    def test_pet_hatch_taps_egg_and_counts_pull_only_on_result(self):
        bot = _make_bot(bank=_FakeBank(pet_score=0.2))
        bot.phase = "pet"
        bot._handle_hatch_overlay(object(), None)
        self.assertEqual(bot._taps, [reroll.COORDS["hatch_s_egg_btn"]])
        self.assertTrue(bot.awaiting_pet_result)
        self.assertEqual(bot.pet_pulls, 0)
        # First overlay frame after the tap: could be animation latency -> wait.
        bot._handle_hatch_overlay(object(), None)
        self.assertEqual(len(bot._taps), 1)
        self.assertEqual(bot.pet_pulls, 0)
        # Still on the overlay on the second frame -> tap was swallowed:
        # retry the pull, still without counting it.
        bot._handle_hatch_overlay(object(), None)
        self.assertEqual(len(bot._taps), 2)
        self.assertEqual(bot.pet_pulls, 0)
        # Result dialog arrives -> pull is counted once and dialog closes.
        bot._handle_pet_result(object(), (1.0, (1012, 107)))
        self.assertEqual(bot.pet_pulls, 1)
        self.assertFalse(bot.awaiting_pet_result)
        self.assertFalse(bot.pet_found)
        self.assertIn((1012, 107), bot._taps)

    def test_pet_result_marks_target_and_stops_tapping_egg(self):
        bot = _make_bot(bank=_FakeBank(pet_score=0.85))
        bot.phase = "pet"
        bot._handle_hatch_overlay(object(), None)
        bot._handle_pet_result(object(), (1.0, (1012, 107)))
        self.assertTrue(bot.pet_found)
        self.assertEqual(bot.pet_pulls, 1)
        # Next overlay visit must not buy more eggs when the target is owned.
        bot._handle_hatch_overlay(object(), None)
        self.assertNotEqual(bot._taps[-1], reroll.COORDS["hatch_s_egg_btn"])
        self.assertFalse(bot.awaiting_pet_result)


class RerollTreasureTests(unittest.TestCase):
    def _treasure_bot(self, pet_pulls=1, bank=None):
        bot = _make_bot(bank=bank or _FakeBank())
        bot.phase = "treasure"
        bot.pet_found = True
        bot.pet_pulls = pet_pulls
        bot.nickname_done = True
        return bot

    def test_treasure_spend_order_tickets_then_bundles_then_redraw_then_singles(self):
        bot = self._treasure_bot(pet_pulls=4)  # 240 crystals left
        screen = object()

        # 5 free tickets -> single draw button each time
        for _ in range(5):
            bot.awaiting_draw_result = False
            self.assertIsNone(bot._handle_treasure_draw(screen))
            self.assertEqual(bot._taps[-1], reroll.COORDS["treasure_draw_single"])
            self.assertTrue(bot.awaiting_draw_result)
            self.assertEqual(bot.awaiting_draw, "single")
            bot._taps.clear()
        self.assertEqual(bot.tickets_left, 0)
        self.assertEqual(bot.crystal_spent, 0)

        # First crystal spend is the 6+1 bundle (119) instead of a single.
        bot.awaiting_draw_result = False
        bot._handle_treasure_draw(screen)
        self.assertEqual(bot._taps[-1], reroll.COORDS["treasure_draw_bundle"])
        self.assertEqual(bot.awaiting_draw, "bundle")
        self.assertEqual(bot.crystal_spent, 119)
        self.assertEqual(bot.crystals_left, 121)
        bot._taps.clear()

        # Summary offers the 10% redraw (108): 121 -> 13 crystals, then broke.
        bot.awaiting_draw_result = True
        bot._handle_bundle_summary()
        self.assertTrue(bot.awaiting_draw_result)
        self.assertEqual(bot._taps[-1], reroll.COORDS["treasure_summary_redraw"])
        self.assertEqual(bot.crystal_spent, 119 + reroll.BUNDLE_REDRAW_COST)
        self.assertEqual(bot.crystals_left, 13)
        bot._taps.clear()
        bot.awaiting_draw_result = False
        bot.awaiting_draw = None
        self.assertIsNone(bot._handle_treasure_draw(screen))
        self.assertEqual(bot.phase, "treasure_cleanup")
        self.assertEqual(bot._taps, [])

        # If the pet came earlier (more crystals left), the remainder goes to
        # the first 25-crystal single and then 20-crystal singles.
        bot2 = self._treasure_bot(pet_pulls=1)  # 300 crystals left
        bot2.tickets_left = 0
        bot2.crystal_spent = 119 + reroll.BUNDLE_REDRAW_COST  # 73 left
        bot2.awaiting_draw_result = False
        bot2._handle_treasure_draw(screen)
        self.assertTrue(bot2.first_single_done)
        self.assertEqual(bot2.crystal_spent, 119 + 108 + 25)
        self.assertEqual(bot2.crystals_left, 48)
        self.assertEqual(bot2._taps[-1], reroll.COORDS["treasure_draw_single"])
        bot2._taps.clear()
        bot2.awaiting_draw_result = False
        bot2._handle_treasure_draw(screen)
        self.assertEqual(bot2.crystal_spent, 119 + 108 + 25 + 20)
        self.assertEqual(bot2.crystals_left, 28)
        self.assertEqual(bot2._taps[-1], reroll.COORDS["treasure_draw_single"])

    def test_treasure_success_when_all_targets_and_pet_owned(self):
        bot = self._treasure_bot(pet_pulls=1)
        bot.wreath_found = True
        bot.sour_found = True
        self.assertEqual(bot._handle_treasure_draw(object()), "success")

    def test_bundle_summary_redraw_uses_10_percent_discount(self):
        bot = self._treasure_bot(pet_pulls=1)
        bot.crystal_spent = 119  # 181 crystals left
        bot.awaiting_draw_result = True
        bot.awaiting_draw = "bundle"
        bot._handle_bundle_summary()
        self.assertTrue(bot.awaiting_draw_result)
        self.assertEqual(bot._taps[-1], reroll.COORDS["treasure_summary_redraw"])
        self.assertEqual(bot.crystal_spent, 119 + reroll.BUNDLE_REDRAW_COST)

    def test_bundle_summary_closes_when_not_enough_crystals_or_done(self):
        bot = self._treasure_bot(pet_pulls=4)  # 240 left
        bot.crystal_spent = 150  # 90 left < 108
        bot.awaiting_draw_result = True
        bot.awaiting_draw = "bundle"
        bot._handle_bundle_summary()
        self.assertFalse(bot.awaiting_draw_result)
        self.assertEqual(bot._taps[-1], reroll.COORDS["treasure_summary_x"])

        bot2 = self._treasure_bot(pet_pulls=1)
        bot2.wreath_found = True
        bot2.sour_found = True
        bot2.awaiting_draw_result = True
        bot2.awaiting_draw = "bundle"
        bot2._handle_bundle_summary()
        self.assertEqual(bot2._taps[-1], reroll.COORDS["treasure_summary_x"])
        self.assertEqual(bot2.crystal_spent, 0)

    def test_read_targets_sets_flags_from_template_scores(self):
        bank = _FakeBank(target_scores={"target_wreath": 0.9, "target_sour_soda": 0.4})
        bot = self._treasure_bot(bank=bank)
        bot._read_targets(np.zeros((720, 1280, 3), dtype=np.uint8))
        self.assertTrue(bot.wreath_found)
        self.assertFalse(bot.sour_found)
        bank.target_scores["target_sour_soda"] = 0.85
        bot._read_targets(np.zeros((720, 1280, 3), dtype=np.uint8))
        self.assertTrue(bot.sour_found)

    def test_delete_confirm_taps_quietly_and_logs_waiting(self):
        bot = _make_bot()
        bot.phase = "deleting"
        for _ in range(3):
            bot.delete_confirm_taps += 1
            bot._tap(*reroll.COORDS["delete_confirm_btn"], after=0.7, quiet=True)
        self.assertEqual(
            bot._taps, [reroll.COORDS["delete_confirm_btn"]] * 3
        )

    def test_pet_phase_back_on_clean_menu_retries_pet_button(self):
        bot = _make_bot()
        bot.phase = "pet"
        bot.mainmenu_streak = 2
        bot.mainmenu_since = 0.0  # long ago -> ready
        bot._handle_main_menu()
        self.assertEqual(bot._taps, [reroll.COORDS["main_pet_btn"]])

    def test_onboarding_waits_for_stable_main_menu_before_leaving(self):
        import time as _time
        bot = _make_bot()
        bot.phase = "onboarding"
        bot.nickname_done = True
        bot.mainmenu_streak = 2
        bot.mainmenu_since = _time.monotonic()  # just appeared -> transient gap
        bot._handle_main_menu()
        self.assertEqual(bot.phase, "onboarding")
        self.assertEqual(bot._taps, [])
        bot.mainmenu_since = _time.monotonic() - 10.0
        bot._handle_main_menu()
        self.assertEqual(bot.phase, "pet")
        self.assertEqual(bot._taps, [reroll.COORDS["main_pet_btn"]])

    def test_login_failure_popup_backs_off_and_retries_login(self):
        bot = _make_bot()
        bot.phase = "waiting_login"
        bot._handle_green_ok(object(), (0.99, (640, 460)))
        self.assertEqual(bot.login_failures, 1)
        self.assertEqual(bot.phase, "login")
        self.assertGreaterEqual(bot._sleeps[-1], 20.0)
        self.assertLessEqual(bot._sleeps[-1], 180.0)


class RerollCliGuiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original_print = builtins.print
        cls.main_module = importlib.import_module("main")
        builtins.print = original_print

    def test_cli_parser_accepts_reroll_mode(self):
        args = self.main_module.build_parser().parse_args(
            ["--reroll", "--reroll-max-cycles", "3", "--device-port", "5555"]
        )
        self.assertTrue(args.reroll)
        self.assertEqual(args.reroll_max_cycles, 3)
        self.assertEqual(args.device_port, 5555)

    def test_gui_start_reroll_launches_worker_without_play_options(self):
        gui = object.__new__(CookieRunBotGUI)
        gui.process = None
        gui._base_command = lambda mode: ["worker", mode]
        gui._append_log = lambda _line: None
        launched = []
        gui._launch_process = lambda command, mode: launched.append((command, mode))

        gui._start_reroll()

        self.assertEqual(launched, [(["worker", "--reroll"], "reroll")])
        self.assertFalse(CookieRunBotGUI._is_hearts_mode("reroll"))
        self.assertTrue(CookieRunBotGUI._is_reroll_mode("reroll"))

    def test_reroll_worker_exit_zero_reports_success_status(self):
        import queue
        gui = object.__new__(CookieRunBotGUI)
        gui.events = queue.Queue()
        process = object()
        gui.process = process
        gui.process_mode = "reroll"
        gui.stop_requested = False
        gui._finish_bot_session = lambda: None
        gui._set_running_controls = lambda _running: None
        gui._set_status = mock.Mock()
        gui._set_game_stage = mock.Mock()
        gui._append_log = mock.Mock()
        gui.root = mock.Mock()
        gui.events.put(("bot_exit", (process, 0)))

        gui._poll_events()

        self.assertEqual(gui._set_status.call_args.args[1], "success")
        self.assertIn("รีโรลสำเร็จ", gui._set_status.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
