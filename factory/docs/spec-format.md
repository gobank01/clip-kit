# spec.json format

```json
{"title": "ชื่อคลิป",
 "images": {"<name>": "<English prompt — people seen from behind, no text, no logos>"},
 "lines": ["บรรทัดพากย์ภาษาพูด 9–11 บรรทัด ใช้ ... เว้นจังหวะ เขียนตัวเลขเป็นคำอ่าน"],
 "long": [0, 4, 8],
 "scenes": [{"from": <line index>, "bg": "img:<name>|wood|grid|paper", "gray": false, "items": [ ... ]}],
 // optional overrides: "speed", "voice", "image_style", "image_model", "char_dir"
}
```
- ฉากเริ่มที่บรรทัด `from` และจบเมื่อฉากถัดไปเริ่ม · `long` = บรรทัดที่เว้นหายใจยาวหลังจบ
- `at: [line, "คำในบรรทัดนั้น"]` = โผล่ตอนพูดคำนั้น (ต้องมีจริง check.py ตรวจ) หรือ `at: 0.35` = วินาทีจากต้นฉาก

## items
| item | ฟิลด์ | ใช้ทำอะไร |
|---|---|---|
| `sticker` | `"costume-<name>"`, x, y, w | การ์ตูนผู้เล่า (ฉากแรก) |
| `bub` | ข้อความ, `cls:"q"` (บับเบิลคำถามใหญ่), x, y, size | คำพูด/แชท |
| `torn` | ข้อความ, `cls:"w|y|r"`, x, y, size, rot | ป้ายกระดาษฉีก (ขาว/เหลือง/แดง) |
| `big` | ข้อความหรือ "0" + `count`, `pre`, `post`, `cls:"c|ink"`, size | ตัวเลขใหญ่/นับขึ้น |
| `stamp` | ข้อความ, x, y, size, rot, `boom`, `shake` | ตราประทับแดง |
| `badge` | ข้อความสั้น, `cls:"rd|bl|yl|gr|nv"`, `d` (ขนาดวง), size | วงกลมตัวเลข |
| `logo` | `"<name>"` (assets/logo_<name>.png), w, y, `bg` | โลโก้/ภาพจริง |
| `pol` | `"<image>"`, x, y, w, h, cap, rot, from | รูปโพลารอยด์ |
| `line` | `[x1,y1,x2,y2]`, `pins:true` | เชือกแดงเชื่อม |
| `card` | `["บรรทัดเล็ก","บรรทัดใหญ่ <em>คำเน้น</em>"]`, `at2` | หน้าจบ (ฉากสุดท้าย bg paper) |
ทุก item ใส่ `punch:true` ให้กล้องกระแทก · พิกัดเฟรม 1080×1920 · ข้อความบนสุดใช้ y≈260 ล่างสุด y≈1450
