# CookieRun Classic Bot v1.4.22

This build adds the automated account reroll mode, the auto add-friends worker,
and memory-usage reductions across the GUI and workers.

## Added

- **Reroll mode** (`reroll.py`, `--reroll`, 🎲 Reroll button): delete account → Google re-login → onboarding (skip tutorial, random nickname, dismiss all popups) → hatch S eggs up to 80 crystals (4 pulls) for Tater Trader (ขนมปังเหมาเหมด) → if found, spend 5 free tickets, then 6+1 bundles (119, then the 108 redraw), then leftover singles (25/20) on Supreme Treasure draws until Wreath + Sour Soda are both obtained → keep on success, otherwise delete and repeat. Handles the ~60s delete-confirm countdown, avoids double egg taps, and backs off automatically when login fails.
- **Auto add-friends worker** (`auto_friends.py`, `--add-friends`, 👥 button): opens the Friends popup, switches to the "เพื่อนใหม่" tab, sends "คำขอเป็นเพื่อน" row by row (skipping players whose friend list is full), refreshes recommendations until the list is empty (daily limit) or nothing is addable, then closes the popup. Thai templates live in `templates/friends/`.
- GUI: Quick Actions rearranged to a 2×2 grid with the new "เพิ่มเพื่อนออโต้ / ADD FRIENDS" card; classic sidebar also gets the button.

## Changed

- Memory usage: single-threaded BLAS/OpenMP env defaults (worker commit charge ~259 MB → ~32 MB), OpenCV limited to one thread, GUI no longer imports OpenCV/NumPy (~81 MB → ~66 MB working set), GUI log widget trims old lines past ~1,600 lines; `main.py` imports the bot stack only for the modes that need it.

## Validation

- Full automated suite: **229 tests passed**.
- Python compile gate: passed.
- Live emulator checks: reroll delete-confirm countdown, fresh Google login + onboarding, Tater pet detection on a real result dialog (score 0.844), and the add-friends navigation/empty-list stop path.

## Build artifacts

- Not rebuilt for this version yet (run `build_exe.bat` / `build_installer.bat` to refresh `dist\CookieRunClassicBot.exe` and `installer\CookieRunClassicBot-Setup.exe`).
