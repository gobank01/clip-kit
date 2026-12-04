# clip-kit — ชุดทำคลิปสมุดภาพ 9:16 ด้วย Claude Code

ทำคลิปแนวตั้งสไตล์ "สมุดภาพ" ที่มีหมอการ์ตูนเป็นคนเล่า พิมพ์สั่งภาษาไทยใน **Claude Code** ได้เลย เช่น

> ทำคลิปสมุดภาพ เรื่อง "กินข้าวเหนียวทุกวันอ้วนไหม"

Claude จะเขียนบท → เจนภาพฉาก+ปก (ฟรี ผ่านบัญชี ChatGPT) → ทำเสียงพากย์ (ElevenLabs) → ประกอบ → เรนเดอร์เป็น mp4 ให้

## ติดตั้ง (ก๊อปวางบรรทัดเดียวใน Claude Code)

```
ติดตั้ง clip-kit ให้หน่อย: รัน mkdir -p ~/clip-kit && curl -fsSL https://github.com/gobank01/clip-kit/archive/refs/heads/main.tar.gz | tar -xz --strip-components=1 -C ~/clip-kit แล้วอ่าน ~/clip-kit/skills/clip-kit-setup/SKILL.md ทำตามทุกขั้นจนจบ
```

Claude ทำเองเกือบหมด คุณแค่ (1) วาง API key ElevenLabs + OpenRouter ครั้งเดียว (2) กดล็อกอิน ChatGPT ในเบราว์เซอร์ (3) Mac: ใส่รหัสผ่านเครื่องถ้ายังไม่มี Homebrew · Windows: กด Yes ตอนลงโปรแกรม

ต้องมี: Mac หรือ Windows 10/11 · Claude Code · บัญชี ChatGPT Plus ขึ้นไป · บัญชี ElevenLabs (มี API key) · OpenRouter ไม่บังคับ

## ในนี้มีอะไร

| โฟลเดอร์ | คืออะไร |
|---|---|
| `skills/scrapbook-clip/` | สกิลทำคลิป: สูตรบทสำหรับคนดู 50+, ท่าการ์ตูน, กับดักที่เจอแล้ว |
| `skills/clip-kit-setup/` | wizard ติดตั้ง + ตรวจเครื่อง + ใส่/ทดสอบ API key |
| `skills/gpt-image-gen/` | เจนภาพผ่าน Codex CLI ด้วยบัญชี ChatGPT (ไม่เสียเงินต่อภาพ) |
| `character/poses/` | หมอการ์ตูนตัวอย่าง (mockup กลางๆ ไม่ใช่บุคคลจริง) 9 ท่า |
| `factory/` | โรงงานทำคลิป: spec → ภาพ → เสียง → ประกอบ → เรนเดอร์ (hyperframes) |
| `setup/` | `doctor.sh` ตรวจเครื่อง · `fix.sh` ลงของที่ขาด · `keys.py` ใส่/ทดสอบ key |

## ทำให้เป็นของตัวเอง

- **ตัวละคร:** พิมพ์ใน Claude Code ว่า "เปลี่ยนตัวละครเป็นของฉัน" แล้วแนบรูปตัวละคร Claude จะเจนครบ 9 ท่าให้ (`factory/studio/pose.py`)
- **เสียง:** โคลนเสียงตัวเองใน ElevenLabs แล้ว `python3 setup/keys.py voices` เลือกเสียงนั้น
- **outro:** วางคลิปปิดท้าย 3 วิไว้ที่ `factory/assets/outro.mp4` ระบบต่อท้ายทุกคลิปให้เอง
- **บุคลิกการพูด:** เขียน `persona.md` ไว้ในโฟลเดอร์นี้ (คำลงท้าย สำนวน วิธีเรียกคนดู) สกิลจะอ่านก่อนเขียนบท

## คำสั่งที่ใช้บ่อย (จากโฟลเดอร์ `factory/`)

Windows: พิมพ์ใน Claude Code ได้เหมือนกัน (ใช้ Git Bash) ถ้า `python3` ไม่มีให้ใช้ `python`

| คำสั่ง | ทำอะไร |
|---|---|
| `python3 scrapbook/check.py clips/<id>/spec.json` | ตรวจ spec |
| `bash studio/run.sh <id> 'ฮุกบนปก [คำสีแดง]'` | ทำคลิปทั้งชุด |
| `bash scrapbook/rerender.sh <id>` | แก้ตัวหนังสือแล้วเรนเดอร์ใหม่ ไม่เสียเครดิตเสียง |
| `bash studio/queue.sh myqueue.txt` | ทำทีละหลายคลิป (บรรทัดละ `id\|ฮุก [คำแดง]`) |
| `python3 ../setup/keys.py test` | เช็ก key + เครดิตเสียงที่เหลือ |
| `bash ../setup/doctor.sh` | ตรวจเครื่องทั้งหมด |

## ค่าใช้จ่ายโดยประมาณ (ต่อคลิป)

- ภาพ 5–6 ภาพ + ปก: ฿0 (โควตา ChatGPT)
- เสียง: ~350–730 ตัวอักษร ElevenLabs + ตรวจเสียง ~50

## กติกาเนื้อหา

- ห้ามแต่งตัวเลข งานวิจัย หรือเคสที่ไม่มีจริง · เรื่องยาให้แนะนำปรึกษาแพทย์
- ไม่ขายของในเนื้อคลิป (ใส่แบรนด์ได้ใน outro)
- ไฟล์ `.env` (มี API key) ห้ามส่งให้ใคร และห้าม commit (`.gitignore` กันไว้แล้ว)

MIT License
