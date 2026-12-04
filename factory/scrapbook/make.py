#!/usr/bin/env python3
"""Scrapbook clip factory (vertical 9:16, cloned voice v4, speed 1.1).
usage: python3 scrapbook/make.py clips/<dir> [voice|build|render|all]   (default all)
spec.json: {title, images:{name:prompt}, lines:[...], long:[i], scenes:[{from, bg, gray?, items:[...]}]}
voice  → images (parallel, Flash Lite) + TTS + pack + Scribe check
build  → spec.js + index.html + sfx cues + mix + lint
render → local render (hyperframes) → mux → 720p preview + contact sheet
"""
import json, os, subprocess, sys, shutil, hashlib, time, concurrent.futures as cf
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE.parent
KIT = R.parent


def env(n):  # key from env var → <kit>/.env
    if os.environ.get(n): return os.environ[n].strip()
    f = KIT / ".env"
    for l in (f.read_text().splitlines() if f.exists() else []):
        if l.strip().startswith(n + "="): return l.split("=", 1)[1].strip().strip("'\"")
    raise SystemExit(f"ไม่พบ {n} — ใส่ใน {f} (ดู .env.example)")

EL = R / "skill/scripts/el_audio.py"
REF = R / "ref"  # sfx + desk backgrounds + default voice fx/music
MODEL = "google/gemini-3.1-flash-lite-image"
SPEED, GAP = 1.1, 0.35
NOFACE = "No text, no letters, no logos, no brand names, no signage, no visible faces. Vertical 9:16, {style}."
CHAR_DIR = KIT / "character/poses"  # ตัวละครผู้เล่า
# spec.json may override (all optional): "speed": 1.1 · "voice": {"id","model","stability","similarity"} ·
#   "image_style": "realistic photo" · "image_model": "<openrouter model>" · "char_dir": "/path/to/poses"


def exe(n):  # Windows: npx/codex เป็น .cmd ต้องหา path เต็มก่อน
    return shutil.which(str(n)) or str(n)


def sh(*a, **k):
    return subprocess.run([exe(a[0]), *a[1:]], check=True, **k)


def img(prompt, out, style="realistic photo", model=None):
    import base64, urllib.request
    # ปกติ assets.py เจนภาพด้วย ChatGPT ครบแล้ว — มาถึงตรงนี้แปลว่าภาพยังขาด
    if not os.environ.get("OPENROUTER_API_KEY"):
        raise SystemExit(f"ภาพ {out.name} ยังไม่มี — รัน studio/assets.py ใหม่ (เจนภาพผ่าน ChatGPT)")
    key = os.environ["OPENROUTER_API_KEY"]
    body = json.dumps({"model": model or MODEL, "modalities": ["image", "text"], "image_config": {"aspect_ratio": "9:16"},
                       "messages": [{"role": "user", "content": prompt + " " + NOFACE.format(style=style)}]}).encode()
    for _ in range(3):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", body,
                {"Authorization": "Bearer " + key, "content-type": "application/json"}), timeout=300).read())
            out.write_bytes(base64.b64decode(d["choices"][0]["message"]["images"][0]["image_url"]["url"].split(",", 1)[1]))
            return d.get("usage", {}).get("cost", 0)
        except Exception as e:
            print("  img retry", out.name, e, flush=True)
    raise SystemExit("image failed: " + out.name)


def timing(P):
    txt = (P / "audio/timing.js").read_text()
    return json.loads(txt[len("window.VO="):].rstrip().rstrip(";"))


def voice(P, S):
    A = P / "assets"; A.mkdir(exist_ok=True); (P / "audio").mkdir(exist_ok=True)
    for b in ("desk_wood", "desk_mat"):
        if not (A / f"{b}.png").exists(): shutil.copy(REF / f"assets/{b}.png", A)
    POSES = Path(S.get("char_dir", CHAR_DIR))
    for sc in S["scenes"]:
        for it in sc.get("items", []):
            if "sticker" in it: shutil.copy(POSES / f"{it['sticker']}.png", A / f"st_{it['sticker']}.png")
    todo = {n: p for n, p in S["images"].items() if not (A / f"{n}.png").exists()}
    with cf.ThreadPoolExecutor(8) as ex:
        cost = sum(ex.map(lambda kv: img(kv[1], A / f"{kv[0]}.png", S.get("image_style", "realistic photo"), S.get("image_model")), todo.items()))
    print(f"  images {len(todo)} new · ${cost:.3f}", flush=True)
    J = json.loads((P / "audio.json").read_text()) if (P / "audio.json").exists() else {}
    lines = [{"t": 0, "text": s} for s in S["lines"]]
    if [l["text"] for l in J.get("lines", [])] != S["lines"]:
        t = 0.3
        for l in lines: l["t"] = round(t, 2); t += len(l["text"]) / 10 + 0.8
        J = {"duration": round(t + 2, 1), "speed": S.get("speed", SPEED), "voice": {**json.loads((REF / "audio.json").read_text())["voice"], **S.get("voice", {})}, "lines": lines}
        (P / "audio.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
    sh(sys.executable, EL, P, "voice", stdout=subprocess.DEVNULL)
    sh(sys.executable, R / "skill/scripts/pack_times.py", P, "--gap", str(GAP), "--long", ",".join(map(str, S.get("long", [0]))), "--tail", "2.4")
    sh(sys.executable, EL, P, "voice", stdout=subprocess.DEVNULL)
    key = env("ELEVENLABS_API_KEY")
    def stt(i):
        r = subprocess.run([exe("curl"), "-s", "https://api.elevenlabs.io/v1/speech-to-text", "-H", f"xi-api-key: {key}", "-F", "model_id=scribe_v1",
                            "-F", "language_code=th", "-F", f"file=@{P}/audio/vo{i}.mp3"], capture_output=True, text=True)
        try: return json.loads(r.stdout).get("text")
        except Exception: return r.stdout[:80]
    with cf.ThreadPoolExecutor(6) as ex:
        for i, t in enumerate(ex.map(stt, range(len(S["lines"])))): print(f"  stt {i}: {t}")


def cues_for(S, VO, D):
    def vo(i, w):
        L = VO[i]; k = L["chars"].index(w); return L["t"] + L["st"][k]
    cuts = [max(0, VO[sc["from"]]["t"] - 0.3) for sc in S["scenes"]]; cuts[0] = 0
    C = []
    for si, sc in enumerate(S["scenes"]):
        t0 = cuts[si]
        if si: C.append(["whoosh", t0 - 0.1, 0.25])
        for it in sc.get("items", []):
            a = it.get("at"); t = (t0 + 0.2 if a is None else t0 + a if isinstance(a, (int, float)) else vo(a[0], a[1]) + (a[2] if len(a) > 2 else 0)) - 0.1
            if "sticker" in it or "logo" in it: C.append(["pop", t, 0.22])
            elif "pol" in it: C.append(["shutter", t, 0.2])
            elif "line" in it: C.append(["tap", t, 0.18])
            elif "card" in it:
                a2 = it.get("at2"); C.append(["stamp", (vo(a2[0], a2[1]) - 0.1) if a2 else t0 + 1.2, 0.2])
            elif "badge" in it or "bub" in it: C.append(["pop", t, 0.2])
            else: C.append(["boom" if it.get("boom") else "stamp", t + 0.1, 0.2])
    C.append(["sparkle", VO[-1]["t"] + 0.3, 0.18])
    # drop near-duplicates (two hits within 0.12 s)
    C.sort(key=lambda c: c[1]); out = []
    for c in C:
        if not out or c[1] - out[-1][1] > 0.12: out.append([c[0], round(max(0, c[1]), 2), c[2]])
    return out


def build(P, S):
    J = json.loads((P / "audio.json").read_text()); VO = timing(P); D = J["duration"]; SP = S.get("speed", SPEED); RD = round(D / SP, 2)
    S2 = dict(S, duration=D, speed=SP)
    (P / "spec.js").write_text("window.SPEC=" + json.dumps(S2, ensure_ascii=False) + ";\n")
    for f in ("engine.js", "engine.css"): shutil.copy(HERE / f, P / f)
    # ponytail: fonts+gsap vendored → render works offline (mini headless Chrome lost outbound net 26 พ.ย. 69)
    shutil.copytree(HERE / "vendor", P / "vendor", dirs_exist_ok=True)
    (P / "index.html").write_text(f"""<!doctype html>
<html lang="th"><head><meta charset="utf-8" /><title>{S['title']}</title>
<link href="vendor/kanit.css" rel="stylesheet" />
<script src="vendor/gsap.min.js"></script>
<link rel="stylesheet" href="engine.css" />
<style>html,body{{margin:0;background:#2a1d14;}} #root{{position:relative;width:1080px;height:1920px;overflow:hidden;font-family:Kanit,sans-serif;background:#2a1d14;}} #stage{{position:absolute;inset:0;}}</style>
</head><body>
<div id="root" data-composition-id="main" data-width="1080" data-height="1920" data-start="0" data-duration="{RD}">
  <div id="stage"></div>{'<img id="cover" src="cover.png" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:99">' if (P / "cover.png").exists() else ""}
  <audio id="mix" src="audio.wav" data-start="0" data-duration="{RD}" data-track-index="10" data-volume="1"></audio>
</div>
<script src="audio/timing.js"></script><script src="spec.js"></script><script src="engine.js"></script>
</body></html>
""")
    O = json.loads((REF / "audio.json").read_text()); L0 = json.loads((REF / "audio/lock.json").read_text())
    J.update(sfx=O["sfx"], music=O["music"], fade_out=1.6, cues=cues_for(S, VO, D))
    lock = json.loads((P / "audio/lock.json").read_text())
    for n in O["sfx"]:
        shutil.copy(REF / f"audio/sfx_{n}.mp3", P / f"audio/sfx_{n}.mp3"); lock[f"sfx_{n}.mp3"] = L0[f"sfx_{n}.mp3"]
    (P / "audio/lock.json").write_text(json.dumps(lock, indent=1))
    (P / "audio.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
    for step in ("sfx", "music", "mix"): sh(sys.executable, EL, P, step, stdout=subprocess.DEVNULL)
    r = subprocess.run([exe("npx"), "--yes", "hyperframes@0.8.144", "lint"], cwd=P, capture_output=True, text=True)
    print("  lint:", [l for l in r.stdout.splitlines() if "error(s)" in l or "✗" in l])
    print(f"  built · {RD}s · {len(J['cues'])} cues")


def render(P, S):
    name = P.name
    out = R / "renders/scrapbook"; out.mkdir(parents=True, exist_ok=True)
    F = out / f"{name}.mp4"
    shutil.rmtree(P / "snapshots", ignore_errors=True)
    sh("npx", "--yes", "hyperframes@0.8.144", "render", "-o", str(F), cwd=P)
    sh(sys.executable, EL, P, "mux", str(F), stdout=subprocess.DEVNULL)
    O = R / "assets/outro.mp4"  # ต่อท้ายทุกคลิปเสมอ (ปิดได้ด้วย "no_outro": true ใน spec)
    if O.exists() and not S.get("no_outro"):
        T = F.with_suffix(".tmp.mp4")
        sh("ffmpeg", "-loglevel", "error", "-y", "-i", str(F), "-i", str(O), "-filter_complex",
           "[1:v]scale=1080:1920,fps=30,setsar=1[ov];[1:a]aresample=48000,aformat=channel_layouts=stereo[oa];"
           "[0:v]fps=30,setsar=1[mv];[0:a]aresample=48000,aformat=channel_layouts=stereo[ma];[mv][ma][ov][oa]concat=n=2:v=1:a=1[v][a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(T))
        T.replace(F); print("  + outro", flush=True)
    pv = out / f"{name}-preview.mp4"
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", str(F), "-vf", "scale=720:-2", "-c:v", "libx264", "-b:v", "1300k", "-maxrate", "1500k",
       "-bufsize", "3000k", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(pv))
    sh("ffmpeg", "-loglevel", "error", "-y", "-i", str(F), "-vf", "fps=1/3,scale=150:-1,tile=11x3", "-frames:v", "1", str(P / "sheet.jpg"))
    lu = subprocess.run([exe("ffmpeg"), "-i", str(F), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    sil = subprocess.run([exe("ffmpeg"), "-i", str(F), "-af", "silencedetect=n=-40dB:d=1.0", "-f", "null", "-"], capture_output=True, text=True).stderr.count("silence_start")
    I = [l.strip() for l in lu.splitlines() if l.strip().startswith("I:")][-1:]
    print(f"  rendered {F.name} · {I} · silences {sil} · preview {pv.stat().st_size // 1e6:.0f}MB")


if __name__ == "__main__":
    P = Path(sys.argv[1]).resolve(); step = sys.argv[2] if len(sys.argv) > 2 else "all"
    S = json.loads((P / "spec.json").read_text())
    if step in ("voice", "all"): voice(P, S)
    if step in ("build", "all"): build(P, S)
    if step in ("render", "all"): render(P, S)
