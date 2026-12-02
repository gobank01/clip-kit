"""ElevenLabs soundtrack for a crayon-story project: Thai voiceover + SFX + music → mixed audio.wav

Usage:  python3 el_audio.py <project_dir> [voice|sfx|music|mix|all]   (default: all)
        python3 el_audio.py <project_dir> check        list SFX that sit on the voice or on each other (run before mix)
        python3 el_audio.py <project_dir> mux <rendered.mp4>   swap the render's audio for audio.wav (render adds ~+3 dB)
Reads   <project_dir>/audio.json  (see SKILL.md for the schema)
Writes  audio/vo{i}.mp3+json, audio/sfx_<name>.mp3, audio/music.mp3, audio/timing.js, audio.wav
Cached: each file is regenerated only when its text/prompt changes (audio/lock.json) → re-running costs nothing.
Speed:  "speed": 1.2 plays the whole clip faster. All times in audio.json stay in the authored (1×) timebase, same as
        index.html's timeline; voice gets atempo, every cue/line/dip is divided by speed, output length = duration/speed.
"""
import shutil, base64, hashlib, json, os, shlex, subprocess, sys, urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io"
REPO = Path(__file__).resolve().parents[2]          # <repo>/skill/scripts/el_audio.py → <repo>


def key():
    """ELEVENLABS_API_KEY from: env var → <repo>/.env → ~/.config/motion-story/.env → any parent templates/_shared/env/.env"""
    k = os.environ.get("ELEVENLABS_API_KEY")
    if k:
        return k.strip()
    here = [Path.cwd(), *Path.cwd().parents]
    envs = [REPO.parent / ".env", REPO / ".env", Path.home() / ".config/motion-story/.env"] + [d / "templates/_shared/env/.env" for d in here]
    for env in (e for e in envs if e.exists()):
        for line in env.read_text().splitlines():
            n, s, v = line.strip().removeprefix("export ").partition("=")
            if s and n.strip() == "ELEVENLABS_API_KEY" and v.strip():
                return shlex.split(v, comments=True)[0]
    sys.exit("ไม่พบ ELEVENLABS_API_KEY — ใส่ใน <repo>/.env (ดู .env.example) หรือ export ELEVENLABS_API_KEY=...")


def post(path, payload, timeout=180):
    r = urllib.request.Request(API + path, data=json.dumps(payload, ensure_ascii=False).encode(),
                               headers={"xi-api-key": key(), "Content-Type": "application/json"})
    try:
        return urllib.request.urlopen(r, timeout=timeout).read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs {path} → {e.code}: {e.read()[:300]!r}")


def dur(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                                capture_output=True, text=True).stdout.strip())


LIB = Path(__file__).resolve().parents[1] / "sfx-lib"   # shared SFX library (mp3 + lock.json), filled as clips pay for sounds
LIB.mkdir(exist_ok=True)


class Lock:  # file → hash of what produced it; skip regeneration when unchanged
    def __init__(self, a):
        self.p = a / "lock.json"
        self.d = json.loads(self.p.read_text()) if self.p.exists() else {}

    def fresh(self, f, spec):
        return f.exists() and self.d.get(f.name) == self.h(spec)

    def mark(self, f, spec):
        self.d[f.name] = self.h(spec)
        self.p.write_text(json.dumps(self.d, indent=1))

    h = staticmethod(lambda spec: hashlib.sha1(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12])


SAY = {k: v for k, v in json.loads((Path(__file__).parent / "say.json").read_text()).items() if k != "_"}
def say(t):  # Thai words the voice misreads (แผนก → ผะแหนก) — captions map them back in kit.js
    for k, v in SAY.items(): t = t.replace(k, v)
    return t


def voice(P, A, L):
    v = P.get("voice", {})
    vid = v.get("id", "brM9iIbwDREZaWL8luun")  # default = Anna-Thailand-Female (เสียงพื้นฐาน)
    for i, line in enumerate(P["lines"]):
        f = A / f"vo{i}.mp3"
        vs = {"stability": v.get("stability", 0.3)}
        if "similarity" in v:  # ponytail: ใส่เฉพาะเมื่อกำหนด ไม่ให้ cache ของโปรเจคเก่าแตก
            vs["similarity_boost"] = v["similarity"]
        spec = {"text": say(line["text"]), "model_id": v.get("model", "eleven_v4"), "language_code": "th",
                "voice_settings": vs}
        if L.fresh(f, [vid, spec]):
            continue
        d = json.loads(post(f"/v1/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128", spec))
        f.write_bytes(base64.b64decode(d["audio_base64"]))
        (A / f"vo{i}.json").write_text(json.dumps(d.get("normalized_alignment") or d["alignment"], ensure_ascii=False))
        L.mark(f, [vid, spec])
        print(f"  voice {i} ✓", flush=True)
    report(P, A)


def untag(ch, st):
    """Drop ElevenLabs v3 audio tags like "[excited] " from the alignment so vo()/captions only see spoken text."""
    keep, inside = [], False
    for c, t in zip(ch, st):
        if c == "[": inside = True
        if not inside and not (c == " " and (not keep or keep[-1][0] == " ")): keep.append((c, t))
        if c == "]": inside = False
    return [c for c, _ in keep], [t for _, t in keep]


def report(P, A):
    """Prints each VO line against its slot — the timeline must fit these numbers."""
    lines, out = P["lines"], []
    print("\n  #  start   dur    end   next   fit")
    for i, line in enumerate(lines):
        d = dur(A / f"vo{i}.mp3")  # at SPEED× it plays raw/S real seconds = raw seconds of authored time
        nxt = lines[i + 1]["t"] if i + 1 < len(lines) else P["duration"] - 0.3
        end = line["t"] + d
        print(f"  {i}  {line['t']:5.1f}  {d:5.2f}  {end:5.1f}  {nxt:5.1f}   {'OK' if end <= nxt - 0.15 else '⚠ OVERLAP ' + format(end - nxt, '.2f') + 's'}")
        al = json.loads((A / f"vo{i}.json").read_text())
        ch, st = untag(al["characters"], al["character_start_times_seconds"])
        out.append({"t": line["t"], "end": round(end, 3), "chars": "".join(ch), "show": line.get("show"),
                    "st": [round(x, 3) for x in st]})  # authored timebase, like index.html
    (A / "timing.js").write_text("window.VO=" + json.dumps(out, ensure_ascii=False) + ";\n")


def check(P, A):
    """Overlap report in authored time. Voice windows use the real end of speech (alignment), SFX use file length × speed.
    Rules: an SFX louder than VOICE_MAX must not touch a voice line; two SFX louder than 0.3 must not overlap > 0.15 s."""
    S, VOICE_MAX = P.get("speed", 1.0), 0.35
    voice = []
    for i, line in enumerate(P["lines"]):
        al = json.loads((A / f"vo{i}.json").read_text())
        voice.append((line["t"], line["t"] + al["character_end_times_seconds"][-1], i))
    cues = sorted((t, t + dur(A / f"sfx_{n}.mp3") * S, n, v) for n, t, v in P.get("cues", []))
    bad = 0
    for t0, t1, n, v in cues:
        for a, b, i in voice:
            if v > VOICE_MAX and t0 < b and t1 > a:
                print(f"  ⚠ VOICE  {n:<8} @{t0:6.2f} vol {v} on voice line {i} ({a:.2f}–{b:.2f}) → ≤{VOICE_MAX} or move"); bad += 1
    for j, (t0, t1, n, v) in enumerate(cues):
        for u0, u1, m, w in cues[j + 1:]:
            if u0 >= t1: break
            if v >= 0.3 and w >= 0.3 and min(t1, u1) - u0 > 0.15:
                print(f"  ⚠ CLASH  {n}@{t0:.2f} + {m}@{u0:.2f} overlap {min(t1, u1) - u0:.2f}s"); bad += 1
    print(f"  check: {len(cues)} cues · {bad} problem(s)")
    return bad


def sfx(P, A, L):
    used = {c[0] for c in P.get("cues", [])}
    for name, (prompt, secs) in P.get("sfx", {}).items():
        if name not in used:  # library entry not cued in this story → don't pay for it
            continue
        f, spec = A / f"sfx_{name}.mp3", {"text": prompt, "duration_seconds": max(0.5, secs), "prompt_influence": 0.5}
        if L.fresh(f, spec):
            continue
        lib = Lock(LIB)  # shared library: any clip that already paid for this exact sound hands it over for free
        if lib.fresh(LIB / f.name, spec):
            shutil.copy(LIB / f.name, f); L.mark(f, spec); print(f"  sfx {name} ← library", flush=True)
            continue
        f.write_bytes(post("/v1/sound-generation?output_format=mp3_44100_128", spec, 120))
        L.mark(f, spec)
        shutil.copy(f, LIB / f.name); lib.mark(LIB / f.name, spec)
        print(f"  sfx {name} ✓", flush=True)


def music(P, A, L):
    m = P.get("music")
    if not m:
        return
    if m.get("file"):  # reuse an existing track (path relative to the clip) instead of paying for a new one
        shutil.copy(Path(P["_dir"]) / m["file"], A / "music.mp3"); print("  music ← " + m["file"], flush=True)
        return
    f, spec = A / "music.mp3", {"prompt": m["prompt"], "music_length_ms": int(P["duration"] / P.get("speed", 1.0) * 1000), "model_id": "music_v1"}
    if L.fresh(f, spec):
        return
    f.write_bytes(post("/v1/music?output_format=mp3_44100_128", spec, 600))
    L.mark(f, spec)
    print("  music ✓", flush=True)


def mix(P, A, out):
    S, lines, cues, m = P.get("speed", 1.0), P["lines"], P.get("cues", []), P.get("music")
    D = round(P["duration"] / S, 3)
    tempo = f",atempo={S}" if S != 1.0 else ""
    ins, f = [], []
    for i in range(len(lines)):
        ins += ["-i", str(A / f"vo{i}.mp3")]
        f.append(f"[{i}:a]{tempo.lstrip(',') + ',' if tempo else ''}adelay={int(lines[i]['t'] / S * 1000)}:all=1[v{i}]")  # tempo first, then delay
    n = len(lines)
    fx = P.get("voice", {}).get("fx")  # optional voice polish chain (EQ/compressor) on the summed VO bus, e.g. "highpass=f=90,acompressor=..."
    f.append("".join(f"[v{i}]" for i in range(n)) + f"amix=inputs={n}:normalize=0,{fx + ',' if fx else ''}apad=whole_dur={D},asplit=3[vo][sc][sc2]")
    mixin = ["[vo]"]
    if m:
        ins += (["-stream_loop", "-1"] if m.get("file") else []) + ["-i", str(A / "music.mp3")]  # reused track may be shorter → loop
        vol = str(m.get("volume", 0.5))
        for a, b, g in reversed(m.get("dips", [])):  # quieter windows, e.g. a sad beat
            vol = f"if(between(t,{a / S:.3f},{b / S:.3f}),{g},{vol})"
        fo = P.get("fade_out", 1.5)
        f.append(f"[{n}:a]atrim=0:{D},volume='{vol}':eval=frame,afade=t=out:st={D - fo}:d={fo}[mu]")
        f.append("[mu][sc]sidechaincompress=threshold=0.02:ratio=8:attack=30:release=500[duck]")
        mixin.append("[duck]")
        n += 1
    else:  # no music → the music sidechain tap is unused
        f.append("[sc]anullsink")
    for j, (name, t, v) in enumerate(cues):
        ins += ["-i", str(A / f"sfx_{name}.mp3")]
        f.append(f"[{n + j}:a]adelay={int(t / S * 1000)}:all=1,volume={v}[s{j}]")
    if cues:  # SFX bus also ducks under the voice so no effect ever masks a word
        f.append("".join(f"[s{j}]" for j in range(len(cues))) + f"amix=inputs={len(cues)}:normalize=0,apad=whole_dur={D}[sfxbus]")
        f.append("[sfxbus][sc2]sidechaincompress=threshold=0.03:ratio=4:attack=5:release=250[sfxduck]")
        mixin.append("[sfxduck]")
    else:
        f.append("[sc2]anullsink")
    f.append("".join(mixin) + f"amix=inputs={len(mixin)}:normalize=0,apad=whole_dur={D},atrim=0:{D},loudnorm=I=-14:TP=-1.5:LRA=11,apad=whole_dur={D},atrim=0:{D}[out]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(f), "-map", "[out]", "-ar", "48000", str(out)], check=True)
    print(f"  mix → {out} ({dur(out):.1f}s)")
    sync(P, A)


def onset(path, af):
    """First audible sample (s) of `path` after filter chain `af`."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-af", af, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    import array
    a = array.array("h", raw)
    return next((i for i, v in enumerate(a) if abs(v) > 1500), 0) / 8000


def sync(P, A):
    """A/V sync gate: every voice line must start where the timeline expects it (authored t / speed) ±0.1 s."""
    S, bad = P.get("speed", 1.0), 0
    tempo = f"atempo={S}," if S != 1.0 else ""
    for i, line in enumerate(P["lines"]):
        lead = onset(A / f"vo{i}.mp3", "anull")  # silence at the head of the raw file
        want = (line["t"] + lead) / S
        got = onset(A / f"vo{i}.mp3", f"{tempo}adelay={int(line['t'] / S * 1000)}:all=1")
        if abs(got - want) > 0.1:
            print(f"  ✗ SYNC line {i}: expected {want:.2f}s, mix has {got:.2f}s"); bad += 1
    print(f"  sync: {len(P['lines'])} voice lines · {'OK' if not bad else str(bad) + ' off'}")
    if bad:
        sys.exit("A/V sync failed — do not render/mux")


def mux(root, video):
    """HyperFrames' render re-levels the audio; put the exact -14 LUFS mix back (video stream copied, not re-encoded)."""
    v = root / video
    tmp = v.with_suffix(".mux.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-i", str(root / "audio.wav"), "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.replace(v)
    print(f"  mux → {v} ({dur(v):.1f}s)")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    step = sys.argv[2] if len(sys.argv) > 2 else "all"
    P = json.loads((root / "audio.json").read_text())
    P["_dir"] = str(root)
    A = root / "audio"
    A.mkdir(exist_ok=True)
    L = Lock(A)
    if step in ("voice", "all"): voice(P, A, L)
    if step in ("sfx", "all"): sfx(P, A, L)
    if step in ("music", "all"): music(P, A, L)
    if step in ("mix", "all"): mix(P, A, root / "audio.wav")
    if step == "mux": mux(root, sys.argv[3])
    if step == "check": sys.exit(1 if check(P, A) else 0)
