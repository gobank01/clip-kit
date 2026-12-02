"""pose.py <name> "<pose description>"  → costume-<name>.png in character/poses (gpt-image-gen, ฿0, magenta key because shirt is green)"""
import sys, subprocess, io
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
POSES = Path(__file__).resolve().parents[2] / "character/poses"
name, desc = sys.argv[1], sys.argv[2]
raw = POSES / f"raw-{name}.png"
prompt = (f"{desc} Keep EXACTLY the same cartoon character from the reference image: same face, same hairstyle, same 3D chibi art style, "
          "same white doctor lab coat and light green shirt, same light skin tone, full body, white sticker outline. "
          "Plain solid pure magenta background (#FF00FF), nothing else, no shadows on the background, no text, no logos. Vertical 3:4.")
subprocess.run([sys.executable, str(Path(__file__).with_name("gen_image.py")), prompt, "--verbatim",
                "--ref", str(POSES / "ref.png"), "--out", str(raw)], check=True)
a = np.asarray(Image.open(raw).convert("RGB")).astype(int); r, g, b = a[..., 0], a[..., 1], a[..., 2]
k = np.minimum(r, b) - g
alpha = np.clip(255 - (k - 40) * 4, 0, 255).astype(np.uint8)
interior = np.asarray(Image.fromarray((alpha > 250).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(9))) > 0
sp = (np.minimum(r, b) > g) & ~interior; a2 = a.copy()
a2[..., 0] = np.where(sp, np.minimum(r, g + 40), r); a2[..., 2] = np.where(sp, np.minimum(b, g + 40), b)
out = Image.fromarray(np.dstack([a2.clip(0, 255).astype(np.uint8), alpha]), "RGBA"); out = out.crop(out.getbbox())
out.save(POSES / f"costume-{name}.png"); raw.unlink(); print("pose", name)
