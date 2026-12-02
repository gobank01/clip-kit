# วิธีใช้ / Usage Guide

สกิลนี้สร้างภาพผ่าน **Codex CLI** โดยใช้บัญชี ChatGPT ที่ล็อกอินไว้ — ไม่มี API key
ไม่คิดเงินต่อรูป ใช้ quota ChatGPT ของคุณเหมือนพิมพ์ใน Codex เอง

---

## 1. เตรียมก่อนใช้ (ทำครั้งเดียว)

ต้องมี **Codex CLI** ที่ล็อกอินบัญชี ChatGPT (Plus/Pro) ไว้แล้ว:

```bash
codex login status                    # ต้องขึ้นว่า authenticated
grep '^model' ~/.codex/config.toml    # ควรเป็นโมเดลที่มี imagegen เช่น gpt-5.5
```

> อย่าฝืนตั้งโมเดลเป็น `gpt-5` / `gpt-5-codex` — บัญชีแบบ ChatGPT login จะถูกปฏิเสธ
> ปล่อยให้ codex ใช้ค่า default ของมันเอง

---

## 2. เรียกใช้ 2 แบบ

### แบบ A — บอก Claude Code ตรงๆ (ง่ายสุด)

พิมพ์คำสั่งภาษาคนได้เลย สกิลจะเด้งเอง:

```
gen รูปถนนเยาวราชตอนกลางคืน นีออนสะท้อนพื้นเปียก ฟิล์มซีเนม่า 16:9
```

หรือเรียกชัดๆ ด้วย `/gpt-image-gen`

### แบบ B — รันสคริปต์เอง

```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py "<prompt>" --out ~/Desktop/out.png
```

---

## 3. Flags ทั้งหมด

| Flag | ค่า | ใช้ทำอะไร |
|---|---|---|
| `prompt` | ข้อความ | คำอธิบายภาพ (อาร์กิวเมนต์แรก) |
| `--prompt-file <path>` | path | อ่าน prompt จากไฟล์ (เลี่ยงปัญหา quote ตอน prompt ยาว) |
| `--out <path>` | path | ที่เซฟ PNG · ไม่ใส่ = เก็บที่ `~/.codex/generated_images/` |
| `--ref <file-หรือ-url>` | path/URL | แนบภาพอ้างอิง/mockup · ใส่ซ้ำได้หลายรูป |
| `--verbatim` | — | ใช้ prompt เป๊ะๆ ไม่ให้ codex ขยายความเอง (งานแบรนด์/CI) |
| `--timeout <วินาที>` | เลข | หมดเวลารอ (default 600) |

โดยปกติสคริปต์จะ **ขยาย prompt + ดันความละเอียดสูงสุดให้อัตโนมัติ** (เลียนแบบที่แอป
ChatGPT ทำเงียบๆ) สั่งสั้นๆ ก็ได้ภาพคมชัด — ถ้าอยากคุมเป๊ะเองค่อยใส่ `--verbatim`

---

## 4. ตัวอย่างจริง

**เร็วสุด — ให้ codex เก็บไฟล์เอง:**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  "a red panda astronaut floating in space, cinematic, photorealistic"
```

**เซฟลง path ที่ต้องการ:**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  "minimalist line-art mountain logo, single weight stroke, black on white" \
  --out ~/Desktop/mountain-logo.png
```

**สินค้าวางบน mockup (ภาพอ้างอิง local หรือ URL):**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  "place this product on a marble kitchen counter, soft morning light, lifestyle photo" \
  --ref https://example.com/my-bottle.png \
  --out ~/Desktop/product-scene.png
# ใส่ --ref ซ้ำได้หลายรูป
```

**prompt ยาวจากไฟล์:**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  --prompt-file /tmp/bento_prompt.txt --out ./thumbnail.png
```

---

## 5. เขียน prompt ให้ได้ภาพดี

ยิ่งละเอียดยิ่งตรง — ใส่ครบ 5 อย่างนี้:

1. **Subject** — อะไร/ใคร (a red panda astronaut)
2. **Medium/Style** — ภาพถ่าย / วาดมือ / 3D / isometric / watercolor / pixel-art
3. **Lighting & Mood** — soft morning light, neon, golden hour, moody
4. **Palette** — warm pastel, monochrome, dusty teal
5. **Composition/Aspect** — close-up, wide shot, 16:9, 1:1, top-down

ตัวอย่าง: `"isometric 3D illustration of a coffee shop, warm pastel palette, soft shadows, 16:9"`

---

## 6. ใช้คลัง prompt (34 หมวด)

ในโฟลเดอร์ `references/` มีตัวอย่าง prompt ระดับมือโปร 34 หมวด — เปิดดูเป็นแม่แบบได้:

```bash
open ~/.claude/skills/gpt-image-gen/references/gallery.md    # สารบัญรวม
```

หมวดที่มี เช่น: โปสเตอร์/typography, UI-UX mockup, อนิเมะ/มังงะ, data-viz, สินค้า/อาหาร,
ภาพถ่าย, สถาปัตย์/interior, pixel-art, isometric, tattoo, watercolor, งานวิจัย/figure,
brand identity, gaming HUD, ตัวอักษรจีน/หมึก ฯลฯ

วิธีใช้: เปิดหมวดที่ใกล้เคียง → ก็อป `**Prompt**` ในนั้นมาปรับ subject/สีให้เป็นงานเรา

---

## 7. ภาพเซฟที่ไหน

- ถ้าใส่ `--out` → ไฟล์ไปที่ path นั้น
- ถ้าไม่ใส่ → อยู่ที่ `~/.codex/generated_images/` (สคริปต์จะพิมพ์ path เต็มบรรทัดสุดท้าย
  ในรูปแบบ `IMAGE: <abs-path>`)

> ไม่มี seed และขนาดโมเดลเลือกเอง → ภาพไม่ reproducible ถ้าไม่ถูกใจ รันใหม่ได้เลย ถูก

---

## 8. แก้ปัญหา

| อาการ | สาเหตุ / วิธีแก้ |
|---|---|
| **exit 2** — codex missing/not logged in | รัน `codex login status` แล้ว login ใหม่ |
| **exit 3** — รันได้แต่ไม่มี PNG / timeout | โมเดลอาจไม่มี imagegen หรือ backend สะดุด → รันซ้ำ 1 รอบ; ถ้ายังไม่ได้ดู stderr ที่ codex พิมพ์ |
| ภาพไม่ตรงใจ | เพิ่มรายละเอียดใน prompt (ดูข้อ 5) หรือหยิบแม่แบบจาก gallery (ข้อ 6) |
| อยากคุม prompt เป๊ะ | ใส่ `--verbatim` |

> สกิลนี้ **ไม่ fallback ไป API ที่คิดเงินเงียบๆ** — ถ้า codex สร้างภาพไม่ได้จริง มันจะบอก
> error ตรงๆ ไม่แอบไปใช้ endpoint ที่เสียเงิน
