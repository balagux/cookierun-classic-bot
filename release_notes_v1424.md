# CookieRun Classic Bot v1.4.24

This build adds the automated account reroll mode, the auto add-friends worker, memory-usage reductions, and the tuned reroll rules.

## Added

- **Reroll mode** (`reroll.py`, `--reroll`, 🎲 Reroll button): delete account → Google re-login → onboarding (skip tutorial, random nickname, dismiss all popups) → hatch S eggs with an **80-crystal budget (4 hatches)** for Tater Trader (ขนมปังเหมาเหมด) → if found, spend 5 free treasure tickets, then the **6+1 bundle (119 crystals)** and its **10% redraw (108 crystals)** (119 + 108 = 227 fits the 240 crystals left), then leftover 25/20 singles until Wreath + Sour Soda are both obtained → keep the account on success, otherwise delete and repeat. Handles the ~60s delete-confirm countdown, avoids double egg taps, backs off automatically when login fails, and connects ADB at worker start.
- **Auto add-friends worker** (`auto_friends.py`, `--add-friends`, 👥 button): opens the Friends popup, switches to the "เพื่อนใหม่" tab, sends "คำขอเป็นเพื่อน" row by row (skipping players whose friend list is full), refreshes recommendations until the list is empty (daily limit) or nothing is addable, then closes the popup. Thai templates live in `templates/friends/`.
- GUI: Quick Actions rearranged to a 2×2 grid with the new "เพิ่มเพื่อนออโต้ / ADD FRIENDS" card; classic sidebar also gets the buttons.

## Changed

- Memory usage: single-threaded BLAS/OpenMP env defaults (worker commit charge ~259 MB → ~32 MB), OpenCV limited to one thread, GUI no longer imports OpenCV/NumPy (~81 MB → ~66 MB working set), GUI log widget trims old lines past ~1,600 lines; `main.py` imports the bot stack only for the modes that need it.
- Build: `build_exe.py` now passes `--additional-hooks-dir=build_hooks` with an override hook for the project's local `humanize.py`, fixing the PyInstaller build against the contrib `humanize` metadata hook.

## Validation

- Full automated suite: **230 tests passed**.
- Python compile gate: passed.
- Live emulator checks: fresh Google login + onboarding, 4-hatch pet phase (not found → delete with 240 crystals left), delete-confirm countdown (~60s), account re-login loop, Tater pet detection on a real result dialog (score 0.844), and the add-friends navigation/empty-list stop path.

## Build artifacts

- `dist\CookieRunClassicBot.exe` (122,302,410 bytes)
- `installer\CookieRunClassicBot-Setup.exe` (124,040,754 bytes)

SHA-256:
- `dist\CookieRunClassicBot.exe`: `C222C0701C72129819C77449566783C366D35667DED1D75976CAC3CA0C09FDEF`
- `installer\CookieRunClassicBot-Setup.exe`: `77E41406DDF1A427529DAEE587AF3F9604D75073B9B33AC4E6139B451624402F`

Installer ProductVersion: **1.4.24**.
Packaged EXE smoke test: `--check-connection` exited 0 against the live emulator; GUI launch remained alive after 10 seconds and was terminated intentionally after verification.
