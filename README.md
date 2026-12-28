# CookieRun Classic Bot

โปรแกรมช่วยจัดการรอบ CookieRun Classic บน Windows ผ่าน ADB และ OpenCV โดยเน้นเมนูที่จำเป็น:
เชื่อมต่อเกม เลือกซื้อไอเทม และสั่ง START/STOP บอทจากหน้าต่างขนาดกะทัดรัด

> เวอร์ชันปัจจุบัน: **1.4.21**
>
> โปรแกรมนี้เป็นโครงการทดลองด้าน Automation และ Computer Vision การใช้งานกับบัญชีจริง
> อาจขัดกับข้อกำหนดของเกม ผู้ใช้ต้องรับผิดชอบความเสี่ยงด้วยตนเอง
>
> 📖 **คู่มือเริ่มไอดีใหม่ / รีรอลสมบัติ / เซ็ตฟาร์มเงิน &amp; ออโต้รัน:** https://balagux.github.io/cookierun-classic-bot/

> ℹ️ **หมายเหตุ (28 ธ.ค. 2026):** ถอดฟีเจอร์แจ้งเตือน Telegram ออกแล้ว (ลบ `notifier.py`, แท็บ/ปุ่มใน GUI, การส่งสรุปในบอท และค่า `TELEGRAM_*` ใน `config.py`)

## Release 1.4.21

- เพิ่มความทนของ **ส่งหัวใจ** ต่อช่วง transition หลัง Confirm: รอ recovery ได้นานขึ้นและปิด `Message sent!` ที่โผล่ช้าระหว่าง recovery ก่อนทำรายการถัดไป
- เพิ่มความทนของ **รับ/ส่งหัวใจ Mailbox** ต่อเฟรมมืด/animation ที่กินเวลาหลายเฟรม โดยไม่รีบสรุปว่าหน้า Mailbox หาย
- แก้ **Event/Announcement ใหม่ที่ยังไม่มี template**: ถ้า Main Menu ยังถูก overlay บัง จะไม่ถือว่าปิด popup สำเร็จจากการกด X ผิดตำแหน่งครั้งแรก
- เพิ่ม regression tests สำหรับ delayed acknowledgement, slow Mailbox transition และ unknown Event overlay
- Full automated suite: **179 tests passed** และ Python compile gate ผ่าน

## Release 1.4.20

- แก้ **ส่งหัวใจหยุดเองหลังส่งไปหลายคน**: หากหน้าต่าง `Message sent!` โผล่ช้าหลังหน้า Friends สว่างกลับมาชั่วครู่ บอทจะตรวจพบและปิด Confirm ก่อนสแกนคนถัดไป
- แก้ **รับหัวใจ Mailbox จบแล้วแต่ Confirm สุดท้ายค้าง**: ใช้ตำแหน่งปุ่มจริงจากภาพและตรวจซ้ำว่าหน้าต่าง `All Lives received and sent!` ปิดแล้วจริงก่อนรายงานว่าสำเร็จ
- ปรับ fallback ของ Confirm สุดท้ายจาก `(640, 520)` เป็น `(640, 460)` ให้ตรงกับ UI เกมปัจจุบัน
- ให้ `NEWS` / `ANNOUNCEMENT` มี priority เหนือ stage ของเกมที่ยังมองเห็นอยู่ด้านหลัง popup
- หาก Main Menu ถูก overlay บัง บอทจะปิด popup ก่อนกด START แทนการรอให้ START ล้มเหลวหลายครั้ง
- Regression suite: **176 tests passed** และทดสอบส่งหัวใจบนเกมจริงพบ/กู้ delayed acknowledgement ได้สำเร็จ

## Release 1.4.19

- แก้ **รับ/ส่งหัวใจจาก Mailbox หยุดกลางคัน**: ไม่ถือว่าเสร็จจากเฟรมมืดเพียงเฟรมเดียว และ retry หลายเฟรมก่อนสรุปว่าหน้า Mailbox หาย
- รองรับกรณี Confirm ของหัวใจถัดไปขึ้นต่อทันทีโดยปุ่มเดิมไม่เคยหาย ด้วยการตรวจการเปลี่ยนแปลงของข้อมูลผู้ส่งเหนือปุ่ม Confirm
- หาก Confirm ค้างจริง จะหยุดพร้อม error + debug screenshot แทนการรายงานผลบางส่วนว่าเสร็จแล้ว
- แก้หน้า **News/Announcement ถูกตรวจผิดเป็น Anti-Bot** โดยให้ template ของ News/Announcement/Party Run มีสิทธิ์เหนือ heuristic แบบกว้างของ Anti-Bot
- ปิด News จากตำแหน่ง X ที่ตรวจจาก template จริงก่อน แล้วค่อย fallback ไปพิกัดเดิมและ popup recovery
- Regression suite: **172 passed + 12 subtests**.

## Release 1.4.18

- แก้บอทค้างที่หน้า **News / Episode Cookie Challenge** เพราะไฟล์ template `NEWS_TITLE_1.png` เดิมเสียและ OpenCV อ่านไม่ได้
- เปลี่ยน News template เป็นภาพที่อ่านได้จริงจากหน้าจอเกม 1280×720 และยืนยันว่า detector คืนค่า `NEWS` ได้
- คงระบบกดปุ่ม X ของหน้า News และ fallback ปิด popup แบบเดิมไว้ครบ
- Regression tests สำหรับ popup recovery ผ่านทั้งหมดก่อนแพ็ก release

## Release 1.4.17

- Redesigned the desktop UI as a CookieRun-inspired game-themed modern command center.
- Added bundled game artwork for navigation, action cards, Mystery Box stats, Friends and Mailbox controls.
- Replaced the main mascot and now use the same artwork for the window/taskbar icon, EXE icon, installer icon and shortcuts.
- Fixed sprite buttons overflowing their cards: buttons now resize with their containers, including Quick Actions, Run Control and Telegram actions.
- Updated PyInstaller packaging so `ui_assets` are bundled and source/packaged builds share the same visuals.
- Core bot logic and the Anti-Bot solver remain based on v1.4.16.
- Regression suite: **168 passed + 12 subtests**.

## รุ่น 1.4.16

- แก้ Anti-Bot ให้แยกคำสั่ง **jumping** กับ **sliding** จากส่วนคำสั่งใน header แทนการเดาจาก layout อย่างเดียว
- เลือกการ์ดตามท่าที่โจทย์สั่งจริง: jumping ใช้คะแนน pose ต่ำ, sliding ใช้คะแนน pose สูง
- หาก candidate แรกไม่ผ่าน จะลอง candidate อันดับถัดไปแทนการกดการ์ดใบเดิมซ้ำ 3 ครั้ง
- หากครบ 3 candidate แล้วยังไม่ผ่าน จะหยุดอย่างปลอดภัยและบันทึก screenshot สำหรับวิเคราะห์
- Automated tests: **168 passed + 12 subtests**

## รุ่น 1.4.15

- รวมฟีเจอร์จาก v1.4.14 (Telegram notifications, News popup recovery และ Mailbox Hearts) เข้ากับชุด reliability fixes
- เพิ่ม START preflight ตรวจ ADB, ความละเอียด 1280×720 และ Main Menu ก่อนเริ่ม
- ปรับ GUI/CustomTkinter, Bot Health, Quick Jump และ Start/Stop ให้ใช้งานได้ดีขึ้นในหน้าต่าง 720×500
- เพิ่ม ADB fallback สำหรับ LDPlayer 14/9 และ timeout 10 วินาทีสำหรับคำสั่ง ADB
- แก้ STOP ของ PyInstaller one-file ให้ปิดทั้ง process tree ไม่ทิ้ง worker เบื้องหลัง
- แก้ Friends/Main Menu false-positive, Mystery Box frame ซ้ำ และ Cookie Relay ใช้ซ้ำในรอบเดียว
- แก้ Daily Check-in ถูกตรวจผิดเป็น Anti-Bot พร้อม fail-safe หยุดบอทหาก Anti-Bot แก้ไม่สำเร็จหลัง 3 ครั้ง
- ผ่าน stress test เกมจริง 10 รอบ; รายละเอียด automated tests และ hashes อยู่ใน `release_notes_v1415.md`

## รุ่น 1.4.6

- กันบอทกดปุ่ม Play! ผิดจังหวะเมื่อมีหน้า Friends leaderboard ซ้อนทับบนหน้าหลักหลังจบรอบ
- เพิ่มการกด BACK เพื่อปิด overlay และกลับมาที่ Main Menu ก่อนเริ่มรอบถัดไป
- เพิ่มระบบกู้คืนอัตโนมัติ เมื่อบอทค้างหน้าจอที่ไม่รู้จัก (เช่น หน้าจดหมาย/อบคุ้กกี้) เป็นเวลานาน

## รุ่น 1.4.5

- เพิ่มแท็บ **สถิติกล่อง** แยกกล่องไม้ กล่องเงิน กล่องทอง และกล่องรุ้ง
- แสดงจำนวนรวมของแต่ละชนิด จำนวนกล่องทั้งหมด และค่าเฉลี่ยต่อรอบที่จบ
- อ่านกล่องทุกใบจากหน้ารางวัล Mystery Box ก่อนกดเปิด พร้อมป้องกันการนับหน้าต่างเดิมซ้ำ
- หากสีของกล่องไม่ชัดพอ โปรแกรมจะรวมไว้ในยอดทั้งหมดเป็น **ยังแยกประเภทไม่ได้** โดยไม่เดาชนิดผิด
- รีเซ็ตสถิติกล่องทุกครั้งที่กด START BOT และไม่เปลี่ยนค่าเมื่อใช้โหมดส่งหัวใจ

## รุ่น 1.4.4

- เพิ่มสถิติเวลาจบรอบล่าสุดและเวลาเฉลี่ยต่อรอบในหน้าโปรแกรม
- เริ่มจับเวลาตอนกด Play และหยุดทันทีเมื่อพบหน้า Result จึงไม่รวมเวลารอตัวเลขรางวัลหรือ OCR
- รอบที่หลุด กลับ Main Menu ก่อนจบ หยุดกลางคัน หรือ Connection Lost จะไม่นำมาคิดเวลาเฉลี่ย
- รองรับทั้งการรอ Cookie Relay จนตายตามปกติและโหมดออกเร็ว โดยโหมดออกเร็วจะนับเมื่อกลับ Main Menu สำเร็จแล้ว

## รุ่น 1.4.3

- เพิ่มสวิตช์ **ออกเร็วเมื่อไม้ 2 เริ่มวิ่ง** สำหรับ Cookie Relay
- เปิดสวิตช์: รอไม้ 2 ออกมาแล้วกด Pause/Quit เพื่อจบรอบเร็วเหมือนเดิม
- ปิดสวิตช์: ปล่อยไม้ 2 วิ่งจนตายเอง แล้วอ่าน Coins/EXP และรับผลรอบตามปกติ
- จำค่าที่เลือกไว้ และจะนำค่าใหม่ไปใช้เมื่อกด START BOT ครั้งถัดไป
- แก้การส่งหัวใจไม่ให้เลื่อนย้อนกลับไปอันดับ 1 แล้วเลื่อนลงซ้ำ
- เริ่มส่งจากตำแหน่งที่เปิดอยู่ เลื่อนลงทางเดียวด้วยระยะคงที่ และรอให้รายการหยุดก่อนตรวจปุ่มถัดไป

## รุ่น 1.4.2

- เพิ่มปุ่ม **ส่งหัวใจ** สำหรับไล่กดซองหัวใจสีเขียวในรายชื่อเพื่อนทีละคน
- จับภาพใหม่ทุกครั้งก่อนเลือกคนถัดไป ไม่ใช้พิกัดจากภาพเก่าซ้ำ
- รอให้พบปุ่ม Confirm จริงก่อนกด และจัดการหน้าต่างแจ้งว่าส่งสำเร็จก่อนทำรายการต่อ
- แยกการส่งหัวใจออกจาก START BOT จึงไม่ซื้อไอเทม ไม่เริ่มรอบ และไม่รีเซ็ตสถิติ Coins/EXP
- จำกัดจำนวนครั้งที่เลื่อนและรอหน้าจอ หากเปิดผิดหน้าจะหยุดพร้อมแจ้งแทนการคลิกต่อ

## รุ่น 1.4.1

- เมื่อเปลี่ยน Desired Random Boost จะเอาติ๊กตัวเก่าออกและยืนยันให้เหลือตัวใหม่เพียงตัวเดียว
- เพิ่มสวิตช์รับรางวัล Relic อัตโนมัติ ปิดได้เมื่อต้องการดองชิ้นส่วน
- ย่อหน้าต่างโปรแกรมและเหลือเฉพาะส่วนควบคุมที่จำเป็น
- นำหน้า Record, Profile Gallery และระบบเลือก Recorder ออกจาก GUI
- คงระบบซื้อ Fast Start, Cookie Relay และ Desired Random Boost
- คงปุ่ม START BOT / STOP BOT, จำนวนรอบ และสถิติ Coins/EXP
- ปรับการเริ่มเกมให้ทนต่อกรณี `com.devsisters.crg` เปิดไม่สำเร็จ โดยลองเชื่อมต่อใหม่อย่างปลอดภัย

## โปรแกรมทำอะไรได้บ้าง

- เชื่อมต่อ LDPlayer/Android ผ่าน ADB โดยไม่เปิดหน้าต่าง CMD รบกวน
- เริ่มจาก Main Menu แล้วเข้าเมนูซื้อไอเทมตามที่เลือก
- ซื้อ Fast Start และ Cookie Relay ตามเงื่อนไขในเกม
- เลือก Desired Random Boost และยืนยันตัวเลือกก่อนซื้อ
- กด Play และตรวจหน้าจอระหว่างรอบ
- กด Confirm, Result และหน้ารางวัลที่รองรับ
- รับ Mystery Box, Level Up, Daily Reward, Relic และรางวัลหลังจบเกม
- ตรวจ Anti-Bot, Connection Lost และ Inactive พร้อมพยายามกู้สถานะ
- OCR อ่าน Coins/EXP หลังค่าบนหน้า Result หยุดนับ
- สรุปจำนวนรอบ ยอดรวม ค่าเฉลี่ย เวลาจบรอบ และเวลาทำงานของ Session
- สรุป Mystery Box แยกเป็นไม้ เงิน ทอง และรุ้งในแท็บสถิติกล่อง
- ส่งหัวใจให้เพื่อนจากหน้า Friends leaderboard ทีละคนด้วยปุ่มแยก
- รับ/ส่งหัวใจจากกล่องจดหมายด้วยปุ่มแยก กด Confirm สีเขียวซ้ำจนครบทุกรายการแล้วปิดกล่องเอง
- ปิดป๊อปอัปอีเวนท์/ประกาศที่กด X ไม่โดนตำแหน่งเดิมได้เอง (ไล่กดหลายจุด + BACK + รีสตาร์ทเกม) และบันทึกภาพตอนค้างลง `debug_screens`

รุ่นนี้ไม่มีเมนู Record/Replay ใน GUI และไม่อัดหรือเล่นจังหวะ W/S ให้ ผู้ใช้ควบคุมการเล่น
หรือใช้ระบบภายนอกของ Emulator ได้เอง โดยบอทยังคงดูแลเมนู ไอเทม ผลรอบ และรางวัลตามเดิม

## ดาวน์โหลดสำหรับ Windows

ดาวน์โหลด `CookieRunClassicBot-Setup.exe` จากหน้า
[GitHub Releases](../../releases/latest) แล้วติดตั้งได้โดยไม่ต้องลง Python

ตัวติดตั้งรองรับภาษาไทย/อังกฤษ ติดตั้งแบบรายผู้ใช้ ไม่ต้องใช้สิทธิ์ Administrator และมีตัวถอนการติดตั้ง

## สิ่งที่ต้องมี

- Windows 10 หรือ Windows 11 แบบ 64-bit
- LDPlayer หรือ Android Emulator ที่เปิด ADB ได้
- ความละเอียดภายใน Emulator **1280×720 เท่านั้น**
- Android Platform Tools (ADB)

โปรแกรมค้นหา `adb.exe` ตามลำดับนี้:

1. `platform-tools\adb.exe` ที่อยู่ข้างโปรแกรม
2. `D:\platform-tools-latest-windows\platform-tools\adb.exe`
3. `D:\LDPlayer\LDPlayer14\adb.exe`
4. `C:\LDPlayer\LDPlayer14\adb.exe`
5. `D:\LDPlayer\LDPlayer9\adb.exe`
6. `C:\LDPlayer\LDPlayer9\adb.exe`
7. ADB ที่อยู่ในตัวแปร `PATH`

## เริ่มใช้งาน

1. ตั้งความละเอียดภายใน LDPlayer เป็น `1280×720`
2. เปิด ADB debugging ของ LDPlayer
3. เปิด CookieRun Classic และค้างไว้ที่ Main Menu
4. เปิด CookieRun Classic Bot
5. กรอก IP/Host และ Port เช่น `127.0.0.1:5556`
6. กด **ทดสอบ ADB** และตรวจว่ารายงานความละเอียด `1280×720`
7. เลือก Fast Start, Cookie Relay หรือ Random Boost ที่ต้องการ
8. ถ้าใช้ Cookie Relay ให้เลือกว่าจะ **ออกเร็วเมื่อไม้ 2 เริ่มวิ่ง** หรือปิดเพื่อรอจนไม้ 2 ตาย
9. เปิด **รับ Relic อัตโนมัติ** เมื่อต้องการกด Get/Claim หรือปิดเพื่อดองชิ้นส่วน
10. กำหนดจำนวนรอบ โดย `0` หมายถึงเล่นต่อเนื่อง
11. กด **START BOT** โปรแกรมจะตรวจ ADB, ความละเอียด และหน้า Main Menu ก่อนเริ่มรอบ หากไม่พร้อมจะแจ้งสาเหตุโดยไม่สั่งเริ่มเกม
12. ระหว่างทำงาน ดูขั้นตอนปัจจุบันและเวลาที่อยู่ในขั้นตอนนั้นใต้ชื่อโปรแกรม ตัวเลือกการเล่นจะถูกล็อกจนกว่าบอทจะหยุด แล้วกด **STOP BOT** เมื่อต้องการหยุด

เมื่อกด START BOT โปรแกรมจะรีเซ็ตจำนวนรอบ Coins/EXP สถิติกล่อง ค่าเฉลี่ย เวลาจบรอบ และเวลาของ Session ใหม่

## ส่งหัวใจให้เพื่อน

1. กลับมาที่ Main Menu เปิดแท็บ **Friends** และเลื่อนไปตำแหน่งที่ต้องการเริ่ม (เลื่อนไปอันดับ 1 ก่อนถ้าต้องการส่งให้ครบตั้งแต่ต้น)
2. กดปุ่ม **ส่งหัวใจ** ในแถบ RUN CONTROL
3. โปรแกรมจะเริ่มจากแถวที่มองเห็น กดทีละคน รอ Confirm และเลื่อนลงทางเดียวจนถึงท้ายรายชื่อ
4. ดูจำนวนที่ส่งสำเร็จได้จาก Live Activity และกด **STOP** ได้ตลอดเวลา

โหมดนี้ไม่ใช้ตัวเลือก Fast Start, Cookie Relay, Random Boost หรือจำนวนรอบ และไม่เปลี่ยนสถิติ
Coins/EXP ของ Session เดิม หากไม่ได้อยู่หน้า Friends โปรแกรมจะหยุดโดยไม่คลิกส่วนอื่นของเกม
การเลื่อนใช้พิกัดและระยะคงที่ ไม่มีการสุ่ม และจะรอให้รายชื่อหยุดนิ่งก่อนตรวจหรือกดแถวถัดไป

## รับ/ส่งหัวใจจากกล่องจดหมาย

1. เปิดหน้า **Friends** (เห็นปุ่มกล่องจดหมายที่มุมขวาของรายชื่อ)
2. กดปุ่ม **รับหัวใจจากกล่องจดหมาย** ในแถบ RUN CONTROL (ปุ่มสีน้ำเงิน ถัดจาก "ส่งหัวใจ")
3. บอทจะเปิดกล่องจดหมาย → เปิดแท็บ Lives → กดรับทั้งหมด แล้วไล่กด Confirm สีเขียวซ้ำ
   จนกว่าจะครบทุกรายการ จากนั้นกดปิดกล่องและกลับมาที่หน้า Friends
4. ถ้าไม่มีหัวใจให้รับในกล่อง บอทจะปิดกล่องทันทีโดยไม่กดปุ่มใดเพิ่ม

โหมดนี้ทำงานเป็นกระบวนการแยก (ไม่เริ่มรอบ ไม่ซื้อไอเทม) และปลอดภัยแบบเดียวกับ "ส่งหัวใจ":
ตรวจหน้าจอทุกครั้งก่อนกด มีขีดจำกัดรอบและกันการกดซ้ำตำแหน่งเดิม หากหน้าจอเปลี่ยนไปโดยไม่คาดคิด
บอทจะหยุดทันทีและบันทึกภาพหน้าจอลงโฟลเดอร์ `debug_screens` เพื่อใช้ปรับปรุงภายหลัง

## ป๊อปอัปอีเวนท์/ประกาศที่ปิดไม่ได้

หน้ายืนยัน/ประกาศบางแบบมีปุ่ม X อยู่คนละตำแหน่งตามขนาดหน้าต่าง เช่น
**หน้าต่าง News (ประกาศข่าว/อัปเดต)** ใช้ปุ่ม X วงกลมมุมขวาบนที่ `(1125, 55)`
ซึ่งไม่ใช่ตำแหน่งเดียวกับประกาศแบบอื่น บอทรุ่นนี้จะจำหน้า News ได้เองแล้วกด X ปิดถูกจุด
ส่วนป๊อปอัปอื่นจะไล่กดปุ่ม X หลายตำแหน่งที่เคยพบ แล้วกด BACK เป็นตัวสำรอง
หากยังปิดไม่ได้ บอทจะบันทึกภาพหน้าจอลง `debug_screens` แล้วรีสตาร์ทเกมเพื่อกลับมาทำงานต่อเอง
ไม่ต้องกดปุ่มใดด้วยมือระหว่างที่บอทค้างอยู่

## ตัวเลือกซื้อไอเทม

### Fast Start

เมื่อเปิดตัวเลือกนี้ บอทจะซื้อและใช้ Fast Start ก่อนกด Play

### Cookie Relay

บอทจะซื้อ Cookie Relay เมื่อของเหลือ `0` และใช้ Relay เมื่อไม้แรกตาย

- เปิด **ออกเร็วเมื่อไม้ 2 เริ่มวิ่ง**: รอให้หน้าผลัดหายและไม้ 2 เริ่มวิ่ง จากนั้นกด Pause, Quit และยืนยันออกทันที
- ปิด **ออกเร็วเมื่อไม้ 2 เริ่มวิ่ง**: ไม่กด Pause/Quit และรอให้ไม้ 2 ตายตามธรรมชาติ ก่อนอ่าน Coins/EXP และจัดการรางวัลหลังจบ

สวิตช์นี้มีผลเฉพาะเมื่อเปิด Cookie Relay เท่านั้น

### Desired Random Boost

รองรับตัวเลือกต่อไปนี้:

1. Double Coins
2. +15% Score Bonus
3. -15% HP Drain
4. Revive Once with 80 HP
5. 70% Crush Chance
6. +17% Base Speed
7. Gold Coin Magic
8. -30% Collision Damage
9. +20% HP from Potions
10. Magnetic Aura
11. 2 Pit Lifts

หลังเปิด Multi-Buy บอทจะเลือก Boost และตรวจยืนยันเครื่องหมายถูกซ้ำสูงสุด 3 ครั้ง
หากยืนยันตัวเลือกไม่ได้จะปิดหน้าต่างโดยไม่กดซื้อ

เมื่อเปลี่ยน Boost ใน GUI บอทจะยกเลิกเครื่องหมายถูกของตัวเลือกเดิมก่อน แล้วจึงเลือกตัวใหม่
และจะกด Multi-Buy ต่อเมื่อยืนยันได้ว่าเหลือเครื่องหมายถูกเพียงรายการเดียว

### Relic Reward

- เปิดสวิตช์: กด `Get!` และรับรางวัล Relic อัตโนมัติเหมือนเดิม
- ปิดสวิตช์: ไม่กด `Get!` และเก็บชิ้นส่วนที่ครบไว้
- หากเปิดบอทตอนหน้ารับ Relic แสดงอยู่ โหมดดองจะกดเฉพาะ `X` โดยไม่กด Claim

ค่าที่เปลี่ยนใน GUI จะมีผลเมื่อกด START BOT ครั้งถัดไป

## Coins และ EXP

OCR ทำงานภายในเครื่องด้วย RapidOCR/ONNX Runtime ไม่มีการส่งภาพไปเซิร์ฟเวอร์ภายนอก
เมื่อพบหน้า Result โปรแกรมจะรอให้ตัวเลขหยุดนับ อ่านซ้ำจนได้ค่าคงที่ แล้วจึงรวมผลเข้า Session

หน้าสรุปแสดงข้อมูลต่อไปนี้:

- จำนวนรอบที่เริ่มและจบสำเร็จ
- Coins รวมและค่าเฉลี่ยต่อรอบ
- EXP รวมและค่าเฉลี่ยต่อรอบ
- เวลาจบรอบล่าสุดและเวลาเฉลี่ยต่อรอบ โดยวัดตั้งแต่กด Play จนพบหน้า Result
- เวลาที่บอททำงานใน Session

รอบที่หลุดกลับ Main Menu ก่อนถึง Result หรือหยุดกลางคันจะไม่นำมาคิดยอดรวมหรือค่าเฉลี่ย

## สถิติ Mystery Box

เมื่อหน้ารางวัล Mystery Box แสดงหลังจบรอบ โปรแกรมจะอ่านกล่องทุกใบบนหน้าจอก่อนกดเปิด
แล้วสะสมไว้ในแท็บ **สถิติกล่อง** เป็นกล่องไม้ กล่องเงิน กล่องทอง และกล่องรุ้ง

- กล่องหลายใบในหน้ารางวัลเดียวกันจะถูกนับครบ
- หน้ารางวัลเดิมที่ค้างอยู่จะไม่ถูกนับซ้ำ
- กล่องจากรอบที่ไม่ได้เริ่มและจบด้วยบอทจะไม่ถูกรวมใน Session
- กล่องที่ระบบสีแยกไม่ได้อย่างมั่นใจจะอยู่ในยอดรวมและแสดงเป็น **ยังแยกประเภทไม่ได้**
- ค่าเฉลี่ยคำนวณจากจำนวนรอบที่จบสำเร็จ และสถิติจะรีเซ็ตเมื่อกด START BOT ครั้งใหม่

ตัวตรวจจับใช้ภาพสีของกล่องทั้ง 4 ระดับตามรูปแบบ Mystery Box ของเกม
([ข้อมูลระดับกล่อง](https://cookierun.wiki/w/Mystery_Boxes)) และทำงานบนภาพเกม 1280×720 ตามข้อกำหนดของโปรแกรม

## แก้ปัญหาเบื้องต้น

### `Failed to start com.devsisters.crg after 5 attempts`

1. ปิดโปรแกรมและ LDPlayer ให้หมด
2. เปิด LDPlayer ใหม่และรอจน Android เข้าหน้าหลัก
3. เปิด ADB debugging แล้วตรวจ Port ของ Instance
4. เปิดโปรแกรมและกด **ทดสอบ ADB** ก่อน START BOT
5. หากยังไม่สำเร็จ ให้ตรวจว่า Port ไม่ถูก Instance อื่นใช้ และลอง Restart ADB/LDPlayer

### เชื่อมต่อ ADB ไม่ได้

- ตรวจ IP/Port เช่น `127.0.0.1:5556`
- ตรวจว่า `adb.exe` อยู่ใน standalone Platform Tools, โฟลเดอร์ LDPlayer 14/9 หรืออยู่ใน `PATH`
- ตรวจ Firewall และการตั้งค่า ADB debugging ใน Emulator
- หากใช้หลาย Instance ให้เลือก Port ของหน้าต่างที่เปิดเกมอยู่

### โปรแกรมแจ้งความละเอียดไม่รองรับ

Coordinate และ Template ของเกมรองรับเฉพาะ `1280×720` การย่อหน้าต่าง GUI บนจอคอม
ไม่เปลี่ยนข้อกำหนดความละเอียดภายใน Emulator

### OCR อ่าน Coins/EXP ไม่ได้

- อย่ากด OK บนหน้า Result ก่อนตัวเลขหยุดนับ
- ตรวจว่าหน้าจอเกมเป็น 1280×720 และไม่มีหน้าต่างอื่นบัง
- ดูภาพวิเคราะห์ใน `debug_screens/`

## รันจาก Source Code

```powershell
git clone https://github.com/balagux/cookierun-classic-bot.git
cd cookierun-classic-bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

หรือดับเบิลคลิก `start_gui.bat`

## สร้าง EXE และ Installer

```powershell
pip install -r requirements-build.txt
.\build_exe.bat
.\build_installer.bat
```

ไฟล์ที่ได้:

- `dist\CookieRunClassicBot.exe`
- `installer\CookieRunClassicBot-Setup.exe`

การสร้าง Installer ต้องติดตั้ง [Inno Setup 6](https://jrsoftware.org/isinfo.php)

## โครงสร้างโปรเจกต์

```text
├── main.py                จุดเริ่มต้นโปรแกรม
├── modern_gui.py          หน้าต่างโปรแกรม
├── gui.py                 Logic ของ GUI และสถิติ Session
├── bot.py                 Game loop และการจัดการ Stage
├── actions.py             คำสั่งกดปุ่ม ซื้อของ และรับรางวัล
├── adb.py                 การเชื่อมต่อ จับภาพ และส่งอินพุตผ่าน ADB
├── detection.py           OpenCV template matching
├── result_ocr.py          OCR อ่าน Coins/EXP
├── config.py              Template, Region, Coordinate และ Timing
├── runtime_paths.py       Path สำหรับ Source/EXE
├── templates/             ภาพ Template ที่ความละเอียด 1280×720
└── tests/                 Automated tests
```

## หมายเหตุ

- UI หรือภาพในเกมเปลี่ยนอาจทำให้ต้องถ่าย Template ใหม่
- Timing อาจต่างกันตามสเปกเครื่องและอาการ Lag ของ Emulator
- โปรเจกต์ยังไม่ได้ระบุสัญญาอนุญาต (License) สำหรับการนำไปแจกจ่ายต่อ
