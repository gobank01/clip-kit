"""Re-time audio.json lines to the real voice lengths (run after the first `el_audio.py <clip> voice`).
Line i+1 starts `gap` s after line i stops talking; lines listed in --long get a 1.0 s breath (reveals, questions).
duration = last line end + --tail. Then re-run `el_audio.py <clip> voice` (cached, free) to rewrite audio/timing.js.

usage: python3 pack_times.py <clip> [--gap 0.6] [--long 3,5,10,12] [--tail 2.6]
"""
import argparse, json
from pathlib import Path

a = argparse.ArgumentParser()
a.add_argument("clip")
a.add_argument("--gap", type=float, default=0.6)
a.add_argument("--long", default="")
a.add_argument("--tail", type=float, default=2.6)
o = a.parse_args()
P = Path(o.clip)
J = json.loads((P / "audio.json").read_text())
long = {int(i) for i in o.long.split(",") if i}
t = 0.3
for i, line in enumerate(J["lines"]):
    if i:
        t += 1.0 if i in long else o.gap
    line["t"] = round(t, 2)
    t = line["t"] + json.loads((P / f"audio/vo{i}.json").read_text())["character_end_times_seconds"][-1]
J["duration"] = round(t + o.tail, 2)
(P / "audio.json").write_text(json.dumps(J, ensure_ascii=False, indent=1))
print(f"{len(J['lines'])} lines · duration {J['duration']} (rendered {J['duration'] / J.get('speed', 1):.2f} s)")
