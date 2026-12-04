#!/usr/bin/env python3
"""keys.py — เก็บและทดสอบ API key ของชุดทำคลิป clip-kit (เก็บใน <kit>/.env เท่านั้น ไม่พิมพ์ key เต็มออกจอ)

  python3 setup/keys.py set ELEVENLABS_API_KEY <key>     บันทึกค่าลง .env (ไม่ใส่ <key> = พิมพ์แบบซ่อน)
  python3 setup/keys.py test                             ทดสอบทุก key ที่ใส่ไว้
  python3 setup/keys.py test eleven | openrouter         ทดสอบทีละเจ้า
  python3 setup/keys.py voices                           รายชื่อเสียงในบัญชี ElevenLabs (เลือก NARRATOR_VOICE_ID)
  python3 setup/keys.py autovoice                        เลือกเสียงผู้เล่าให้อัตโนมัติ (เสียงโคลนของคุณ ถ้ามี 1 เสียง)
  python3 setup/keys.py say ["ข้อความ"]                   ลองพูดด้วยเสียงผู้เล่า (~30 ตัวอักษร) แล้วเปิดฟัง

exit code: 0 = ผ่านหมด · 1 = มีอย่างน้อย 1 อย่างไม่ผ่าน
"""
import getpass, json, os, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
ENV = KIT / ".env"
NAMES = ("ELEVENLABS_API_KEY", "NARRATOR_VOICE_ID", "OPENROUTER_API_KEY", "CODEX_IMAGE_MODEL")
EL = "https://api.elevenlabs.io"


def mask(v):
    return v[:4] + "…" + v[-4:] if len(v) > 12 else "…" * 3


def read_env():
    d = {}
    if ENV.exists():
        for l in ENV.read_text(encoding="utf-8").splitlines():
            if "=" in l and not l.lstrip().startswith("#"):
                k, v = l.split("=", 1)
                d[k.strip()] = v.strip().strip("'\"")
    for k in NAMES:  # env var ชนะไฟล์ (เหมือน make.py)
        if os.environ.get(k):
            d[k] = os.environ[k].strip()
    return d


def set_key(name, value):
    if name not in NAMES:
        sys.exit("ชื่อไม่ถูก ต้องเป็นหนึ่งใน: " + ", ".join(NAMES))
    value = value.strip().strip("'\"").strip()
    if not value or any(c.isspace() for c in value):
        sys.exit("ค่าว่างหรือมีช่องว่างอยู่ข้างใน — ก๊อปมาใหม่อีกที")
    if not ENV.exists():
        ex = KIT / ".env.example"
        ENV.write_text(ex.read_text(encoding="utf-8") if ex.exists() else "", encoding="utf-8")
    lines, done = ENV.read_text(encoding="utf-8").splitlines(), False
    for i, l in enumerate(lines):
        if l.split("=", 1)[0].strip() == name:
            lines[i] = name + "=" + value
            done = True
    if not done:
        lines.append(name + "=" + value)
    ENV.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.chmod(ENV, 0o600)
    print("✓ บันทึก %s = %s ลง %s" % (name, value if name in ("NARRATOR_VOICE_ID", "CODEX_IMAGE_MODEL") else mask(value), ENV))


def call(url, headers, body=None, timeout=30):
    """คืน (status, json|bytes|None, error_detail)"""
    req = urllib.request.Request(url, data=body, headers=dict(headers, **{"User-Agent": "clip-kit-setup"}))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            try:
                return r.status, json.loads(raw), ""
            except ValueError:
                return r.status, raw, ""
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(txt)
            det = j.get("detail") or j.get("error") or j
        except ValueError:
            det = txt[:200]
        return e.code, None, det
    except Exception as e:  # เน็ต/SSL
        return 0, None, str(e)


def detail_status(det):
    return det.get("status", "") if isinstance(det, dict) else ""


def detail_msg(det):
    if isinstance(det, dict):
        return det.get("message") or json.dumps(det, ensure_ascii=False)[:200]
    return str(det)[:200]


def test_eleven(env):
    key, vid, ok = env.get("ELEVENLABS_API_KEY", ""), env.get("NARRATOR_VOICE_ID", ""), True
    if not key:
        print("✗ ElevenLabs           ยังไม่ได้ใส่ ELEVENLABS_API_KEY → https://elevenlabs.io/app/settings/api-keys")
        return False
    h = {"xi-api-key": key}
    st, j, det = call(EL + "/v1/user/subscription", h)
    if st == 200:
        left = j.get("character_limit", 0) - j.get("character_count", 0)
        reset = j.get("next_character_count_reset_unix")
        when = time.strftime("%d/%m/%Y", time.localtime(reset)) if reset else "-"
        print("✓ ElevenLabs key        %s · แพ็ก %s · เหลือ %s ตัวอักษร (รีเซ็ต %s) · พอทำได้ราว %d คลิป"
              % (mask(key), j.get("tier", "?"), format(left, ","), when, left // 800))
        if left < 900:
            print("! เครดิตเหลือน้อย (< 900) ทำคลิปได้แค่ภาพ ยังทำเสียงไม่ได้")
        if j.get("can_use_instant_voice_cloning") is False:
            print("! แพ็กนี้โคลนเสียงไม่ได้ (ต้อง Starter/Creator ขึ้นไป) — ใช้ได้เฉพาะเสียงที่มีคนแชร์ให้")
    elif st == 401 and detail_status(det) == "missing_permissions":
        print("! ElevenLabs key        %s ใช้ได้ แต่ไม่มีสิทธิ์ User: Read (ดูเครดิตไม่ได้ — queue.sh ต้องใช้)" % mask(key))
        print("    → แก้: elevenlabs.io → Settings → API Keys → แก้ key ให้เปิดสิทธิ์ทั้งหมด (หรือสร้างใหม่แบบ Unrestricted)")
    elif st in (401, 403):
        print("✗ ElevenLabs key        %s ใช้ไม่ได้: %s" % (mask(key), detail_msg(det)))
        print("    → ก๊อป key ใหม่จาก https://elevenlabs.io/app/settings/api-keys")
        return False
    else:
        print("✗ ElevenLabs           ต่อไม่ได้ (%s): %s — เช็กเน็ตแล้วลองใหม่" % (st, detail_msg(det)))
        return False

    if not vid:
        print("✗ NARRATOR_VOICE_ID       ยังว่าง → python3 setup/keys.py voices แล้วเลือกเสียงผู้เล่า")
        return False
    st, j, det = call(EL + "/v1/voices/" + vid, h)
    if st == 200:
        print("✓ เสียงผู้เล่า           %s = \"%s\" (%s)" % (vid, j.get("name", "?"), j.get("category", "?")))
    elif st == 401 and detail_status(det) == "missing_permissions":
        print("! NARRATOR_VOICE_ID        ตรวจไม่ได้ เพราะ key ไม่มีสิทธิ์ Voices: Read")
    else:
        print("✗ NARRATOR_VOICE_ID       %s ไม่อยู่ในบัญชีนี้: %s" % (vid, detail_msg(det)))
        print("    → เลือกเสียงใหม่: python3 setup/keys.py voices")
        ok = False
    return ok


def test_openrouter(env):
    key = env.get("OPENROUTER_API_KEY", "")
    if not key:
        print("! OpenRouter            ยังไม่ได้ใส่ (ไม่บังคับ — สำรองเจนภาพเมื่อโควตา ChatGPT หมด)")
        return True
    st, j, det = call("https://openrouter.ai/api/v1/key", {"Authorization": "Bearer " + key})
    if st == 200:
        d = j.get("data", j)
        rem = d.get("limit_remaining")
        st2, c, _ = call("https://openrouter.ai/api/v1/credits", {"Authorization": "Bearer " + key})
        bal = ""
        if st2 == 200 and isinstance(c, dict):
            cd = c.get("data", c)
            bal = " · ยอดเงินคงเหลือ $%.2f" % (float(cd.get("total_credits", 0)) - float(cd.get("total_usage", 0)))
        lim = " · วงเงิน key เหลือ $%.2f" % rem if isinstance(rem, (int, float)) else ""
        print("✓ OpenRouter key        %s · ใช้ไปแล้ว $%.2f%s%s" % (mask(key), float(d.get("usage", 0) or 0), lim, bal))
        if bal and float(cd.get("total_credits", 0)) - float(cd.get("total_usage", 0)) <= 0:
            print("! ยอดเงิน OpenRouter เป็น 0 — key ใช้ได้ แต่จะเจนภาพสำรองไม่ได้จนกว่าจะเติมเงิน (ไม่จำเป็นถ้าใช้ ChatGPT)")
        return True
    if st == 0 or st >= 500:
        print("✗ OpenRouter           ต่อไม่ได้ (%s): %s — เช็กเน็ตแล้วลองใหม่" % (st, detail_msg(det)))
        return False
    print("✗ OpenRouter key        %s ใช้ไม่ได้ (%s): %s" % (mask(key), st, detail_msg(det)))
    print("    → สร้าง key ใหม่ที่ https://openrouter.ai/settings/keys")
    return False


def voices(env):
    key = env.get("ELEVENLABS_API_KEY", "")
    if not key:
        sys.exit("ใส่ ELEVENLABS_API_KEY ก่อน")
    st, j, det = call(EL + "/v2/voices?page_size=100", {"xi-api-key": key})
    if st != 200:
        st, j, det = call(EL + "/v1/voices", {"xi-api-key": key})
    if st != 200:
        sys.exit("ดึงรายชื่อเสียงไม่ได้ (%s): %s" % (st, detail_msg(det)))
    vs = j.get("voices", [])
    mine = [v for v in vs if v.get("category") != "premade"]
    print("เสียงในบัญชี (โคลน/แชร์มา %d เสียง จากทั้งหมด %d):" % (len(mine), len(vs)))
    for v in sorted(vs, key=lambda v: v.get("category") == "premade"):
        star = "★" if v.get("category") != "premade" else " "
        print(" %s %-24s %s  (%s)" % (star, v.get("voice_id"), v.get("name"), v.get("category")))
    print("★ = เสียงของคุณเอง (โคลน/แชร์มา) · บันทึกด้วย: python3 setup/keys.py set NARRATOR_VOICE_ID <voice_id>")


def autovoice(env):
    """เลือกเสียงผู้เล่า: มีเสียงโคลน/แชร์มา 1 เสียง → ใช้เลย · ไม่มี → ใช้เสียงพื้นฐานตัวแรก · หลายเสียง → ให้เลือก"""
    key = env.get("ELEVENLABS_API_KEY", "")
    if not key:
        sys.exit("ใส่ ELEVENLABS_API_KEY ก่อน")
    st, j, det = call(EL + "/v2/voices?page_size=100", {"xi-api-key": key})
    if st != 200:
        st, j, det = call(EL + "/v1/voices", {"xi-api-key": key})
    if st != 200:
        sys.exit("ดึงรายชื่อเสียงไม่ได้ (%s): %s" % (st, detail_msg(det)))
    vs = j.get("voices", [])
    mine = [v for v in vs if v.get("category") != "premade"]
    pick = mine[0] if len(mine) == 1 else (vs[0] if not mine and vs else None)
    if pick:
        set_key("NARRATOR_VOICE_ID", pick["voice_id"])
        print("✓ ตั้งเสียงผู้เล่าเป็น \"%s\" (%s) — เปลี่ยนทีหลังได้ด้วย keys.py voices" % (pick["name"], pick.get("category")))
        return
    print("! มีเสียงของคุณหลายเสียง — เลือกเองด้วย keys.py set NARRATOR_VOICE_ID <id>:")
    for v in mine:
        print("   %s  %s" % (v["voice_id"], v["name"]))
    sys.exit(1)


def say(env, text):
    key, vid = env.get("ELEVENLABS_API_KEY", ""), env.get("NARRATOR_VOICE_ID", "")
    if not (key and vid):
        sys.exit("ต้องมี ELEVENLABS_API_KEY และ NARRATOR_VOICE_ID ก่อน")
    body = json.dumps({"text": text, "model_id": "eleven_v4",
                       "voice_settings": {"stability": 0.3, "similarity_boost": 0.8, "speed": 1.15}}).encode()
    st, raw, det = call(EL + "/v1/text-to-speech/%s?output_format=mp3_44100_128" % vid,
                        {"xi-api-key": key, "content-type": "application/json"}, body, 60)
    if st != 200 or not isinstance(raw, bytes):
        sys.exit("✗ ทำเสียงไม่ได้ (%s): %s" % (st, detail_msg(det)))
    out = Path(tempfile.gettempdir()) / "clipkit-voice-test.mp3"
    out.write_bytes(raw)
    print("✓ ทำเสียงทดสอบได้ (%d ตัวอักษร) → %s" % (len(text), out))
    if sys.platform == "darwin":
        subprocess.run(["afplay", str(out)])
    elif os.name == "nt":
        os.startfile(str(out))  # เปิดด้วยโปรแกรมเล่นเสียงของ Windows


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    env = read_env()
    if a[0] == "set" and len(a) >= 2:
        val = a[2] if len(a) > 2 else (getpass.getpass("วาง %s แล้วกด Enter (ไม่แสดงบนจอ): " % a[1]) if sys.stdin.isatty() else sys.stdin.readline())
        set_key(a[1], val)
    elif a[0] == "test":
        which = a[1] if len(a) > 1 else "all"
        res = []
        if which in ("all", "eleven", "elevenlabs"):
            res.append(test_eleven(env))
        if which in ("all", "openrouter"):
            res.append(test_openrouter(env))
        sys.exit(0 if all(res) else 1)
    elif a[0] == "voices":
        voices(env)
    elif a[0] == "autovoice":
        autovoice(env)
    elif a[0] == "say":
        say(env, a[1] if len(a) > 1 else "สวัสดีครับ วันนี้มีเรื่องสุขภาพดีๆ มาเล่าให้ฟัง ลุยกันเลย")
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
