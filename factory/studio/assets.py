"""assets.py clips/<id> "<cover hook with [red words]>"  → scene images + cover.png via gpt-image-gen (ChatGPT quota, ฿0), one at a time.
Skips files that already exist, so make.py then generates nothing on OpenRouter."""
import json, os, sys, shutil, subprocess
from pathlib import Path
from PIL import Image
GEN = Path(__file__).with_name("gen_image.py"); POSES = Path(__file__).resolve().parents[2] / "character/poses"
P = Path(sys.argv[1]).resolve(); hook = sys.argv[2]; S = json.loads((P / "spec.json").read_text()); A = P / "assets"; A.mkdir(exist_ok=True)
S.setdefault("voice", {"id": "brM9iIbwDREZaWL8luun", "model": "eleven_v4", "stability": 0.3, "similarity": 0.8})
if os.environ.get("NARRATOR_VOICE_ID"): S["voice"]["id"] = os.environ["NARRATOR_VOICE_ID"]  # เสียงผู้เล่าในบัญชี ElevenLabs ของตัวเอง; S.setdefault("char_dir", str(POSES)); S.setdefault("speed", 1.15)
for sc in S["scenes"]:  # every narrator sticker talks
    for it in sc.get("items", []):
        if "sticker" in it: it.setdefault("talk", True)
if not S.get("text_scaled"):  # พี่สั่ง: ตัวหนังสือใหญ่ขึ้น 30% (big ไม่ให้ล้น ~960px)
    for sc in S["scenes"]:
        for it in sc.get("items", []):
            if any(k in it for k in ("torn", "bub", "stamp", "badge", "big")):
                base = it.get("size", 64 if "bub" in it else 60); n = int(base * 1.3)
                if "big" in it: n = min(n, int(960 / (max(len(it["big"]), 1) * 0.55)))
                if "torn" in it: n = min(n, int(1000 / (max(len(it["torn"]), 1) * 0.5)))
                it["size"] = max(n, base)
                if "d" in it: it["d"] = int(it["d"] * 1.3)
    S["text_scaled"] = 1.3
(P / "spec.json").write_text(json.dumps(S, ensure_ascii=False, indent=1))
STYLE = S.get("image_style", "realistic photo")
def gen(prompt, out, ref=None):
    tmp = out.with_suffix(".raw.png")
    cmd = [sys.executable, str(GEN), prompt, "--verbatim", "--out", str(tmp)] + (["--ref", str(ref)] if ref else [])
    for _ in range(2):
        if subprocess.run(cmd, stdout=subprocess.DEVNULL).returncode == 0 and tmp.exists(): break
    else: raise SystemExit(f"gpt-image-gen failed: {out.name} (ChatGPT quota?)")
    im = Image.open(tmp).convert("RGB"); w, h = im.size; tw = round(h * 9 / 16)  # center-crop to 9:16
    if tw < w: im = im.crop(((w - tw) // 2, 0, (w - tw) // 2 + tw, h))
    im.save(out); tmp.unlink(); print("  img", out.name, flush=True)
for n, p in S["images"].items():
    if not (A / f"{n}.png").exists():
        gen(f"{p} Set in everyday modern Thailand (Thai homes, condos, local fresh markets, Bangkok streets, Thai food), Thai/Southeast Asian people, not Western; realistic daily life, not a tourist postcard, no temples or floating markets unless the subject needs them. Eye-catching and vivid: bold colors, dramatic lighting, cinematic close angle, one clear striking subject. Vertical 9:16 portrait composition, {STYLE}. No faces visible (people only from behind or silhouettes), no readable text, no logos.", A / f"{n}.png")
if not (P / "cover.png").exists():
    import re
    pose = next((it["sticker"] for it in S["scenes"][0].get("items", []) if "sticker" in it), "costume-coat")
    red = re.findall(r"\[(.+?)\]", hook); plain = hook.replace("[", "").replace("]", "")
    gen(f"Vertical 9:16 YouTube Shorts / Reels cover, very high click-through, polished. Use the attached cartoon doctor character exactly "
        f"(same face, same white lab coat and green shirt, white sticker outline), large in the lower-left half with an expressive face. "
        f"Background setting: {next(iter(S['images'].values()))} Huge bold Thai headline in the upper-middle area: '{plain}'. "
        f"The words {', '.join(repr(r) for r in red) or 'key words'} in bright red; other words white with thick black outline; all text fully inside the frame, never cut off. "
        "Navy and yellow accent shapes behind the text, one red hand-drawn circle or arrow on the key object. Keep the bottom 15% free of text. No logos, no extra text.",
        P / "cover.png", ref=POSES / f"{pose}.png")
    out = P.parents[1] / "renders/scrapbook"; out.mkdir(parents=True, exist_ok=True); shutil.copy(P / "cover.png", out / f"{P.name}-cover.png")
print("assets done", P.name)
