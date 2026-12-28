import argparse
import builtins
import os
import sys
from datetime import datetime

# Keep BLAS/OpenMP single-threaded: the bot only runs small template matching
# and OCR, while OpenBLAS otherwise reserves ~200+ MB of commit charge across
# every CPU core.  Must be set before NumPy/OpenCV are imported.
for _thread_var in (
    "OPENBLAS_NUM_THREADS",
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ.setdefault(_thread_var, "1")


_worker_log_stream = None
_worker_log_path = os.environ.get("COOKIEBOT_LOG_FILE")
if _worker_log_path:
    try:
        _worker_log_stream = open(
            _worker_log_path,
            "w",
            encoding="utf-8",
            errors="replace",
            buffering=1,
        )
        sys.stdout = _worker_log_stream
        sys.stderr = _worker_log_stream
    except OSError:
        _worker_log_stream = None

from config import BOOST_CHOICES, DEVICE_IP, DEVICE_PORT


def run_bot(*args, **kwargs):
    """Import the OpenCV/OCR bot stack only when a play mode is started."""
    from bot import main as _run_bot

    return _run_bot(*args, **kwargs)


def send_friend_hearts(*args, **kwargs):
    from bot import send_friend_hearts as _send_friend_hearts

    return _send_friend_hearts(*args, **kwargs)


def receive_and_send_mailbox_hearts(*args, **kwargs):
    from bot import receive_and_send_mailbox_hearts as _receive_mailbox_hearts

    return _receive_mailbox_hearts(*args, **kwargs)


for _stream in (sys.stdout, sys.stderr):
    if _stream is not None and hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")


_original_print = builtins.print


def _print_with_datetime(*args, **kwargs):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    _original_print(f"[{timestamp}]", *args, **kwargs)


builtins.print = _print_with_datetime


def build_parser():
    parser = argparse.ArgumentParser(description="CookieRun Classic Bot")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--console", action="store_true", help="run with the original terminal prompts")
    mode.add_argument("--run-bot", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--send-hearts", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--mailbox-hearts", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--reroll", action="store_true", help="reroll accounts until the target pet and treasures are obtained")
    mode.add_argument("--add-friends", action="store_true", help="send friend requests to recommended players automatically")
    mode.add_argument("--check-connection", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--check-ready", action="store_true", help=argparse.SUPPRESS)
    mode.add_argument("--check-ocr-runtime", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--device-ip", default=DEVICE_IP)
    parser.add_argument("--device-port", type=int, default=DEVICE_PORT)
    parser.add_argument("--fast-start", action="store_true")
    parser.add_argument("--cookie-relay", action="store_true")
    parser.add_argument("--quick-exit-after-relay", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--wait-relay-death", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--boost-index", type=int, choices=range(0, len(BOOST_CHOICES) + 1), default=0)
    parser.add_argument("--keep-relic-parts", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--no-humanize", action="store_true", help="disable human-like timing and breaks")
    parser.add_argument("--reroll-max-cycles", type=int, default=0, help=argparse.SUPPRESS)
    parser.add_argument("--friend-max-requests", type=int, default=0, help=argparse.SUPPRESS)
    parser.add_argument("--max-runs", type=int, default=0, help=argparse.SUPPRESS)
    return parser


def _options_from_args(args):
    boost = BOOST_CHOICES[args.boost_index - 1] if args.boost_index else None
    return {
        "use_fast_start": args.fast_start,
        "use_cookie_relay": args.cookie_relay,
        # Relay quick-exit is intentionally opt-in. Waiting for natural death
        # is the safe default when no explicit quick-exit flag is provided.
        "quick_exit_after_relay": args.quick_exit_after_relay and not args.wait_relay_death,
        "use_desired_random_boost": boost is not None,
        "desired_boost_template": boost[1] if boost else None,
        "desired_boost_name": boost[0] if boost else None,
        "claim_relic_rewards": not args.keep_relic_parts,
        "humanize": not args.no_humanize,
        "max_runs": max(0, args.max_runs),
    }


def _check_connection(ip, port):
    from adb import device_capture_screen, device_connect

    device_connect(ip, port)
    screen = device_capture_screen(ip, port)
    if screen is None:
        raise RuntimeError("Connected, but could not decode the device screenshot.")
    height, width = screen.shape[:2]
    print(f"✅ Connected successfully — screen resolution {width}x{height}")
    if (width, height) != (1280, 720):
        raise RuntimeError(
            f"Unsupported screen resolution {width}x{height}. "
            "Please change LDPlayer to 1280x720 before starting the bot."
        )
    return screen


def _check_ready(ip, port):
    from detection import detect_stage, load_templates

    screen = _check_connection(ip, port)
    load_templates()
    if detect_stage(screen, ("MAINMENU",)) != "MAINMENU":
        raise RuntimeError("Main Menu not detected. Return to the game main screen before START BOT.")
    print("✅ Main Menu ready — bot can start.")


def _with_humanize(enabled, func):
    """Run ``func`` with the human-like layer toggled, restoring it after."""
    import humanize

    previous = humanize.set_enabled(enabled)
    try:
        return func()
    finally:
        humanize.set_enabled(previous)


def main(argv=None):
    args = build_parser().parse_args(argv)

    if args.check_ready:
        try:
            _check_ready(args.device_ip, args.device_port)
            return 0
        except Exception as exc:
            print(f"❌ Start check failed: {exc}")
            return 1

    if args.check_connection:
        try:
            _check_connection(args.device_ip, args.device_port)
            return 0
        except Exception as exc:
            print(f"❌ Connection test failed: {exc}")
            return 1

    if args.check_ocr_runtime:
        try:
            from result_ocr import runtime_self_test

            result = runtime_self_test()
            print(f"✅ OCR runtime self-test passed: {result}")
            return 0
        except Exception as exc:
            print(f"❌ OCR runtime self-test failed: {exc}")
            return 1

    if args.send_hearts:
        try:
            _with_humanize(
                not args.no_humanize,
                lambda: send_friend_hearts(
                    device_ip=args.device_ip,
                    device_port=args.device_port,
                ),
            )
            return 0
        except Exception as exc:
            print(f"❌ Sending hearts stopped safely: {exc}")
            return 1

    if args.mailbox_hearts:
        try:
            _with_humanize(
                not args.no_humanize,
                lambda: receive_and_send_mailbox_hearts(
                    device_ip=args.device_ip,
                    device_port=args.device_port,
                ),
            )
            return 0
        except Exception as exc:
            print(f"❌ Mailbox hearts stopped safely: {exc}")
            return 1

    if args.reroll:
        try:
            from reroll import run_reroll

            success = run_reroll(
                device_ip=args.device_ip,
                device_port=args.device_port,
                max_cycles=max(0, args.reroll_max_cycles),
            )
            return 0 if success else 2
        except Exception as exc:
            print(f"❌ Reroll stopped safely: {exc}")
            return 1

    if args.add_friends:
        try:
            from auto_friends import run_add_friends

            run_add_friends(
                device_ip=args.device_ip,
                device_port=args.device_port,
                max_requests=max(0, args.friend_max_requests),
            )
            return 0
        except Exception as exc:
            print(f"❌ Auto add-friends stopped safely: {exc}")
            return 1

    if args.console:
        try:
            run_bot(device_ip=args.device_ip, device_port=args.device_port)
            return 0
        except Exception as exc:
            print(f"❌ Bot stopped safely: {exc}")
            return 1

    if args.run_bot:
        try:
            run_bot(
                options=_options_from_args(args),
                device_ip=args.device_ip,
                device_port=args.device_port,
            )
            return 0
        except Exception as exc:
            # A frozen/windowed worker must never leak an unhandled exception;
            # PyInstaller would otherwise show a disruptive crash dialog over
            # the emulator.  The GUI receives this line and the non-zero exit.
            print(f"❌ Bot stopped safely: {exc}")
            return 1

    from modern_gui import launch_gui

    launch_gui()
    return 0


if __name__ == "__main__":
    sys.exit(main())
