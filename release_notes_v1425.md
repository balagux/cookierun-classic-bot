# CookieRun Classic Bot v1.4.25

This build makes the original bot functions work with the **Thai game client** by adding Thai template alternatives (auto-matched alongside the existing English ones).

## Added

- Thai templates for: Main Menu (`เพื่อน`), pre-run booster screen (`ซื้อบูสเตอร์`), Result (`ผลการแข่งขัน`), Level Up (`อัปเลเวล`), Daily Bonus (`โบนัสประจำวัน`), Notice/News (`ประกาศ` + X button), League popup (`ได้เข้าร่วมการแข่งขันลีกแล้ว`), Congratulations (`ขอแสดงความยินดี!`), green `ตกลง` confirm button, all 11 random-boost banners, friends-panel `เพิ่มเพื่อน` button, and the empty-hearts mailbox state.
- Detection regions widened so both the original English and the Thai templates fit.

## Validation

- Live emulator checks on the Thai client: `detect_stage` recognised MAINMENU, PURCHASE_ITEM, GAME_COMPLETE, GAME_START (icon template), ENTER_LEAGUE, LEVEL_UP, DAILY_CHECKIN, NEWS and CONGRATULATIONS during real runs; negatives (shop, multi-buy dialog, friends popup, mailbox, title) return no stage.
- Full automated suite: **230 tests passed**.
- Python compile gate: passed.

## Known gaps (no Thai template yet)

- Mystery Box, Relic, Daily Treasure, League/Previous rank results, Overtake, Party Run, Too Many Treasures, Connection Lost, Inactive (Anti-Bot uses the existing layout heuristic).
- Friends/hearts: the Thai client uses an auto-send `ON` toggle in the main-menu friends panel instead of per-friend send buttons; mailbox receive/send dialogs need hearts present.

## Build artifacts

- `dist\CookieRunClassicBot.exe`
- `installer\CookieRunClassicBot-Setup.exe`

Installer ProductVersion: **1.4.25**.
