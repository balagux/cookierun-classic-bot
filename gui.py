import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

from config import BOOST_CHOICES, DEVICE_IP, DEVICE_PORT
from runtime_paths import APP_DIR, FROZEN, RESOURCE_DIR


BASE_DIR = RESOURCE_DIR
SETTINGS_FILE = APP_DIR / "gui_settings.json"


class CookieRunBotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("CookieRun Classic Bot")
        self.root.geometry("720x500")
        self.root.minsize(660, 430)
        self.root.configure(bg="#f4f6fb")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self.process = None
        self.process_mode = None
        self.stop_requested = False
        self.events = queue.Queue()
        self.connection_test_running = False
        self._pending_start_command = None
        self._controls_locked = False
        self._game_stage_text = "ยังไม่เริ่ม"
        self._game_stage_at = None
        self._game_stage_elapsed_second = None
        self._session_started_at = None
        self._session_last_elapsed_second = None
        self._heart_sent_count = None

        self.ip_var = tk.StringVar(value=DEVICE_IP)
        self.port_var = tk.StringVar(value=str(DEVICE_PORT))
        self.fast_start_var = tk.BooleanVar(value=False)
        self.cookie_relay_var = tk.BooleanVar(value=False)
        self.relay_quick_exit_var = tk.BooleanVar(value=False)
        self.use_boost_var = tk.BooleanVar(value=False)
        self.claim_relic_rewards_var = tk.BooleanVar(value=True)
        self.humanize_var = tk.BooleanVar(value=True)
        self.max_runs_var = tk.StringVar(value="0")
        self.status_var = tk.StringVar(value="พร้อมใช้งาน")
        self.game_stage_var = tk.StringVar(value="สถานะเกม: ยังไม่เริ่ม")
        self.session_stats_var = tk.StringVar(
            value="รอบ 0/0 • Coins 0 (เฉลี่ย 0) • EXP 0 (เฉลี่ย 0)"
        )
        self.session_runs_var = tk.StringVar(value="0 / 0")
        self.session_coins_total_var = tk.StringVar(value="0")
        self.session_coins_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.session_exp_total_var = tk.StringVar(value="0")
        self.session_exp_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.session_elapsed_var = tk.StringVar(value="00:00:00")
        self.session_elapsed_detail_var = tk.StringVar(value="ยังไม่ได้เริ่ม")
        self.session_last_run_duration_var = tk.StringVar(value="--:--")
        self.session_average_run_duration_var = tk.StringVar(value="เฉลี่ย --:-- / รอบ")
        self.box_wood_total_var = tk.StringVar(value="0")
        self.box_wood_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.box_silver_total_var = tk.StringVar(value="0")
        self.box_silver_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.box_gold_total_var = tk.StringVar(value="0")
        self.box_gold_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.box_rainbow_total_var = tk.StringVar(value="0")
        self.box_rainbow_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.box_total_var = tk.StringVar(value="0")
        self.box_total_average_var = tk.StringVar(value="เฉลี่ย 0 / รอบ")
        self.box_unknown_detail_var = tk.StringVar(value="ยังไม่พบกล่องในรอบนี้")
        self._session_completed_runs = 0
        self._box_stats_counts = self._empty_box_stats()

        self._create_app_icon()
        self._configure_styles()
        self._build_ui()
        self._load_settings()
        self._toggle_boost()
        self.root.after(100, self._poll_events)

    def _create_app_icon(self):
        """Create a tiny CookieRun-style app icon without external image files."""
        icon = tk.PhotoImage(width=32, height=32)
        icon.put("#6c5ce7", to=(0, 0, 32, 32))
        for y in range(32):
            for x in range(32):
                distance = (x - 16) ** 2 + (y - 16) ** 2
                if distance <= 12 ** 2:
                    icon.put("#e99b35" if distance > 10 ** 2 else "#f6bd4a", (x, y))
        for dot_x, dot_y in ((11, 11), (20, 10), (14, 20), (22, 19)):
            for y in range(dot_y - 2, dot_y + 2):
                for x in range(dot_x - 2, dot_x + 2):
                    icon.put("#6c3d2d", (x, y))
        self.app_icon = icon
        self.root.iconphoto(True, icon)

    def _configure_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("App.TFrame", background="#f4f6fb")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#ffffff", foreground="#202336", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#ffffff", foreground="#81869a", font=("Segoe UI", 9))
        style.configure(
            "Count.TLabel",
            background="#f0edff",
            foreground="#6551d7",
            font=("Segoe UI Semibold", 9),
            padding=(10, 5),
        )
        style.configure(
            "TButton",
            background="#f2f3f8",
            foreground="#464b60",
            bordercolor="#f2f3f8",
            lightcolor="#f2f3f8",
            darkcolor="#f2f3f8",
            borderwidth=0,
            relief="flat",
            font=("Segoe UI Semibold", 10),
            padding=(13, 9),
        )
        style.map(
            "TButton",
            background=[("active", "#e8eaf2"), ("pressed", "#dde0e9")],
            foreground=[("disabled", "#a3a7b6")],
        )
        style.configure(
            "Accent.TButton",
            background="#6c5ce7",
            foreground="#ffffff",
            bordercolor="#6c5ce7",
            lightcolor="#6c5ce7",
            darkcolor="#6c5ce7",
            borderwidth=0,
            font=("Segoe UI Semibold", 11),
            padding=(18, 12),
        )
        style.map(
            "Accent.TButton",
            background=[("active", "#7a6bed"), ("pressed", "#5847cf"), ("disabled", "#4b4e6b")],
            foreground=[("disabled", "#9092a8")],
        )
        style.configure(
            "Danger.TButton",
            background="#2a2d49",
            foreground="#ff94ac",
            bordercolor="#2a2d49",
            lightcolor="#2a2d49",
            darkcolor="#2a2d49",
            borderwidth=0,
            font=("Segoe UI Semibold", 10),
            padding=(16, 11),
        )
        style.map("Danger.TButton", background=[("active", "#363a5a"), ("pressed", "#20233c")])
        style.configure(
            "Heart.TButton",
            background="#2e9f78",
            foreground="#ffffff",
            bordercolor="#2e9f78",
            lightcolor="#2e9f78",
            darkcolor="#2e9f78",
            borderwidth=0,
            font=("Segoe UI Semibold", 10),
            padding=(14, 10),
        )
        style.map(
            "Heart.TButton",
            background=[("active", "#38ad85"), ("pressed", "#278766"), ("disabled", "#425a58")],
            foreground=[("disabled", "#94aaa7")],
        )
        style.configure(
            "TCheckbutton",
            background="#ffffff",
            foreground="#3f4459",
            font=("Segoe UI", 10),
            padding=(4, 5),
        )
        style.map(
            "TCheckbutton",
            background=[("active", "#ffffff")],
            indicatorcolor=[("selected", "#6c5ce7"), ("!selected", "#e6e8f0")],
        )
        style.configure(
            "TEntry",
            fieldbackground="#f7f8fc",
            foreground="#272b3d",
            bordercolor="#e5e7ef",
            lightcolor="#e5e7ef",
            darkcolor="#e5e7ef",
            padding=(10, 8),
        )
        style.map("TEntry", bordercolor=[("focus", "#7b6dea")], lightcolor=[("focus", "#7b6dea")])
        style.configure(
            "TCombobox",
            fieldbackground="#f7f8fc",
            background="#f7f8fc",
            bordercolor="#e5e7ef",
            lightcolor="#e5e7ef",
            darkcolor="#e5e7ef",
            padding=(9, 7),
        )
        style.map("TCombobox", bordercolor=[("focus", "#7b6dea")], lightcolor=[("focus", "#7b6dea")])
        style.configure(
            "TSpinbox",
            fieldbackground="#2a2d49",
            foreground="#ffffff",
            arrowcolor="#b9bdd2",
            bordercolor="#383b59",
            lightcolor="#383b59",
            darkcolor="#383b59",
            padding=(8, 7),
        )
        style.configure(
            "Stats.TNotebook",
            background="#ffffff",
            borderwidth=0,
            tabmargins=(0, 0, 0, 0),
        )
        style.configure(
            "Stats.TNotebook.Tab",
            background="#eef0f6",
            foreground="#666b7e",
            font=("Segoe UI Semibold", 9),
            padding=(13, 6),
        )
        style.map(
            "Stats.TNotebook.Tab",
            background=[("selected", "#6c5ce7"), ("active", "#e5e2fb")],
            foreground=[("selected", "#ffffff")],
        )
    def _build_ui(self):
        shell = tk.Frame(self.root, bg="#f4f6fb")
        shell.pack(fill="both", expand=True)

        sidebar = tk.Frame(shell, bg="#171a2e", width=190)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg="#171a2e")
        brand.pack(fill="x", padx=16, pady=(18, 20))
        logo = tk.Label(
            brand,
            text="🍪",
            bg="#6c5ce7",
            fg="#ffffff",
            width=2,
            height=1,
            font=("Segoe UI Emoji", 20),
        )
        logo.pack(side="left")
        brand_copy = tk.Frame(brand, bg="#171a2e")
        brand_copy.pack(side="left", padx=(11, 0))
        tk.Label(
            brand_copy,
            text="COOKIEBOT",
            bg="#171a2e",
            fg="#ffffff",
            font=("Segoe UI Semibold", 13),
        ).pack(anchor="w")
        tk.Label(
            brand_copy,
            text="CLASSIC  •  v1.4.22",
            bg="#171a2e",
            fg="#797e9b",
            font=("Segoe UI Semibold", 8),
        ).pack(anchor="w", pady=(1, 0))

        tk.Label(
            sidebar,
            text="BOT MENU",
            bg="#171a2e",
            fg="#696e8b",
            font=("Segoe UI Semibold", 8),
        ).pack(anchor="w", padx=18, pady=(0, 2))

        run_panel = tk.Frame(sidebar, bg="#20233b", padx=13, pady=14)
        run_panel.pack(fill="x", padx=13, pady=(8, 10))
        tk.Label(
            run_panel,
            text="RUN CONTROL",
            bg="#20233b",
            fg="#858aa4",
            font=("Segoe UI Semibold", 8),
        ).pack(anchor="w", pady=(0, 9))
        self.start_button = ttk.Button(
            run_panel,
            text="▶   START BOT",
            style="Accent.TButton",
            command=self._start_bot,
        )
        self.start_button.pack(fill="x")
        self.stop_button = ttk.Button(
            run_panel,
            text="■   STOP",
            style="Danger.TButton",
            command=self._stop_bot,
            state="disabled",
        )
        self.stop_button.pack(fill="x", pady=(7, 12))
        self.send_hearts_button = ttk.Button(
            run_panel,
            text="♥   ส่งหัวใจ",
            style="Heart.TButton",
            command=self._send_hearts,
        )
        self.send_hearts_button.pack(fill="x", pady=(0, 12))
        self.reroll_button = ttk.Button(
            run_panel,
            text="🎲   รีโรลไอดี",
            command=self._start_reroll,
        )
        self.reroll_button.pack(fill="x", pady=(0, 12))
        self.add_friends_button = ttk.Button(
            run_panel,
            text="👥   เพิ่มเพื่อนออโต้",
            command=self._start_add_friends,
        )
        self.add_friends_button.pack(fill="x", pady=(0, 12))
        repeat_row = tk.Frame(run_panel, bg="#20233b")
        repeat_row.pack(fill="x")
        tk.Label(
            repeat_row,
            text="จำนวนรอบ",
            bg="#20233b",
            fg="#b7bbcc",
            font=("Segoe UI", 9),
        ).pack(side="left")
        self.max_runs_spinbox = ttk.Spinbox(
            repeat_row,
            from_=0,
            to=999,
            width=5,
            textvariable=self.max_runs_var,
            justify="center",
        )
        self.max_runs_spinbox.pack(side="right")
        tk.Label(
            run_panel,
            text="0 = เล่นต่อเนื่องไม่จำกัด",
            bg="#20233b",
            fg="#6f748e",
            font=("Segoe UI", 8),
        ).pack(anchor="w", pady=(7, 0))

        workspace = tk.Frame(shell, bg="#f4f6fb")
        workspace.pack(side="left", fill="both", expand=True)

        topbar = tk.Frame(workspace, bg="#ffffff", height=62)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        title_block = tk.Frame(topbar, bg="#ffffff")
        title_block.pack(side="left", padx=18, pady=8)
        tk.Label(
            title_block,
            text="CookieRun Bot",
            bg="#ffffff",
            fg="#1f2233",
            font=("Segoe UI Semibold", 17),
        ).pack(anchor="w")
        tk.Label(
            title_block,
            textvariable=self.game_stage_var,
            bg="#ffffff",
            fg="#8a8fa2",
            font=("Segoe UI", 9),
        ).pack(anchor="w", pady=(1, 0))
        self.status_label = tk.Label(
            topbar,
            textvariable=self.status_var,
            bg="#f0f1f6",
            fg="#54596d",
            font=("Segoe UI Semibold", 9),
            padx=13,
            pady=7,
        )
        self.status_label.pack(side="right", padx=18)

        body = tk.Frame(workspace, bg="#f4f6fb", padx=12, pady=10)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=1)
        body.rowconfigure(3, weight=1)

        def make_card(row, pady=(0, 10)):
            card = tk.Frame(body, bg="#ffffff", highlightbackground="#e9ebf2", highlightthickness=1)
            card.grid(row=row, column=0, sticky="nsew", pady=pady)
            return card

        def add_header(parent, icon, title, subtitle=None):
            header = tk.Frame(parent, bg="#ffffff")
            header.pack(fill="x", padx=15, pady=(11, 8))
            tk.Label(
                header,
                text=icon,
                bg="#f0edff",
                fg="#6754dc",
                width=3,
                font=("Segoe UI Symbol", 11),
                padx=2,
                pady=5,
            ).pack(side="left")
            copy = tk.Frame(header, bg="#ffffff")
            copy.pack(side="left", padx=(10, 0))
            tk.Label(copy, text=title, bg="#ffffff", fg="#25283a", font=("Segoe UI Semibold", 11)).pack(anchor="w")
            if subtitle:
                tk.Label(copy, text=subtitle, bg="#ffffff", fg="#9095a7", font=("Segoe UI", 8)).pack(anchor="w")
            return header

        connection = make_card(0)
        add_header(connection, "⌁", "การเชื่อมต่อ ADB", "LDPlayer / Android Emulator")
        connection_fields = tk.Frame(connection, bg="#ffffff")
        connection_fields.pack(fill="x", padx=15, pady=(0, 12))
        connection_fields.columnconfigure(1, weight=1)
        ttk.Label(connection_fields, text="IP / HOST", style="Muted.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.ip_entry = ttk.Entry(connection_fields, textvariable=self.ip_var, width=22)
        self.ip_entry.grid(row=0, column=1, sticky="ew", padx=(0, 14))
        ttk.Label(connection_fields, text="PORT", style="Muted.TLabel").grid(row=0, column=2, sticky="w", padx=(0, 8))
        self.port_entry = ttk.Entry(connection_fields, textvariable=self.port_var, width=9)
        self.port_entry.grid(row=0, column=3, padx=(0, 14))
        self.test_button = ttk.Button(connection_fields, text="↻  ทดสอบ ADB", command=self._test_connection)
        self.test_button.grid(row=0, column=4)

        options = make_card(1)
        add_header(options, "✦", "ตัวเลือกในแต่ละรอบ", "ตั้งค่าการซื้อและ Boost ก่อนเริ่มเล่น")
        option_fields = tk.Frame(options, bg="#ffffff")
        option_fields.pack(fill="x", padx=14, pady=(0, 11))
        option_fields.columnconfigure(3, weight=1)
        self.fast_start_switch = ttk.Checkbutton(option_fields, text="⚡  Fast Start", variable=self.fast_start_var)
        self.fast_start_switch.grid(row=0, column=0, sticky="w", padx=(0, 16))
        self.cookie_relay_switch = ttk.Checkbutton(option_fields, text="Cookie Relay (ซื้อเมื่อหมด)", variable=self.cookie_relay_var)
        self.cookie_relay_switch.grid(row=0, column=1, sticky="w", padx=(0, 16))
        self.random_boost_switch = ttk.Checkbutton(
            option_fields,
            text="Random Boost",
            variable=self.use_boost_var,
            command=self._toggle_boost,
        )
        self.random_boost_switch.grid(row=0, column=2, sticky="w", padx=(0, 9))
        self.boost_combo = ttk.Combobox(
            option_fields,
            values=[name for name, _ in BOOST_CHOICES],
            state="readonly",
            width=22,
        )
        self.boost_combo.grid(row=0, column=3, sticky="ew")
        self.boost_combo.current(0)
        self.relay_quick_exit_switch = ttk.Checkbutton(
            option_fields,
            text="ออกเร็วหลังไม้ 2 (ปิด = รอจนตาย)",
            variable=self.relay_quick_exit_var,
        )
        self.relay_quick_exit_switch.grid(row=1, column=0, columnspan=4, sticky="w", pady=(7, 0))
        self.relic_reward_switch = ttk.Checkbutton(
            option_fields,
            text="รับรางวัล Relic อัตโนมัติ (ปิดเพื่อดองชิ้นส่วน)",
            variable=self.claim_relic_rewards_var,
        )
        self.relic_reward_switch.grid(row=2, column=0, columnspan=4, sticky="w", pady=(7, 0))
        self.humanize_switch = ttk.Checkbutton(
            option_fields,
            text="🧍 โหมดเหมือนคนเล่น (สุ่มจังหวะ + พักเป็นช่วง — ไม่การันตีไม่โดนแบน)",
            variable=self.humanize_var,
        )
        self.humanize_switch.grid(row=3, column=0, columnspan=4, sticky="w", pady=(7, 0))

        statistics = make_card(2)
        statistics_header = add_header(
            statistics,
            "▦",
            "สถิติรอบปัจจุบัน",
            "รีเซ็ตอัตโนมัติทุกครั้งที่กด Start Bot",
        )
        ttk.Label(statistics_header, textvariable=self.session_elapsed_var, style="Count.TLabel").pack(side="right")

        statistics_tabs = ttk.Notebook(statistics, style="Stats.TNotebook")
        statistics_tabs.pack(fill="x", padx=15, pady=(0, 11))
        overview_tab = tk.Frame(statistics_tabs, bg="#ffffff")
        boxes_tab = tk.Frame(statistics_tabs, bg="#ffffff")
        statistics_tabs.add(overview_tab, text="ภาพรวม")
        statistics_tabs.add(boxes_tab, text="สถิติกล่อง")
        ttk.Label(
            overview_tab,
            textvariable=self.session_stats_var,
            style="TLabel",
            font=("Segoe UI Semibold", 11),
        ).pack(fill="x", padx=3, pady=10)

        box_variables = (
            ("ไม้", self.box_wood_total_var, self.box_wood_average_var, "#916640"),
            ("เงิน", self.box_silver_total_var, self.box_silver_average_var, "#65788e"),
            ("ทอง", self.box_gold_total_var, self.box_gold_average_var, "#b57b08"),
            ("รุ้ง", self.box_rainbow_total_var, self.box_rainbow_average_var, "#8956c6"),
            ("รวม", self.box_total_var, self.box_total_average_var, "#6551d7"),
        )
        box_row = tk.Frame(boxes_tab, bg="#ffffff")
        box_row.pack(fill="x", pady=(6, 1))
        for column, (title, total_var, average_var, color) in enumerate(box_variables):
            box_row.columnconfigure(column, weight=1, uniform="box_stats")
            tile = tk.Frame(box_row, bg="#f7f8fc", padx=5, pady=4)
            tile.grid(row=0, column=column, sticky="nsew", padx=2)
            tk.Label(
                tile,
                text=title,
                bg="#f7f8fc",
                fg="#777c90",
                font=("Segoe UI Semibold", 8),
            ).pack()
            tk.Label(
                tile,
                textvariable=total_var,
                bg="#f7f8fc",
                fg=color,
                font=("Segoe UI Semibold", 11),
            ).pack()
            tk.Label(
                tile,
                textvariable=average_var,
                bg="#f7f8fc",
                fg="#969bad",
                font=("Segoe UI", 7),
            ).pack()
        tk.Label(
            boxes_tab,
            textvariable=self.box_unknown_detail_var,
            bg="#ffffff",
            fg="#8b7180",
            font=("Segoe UI", 8),
        ).pack(anchor="w", padx=3, pady=(1, 5))

        log_frame = make_card(3, pady=(0, 0))
        log_header = add_header(log_frame, "≡", "Live Activity", "สถานะการทำงานล่าสุดของบอท")
        ttk.Button(log_header, text="ล้าง Log", command=self._clear_log).pack(side="right")
        self.log = scrolledtext.ScrolledText(
            log_frame,
            wrap="word",
            height=4,
            font=("Cascadia Mono", 9),
            bg="#171a2e",
            fg="#dfe2ee",
            insertbackground="#ffffff",
            selectbackground="#5749bd",
            relief="flat",
            padx=12,
            pady=9,
            state="disabled",
        )
        self.log.pack(fill="both", expand=True, padx=15, pady=(0, 13))
        self._append_log("READY  •  ตั้งค่าไอเทม แล้วทดสอบ ADB ก่อนเริ่ม\n")

    def _python_executable(self):
        executable = Path(sys.executable)
        if executable.name.lower() == "pythonw.exe":
            console_python = executable.with_name("python.exe")
            if console_python.exists():
                return str(console_python)
        return str(executable)

    def _validated_connection(self):
        ip = self.ip_var.get().strip()
        if not ip:
            raise ValueError("กรุณากรอก IP หรือชื่ออุปกรณ์")
        try:
            port = int(self.port_var.get().strip())
        except ValueError as exc:
            raise ValueError("Port ต้องเป็นตัวเลข") from exc
        if not 1 <= port <= 65535:
            raise ValueError("Port ต้องอยู่ระหว่าง 1 ถึง 65535")
        return ip, port

    def _base_command(self, mode):
        ip, port = self._validated_connection()
        if FROZEN:
            command = [sys.executable, mode]
        else:
            command = [self._python_executable(), "-u", str(BASE_DIR / "main.py"), mode]
        command.extend(["--device-ip", ip, "--device-port", str(port)])
        return command

    @staticmethod
    def _new_worker_log_path():
        filename = f"cookierun_bot_{os.getpid()}_{time.time_ns()}.log"
        return Path(tempfile.gettempdir()) / filename

    def _start_bot(self):
        if self.connection_test_running or (self.process is not None and self.process.poll() is None):
            return
        try:
            command = self._base_command("--run-bot")
        except ValueError as exc:
            messagebox.showerror("ข้อมูลไม่ถูกต้อง", str(exc), parent=self.root)
            return

        self._append_play_options(command)
        try:
            max_runs = int(self.max_runs_var.get().strip() or "0")
            if max_runs < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("จำนวนรอบไม่ถูกต้อง", "จำนวนรอบต้องเป็นเลข 0 ขึ้นไป", parent=self.root)
            return
        command.extend(["--max-runs", str(max_runs)])
        self._begin_start_preflight(command)

    def _begin_start_preflight(self, command):
        check_command = self._base_command("--check-ready")
        self._pending_start_command = command
        self.connection_test_running = True
        self._set_preflight_controls(True)
        self._set_status("กำลังตรวจความพร้อม...", "testing")
        self._set_game_stage("กำลังตรวจ ADB และหน้าเกม")
        self._append_log("\nตรวจความพร้อมก่อนเริ่มบอท...\n")
        threading.Thread(
            target=self._run_connection_test,
            args=(check_command, "start_preflight_result"),
            daemon=True,
        ).start()

    def _send_hearts(self):
        """Run the friend-heart sender as a separate, stoppable worker."""
        if self.process is not None and self.process.poll() is None:
            return
        try:
            command = self._base_command("--send-hearts")
        except ValueError as exc:
            messagebox.showerror("ข้อมูลไม่ถูกต้อง", str(exc), parent=self.root)
            return

        self._heart_sent_count = None
        self._append_log(
            "\nส่งหัวใจ: เปิดหน้า Friends แล้วเลื่อนไปจุดเริ่ม "
            "(เริ่มอันดับ 1 หากต้องการส่งครบ)\n"
        )
        self._launch_process(command, "hearts")

    def _send_mailbox_hearts(self):
        """Run the mailbox receive/send worker as a separate process."""
        if self.process is not None and self.process.poll() is None:
            return
        try:
            command = self._base_command("--mailbox-hearts")
        except ValueError as exc:
            messagebox.showerror("ข้อมูลไม่ถูกต้อง", str(exc), parent=self.root)
            return

        self._heart_sent_count = None
        self._append_log(
            "\nรับหัวใจจากกล่องจดหมาย: เปิดหน้า Friends (เห็นปุ่มกล่องจดหมาย) "
            "แล้วกดปุ่มนี้\n"
        )
        self._launch_process(command, "mailbox")

    def _start_reroll(self):
        """Run the delete -> relogin -> harvest reroll loop as a worker."""
        if self.process is not None and self.process.poll() is None:
            return
        try:
            command = self._base_command("--reroll")
        except ValueError as exc:
            messagebox.showerror("ข้อมูลไม่ถูกต้อง", str(exc), parent=self.root)
            return

        self._heart_sent_count = None
        self._append_log(
            "\nเริ่มโหมดรีโรล: บอทจะลบไอดี/ล็อกอิน Google ใหม่/สุ่มเพ็ท-สมบัติเอง "
            "จนกว่าจะได้ครบ (ต้องมีบัญชี Google ค้างในอีมูเลเตอร์) — กด STOP เพื่อหยุด\n"
        )
        self._launch_process(command, "reroll")

    def _start_add_friends(self):
        """Run the auto add-friends worker (recommended players list)."""
        if self.process is not None and self.process.poll() is None:
            return
        try:
            command = self._base_command("--add-friends")
        except ValueError as exc:
            messagebox.showerror("ข้อมูลไม่ถูกต้อง", str(exc), parent=self.root)
            return

        self._heart_sent_count = None
        self._append_log(
            "\nเพิ่มเพื่อนออโต้: บอทจะเปิดแถบเพื่อน → เพื่อนใหม่ → ส่งคำขอเป็นเพื่อน "
            "จนกว่าจะไม่มีรายชื่อให้เพิ่ม (หรือถึงลิมิตต่อวัน) — กด STOP เพื่อหยุด\n"
        )
        self._launch_process(command, "friends")

    @staticmethod
    def _is_reroll_mode(mode):
        return mode == "reroll"

    @staticmethod
    def _is_friends_mode(mode):
        return mode == "friends"

    @staticmethod
    def _hearts_activity(mode):
        """Human-readable activity name for the hearts/mailbox worker modes."""
        return "รับหัวใจจากกล่องจดหมาย" if mode == "mailbox" else "ส่งหัวใจ"

    @staticmethod
    def _is_hearts_mode(mode):
        return mode in ("hearts", "mailbox")

    def _hearts_status(self, mode, count=None):
        """Status text shown after a hearts/mailbox worker finishes."""
        if count is not None and mode == "mailbox":
            return f"รับหัวใจจากกล่องจดหมายแล้ว {count} รายการ"
        if count is not None:
            return f"ส่งหัวใจแล้ว {count} คน"
        return f"{self._hearts_activity(mode)}เสร็จแล้ว" if mode == "mailbox" else "ส่งหัวใจเสร็จแล้ว"

    def _append_play_options(self, command):
        if self.fast_start_var.get():
            command.append("--fast-start")
        if self.cookie_relay_var.get():
            command.append("--cookie-relay")
            if self.relay_quick_exit_var.get():
                command.append("--quick-exit-after-relay")
            else:
                command.append("--wait-relay-death")
        if self.use_boost_var.get():
            command.extend(["--boost-index", str(self.boost_combo.current() + 1)])
        if not self.claim_relic_rewards_var.get():
            command.append("--keep-relic-parts")
        humanize_var = getattr(self, "humanize_var", None)
        if humanize_var is not None and not humanize_var.get():
            command.append("--no-humanize")

    def _launch_process(self, command, mode):
        self._save_settings()
        creation_flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        worker_log = self._new_worker_log_path() if FROZEN else None
        if worker_log is not None:
            env["COOKIEBOT_LOG_FILE"] = str(worker_log)
        try:
            self.process = subprocess.Popen(
                command,
                cwd=APP_DIR,
                stdout=subprocess.DEVNULL if FROZEN else subprocess.PIPE,
                stderr=subprocess.DEVNULL if FROZEN else subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                creationflags=creation_flags,
                env=env,
            )
        except OSError as exc:
            activity = (
                self._hearts_activity(mode)
                if self._is_hearts_mode(mode)
                else (
                    "รีโรล"
                    if self._is_reroll_mode(mode)
                    else ("เพิ่มเพื่อนออโต้" if self._is_friends_mode(mode) else "บอท")
                )
            )
            self._append_log(f"เริ่ม{activity}ไม่สำเร็จ: {exc}\n")
            self._set_status("เริ่มไม่สำเร็จ", "error")
            return

        if self._is_hearts_mode(mode):
            activity = self._hearts_activity(mode)
            self._append_log(f"──────── เริ่ม{activity} ────────\n")
        elif self._is_reroll_mode(mode):
            self._append_log("\n──────── เริ่มโหมดรีโรล ────────\n")
        elif self._is_friends_mode(mode):
            self._append_log("\n──────── เริ่มเพิ่มเพื่อนออโต้ ────────\n")
        else:
            self._append_log("\n──────── เริ่มการทำงาน ────────\n")
        self.process_mode = mode
        if mode == "bot":
            self._begin_bot_session()
        self.stop_requested = False
        self._set_running_controls(True)
        if self._is_hearts_mode(mode):
            self._set_status(f"กำลัง{self._hearts_activity(mode)}...", "running")
        elif self._is_reroll_mode(mode):
            self._set_status("กำลังรีโรล...", "running")
        elif self._is_friends_mode(mode):
            self._set_status("กำลังเพิ่มเพื่อนออโต้...", "running")
        else:
            self._set_status("บอทกำลังทำงาน", "running")
        if worker_log is not None:
            reader = self._read_bot_log
            reader_args = (self.process, worker_log)
        else:
            reader = self._read_bot_output
            reader_args = (self.process,)
        threading.Thread(target=reader, args=reader_args, daemon=True).start()

    def _read_bot_output(self, process):
        if process.stdout is not None:
            for line in iter(process.stdout.readline, ""):
                self.events.put(("log", line))
            process.stdout.close()
        return_code = process.wait()
        self.events.put(("bot_exit", (process, return_code)))

    def _read_bot_log(self, process, log_path):
        stream = None
        try:
            while stream is None and process.poll() is None:
                try:
                    stream = log_path.open("r", encoding="utf-8", errors="replace")
                except FileNotFoundError:
                    time.sleep(0.05)
            if stream is not None:
                while True:
                    line = stream.readline()
                    if line:
                        self.events.put(("log", line))
                    elif process.poll() is None:
                        time.sleep(0.05)
                    else:
                        for remaining in stream.readlines():
                            self.events.put(("log", remaining))
                        break
        finally:
            if stream is not None:
                stream.close()
            try:
                log_path.unlink(missing_ok=True)
            except OSError:
                pass
        return_code = process.wait()
        self.events.put(("bot_exit", (process, return_code)))

    def _stop_bot(self):
        process = self.process
        if process is None or process.poll() is not None:
            return
        self.stop_requested = True
        self._set_status("กำลังหยุด...", "testing")
        self.stop_button.configure(state="disabled")
        activity = (
            self._hearts_activity(self.process_mode)
            if self._is_hearts_mode(self.process_mode)
            else (
                "รีโรล"
                if self._is_reroll_mode(self.process_mode)
                else ("เพิ่มเพื่อนออโต้" if self._is_friends_mode(self.process_mode) else "บอท")
            )
        )
        self._append_log(f"กำลังส่งคำสั่งหยุด{activity}...\n")
        threading.Thread(target=self._terminate_process, args=(process,), daemon=True).start()

    def _terminate_process(self, process):
        # PyInstaller one-file workers have a bootloader parent plus a Python
        # child. Terminating only the Popen PID leaves the child running in the
        # background, so Windows STOP must kill the complete worker tree.
        if os.name == "nt":
            try:
                result = subprocess.run(
                    ["taskkill", "/PID", str(process.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                    timeout=8,
                    check=False,
                )
                if result.returncode == 0:
                    try:
                        process.wait(timeout=2)
                    except (subprocess.TimeoutExpired, OSError):
                        pass
                    return
            except (subprocess.TimeoutExpired, OSError):
                pass

        try:
            process.terminate()
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
        except OSError:
            pass

    def _test_connection(self):
        if self.connection_test_running or (self.process is not None and self.process.poll() is None):
            return
        try:
            command = self._base_command("--check-connection")
        except ValueError as exc:
            messagebox.showerror("ข้อมูลไม่ถูกต้อง", str(exc), parent=self.root)
            return

        self.connection_test_running = True
        self.test_button.configure(state="disabled")
        self.start_button.configure(state="disabled")
        self.send_hearts_button.configure(state="disabled")
        mailbox_button = getattr(self, "mailbox_hearts_button", None)
        if mailbox_button is not None:
            mailbox_button.configure(state="disabled")
        self._set_status("กำลังทดสอบ ADB...", "testing")
        self._append_log("\nกำลังทดสอบการเชื่อมต่อ ADB...\n")
        threading.Thread(target=self._run_connection_test, args=(command,), daemon=True).start()

    def _run_connection_test(self, command, event_name="connection_result"):
        creation_flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        worker_log = self._new_worker_log_path() if FROZEN else None
        if worker_log is not None:
            env["COOKIEBOT_LOG_FILE"] = str(worker_log)
        try:
            result = subprocess.run(
                command,
                cwd=APP_DIR,
                stdout=subprocess.DEVNULL if FROZEN else subprocess.PIPE,
                stderr=subprocess.DEVNULL if FROZEN else subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                creationflags=creation_flags,
                env=env,
            )
            if worker_log is not None:
                try:
                    output = worker_log.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    output = "ไม่พบ Log จากตัวบอท\n"
                finally:
                    try:
                        worker_log.unlink(missing_ok=True)
                    except OSError:
                        pass
            else:
                output = result.stdout
            self.events.put((event_name, (result.returncode, output)))
        except subprocess.TimeoutExpired:
            if worker_log is not None:
                try:
                    worker_log.unlink(missing_ok=True)
                except OSError:
                    pass
            self.events.put((event_name, (1, "หมดเวลารอการเชื่อมต่อ (30 วินาที)\n")))
        except OSError as exc:
            if worker_log is not None:
                try:
                    worker_log.unlink(missing_ok=True)
                except OSError:
                    pass
            self.events.put((event_name, (1, f"เรียกโปรแกรมทดสอบไม่ได้: {exc}\n")))

    def _poll_events(self):
        try:
            while True:
                event, payload = self.events.get_nowait()
                if event == "log":
                    self._append_log(payload)
                    if self.process_mode == "bot":
                        self._update_game_stage_from_log(payload)
                        self._update_session_stats(payload)
                        self._update_box_stats(payload)
                    elif self._is_hearts_mode(self.process_mode):
                        heart_match = re.search(r"\[HEARTS\]\s+sent=(\d+)", payload)
                        if heart_match:
                            self._heart_sent_count = int(heart_match.group(1))
                            continue
                        mailbox_match = re.search(r"\[MAILBOX_HEARTS\]\s+processed=(\d+)", payload)
                        if mailbox_match:
                            self._heart_sent_count = int(mailbox_match.group(1))
                    elif self._is_reroll_mode(self.process_mode):
                        if "=== cycle" in payload:
                            self._set_game_stage("กำลังรีโรลไอดีใหม่")
                        elif "TARGET PET FOUND" in payload:
                            self._set_game_stage("ได้เพ็ทหลักแล้ว → กำลังสุ่มสมบัติ")
                        elif "ALL TARGETS OBTAINED" in payload or "[REROLL_SUCCESS]" in payload:
                            self._set_game_stage("รีโรลสำเร็จ — ได้ครบตามเป้า")
                        elif "login failed popup" in payload:
                            self._set_game_stage("ล็อกอินไม่ผ่าน — รอสักครู่แล้วลองใหม่")
                        elif "deleting account" in payload:
                            self._set_game_stage("ไม่ผ่านเกณฑ์ → กำลังลบไอดี")
                        elif "TARGET TREASURE FOUND" in payload:
                            self._set_game_stage("ได้สมบัติเป้าหมายแล้ว")
                    elif self._is_friends_mode(self.process_mode):
                        friends_match = re.search(r"\[ADD_FRIENDS\]\s+requested=(\d+)", payload)
                        if friends_match:
                            self._heart_sent_count = int(friends_match.group(1))
                        elif "friend request sent" in payload:
                            self._set_game_stage("กำลังส่งคำขอเป็นเพื่อน...")
                        elif "recommendation list is empty" in payload:
                            self._set_game_stage("ไม่มีรายชื่อเพื่อนใหม่ให้เพิ่มแล้ว")
                        elif "opening the Friends popup" in payload:
                            self._set_game_stage("กำลังเปิดแถบเพื่อน")
                elif event == "bot_exit":
                    process, return_code = payload
                    if process is self.process:
                        finished_mode = self.process_mode
                        hearts_mode = self._is_hearts_mode(finished_mode)
                        elapsed_text = self._finish_bot_session() if finished_mode == "bot" else None
                        self.process = None
                        self.process_mode = None
                        self._set_running_controls(False)
                        if self.stop_requested:
                            if hearts_mode:
                                status = f"หยุด{self._hearts_activity(finished_mode)}แล้ว"
                                activity = f"หยุด{self._hearts_activity(finished_mode)}แล้ว"
                            elif self._is_reroll_mode(finished_mode):
                                status = "หยุดรีโรลแล้ว"
                                activity = "รีโรลหยุดทำงานแล้ว"
                            elif self._is_friends_mode(finished_mode):
                                status = "หยุดเพิ่มเพื่อนออโต้แล้ว"
                                activity = "เพิ่มเพื่อนออโต้หยุดทำงานแล้ว"
                            else:
                                status = "หยุดแล้ว"
                                activity = "บอทหยุดทำงานแล้ว"
                            self._set_status(status, "idle")
                            if finished_mode == "bot":
                                self._set_game_stage("หยุดโดยผู้ใช้")
                            duration_note = f" • ใช้เวลา {elapsed_text}" if elapsed_text else ""
                            self._append_log(f"──────── {activity}{duration_note} ────────\n")
                        elif return_code == 0:
                            if self._is_reroll_mode(finished_mode):
                                status = "รีโรลสำเร็จ — ได้ไอดีตามเป้า"
                                status_style = "success"
                                activity = "รีโรลเสร็จแล้ว: พบไอดีตามเป้าหมาย"
                                self._set_game_stage("รีโรลสำเร็จ")
                            elif self._is_friends_mode(finished_mode):
                                count = self._heart_sent_count or 0
                                if count > 0:
                                    status = f"เพิ่มเพื่อนแล้ว {count} คน"
                                else:
                                    status = "เพิ่มเพื่อนแล้ว 0 คน (ไม่มีรายชื่อให้เพิ่ม/ถึงลิมิต)"
                                status_style = "success"
                                activity = f"เพิ่มเพื่อนออโต้เสร็จแล้ว ({count} คน)"
                                self._set_game_stage("เพิ่มเพื่อนออโต้เสร็จแล้ว")
                            elif hearts_mode and self._heart_sent_count is not None:
                                status = self._hearts_status(finished_mode, self._heart_sent_count)
                                status_style = "success"
                                activity = f"{self._hearts_activity(finished_mode)}เสร็จแล้ว"
                            elif hearts_mode:
                                status = self._hearts_status(finished_mode)
                                status_style = "success"
                                activity = f"{self._hearts_activity(finished_mode)}เสร็จแล้ว"
                            else:
                                status = "หยุดแล้ว"
                                status_style = "idle"
                                activity = "บอทหยุดทำงานแล้ว"
                            self._set_status(status, status_style)
                            if finished_mode == "bot":
                                self._set_game_stage("จบตามจำนวนรอบ")
                            duration_note = f" • ใช้เวลา {elapsed_text}" if elapsed_text else ""
                            self._append_log(f"──────── {activity}{duration_note} ────────\n")
                        else:
                            status = (
                                "ส่งหัวใจไม่สำเร็จ"
                                if finished_mode == "hearts"
                                else (
                                    "รับหัวใจไม่สำเร็จ"
                                    if finished_mode == "mailbox"
                                    else (
                                        "รีโรลหยุดด้วยข้อผิดพลาด"
                                        if self._is_reroll_mode(finished_mode)
                                        else (
                                            "เพิ่มเพื่อนออโต้หยุดด้วยข้อผิดพลาด"
                                            if self._is_friends_mode(finished_mode)
                                            else "บอทหยุดด้วยข้อผิดพลาด"
                                        )
                                    )
                                )
                            )
                            self._set_status(status, "error")
                            if finished_mode == "bot":
                                self._set_game_stage("หยุดด้วยข้อผิดพลาด — ดู Live Activity")
                            duration_note = f" • ใช้เวลา {elapsed_text}" if elapsed_text else ""
                            self._append_log(
                                f"──────── กระบวนการจบ (รหัส {return_code}){duration_note} ────────\n"
                            )
                        self.stop_requested = False
                elif event == "start_preflight_result":
                    return_code, output = payload
                    self.connection_test_running = False
                    command = self._pending_start_command
                    self._pending_start_command = None
                    self._set_running_controls(False)
                    self._append_log(output or "ไม่พบผลการตรวจความพร้อม\n")
                    if return_code == 0 and command is not None:
                        self._set_game_stage("กำลังเริ่มบอท")
                        self._launch_process(command, "bot")
                    else:
                        self._set_status("ยังไม่พร้อมเริ่ม", "error")
                        self._set_game_stage(self._preflight_failure_message(output))
                elif event == "connection_result":
                    return_code, output = payload
                    self.connection_test_running = False
                    self.test_button.configure(state="normal")
                    self.start_button.configure(state="normal")
                    self.send_hearts_button.configure(state="normal")
                    mailbox_button = getattr(self, "mailbox_hearts_button", None)
                    if mailbox_button is not None:
                        mailbox_button.configure(state="normal")
                    add_friends_button = getattr(self, "add_friends_button", None)
                    if add_friends_button is not None:
                        add_friends_button.configure(state="normal")
                    self._append_log(output)
                    if return_code == 0:
                        self._set_status("เชื่อมต่อสำเร็จ", "success")
                        self._save_settings()
                    else:
                        self._set_status("เชื่อมต่อไม่สำเร็จ", "error")
        except queue.Empty:
            pass
        if self.process_mode == "bot":
            self._update_session_elapsed()
        if self.process_mode == "bot" or getattr(self, "_pending_start_command", None) is not None:
            self._update_game_stage_elapsed()
        self.root.after(100, self._poll_events)

    def _set_running_controls(self, running):
        self.start_button.configure(state="disabled" if running else "normal")
        self.send_hearts_button.configure(state="disabled" if running else "normal")
        mailbox_button = getattr(self, "mailbox_hearts_button", None)
        if mailbox_button is not None:
            mailbox_button.configure(state="disabled" if running else "normal")
        reroll_button = getattr(self, "reroll_button", None)
        if reroll_button is not None:
            reroll_button.configure(state="disabled" if running else "normal")
        add_friends_button = getattr(self, "add_friends_button", None)
        if add_friends_button is not None:
            add_friends_button.configure(state="disabled" if running else "normal")
        self.stop_button.configure(state="normal" if running else "disabled")
        self.test_button.configure(state="disabled" if running else "normal")
        state = "disabled" if running else "normal"
        self.ip_entry.configure(state=state)
        self.port_entry.configure(state=state)
        self.max_runs_spinbox.configure(state=state)
        self._set_play_option_controls(running)

    def _set_preflight_controls(self, checking):
        state = "disabled" if checking else "normal"
        self.start_button.configure(state=state)
        self.send_hearts_button.configure(state=state)
        reroll_button = getattr(self, "reroll_button", None)
        if reroll_button is not None:
            reroll_button.configure(state=state)
        add_friends_button = getattr(self, "add_friends_button", None)
        if add_friends_button is not None:
            add_friends_button.configure(state=state)
        self.test_button.configure(state=state)
        self.stop_button.configure(state="disabled")
        self.ip_entry.configure(state=state)
        self.port_entry.configure(state=state)
        self.max_runs_spinbox.configure(state=state)
        self._set_play_option_controls(checking)

    def _set_play_option_controls(self, locked):
        self._controls_locked = locked
        state = "disabled" if locked else "normal"
        controls = [
            self.fast_start_switch,
            self.cookie_relay_switch,
            self.relay_quick_exit_switch,
            self.random_boost_switch,
            self.relic_reward_switch,
        ]
        humanize_switch = getattr(self, "humanize_switch", None)
        if humanize_switch is not None:
            controls.append(humanize_switch)
        for control in controls:
            control.configure(state=state)
        self._toggle_boost()

    @staticmethod
    def _preflight_failure_message(output):
        message = (output or "").lower()
        if "screen resolution" in message:
            return "ความละเอียดเกมต้องเป็น 1280×720"
        if "main menu" in message:
            return "กรุณากลับไปหน้า Main Menu"
        if "timeout" in message or "หมดเวลา" in message:
            return "ADB ตอบสนองช้า — ตรวจการเชื่อมต่อ"
        return "ตรวจความพร้อมไม่ผ่าน — ดู Live Activity"

    def _set_game_stage(self, description):
        self._game_stage_text = description
        self._game_stage_at = time.monotonic()
        self._game_stage_elapsed_second = None
        self._update_game_stage_elapsed()

    def _update_game_stage_elapsed(self):
        if not hasattr(self, "game_stage_var"):
            return
        started_at = getattr(self, "_game_stage_at", None)
        description = getattr(self, "_game_stage_text", "ยังไม่เริ่ม")
        if started_at is None:
            self.game_stage_var.set(f"สถานะเกม: {description}")
            return
        seconds = max(0, int(time.monotonic() - started_at))
        if seconds == getattr(self, "_game_stage_elapsed_second", None):
            return
        self._game_stage_elapsed_second = seconds
        self.game_stage_var.set(f"สถานะเกม: {description} • {self._format_run_duration(seconds)}")

    def _update_game_stage_from_log(self, line):
        stage_match = re.search(r"\[STAGE\]\s+name=([A-Z_]+)", line)
        stage_labels = {
            "MAINMENU": "หน้า Main Menu",
            "PURCHASE_ITEM": "กำลังเตรียมไอเทม",
            "GAME_START": "กำลังเล่นเกม",
            "GAME_RELAY": "กำลังใช้ Cookie Relay",
            "GAME_COMPLETE": "กำลังอ่านผลรอบ",
            "MYSTERY_BOX": "กำลังรับ Mystery Box",
            "CONGRATULATIONS": "กำลังรับรางวัล",
            "ANTI_BOT": "กำลังจัดการ Anti-Bot",
            "CONNECTION_LOST": "กำลังกู้การเชื่อมต่อ",
            "INACTIVE": "กำลังปลุกเกม",
        }
        if stage_match:
            stage = stage_match.group(1)
            self._set_game_stage(stage_labels.get(stage, f"กำลังจัดการ {stage.replace('_', ' ').title()}"))
        elif "[OCR] Reward count-up" in line:
            self._set_game_stage("กำลังอ่าน Coins และ EXP")
        elif "No known screen after repeated recovery scans" in line:
            self._set_game_stage("กำลังกู้หน้าจอที่ไม่รู้จัก")
        elif "Screen capture failed" in line:
            self._set_game_stage("ภาพจาก ADB ขัดข้อง")

    def _update_session_stats(self, line):
        match = re.search(
            r"\[STATS\]\s+attempts=(\d+)\s+completed=(\d+)\s+coins=(\d+)\s+exp=(\d+)",
            line,
        )
        if not match:
            return
        attempts, completed, coins, exp = (int(value) for value in match.groups())
        self._set_session_stats(attempts, completed, coins, exp)

        # Duration fields were added after the original STATS protocol. Keep
        # accepting older worker lines so an in-place GUI update can still run
        # with an older worker executable during troubleshooting.
        duration_match = re.search(
            r"\blast_run_seconds=(\d+(?:\.\d+)?)\s+"
            r"total_run_seconds=(\d+(?:\.\d+)?)\s+timed_runs=(\d+)",
            line,
        )
        if duration_match:
            last_seconds, total_seconds = (
                float(value) for value in duration_match.groups()[:2]
            )
            timed_runs = int(duration_match.group(3))
            self._set_run_duration_stats(last_seconds, total_seconds, timed_runs)

    @staticmethod
    def _format_session_average(total, completed):
        if completed <= 0:
            return "0"
        average = total / completed
        if average.is_integer():
            return f"{int(average):,}"
        return f"{average:,.1f}"

    def _set_session_stats(self, attempts, completed, coins, exp):
        attempts = max(0, int(attempts))
        completed = max(0, int(completed))
        coins = max(0, int(coins))
        exp = max(0, int(exp))
        average_coins = self._format_session_average(coins, completed)
        average_exp = self._format_session_average(exp, completed)

        self.session_stats_var.set(
            f"รอบ {completed}/{attempts} • Coins {coins:,} (เฉลี่ย {average_coins}) "
            f"• EXP {exp:,} (เฉลี่ย {average_exp})"
        )
        self.session_runs_var.set(f"{completed:,} / {attempts:,}")
        self.session_coins_total_var.set(f"{coins:,}")
        self.session_coins_average_var.set(f"เฉลี่ย {average_coins} / รอบ")
        self.session_exp_total_var.set(f"{exp:,}")
        self.session_exp_average_var.set(f"เฉลี่ย {average_exp} / รอบ")
        self._session_completed_runs = completed
        if hasattr(self, "_box_stats_counts"):
            self._refresh_box_stats_variables()

    @staticmethod
    def _empty_box_stats():
        return {
            "wood": 0,
            "silver": 0,
            "gold": 0,
            "rainbow": 0,
            "unknown": 0,
            "total": 0,
        }

    @staticmethod
    def _parse_box_stats_line(line):
        """Parse the BOX_STATS protocol without depending on field order."""
        match = re.search(r"\[BOX_STATS\](?P<body>[^\r\n]*)", line)
        if not match:
            return None

        allowed = ("wood", "silver", "gold", "rainbow", "unknown", "total")
        pairs = {
            key: int(value)
            for key, value in re.findall(
                r"\b(wood|silver|gold|rainbow|unknown|total)=(\d+)\b",
                match.group("body"),
            )
        }
        if any(key not in pairs for key in allowed):
            return None
        return {key: pairs[key] for key in allowed}

    def _update_box_stats(self, line):
        counts = self._parse_box_stats_line(line)
        if counts is not None:
            self._set_box_stats(**counts)

    def _set_box_stats(self, wood, silver, gold, rainbow, unknown=0, total=None):
        counts = {
            "wood": max(0, int(wood)),
            "silver": max(0, int(silver)),
            "gold": max(0, int(gold)),
            "rainbow": max(0, int(rainbow)),
            "unknown": max(0, int(unknown)),
        }
        calculated_total = sum(counts.values())
        counts["total"] = calculated_total if total is None else max(0, int(total))
        self._box_stats_counts = counts
        self._refresh_box_stats_variables()

    def _refresh_box_stats_variables(self):
        counts = self._box_stats_counts
        completed = max(0, int(getattr(self, "_session_completed_runs", 0)))
        variables = {
            "wood": (self.box_wood_total_var, self.box_wood_average_var),
            "silver": (self.box_silver_total_var, self.box_silver_average_var),
            "gold": (self.box_gold_total_var, self.box_gold_average_var),
            "rainbow": (self.box_rainbow_total_var, self.box_rainbow_average_var),
            "total": (self.box_total_var, self.box_total_average_var),
        }
        for key, (total_var, average_var) in variables.items():
            value = counts[key]
            total_var.set(f"{value:,}")
            average_var.set(
                f"เฉลี่ย {self._format_session_average(value, completed)} / รอบ"
            )

        unknown = counts["unknown"]
        if unknown:
            self.box_unknown_detail_var.set(
                f"ยังแยกประเภทไม่ได้ {unknown:,} กล่อง (รวมอยู่ในยอดรวม)"
            )
        elif counts["total"]:
            self.box_unknown_detail_var.set("แยกประเภทครบทุกกล่อง")
        else:
            self.box_unknown_detail_var.set("ยังไม่พบกล่องในรอบนี้")

    def _reset_box_stats(self):
        self._box_stats_counts = self._empty_box_stats()
        self._refresh_box_stats_variables()

    @staticmethod
    def _format_run_duration(seconds):
        """Format a stage duration compactly, including hours only as needed."""
        rounded_seconds = max(0, int(float(seconds) + 0.5))
        hours, remainder = divmod(rounded_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    def _reset_run_duration_stats(self):
        self.session_last_run_duration_var.set("--:--")
        self.session_average_run_duration_var.set("เฉลี่ย --:-- / รอบ")

    def _set_run_duration_stats(self, last_seconds, total_seconds, timed_runs):
        timed_runs = max(0, int(timed_runs))
        if timed_runs <= 0:
            self._reset_run_duration_stats()
            return

        last_text = self._format_run_duration(last_seconds)
        average_text = self._format_run_duration(
            max(0.0, float(total_seconds)) / timed_runs
        )
        self.session_last_run_duration_var.set(last_text)
        self.session_average_run_duration_var.set(
            f"เฉลี่ย {average_text} / รอบ"
        )

    @staticmethod
    def _format_session_elapsed(seconds):
        total_seconds = max(0, int(seconds))
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    def _begin_bot_session(self):
        """Reset per-session rewards and start a fresh elapsed-time clock."""
        self._set_session_stats(0, 0, 0, 0)
        self._reset_run_duration_stats()
        self._reset_box_stats()
        self._session_started_at = time.monotonic()
        self._session_last_elapsed_second = 0
        self.session_elapsed_var.set("00:00:00")
        self.session_elapsed_detail_var.set("กำลังทำงาน")

    def _update_session_elapsed(self, force=False):
        if self._session_started_at is None:
            return self.session_elapsed_var.get()
        elapsed_seconds = max(0, int(time.monotonic() - self._session_started_at))
        if force or elapsed_seconds != self._session_last_elapsed_second:
            self._session_last_elapsed_second = elapsed_seconds
            self.session_elapsed_var.set(self._format_session_elapsed(elapsed_seconds))
        return self.session_elapsed_var.get()

    def _finish_bot_session(self):
        elapsed_text = self._update_session_elapsed(force=True)
        self._session_started_at = None
        self._session_last_elapsed_second = None
        self.session_elapsed_detail_var.set("เวลารวมหลังหยุด")
        return elapsed_text

    def _set_status(self, text, state):
        colors = {
            "idle": ("#eeebf6", "#4a455b"),
            "running": ("#dcfce7", "#187444"),
            "success": ("#dcfce7", "#187444"),
            "testing": ("#fff2cf", "#9a6417"),
            "error": ("#ffe2e8", "#b12f4b"),
        }
        bg, fg = colors.get(state, colors["idle"])
        self.status_var.set(text)
        self.status_label.configure(bg=bg, fg=fg)

    def _toggle_boost(self):
        self.boost_combo.configure(
            state="readonly" if self.use_boost_var.get() and not self._controls_locked else "disabled"
        )

    _LOG_MAX_LINES = 1600

    def _append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text)
        # Keep memory flat during long sessions: drop old lines once the log
        # grows past the cap (the widget otherwise keeps every line forever).
        try:
            ending = str(self.log.index("end-1c"))
            line_count = int(ending.split(".")[0])
            if line_count > self._LOG_MAX_LINES + 200:
                self.log.delete("1.0", f"{line_count - self._LOG_MAX_LINES + 1}.0")
        except Exception:
            pass
        self.log.see("end")
        self.log.configure(state="disabled")

    def _clear_log(self):
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")

    def _load_settings(self):
        if not SETTINGS_FILE.exists():
            return
        try:
            settings = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            self.ip_var.set(str(settings.get("device_ip", DEVICE_IP)))
            self.port_var.set(str(settings.get("device_port", DEVICE_PORT)))
            self.fast_start_var.set(bool(settings.get("fast_start", False)))
            self.cookie_relay_var.set(bool(settings.get("cookie_relay", False)))
            self.relay_quick_exit_var.set(
                bool(settings.get("relay_quick_exit", False))
            )
            self.use_boost_var.set(bool(settings.get("use_boost", False)))
            self.claim_relic_rewards_var.set(
                bool(settings.get("claim_relic_rewards", True))
            )
            humanize_var = getattr(self, "humanize_var", None)
            if humanize_var is not None:
                humanize_var.set(bool(settings.get("humanize", True)))
            self.max_runs_var.set(str(settings.get("max_runs", 0)))
            boost_index = int(settings.get("boost_index", 0))
            self.boost_combo.current(max(0, min(boost_index, len(BOOST_CHOICES) - 1)))
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            self._append_log(f"อ่านค่าที่บันทึกไว้ไม่ได้: {exc}\n")

    def _save_settings(self):
        settings = {
            "device_ip": self.ip_var.get().strip(),
            "device_port": self.port_var.get().strip(),
            "fast_start": self.fast_start_var.get(),
            "cookie_relay": self.cookie_relay_var.get(),
            "relay_quick_exit": self.relay_quick_exit_var.get(),
            "use_boost": self.use_boost_var.get(),
            "claim_relic_rewards": self.claim_relic_rewards_var.get(),
            "boost_index": max(0, self.boost_combo.current()),
            "max_runs": self.max_runs_var.get().strip() or "0",
        }
        humanize_var = getattr(self, "humanize_var", None)
        if humanize_var is not None:
            settings["humanize"] = bool(humanize_var.get())
        try:
            SETTINGS_FILE.write_text(
                json.dumps(settings, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            self._append_log(f"บันทึกค่าไม่ได้: {exc}\n")

    def _on_close(self):
        running = self.process is not None and self.process.poll() is None
        running_activity = (
            f"การ{self._hearts_activity(self.process_mode)}"
            if self._is_hearts_mode(self.process_mode)
            else (
                "การรีโรล"
                if self._is_reroll_mode(self.process_mode)
                else ("การเพิ่มเพื่อนออโต้" if self._is_friends_mode(self.process_mode) else "บอท")
            )
        )
        if running and not messagebox.askyesno(
            "ปิดโปรแกรม",
            f"{running_activity}ยังทำงานอยู่ ต้องการหยุดและปิดโปรแกรมหรือไม่?",
            parent=self.root,
        ):
            return
        self._save_settings()
        if running:
            self._terminate_process(self.process)
        self.root.destroy()


def launch_gui():
    root = tk.Tk()
    CookieRunBotGUI(root)
    root.mainloop()


if __name__ == "__main__":
    launch_gui()
