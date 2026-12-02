---
name: clip-kit-setup
description: Wizard ติดตั้งชุดทำคลิปสมุดภาพ clip-kit แบบผู้ใช้แทบไม่ต้องทำอะไร — ตรวจและลงโปรแกรมที่ขาด (Homebrew, Node, ffmpeg, Python, Codex CLI + ล็อกอิน ChatGPT, hyperframes + Chrome, สกิล), ขอ API key ElevenLabs + OpenRouter ครั้งเดียวแล้วทดสอบ เก็บใน .env, เลือกเสียงผู้เล่าอัตโนมัติ, ทดสอบเจนภาพด้วย gpt-image-gen. ใช้เมื่อผู้ใช้บอก "ติดตั้ง clip-kit", "ติดตั้งชุดทำคลิป", "ตรวจเครื่องทำคลิป", "ใส่ API key" หรือทำคลิปแล้วเจอ error เรื่องโปรแกรม/คีย์
---

# clip-kit-setup — wizard ติดตั้งชุดทำคลิป

**เป้าหมาย: ผู้ใช้ไม่ต้องรู้เรื่องเทคนิคเลย** Claude ทำเองทุกอย่าง ผู้ใช้แตะแค่ 3 จุด
1. วาง API key (ขอครั้งเดียว ทั้ง 2 ตัวในข้อความเดียว)
2. กดล็อกอิน ChatGPT ในเบราว์เซอร์ที่เด้งขึ้นมา (Codex)
3. ใส่รหัสผ่านเครื่อง — เฉพาะกรณีเครื่องยังไม่มี Homebrew

กติกา
- พูดไทย สั้น อบอุ่น ไม่ใช้ศัพท์เทคนิค ไม่โชว์ log ยาวๆ — สรุปเป็น ✓/✗ ทีละบรรทัด
- รันทุกอย่างเองด้วย Bash · คำสั่งที่โหลดนาน (fix.sh, codex login, brew) ตั้ง timeout 600000
- อย่าถามยืนยันระหว่างทาง ทำต่อไปเลยจนจบ ยกเว้น 3 จุดข้างบน
- key: บันทึกด้วย `keys.py set` เท่านั้น ห้ามพิมพ์ key เต็ม ห้าม `cat .env` ห้ามเขียน key ลงไฟล์อื่น/memory ห้ามซื้อเครดิตแทนผู้ใช้
- K = `~/clip-kit`

## 1. โหลดชุดเครื่องมือ (ทำเงียบๆ — ไม่ต้องมี git หรือบัญชี GitHub)
- ยังไม่มี K → `mkdir -p ~/clip-kit && curl -fsSL https://github.com/gobank01/clip-kit/archive/refs/heads/main.tar.gz | tar -xz --strip-components=1 -C ~/clip-kit`
- มีแล้ว (อัปเดต) → รันคำสั่งเดียวกันซ้ำได้ ไฟล์ `.env` ของผู้ใช้ไม่โดนทับ (ไม่อยู่ใน repo)
- ผู้ใช้อาจไม่มีอะไรเลยในเครื่อง (ไม่มี Homebrew, git, Python libs, Codex) — ปกติ ขั้น 2 ลงให้ครบ

## 2. ลงโปรแกรม
1. `bash ~/clip-kit/setup/fix.sh` (ลง node, ffmpeg, Pillow/numpy, Codex CLI, hyperframes + Chrome, ติดตั้งสกิล)
2. ถ้า fix.sh บอกว่ายังไม่มี Homebrew → บอกผู้ใช้:
   "ขอให้ช่วย 1 อย่างครับ: เปิดแอป **Terminal** (กด ⌘+Space พิมพ์ Terminal) วางบรรทัดนี้แล้วกด Enter ใส่รหัสผ่านเครื่อง รอจนเสร็จ แล้วกลับมาพิมพ์ว่า เสร็จ"
   แล้วให้บรรทัด `/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"`
   — เมื่อผู้ใช้ตอบว่าเสร็จ: `eval "$(/opt/homebrew/bin/brew shellenv 2>/dev/null || /usr/local/bin/brew shellenv)"` แล้วเพิ่มบรรทัดเดียวกันลง `~/.zprofile` ถ้ายังไม่มี จากนั้นรัน fix.sh ใหม่
3. ถ้าเครื่องเด้งหน้าต่างให้ติดตั้ง Command Line Tools → บอกผู้ใช้กด Install รอเสร็จ (~10 นาที) แล้วรัน fix.sh ใหม่
4. ไม่เจอคำสั่ง `claude` → `curl -fsSL https://claude.ai/install.sh | bash`

## 3. ล็อกอิน Codex (เจนภาพฟรีด้วยโควตา ChatGPT)
- `codex login status` ขึ้นว่าใช้ ChatGPT แล้ว → ข้าม
- ไม่งั้น บอกผู้ใช้ "เดี๋ยวเบราว์เซอร์จะเด้งขึ้นมา ล็อกอิน ChatGPT (บัญชี Plus ขึ้นไป) แล้วกดยืนยันนะครับ" แล้วรัน `codex login` เอง (timeout 600000)
- ถ้ารันเองไม่สำเร็จ → ให้ผู้ใช้พิมพ์ `! codex login` ในช่องแชตนี้แทน

## 4. API key — ขอครั้งเดียว
ถามผู้ใช้ข้อความเดียว:
"วาง API key 2 ตัวมาในข้อความเดียวได้เลยครับ
1) **ElevenLabs** (ต้องมี — ทำเสียงพากย์): elevenlabs.io → Developers/Settings → API Keys → Create → เปิดสิทธิ์ทั้งหมด → ก๊อป
2) **OpenRouter** (ถ้าไม่มีพิมพ์ ข้าม — สำรองเจนภาพตอนโควตา ChatGPT หมด): openrouter.ai/settings/keys → Create Key → ก๊อป"

เมื่อได้มา (ElevenLabs มักขึ้นต้น `sk_` · OpenRouter ขึ้นต้น `sk-or-`):
```
python3 ~/clip-kit/setup/keys.py set ELEVENLABS_API_KEY '<key>'
python3 ~/clip-kit/setup/keys.py set OPENROUTER_API_KEY '<key>'   # ถ้ามี
python3 ~/clip-kit/setup/keys.py autovoice                        # เลือกเสียงผู้เล่าให้เอง
python3 ~/clip-kit/setup/keys.py test
```
- key ไหน ✗ → บอกสาเหตุสั้นๆ แล้วขอเฉพาะตัวนั้นใหม่
- autovoice เจอหลายเสียง → แสดงรายชื่อ ให้ผู้ใช้เลือก 1 เสียง แล้ว `keys.py set NARRATOR_VOICE_ID <id>`

## 5. ทดสอบจริง (ไม่ต้องถาม)
1. เจนภาพ 1 ภาพ (฿0 โควตา ChatGPT):
   `cd ~/clip-kit/factory && set -a && . ../.env && set +a && python3 studio/gen_image.py "Thai grandmother cooking in a bright modern Thai kitchen, realistic photo, vertical 9:16" --verbatim --out /tmp/clipkit-test.png && open /tmp/clipkit-test.png`
   - ล้มเพราะโมเดล → ดูโมเดลใน `~/.codex/config.toml` แล้ว `keys.py set CODEX_IMAGE_MODEL <โมเดลนั้น>` ลองใหม่ 1 ครั้ง · ล้มเพราะล็อกอิน → กลับไปขั้น 3
2. `python3 ~/clip-kit/setup/keys.py say` (เปิดเสียงผู้เล่าให้ฟัง ~30 ตัวอักษร)
3. `bash ~/clip-kit/setup/doctor.sh` → ข้อที่ ✗ แก้ตามคำสั่งที่บอก แล้วรันซ้ำจนผ่าน

## 6. สรุปให้ผู้ใช้ (สั้นๆ)
- ตาราง checklist ✓/✗ (ชื่อเข้าใจง่าย: โปรแกรมพื้นฐาน, เจนภาพ ChatGPT, เรนเดอร์วิดีโอ, เสียงพากย์, OpenRouter สำรอง)
- ถ้าผ่านหมด: "🎉 พร้อมแล้ว! ปิดแล้วเปิด Claude Code ใหม่ 1 ครั้ง แล้วพิมพ์ **ทำคลิปสมุดภาพ เรื่อง "กินข้าวเหนียวทุกวันอ้วนไหม"**"
- บอกเพิ่ม 1 บรรทัด: ตอนนี้ใช้หมอการ์ตูนตัวอย่าง อยากเปลี่ยนเป็นตัวละคร/เสียงของตัวเอง พิมพ์ "เปลี่ยนตัวละครเป็นของฉัน" ได้เลย
- ถ้ายังเหลือ: บอกว่าเหลืออะไร 1 บรรทัด + "แก้แล้วพิมพ์ ตรวจเครื่องทำคลิป ได้ตลอด"
