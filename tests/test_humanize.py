import builtins
import importlib
import io
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import adb
import bot
import humanize
from gui import CookieRunBotGUI


class _Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class _Combo:
    def current(self, index=None):
        return 0


class HumanizeCoreTests(unittest.TestCase):
    def tearDown(self):
        humanize.set_enabled(False)

    def test_disabled_jitter_keeps_original_uniform_bounds(self):
        humanize.set_enabled(False)
        rng = random.Random(1)
        for _ in range(50):
            x, y = humanize.tap_jitter(500, 300, rng=rng)
            self.assertTrue(485 <= x <= 515)
            self.assertTrue(285 <= y <= 315)

    def test_enabled_jitter_is_tighter_gaussian_and_clipped(self):
        humanize.set_enabled(True)
        rng = random.Random(7)
        offsets = []
        for _ in range(400):
            x, y = humanize.tap_jitter(640, 360, rng=rng)
            self.assertLessEqual(abs(x - 640), 18)
            self.assertLessEqual(abs(y - 360), 18)
            offsets.append((x - 640, y - 360))
        avg_abs = sum(abs(dx) + abs(dy) for dx, dy in offsets) / len(offsets)
        self.assertLess(avg_abs, 10.0)
        for _ in range(100):
            ex, ey = humanize.tap_jitter(2, 718, rng=rng)
            self.assertTrue(0 <= ex < 1280)
            self.assertTrue(0 <= ey < 720)

    def test_tap_hold_is_human_range(self):
        rng = random.Random(3)
        for _ in range(100):
            hold = humanize.tap_hold_ms(rng=rng)
            self.assertGreaterEqual(hold, 45)
            self.assertLessEqual(hold, 180)

    def test_set_enabled_returns_previous_state(self):
        humanize.set_enabled(False)
        self.assertFalse(humanize.set_enabled(True))
        self.assertTrue(humanize.is_enabled())
        self.assertTrue(humanize.set_enabled(False))
        self.assertFalse(humanize.is_enabled())

    def test_between_run_delay_can_add_hesitation(self):
        rng = random.Random(11)
        humanize.set_enabled(False)
        base_values = [humanize.between_run_delay((0.5, 1.0), rng=rng) for _ in range(50)]
        self.assertTrue(all(0.5 <= value <= 1.0 for value in base_values))
        humanize.set_enabled(True)
        values = [humanize.between_run_delay((0.5, 1.0), rng=rng) for _ in range(300)]
        self.assertTrue(all(value >= 0.5 for value in values))
        self.assertTrue(any(value > 1.0 for value in values))
        self.assertTrue(any(value > 3.0 for value in values))

    def test_poll_interval_time_scale_and_ack_delay_respect_toggle(self):
        humanize.set_enabled(False)
        self.assertEqual(humanize.poll_interval(0.25), 0.25)
        self.assertEqual(humanize.time_scale(), 1.0)
        self.assertEqual(humanize.anti_bot_ack_delay(0.35), 0.35)
        humanize.set_enabled(True)
        rng = random.Random(5)
        for _ in range(50):
            interval = humanize.poll_interval(0.25, rng=rng)
            self.assertGreaterEqual(interval, 0.175)
            self.assertLessEqual(interval, 0.3375)
            self.assertTrue(0.8 <= humanize.time_scale(rng=rng) <= 1.25)

    def test_pre_tap_delay_sleeps_only_when_enabled(self):
        humanize.set_enabled(False)
        with mock.patch("humanize.time.sleep") as sleep:
            self.assertEqual(humanize.pre_tap_delay(), 0.0)
        sleep.assert_not_called()
        humanize.set_enabled(True)
        with mock.patch("humanize.time.sleep") as sleep:
            delay = humanize.pre_tap_delay(rng=random.Random(2))
        sleep.assert_called_once_with(delay)
        self.assertTrue(0.04 <= delay <= 0.28)


class HumanPacerTests(unittest.TestCase):
    def test_breaks_are_due_after_scheduled_runs_and_short_then_long(self):
        pacer = humanize.HumanPacer(rng=random.Random(4))
        self.assertFalse(pacer.break_due())
        for _ in range(pacer.next_break_at):
            pacer.record_run()
        self.assertTrue(pacer.break_due())
        seconds, kind = pacer.take_break()
        self.assertEqual(kind, "short")
        self.assertTrue(20.0 <= seconds <= 75.0)
        self.assertFalse(pacer.break_due())
        kinds = []
        for _ in range(12):
            for _ in range(pacer.next_break_at):
                pacer.record_run()
            seconds, kind = pacer.take_break()
            kinds.append(kind)
            if kind == "long":
                self.assertTrue(180.0 <= seconds <= 480.0)
            else:
                self.assertTrue(20.0 <= seconds <= 75.0)
        self.assertIn("long", kinds)


class HumanizeAdbTests(unittest.TestCase):
    def tearDown(self):
        humanize.set_enabled(False)

    def test_humanized_tap_uses_swipe_hold_and_reaction_pause(self):
        completed = mock.Mock(returncode=0, stdout="", stderr="")
        humanize.set_enabled(True)
        with (
            mock.patch.object(adb, "_resolve_device_target", return_value="emulator-5556"),
            mock.patch.object(adb, "adb_run", return_value=completed) as adb_command,
            mock.patch("humanize.pre_tap_delay") as pre_delay,
        ):
            adb.safe_device_tap("127.0.0.1", 5556, 640, 360)
        pre_delay.assert_called_once_with()
        command = adb_command.call_args.args[0]
        self.assertEqual(command[-8:-5], ["shell", "input", "swipe"])
        x1, y1, x2, y2, hold = command[-5:]
        self.assertEqual((x1, y1), (x2, y2))
        self.assertGreaterEqual(int(hold), 45)
        self.assertLessEqual(int(hold), 180)

    def test_disabled_tap_keeps_classic_tap_command(self):
        completed = mock.Mock(returncode=0, stdout="", stderr="")
        humanize.set_enabled(False)
        with (
            mock.patch.object(adb, "_resolve_device_target", return_value="emulator-5556"),
            mock.patch.object(adb, "adb_run", return_value=completed) as adb_command,
            mock.patch("humanize.pre_tap_delay") as pre_delay,
        ):
            adb.safe_device_tap("127.0.0.1", 5556, 640, 360)
        pre_delay.assert_not_called()
        command = adb_command.call_args.args[0]
        self.assertEqual(command[-5:-2], ["shell", "input", "tap"])


class HumanizeOptionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        original_print = builtins.print
        cls.main_module = importlib.import_module("main")
        builtins.print = original_print

    def test_cli_enables_humanize_by_default_and_can_disable(self):
        humanize.set_enabled(False)
        args = self.main_module.build_parser().parse_args(["--run-bot"])
        self.assertTrue(self.main_module._options_from_args(args)["humanize"])
        args_off = self.main_module.build_parser().parse_args(["--run-bot", "--no-humanize"])
        self.assertFalse(self.main_module._options_from_args(args_off)["humanize"])

    def test_should_humanize_is_opt_in_for_legacy_option_dicts(self):
        self.assertFalse(bot.should_humanize({}))
        self.assertTrue(bot.should_humanize({"humanize": True}))
        self.assertFalse(bot.should_humanize({"humanize": False}))

    def test_gui_persists_toggle_and_passes_no_humanize_flag_when_off(self):
        gui = object.__new__(CookieRunBotGUI)
        gui.ip_var = _Value("127.0.0.1")
        gui.port_var = _Value("5555")
        gui.fast_start_var = _Value(False)
        gui.cookie_relay_var = _Value(False)
        gui.relay_quick_exit_var = _Value(False)
        gui.use_boost_var = _Value(False)
        gui.claim_relic_rewards_var = _Value(True)
        gui.humanize_var = _Value(True)
        gui.max_runs_var = _Value("0")
        gui.boost_combo = _Combo()
        gui._append_log = mock.Mock()

        command = []
        gui._append_play_options(command)
        self.assertNotIn("--no-humanize", command)

        gui.humanize_var.set(False)
        command = []
        gui._append_play_options(command)
        self.assertIn("--no-humanize", command)

        with tempfile.TemporaryDirectory() as directory:
            settings_file = Path(directory) / "gui_settings.json"
            settings_file.write_text("{}", encoding="utf-8")
            with mock.patch("gui.SETTINGS_FILE", settings_file):
                gui._load_settings()
                self.assertTrue(gui.humanize_var.get())
                gui.humanize_var.set(False)
                gui._save_settings()
            saved = json.loads(settings_file.read_text(encoding="utf-8"))
            self.assertFalse(saved["humanize"])

    def test_gui_locks_humanize_switch_with_other_play_options(self):
        gui = object.__new__(CookieRunBotGUI)
        gui.fast_start_switch = mock.Mock()
        gui.cookie_relay_switch = mock.Mock()
        gui.relay_quick_exit_switch = mock.Mock()
        gui.random_boost_switch = mock.Mock()
        gui.relic_reward_switch = mock.Mock()
        gui.humanize_switch = mock.Mock()
        gui.boost_combo = mock.Mock()
        gui._toggle_boost = mock.Mock()

        gui._set_play_option_controls(True)
        self.assertEqual(
            gui.humanize_switch.configure.call_args.kwargs["state"], "disabled"
        )

    def test_bot_main_enables_humanize_during_run_and_restores_it(self):
        screen = np.full((720, 1280, 3), 225, dtype=np.uint8)
        humanize.set_enabled(False)
        output = io.StringIO()
        options = {
            "use_fast_start": False,
            "use_cookie_relay": False,
            "use_desired_random_boost": False,
            "desired_boost_template": None,
            "desired_boost_name": None,
            "claim_relic_rewards": True,
            "max_runs": 0,
            "humanize": True,
        }
        with (
            mock.patch.object(bot, "device_connect"),
            mock.patch.object(bot, "device_capture_screen", return_value=screen),
            mock.patch.object(bot, "load_templates"),
            mock.patch.object(bot, "detect_all_template_matches", return_value=[]),
            mock.patch.object(
                bot, "detect_stage", side_effect=["MAINMENU", KeyboardInterrupt()]
            ),
            mock.patch.object(bot, "device_back"),
            mock.patch.object(bot, "start_game"),
            mock.patch.object(bot.time, "sleep"),
            mock.patch("sys.stdout", output),
        ):
            bot.main(options)

        self.assertFalse(humanize.is_enabled())
        self.assertIn("Human-like mode enabled", output.getvalue())


if __name__ == "__main__":
    unittest.main()
