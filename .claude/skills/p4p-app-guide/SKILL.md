---
name: p4p-app-guide
description: คู่มือโครงสร้าง สถาปัตยกรรม และงานที่ทำทั้งหมดของเว็บแอป P4P FM (mdhum99.github.io/p4p-fm) — ใช้ก่อนแก้ index.html / Code.gs ทุกครั้ง เพื่อให้ AI agent ตัวอื่นทำงานต่อได้ทันทีโดยไม่ต้องไล่โค้ดใหม่
---

# P4P FM Web App — คู่มือสำหรับ AI agent ที่มาทำงานต่อ

เว็บแอปบันทึกคะแนน P4P ของกลุ่มงานเวชกรรมสังคม รพ.นราธิวาสราชนครินทร์
โปรเจกต์นี้คือ SPA ไฟล์เดียว + GAS bridge ไม่มี build step ไม่มี dependency

## ไฟล์และการ deploy

| ไฟล์ | บทบาท |
|---|---|
| `index.html` (~5,497 บรรทัด) | แอปทั้งหมด: HTML + CSS + JS ในไฟล์เดียว |
| `Code.gs` (524 บรรทัด) | Google Apps Script Web App — backend บนชีตกลาง |
| `README.md` | คู่มือผู้ใช้ทีม + ที่มาของแต่ละฟีเจอร์ |

- **Live**: https://mdhum99.github.io/p4p-fm/ (GitHub Pages, branch `main` root, repo `github.com/mdhum99/p4p-fm`)
- **Deploy**: แก้ไฟล์ → `git add -A && git commit && git push` → Pages build เอง ~30–60 วินาที
  ตรวจว่า build ขึ้นแล้ว: `curl -s https://mdhum99.github.io/p4p-fm/ | grep -c '<symbol id="i-'`
- **Commit message**: ภาษาไทย อธิบายสิ่งที่เปลี่ยน, ท้ายด้วย `Co-Authored-By: Claude Code <noreply@anthropic.com>`
- **ถ้า push พัง**: `git push` error `No user exists for uid 501` = Directory Services (opendirectoryd) พังชั่วคราวทั้งเครื่อง — อาการเดียวกับ `diskutil`/`security`/`dscacheutil` error และ `gh` TLS x509 · git commit ยังใช้ได้ปกติ · **วิธี push ต่อได้เลย** ด้วยสคริปต์ `scripts/push_via_paramiko.py` ในโฟลเดอร์นี้ (SSH ผ่าน paramiko ซึ่งไม่เรียก getpwuid; ใช้ `python3 scripts/push_via_paramiko.py refs/heads/main:refs/heads/main` — แพ็กข้างบนด้วย `git pack-objects --stdout --revs` แล้วส่งผ่าน side-band-64k, **ห้ามส่ง flush 0000 ก่อนอ่านโฆษณาเสร็จ** ไม่งั้น GitHub ปิด session เงียบ ๆ) · ถ้าสคริปต์หาย ทำตามแพตเทิร์นในไฟล์ใหม่ได้ · หมายเหตุ: Pages ซ่อนไฟล์ใน dot-directory (`.claude/…` คืน 404 บนเว็บ) แต่ไฟล์เก็บปลอดภัยใน repo · อาการพังแบบนี้หายเมื่อ reboot (เกิด 10 ธ.ค. 2569)
- **เส้นแบ่ง deploy**: แก้ `index.html` = push ได้เลย · แก้ `Code.gs` = **ผู้ใช้ต้อง redeploy Web App ในชีตเอง** (Deploy → New version) เพราะ `.hermes` ไม่มี Apps Script scope — agent ห้ามอ้างว่า deploy GAS ให้ได้

## สถาปัตยกรรม

- **ข้อมูลผู้ใช้**: `localStorage` key `p4p_fm_app_v1` + เดือน (`p4p_fm_app_v1_<ปี>_<เดือน>`) — 1 คน 1 เดือน 1 ชุดข้อมูล, PIN อยู่ `sessionStorage` key `p4p_fm_pinsession` (ตายตามปิดแท็บ ตั้งใจ)
- **ชีตเป้าหมาย**: "P4P Family Medicine 2569" id `1GLvhWVQj174VaZXpHuOSZ3xH2N_efk69UKlrubg0WTk` — 1 คน = 1 แท็บ ต่อท้ายเดือนอัตโนมัติ `"นพ.ฮัมดี · พ.ย. 2569"`
- **GAS Web App ปัจจุบัน (v2 มี PIN auth)**: URL ในค่า `DEFAULT_GAS_URL` ที่ `index.html:3220`, ตอบ `version: "2026-12-22-rows19"` (Code.gs:30) — URL รุ่นเก่าอยู่ใน `LEGACY_GAS_URLS` (index.html:3304) และ `migrateLegacyGasUrl()` ย้ายเครื่องผู้ใช้เก่าให้อัตโนมัติ
- **Action ฝั่ง GAS**: `roster` (ชื่อ+hasPin), `set_pin`, `load`, `save` — ทุก action ส่ง `name`+`pin` ตรวจทุกครั้ง ผิด 5 ครั้งล็อก 5 นาที (CacheService)
- **กลไกกันทับข้อมูลจริง**: ตารางว่าง + แท็บมีข้อมูล + ไม่มี `force` → `OVERWRITE_PREVENTED`; `tabOwnershipError_` บังคับแท็บขึ้นต้นด้วยชื่อล็อกอิน → `NOT_YOUR_TAB`
- **Sync**: สวิตช์ Auto Sync default ON, debounce 3 วิ → `pushToSheet({auto:true})`, มี dedupe/retry/keepalive, สลับเดือน = `flushPendingAutoSync()` ส่งของเดือนเก่าก่อน

## จุดสำคัญใน index.html (บรรทัดอ้างอิง, อาจเลื่อนถ้าแก้เพิ่ม)

| อะไร | ที่ไหน |
|---|---|
| ชุดสี/token ทั้งหมด (:root light) | ~18–80 |
| CSS `.ic` ไอคอน | 1511–1533 |
| SVG sprite `<symbol>` 27 ตัว | 1823–1938 |
| `ACTIVITIES` (19 กิจกรรม id 1–19; แถวเก่า 2+3 รวมเป็นกิจกรรม 2) | 3005 |
| `CATEGORY_NAMES` A–F | 3027 |
| `CATEGORY_SUB_NAMES` A1–F3 (รวมรหัสย่อยหลายหมวด เช่น "A1/B2", "D1/D3/F3") | 3039 |
| `THAI_HOLIDAYS` 2567–2571 | 3076 |
| `STORAGE_KEY` | 3214 |
| `DEFAULT_GAS_URL` | 3220 |
| `PIN_SESSION_KEY` | 3723 |
| `downloadMatrixExcel()` | 4385 |
| `TAB_MONTH_SUFFIX_RE` | 4729 |
| `effectiveTabName()` | 4749 |
| `iconHtml(name)` | 5368 |

- กิจกรรม id = แถวในชีต 5 + id (กิจกรรม 11 → row 16, กิจกรรม 19 → row 24)
- โซนเขียนชีต: `G6:AK24` (19 แถว × 31 วัน) แต้มรวมชีตคำนวณด้วยสูตร F5 `=SUM(F6:F24)` ฝั่งชีต
- **โครงสร้าง 19 กิจกรรม (ส.ค. 2568)**: แถวเดิม 2+3 รวมเป็นกิจกรรม 2 "ออกหน่วย / ดูแลนอกสถานพยาบาล" (15 แต้ม) เดิม 4–20 เลื่อนเป็น 3–19 · เว็บมี `migrateActivityMerge19()` (activitySchema ขั้น 3) · GAS `handleSaveP4P` รับ matrix 20 แถวจากเว็บเก่าแล้วแปลงเป็น 19 ก่อนบันทึก (VERSION `2026-12-22-rows19`)
- **กับดักในไฟล์**: JS string `"</table></body></html>"` ที่ ~บรรทัด 4429 อยู่ใน `downloadMatrixExcel()` — ถ้าทำเครื่องมือแทนที่ข้อความทั้งไฟล์ (regex/replace ทั้งเอกสาร) ต้องเผื่อตำแหน่งนี้
- `setSyncBadge()` อยู่บรรทัด ~4936 รับ HTML ตรง ๆ (ไม่ escape) — ข้อความที่มาจากผู้ใช้ต้อง escape ก่อนส่ง

## กติกาเฉพาะที่พังมาแล้ว (ห้ามทำซ้ำ)

1. ห้ามเขียน label ปุ่มด้วย `textContent` ทั้งปุ่มเมื่อปุ่มมีไอคอน — ไอคอนจะหาย (แก้ด้วย span-id pattern ด้านบน)
2. แก้สี = แก้ token ใน `:root` + ทั้ง 2 บล็อก dark เสมอ สีใดนิยามเฉพาะบล็อกเดียวจะแสดงผิดธีม
3. โครงสร้างการ์ดกิจกรรม/stepper เปลี่ยนแล้วเกิด overflow มือถือได้ง่าย — หลังแก้ CSS ให้รัน probe มือถือ 390px ตรวจ `scrollWidth` ทุกแท็บ
- แท็บพิเศษในชีต: `_USERS_PIN_` (ฐาน PIN แบบ hash), "หมวดงาน FM" (mapping A–F) — ห้ามแตะจากเว็บ

## ระบบไอคอน (ปัจจุบัน, commit 8ccfb92)

- ห้ามใส่ emoji ใน UI ใหม่ — ใช้ sprite: `<svg class="ic" aria-hidden="true"><use href="#i-ชื่อ"/></svg>` หรือ JS `iconHtml("ชื่อ")`
- 27 symbol: `i-cloud-up i-cloud-down i-calendar i-check i-x i-alert i-refresh i-clock i-sparkles i-lock i-shield i-printer i-file-sheet i-copy i-user i-user-plus i-user-check i-trash i-flag i-chev-l i-chev-r i-zap i-archive i-table i-file-text i-download i-upload`
- เพิ่มไอคอนใหม่ = เพิ่ม `<symbol id="i-…">` ใน defs (viewBox 0 0 24 24, stroke currentColor, fill none) แล้วอ้างผ่าน `.ic`
- **กฎที่พังมาแล้ว**: ถ้า JS เขียน label ปุ่มที่มีไอคอน ห้ามใช้ `textContent` ทับทั้งปุ่ม — ครอบข้อความด้วย `<span id="…BtnText">` แล้วเขียนที่ span (แพตเทิร์นเดิม: `#saveProfileBtnText`, `#clearDayBtnText`, `#overwriteForceBtnText`)
- `setSyncBadge(cls, html, title, spin)` รับ **HTML** ไม่ใช่ข้อความล้วน, `spin:true` หมุนไอคอนแรก (สถานะ "รอส่ง…"/"กำลังส่ง…")

## ดีไซน์ระบบ (Warm Editorial / Anthropic)

- Light: พื้น `#FAF9F5` การ์ด `#FFF` เส้น `#E5E3DC` หลัก terracotta `#CC6B49` ปุ่มชีตเขียว sage `#2D6A4F` อันตราย `#C0392B` พร้อมสีเตือน/วันหยุด/เสาร์อาทิตย์ ดู token เต็มที่ 18–80
- Dark (`prefers-color-scheme` + `[data-theme]`): พื้น `#191816`, การ์ด `#242220`, หลัก `#E07A5F` — สีทุกตัวต้องเป็น token นิยามครบ 3 บล็อก (`:root` / `@media dark` guarded `:root:not([data-theme="light"])` / `:root[data-theme="dark"]`)
- ฟอนต์: `Lora` (serif — หัวเรื่อง/เลข KPI), `Sarabun` (UI ไทย), `JetBrains Mono` (ตัวเลขคำนวณ)
- ไอคอนใช้ `currentColor` → ไม่ต้องเพิ่ม token สีเมื่อย้ายไอคอนข้ามธีม

## การทดสอบ (ทำตามนี้ก่อน commit ทุกครั้ง)

Chrome headless บน macOS clamp ความกว้าง ≥500px — **ทดสอบจอมือถือจริงต้องผ่าน iframe** สคริปต์ตัวอย่าง `/tmp/p4p_shots/probe_icons.py` (desktop) และ `probe_mobile.py` (390px iframe) — ถ้า /tmp โดนลบ เขียนใหม่ตามแพตเทิร์น:
1. อ่าน `index.html` → ฉีด `<script>` ตรวจ DOM **ก่อน `</body>` ตัวสุดท้ายเท่านั้น** (`rfind`) — ไฟล์มีข้อความ `"</table></body></html>"` ใน JS string ของ `downloadMatrixExcel` (~4369) ถ้า replace ทั้งไฟล์จะตัด `<script>` หลักคร่อมกลาง JS = ผลตรวจเพี้ยนทั้งชุด
2. probe ต้องตรวจ: จำนวน `<use>` ที่ resolve (reference ปลายทาง open ไม่ได้ = broken), emoji ตกค้าง, `scrollWidth` ไม่เกิน `innerWidth` ทุกแท็บ (daily/matrix/stats/sync)
3. baseline ล่าสุด: desktop 1440 scrollW=1425, mobile 390 scrollW=375, ไอคอนใน DOM 32 จุด, sprite 27 symbol — ถ้าเลขเพี้ยนหลังแก้ = มี regression

## ประวัติงาน (ย่อ ตาม commit — รายละเอียดเต็มอยู่ใน git log + README.md)

- `36268fa`→`691a969` เวอร์ชันแรก + บันทึกเข้าชีตผ่าน GAS
- `fca3092`–`6ad40e7` Auto Sync (default ON), DEFAULT_GAS_URL ทีมเดียว, ปฏิทินวันหยุดราชการไทย, ชื่อแท็บต่อเดือนอัตโนมัติ
- `a70772e`–`9778912` ลงทะเบียนผู้ใช้ใหม่สร้างแท็บในชีตเลย, หัวชีต 3 แถว, พิมพ์ PDF A4 landscape, ดาวน์โหลด .xls
- `9905ccd`–`eb80333` เพิ่มกิจกรรม 17 (Consult 15 แต้ม) มี `migrateActivityInsert17()`, DM Remission 25 แต้ม
- `651454d` หัวเรื่อง "…แพทย์เวชศาสตร์ครอบครัว"
- `67989cd`–`e70809b` หมวดกิจกรรมแบบ A–F ตามกรอบราชวิทยาลัย 19/2568 + จับคู่หมวดย่อย 3 รายการ
- `141012a`–`7b0c812` กิจกรรม 11 → สั่งการตามหนังสือราชการ 5 แต้ม/ฉบับ, กิจกรรม 12 → ประชุม CUP/PCC (D2)
- `23594c2` GAS ใหม่ 20 แถว + migrate URL เก่าอัตโนมัติ
- `aa841c4` ป้ายสถานะวันนี้/ย้อนหลัง/ล่วงหน้า + ปุ่ม "กลับมาวันนี้"
- `fdc9db9`–`026bc4f` **ระบบ PIN รายคน v2** + ดึงจากชีต + ตัวกันเขียนทับ (`OVERWRITE_PREVENTED`, `NOT_YOUR_TAB`) — redeploy GAS แล้ว
- `5b69480` แก้เครื่องเก่า: `effectiveTabName()` ยึดชื่อล็อกอิน + self-heal `NOT_YOUR_TAB`
- `d241184` Responsive มือถือ (จุดหลัก: `minmax(0,1fr)`, `min-width:0`, stepper wrap, modal ปุ่ม column-reverse ≤480px)
- `d4bf201` ดีไซน์ Warm Editorial (สี/ฟอนต์/ธีมมืด)
- `8ccfb92` **ไอคอน emoji → SVG sprite 27 ตัว** (ทั้ง HTML ตายตัว, `iconHtml`, `setSyncBadge`; แก้บั๊ก `textContent` ทับไอคอนด้วย span-id pattern)
- (ยังไม่ commit ณ 22 ธ.ค. 2569) **โครงสร้าง 19 กิจกรรม**: ACTIVITIES ตามเอกสารหลักเกณฑ์ P4P (เริ่มใช้ ส.ค. 2568), `migrateActivityMerge19()` schema ขั้น 3, GAS รับ matrix 20 แถวเก่า, ชีตจริงย้ายข้อมูลแล้ว (สำรองไว้ `sheet_backup_g1ak25_20261222.json` — ไม่ commit มีข้อมูลทีม), แท็บ "หมวดงาน FM" ในชีตอัปเดตเป็น 19 รายการแล้ว — **ต้อง redeploy GAS เป็นเวอร์ชัน `2026-12-22-rows19`**

## งานค้าง/ถัดไปที่อนุญาตไว้แล้ว

- `OPTIONAL_SECRET` ใน Code.gs ยังว่าง — ใครรู้ URL /exec เขียนชีตได้ (ควรตั้ง, ต้อง redeploy GAS)
- แผนซิงก์ตารางเวร "ตาราง FM" → แอป (get_roster_duties, Duty Context Card, Roster Audit) = **ผู้ใช้สั่งพักไว้** เป็นแผน Next Version — ห้ามเริ่มเอง
- ปัญหาทราบอยู่: ทีมยังไม่ค่อยตั้ง PIN; เครื่องใหม่ควรกด "ดึงจากชีต" ก่อนแก้ข้อมูล
