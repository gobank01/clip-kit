---
name: clip-kit-setup
description: Wizard ติดตั้งชุดทำคลิปสมุดภาพ clip-kit บน Mac หรือ Windows แบบผู้ใช้แทบไม่ต้องทำอะไร — ตรวจและลงโปรแกรมที่ขาด (Homebrew/winget, Node, ffmpeg, Python, Codex CLI + ล็อกอิน ChatGPT, hyperframes + Chrome, สกิล), ขอ API key ElevenLabs + OpenRouter ครั้งเดียวแล้วทดสอบ เก็บใน .env, เลือกเสียงผู้เล่าอัตโนมัติ, ทดสอบเจนภาพด้วย gpt-image-gen. ใช้เมื่อผู้ใช้บอก "ติดตั้ง clip-kit", "ติดตั้งชุดทำคลิป", "ตรวจเครื่องทำคลิป", "ใส่ API key" หรือทำคลิปแล้วเจอ error เรื่องโปรแกรม/คีย์
---

# clip-kit-setup — wizard ติดตั้งชุดทำคลิป (Mac + Windows)

**เป้าหมาย: ผู้ใช้ไม่ต้องรู้เรื่องเทคนิคเลย** Claude ทำเองทุกอย่าง ผู้ใช้แตะแค่ 3 จุด
1. วาง API key (ขอครั้งเดียว ทั้ง 2 ตัวในข้อความเดียว)
2. กดล็อกอิน ChatGPT ในเบราว์เซอร์ที่เด้งขึ้นมา (Codex)
3. Mac: ใส่รหัสผ่านเครื่องถ้ายังไม่มี Homebrew · Windows: กด Yes ถ้ามีหน้าต่างขอสิทธิ์ตอนลงโปรแกรม

กติกา
- พูดไทย สั้น อบอุ่น ไม่ใช้ศัพท์เทคนิค ไม่โชว์ log ยาวๆ — สรุปเป็น ✓/✗ ทีละบรรทัด
- รันทุกอย่างเองด้วย Bash (Windows: Claude Code ใช้ Git Bash อยู่แล้ว คำสั่ง bash ด้านล่างใช้ได้เหมือนกัน) · คำสั่งที่โหลดนาน (fix.sh, codex login) ตั้ง timeout 600000
- อย่าถามยืนยันระหว่างทาง ทำต่อไปเลยจนจบ ยกเว้น 3 จุดข้างบน
- key: บันทึกด้วย `keys.py set` เท่านั้น ห้ามพิมพ์ key เต็ม ห้าม `cat .env` ห้ามเขียน key ลงไฟล์อื่น/memory ห้ามซื้อเครดิตแทนผู้ใช้
- K = `~/clip-kit` · **PY** = คำสั่ง Python ที่ใช้ได้: ลอง `python3 --version` ก่อน ถ้าไม่ได้ (Windows มักเป็นแบบนี้) ใช้ `python` หรือ `py` — ทุกที่ที่เขียน `$PY` ด้านล่างให้แทนด้วยคำสั่งนั้น

## 0. ดูว่าเป็นเครื่องอะไร
`uname -s` → `Darwin` = Mac · ขึ้นต้น `MINGW`/`MSYS` = Windows

## 1. โหลดชุดเครื่องมือ (ทำเงียบๆ — ไม่ต้องมี git หรือบัญชี GitHub)
- `mkdir -p ~/clip-kit && curl -fsSL https://github.com/gobank01/clip-kit/archive/refs/heads/main.tar.gz | tar -xz --strip-components=1 -C ~/clip-kit`
- รันซ้ำเพื่ออัปเดตได้ ไฟล์ `.env` ของผู้ใช้ไม่โดนทับ
- ผู้ใช้อาจไม่มีอะไรเลยในเครื่อง — ปกติ ขั้น 2 ลงให้ครบ

## 2. ลงโปรแกรม
1. `bash ~/clip-kit/setup/fix.sh` (Mac ใช้ Homebrew · Windows ใช้ winget — ลง Node, ffmpeg, Python, Pillow/numpy, Codex CLI, hyperframes + Chrome, ติดตั้งสกิล)
2. **Mac** ถ้า fix.sh บอกว่ายังไม่มี Homebrew → บอกผู้ใช้:
   "ขอให้ช่วย 1 อย่างครับ: เปิดแอป **Terminal** (กด ⌘+Space พิมพ์ Terminal) วางบรรทัดนี้แล้วกด Enter ใส่รหัสผ่านเครื่อง รอจนเสร็จ แล้วกลับมาพิมพ์ว่า เสร็จ"
   แล้วให้บรรทัด `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`
   — เสร็จแล้ว: `eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"` + เพิ่มบรรทัดเดียวกันลง `~/.zprofile` ถ้ายังไม่มี → รัน fix.sh ใหม่
   **Mac** ถ้าเด้งหน้าต่าง Command Line Tools → บอกผู้ใช้กด Install รอเสร็จ (~10 นาที) แล้วรัน fix.sh ใหม่
3. **Windows** ถ้า fix.sh บอกว่าไม่เจอ winget → บอกผู้ใช้เปิด Microsoft Store ค้นหา "App Installer" กด Install/Update แล้วพิมพ์ว่า เสร็จ
   **Windows** ถ้า fix.sh บอกให้เปิด Claude Code ใหม่ (เพราะเพิ่งลง Python/Node) → บอกผู้ใช้ "ปิดหน้าต่าง Claude Code แล้วเปิดใหม่ พิมพ์ ติดตั้ง clip-kit ต่อ" (wizard จะเริ่มต่อจากขั้น 2)
4. รัน fix.sh ซ้ำจนจบโดยไม่มี ✗

## 3. ล็อกอิน Codex (เจนภาพฟรีด้วยโควตา ChatGPT)
- `codex login status` ขึ้นว่าใช้ ChatGPT แล้ว → ข้าม
- ไม่งั้น บอกผู้ใช้ "เดี๋ยวเบราว์เซอร์จะเด้งขึ้นมา ล็อกอิน ChatGPT (บัญชี Plus ขึ้นไป) แล้วกดยืนยันนะครับ" แล้วรัน `codex login` เอง (timeout 600000)
- ถ้ารันเองไม่สำเร็จ → ให้ผู้ใช้พิมพ์ `! codex login` ในช่องแชตนี้แทน

## 4. API key — ขอครั้งเดียว
ถามผู้ใช้ข้อความเดียว (ใช้ข้อความนี้ตามตัว):
"ขั้นสุดท้ายแล้วครับ ขอ API key 2 ตัว วางมาในข้อความเดียวได้เลย

**1) ElevenLabs (ต้องมี — ใช้ทำเสียงพากย์)**
- ยังไม่มีบัญชี: สมัครที่ https://elevenlabs.io (แพ็ก Starter ขึ้นไป ถ้าอยากโคลนเสียงตัวเอง)
- เข้า https://elevenlabs.io/app/settings/api-keys → กด **Create API Key** → ตั้งชื่ออะไรก็ได้ → เปิดสิทธิ์ทั้งหมด (หรือเลือก Unrestricted) → กด Create → กดก๊อป
- หมายเหตุ: ถึงจะเชื่อม ElevenLabs กับ Claude ไว้แล้ว ก็ยังต้องใช้ key นี้ เพราะตัวทำคลิปรันเป็นโปรแกรมบนเครื่อง

**2) OpenRouter (ไม่บังคับ — สำรองเจนภาพตอนโควตา ChatGPT หมด ~฿7/คลิป)**
- เข้า https://openrouter.ai/settings/keys → กด **Create Key** → กดก๊อป (ต้องเติมเงินในบัญชีเองถึงจะใช้ได้)
- ไม่อยากใช้ พิมพ์ว่า ข้าม

key จะเก็บไว้ในเครื่องคุณเท่านั้น ผมจะไม่แสดง key เต็มบนจอ"

เมื่อได้มา (ElevenLabs มักขึ้นต้น `sk_` · OpenRouter ขึ้นต้น `sk-or-`):
```
$PY ~/clip-kit/setup/keys.py set ELEVENLABS_API_KEY '<key>'
$PY ~/clip-kit/setup/keys.py set OPENROUTER_API_KEY '<key>'   # ถ้ามี
$PY ~/clip-kit/setup/keys.py autovoice                        # เลือกเสียงผู้เล่าให้เอง
$PY ~/clip-kit/setup/keys.py test
```
- key ไหน ✗ → บอกสาเหตุสั้นๆ แล้วขอเฉพาะตัวนั้นใหม่
- autovoice เจอหลายเสียง → แสดงรายชื่อ ให้ผู้ใช้เลือก 1 เสียง แล้ว `keys.py set NARRATOR_VOICE_ID <id>`

## 5. ทดสอบจริง (ไม่ต้องถาม)
1. เจนภาพ 1 ภาพ (฿0 โควตา ChatGPT):
   `cd ~/clip-kit/factory && set -a && . <(tr -d '\r' < ../.env) && set +a && $PY studio/gen_image.py "Thai grandmother cooking in a bright modern Thai kitchen, realistic photo, vertical 9:16" --verbatim --out ~/clipkit-test.png`
   แล้วเปิดภาพให้ผู้ใช้ดู: Mac `open ~/clipkit-test.png` · Windows `start "" "$(cygpath -w ~/clipkit-test.png)"`
   - ล้มเพราะโมเดล → ดูโมเดลใน `~/.codex/config.toml` แล้ว `keys.py set CODEX_IMAGE_MODEL <โมเดลนั้น>` ลองใหม่ 1 ครั้ง · ล้มเพราะล็อกอิน → กลับไปขั้น 3
2. `$PY ~/clip-kit/setup/keys.py say` (เปิดเสียงผู้เล่าให้ฟัง ~30 ตัวอักษร)
3. `bash ~/clip-kit/setup/doctor.sh` → ข้อที่ ✗ แก้ตามคำสั่งที่บอก แล้วรันซ้ำจนผ่าน

## 6. สรุปให้ผู้ใช้ (สั้นๆ)
- ตาราง checklist ✓/✗ (ชื่อเข้าใจง่าย: โปรแกรมพื้นฐาน, เจนภาพ ChatGPT, เรนเดอร์วิดีโอ, เสียงพากย์, OpenRouter สำรอง)
- ถ้าผ่านหมด: "🎉 พร้อมแล้ว! ปิดแล้วเปิด Claude Code ใหม่ 1 ครั้ง แล้วพิมพ์ **ทำคลิปสมุดภาพ เรื่อง "กินข้าวเหนียวทุกวันอ้วนไหม"**"
- Windows: เตือนเพิ่ม 1 บรรทัด "ตอนเรนเดอร์ อย่าให้เครื่องเข้าโหมด Sleep (Settings → System → Power)"
- บอกเพิ่ม 1 บรรทัด: ตอนนี้ใช้หมอการ์ตูนตัวอย่าง อยากเปลี่ยนเป็นตัวละคร/เสียงของตัวเอง พิมพ์ "เปลี่ยนตัวละครเป็นของฉัน" ได้เลย
- ถ้ายังเหลือ: บอกว่าเหลืออะไร 1 บรรทัด + "แก้แล้วพิมพ์ ตรวจเครื่องทำคลิป ได้ตลอด"
