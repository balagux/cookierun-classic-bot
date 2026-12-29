# CookieRun Classic Bot v1.4.24

Reroll rule tuning.

## Changed

- Reroll pet phase budget is now **80 crystals = 4 hatches** of the 20-crystal S egg (previously 5 hatches / 100 crystals). If Tater Trader (ขนมปังเหมาเหมด) does not appear within 4 hatches the account is deleted immediately (240 crystals remain unspent).
- Treasure phase order changed: 5 free tickets → **6+1 bundle (119 crystals)** → **10% redraw on the bundle summary (108 crystals)** → first single (25) → singles (20) until broke. 119 + 108 = 227 fits the 240 crystals left after a full 4-hatch pet phase (13 left over); if the pet appears earlier, the extra crystals go to singles after the two bundles.
- Docs and guide website updated to the new rule.

## Validation

- Full automated suite: **230 tests passed**.
- Python compile gate: passed.

## Build artifacts

- Not rebuilt for this version yet.
