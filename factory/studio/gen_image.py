#!/usr/bin/env python3
"""Generate an image via Codex CLI headless (uses your ChatGPT login — no API key, no per-image billing).

The Codex CLI runs its built-in `imagegen` tool under your logged-in ChatGPT
account, so this never touches the OpenAI Images API, OpenRouter, or any key.

Usage:
  python3 gen_image.py "a cozy reading nook, warm light, watercolor"
  python3 gen_image.py "isometric server room, flat vector" --out ~/Desktop/server.png
  python3 gen_image.py --prompt-file prompt.txt --out out.png

Output:
  - With --out: the PNG is copied there and that absolute path is printed.
  - Without --out: Codex's own file is left in ~/.codex/generated_images/ and
    its absolute path is printed (the script just reports where it landed).

Exit codes:
  0  image generated, path printed on the last line as `IMAGE: <abs-path>`
  1  bad args / missing input
  2  codex CLI missing or not authenticated
  3  codex ran but produced no image

Requires:
  - `codex` CLI on PATH and logged in (`codex login status`).
  - ~/.codex/config.toml default model supports imagegen (e.g. gpt-5.5).
    Do NOT force gpt-5 / gpt-5-codex — ChatGPT-account auth rejects them.
"""
from __future__ import annotations

import argparse
import re
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

GEN_DIR = Path.home() / ".codex" / "generated_images"


def resolve_refs(refs: list[str]) -> list[Path]:
    """Turn each --ref (local path or http(s) URL) into a local file path.

    URLs are downloaded to a temp file so codex's `-i` flag (which takes FILEs)
    can attach them. Local paths are validated and returned as-is.
    """
    out: list[Path] = []
    for ref in refs:
        if ref.startswith(("http://", "https://")):
            suffix = os.path.splitext(ref.split("?")[0])[1] or ".png"
            fd, tmp = tempfile.mkstemp(prefix="gptimg_ref_", suffix=suffix)
            os.close(fd)
            try:
                req = urllib.request.Request(ref, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                    shutil.copyfileobj(r, f)
            except Exception as e:  # noqa: BLE001
                print(f"error: could not download reference image {ref!r}: {e}",
                      file=sys.stderr)
                sys.exit(1)
            out.append(Path(tmp))
        else:
            p = Path(ref).expanduser().resolve()
            if not p.exists():
                print(f"error: reference image not found: {p}", file=sys.stderr)
                sys.exit(1)
            out.append(p)
    return out


def find_codex_image(since_ts: float) -> Path | None:
    """Newest codex-generated PNG created at/after `since_ts`."""
    if not GEN_DIR.exists():
        return None
    newest = None
    # codex ≤0.139 names files ig_*.png; 0.140+ names them exec-*.png.
    # GEN_DIR only holds codex output, so match any .png — future-proof.
    for p in GEN_DIR.rglob("*.png"):
        try:
            mt = p.stat().st_mtime
        except OSError:
            continue
        if mt >= since_ts and (newest is None or mt > newest[1]):
            newest = (p, mt)
    return newest[0] if newest else None


def run_codex(prompt: str, dest: Path | None, timeout: int,
              refs: list[Path] | None = None, verbatim: bool = False) -> Path:
    if not shutil.which("codex"):
        print(
            "codex CLI not found on PATH.\n"
            "Install + login: https://github.com/openai/codex",
            file=sys.stderr,
        )
        sys.exit(2)

    refs = refs or []

    # When reference image(s) are attached, tell codex to use them as the visual
    # basis (e.g. a product mockup to place the design onto / match the angle,
    # lighting, and framing of). Otherwise it's a plain text-to-image generation.
    ref_note = ""
    if refs:
        ref_note = (
            f"\n\nThere {'is' if len(refs) == 1 else 'are'} {len(refs)} reference "
            f"image(s) attached to this prompt. Use them as the visual basis — "
            f"match the product, mockup, angle, lighting, framing, and style shown, "
            f"and apply the changes described in the PROMPT. Pass the attached "
            f"image(s) to the imagegen tool as input/reference."
        )

    # Quality push — make codex aim for ChatGPT-app-grade output: high quality,
    # large resolution, photoreal fidelity. (The ChatGPT app silently does this;
    # codex headless does not unless we ask.)
    quality = (
        " Generate at the HIGHEST available quality and the LARGEST resolution the "
        "imagegen tool supports, with rich detail and sharp focus."
    )

    # Two prompt modes:
    #  - default (ChatGPT-like): codex enriches the prompt itself before drawing,
    #    exactly like the ChatGPT app silently rewrites a short request into a
    #    vivid one. Short input → expand richly; already-detailed input → keep its
    #    specifics and only fill gaps.
    #  - verbatim: codex must use the prompt EXACTLY as given (for brand/CI work
    #    where Claude already wrote the precise prompt and nothing should drift).
    if verbatim:
        verb = "Generate one image using the imagegen tool with the EXACT prompt below"
        label = "PROMPT"
    else:
        verb = (
            "Treat the BRIEF below as the creative intent. Like a top art director, "
            "first write a single vivid, detailed image-generation prompt from it — "
            "if the brief is short, enrich it with fitting style, lighting, "
            "composition, palette, lens and mood; if it already contains specific "
            "details, KEEP every one of them and only fill what is missing. Then "
            "generate one image using the imagegen tool from your prompt"
        )
        label = "BRIEF"
    verb += quality

    # We let codex pick the model from ~/.codex/config.toml — passing -m with a
    # non-ChatGPT model breaks ChatGPT-account auth.
    if dest is not None:
        instruction = (
            f"{verb}.{ref_note} After it is generated, copy the resulting PNG to "
            f"{dest} and run 'ls -la {dest}' to confirm it exists.\n\n{label}:\n{prompt}"
        )
    else:
        instruction = (
            f"{verb}.{ref_note} After it is generated, print the absolute path of "
            f"the saved PNG.\n\n{label}:\n{prompt}"
        )

    # codex's `-i/--image <FILE>...` is variadic and would greedily swallow a
    # trailing positional prompt as another image path. So when refs are present
    # we feed the instruction via stdin (codex reads stdin when no prompt arg is
    # given) instead of passing it positionally.
    cmd = [shutil.which("codex") or "codex", "exec", "--skip-git-repo-check", "-c", "model=" + os.environ.get("CODEX_IMAGE_MODEL", "gpt-6.1-sol")]  # config model may be unsupported on ChatGPT
    stdin_input = None
    if refs:
        for r in refs:
            cmd += ["-i", str(r)]
        stdin_input = instruction  # prompt goes through stdin, not argv
    elif os.name == "nt":
        stdin_input = instruction  # Windows: codex.cmd ผ่าน cmd.exe ตัดข้อความหลายบรรทัด → ส่งทาง stdin แทน
    else:
        cmd.append(instruction)

    started = time.time() - 1  # 1s slack for clock skew
    ref_msg = f", {len(refs)} ref image(s)" if refs else ""
    print(f"-> codex headless (ChatGPT login, no API key) — {len(prompt)} char prompt{ref_msg}",
          file=sys.stderr)
    try:
        result = subprocess.run(
            cmd,
            input=stdin_input,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        print(f"codex exec timed out after {timeout}s", file=sys.stderr)
        sys.exit(3)

    if result.returncode != 0:
        sys.stderr.write(result.stdout + "\n")
        sys.stderr.write(result.stderr + "\n")
        if "login" in (result.stdout + result.stderr).lower():
            print("Looks like an auth problem — run `codex login status`.",
                  file=sys.stderr)
            sys.exit(2)
        print(f"codex exec failed (exit {result.returncode})", file=sys.stderr)
        sys.exit(3)

    # Path A: codex copied the file to dest itself (preferred).
    if dest is not None and dest.exists() and dest.stat().st_mtime >= started:
        return dest

    # Path B: file is still in ~/.codex/generated_images/<session>/.
    # Prefer THIS run's session folder (codex prints "session id: <uuid>") so parallel runs never grab each other's image.
    src = None
    m = re.search(r"session id:\s*([0-9a-f-]{36})", result.stdout + result.stderr)
    if m and (GEN_DIR / m.group(1)).is_dir():
        own = sorted((GEN_DIR / m.group(1)).rglob("*.png"), key=lambda p: p.stat().st_mtime)
        src = own[-1] if own else None
    if src is None:
        src = find_codex_image(started)
    if src is None:
        sys.stderr.write(result.stdout + "\n")
        print(
            "codex finished but no PNG appeared in ~/.codex/generated_images/.\n"
            "Check `codex login status` and that the model in "
            "~/.codex/config.toml supports imagegen.",
            file=sys.stderr,
        )
        sys.exit(3)

    if dest is None:
        return src  # report codex's own location

    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)
    return dest


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate an image via Codex imagegen.")
    ap.add_argument("prompt", nargs="?", help="The image prompt (or use --prompt-file).")
    ap.add_argument("--prompt-file", help="Read the prompt from this file instead.")
    ap.add_argument("--out", help="Destination PNG path. Omit to keep codex's default location.")
    ap.add_argument("--ref", action="append", default=[], metavar="FILE_OR_URL",
                    help="Reference/mockup image to base the result on (local path or http(s) URL). "
                         "Repeat for multiple references.")
    ap.add_argument("--verbatim", action="store_true",
                    help="Use the prompt EXACTLY as given (no codex enrichment). For brand/CI work "
                         "where Claude already wrote the precise prompt. Default is ChatGPT-like "
                         "auto-enrichment.")
    ap.add_argument("--timeout", type=int, default=600, help="Seconds before giving up (default 600).")
    args = ap.parse_args()

    if args.prompt_file:
        prompt = Path(args.prompt_file).expanduser().read_text(encoding="utf-8").strip()
    elif args.prompt:
        prompt = args.prompt.strip()
    else:
        print("error: provide a prompt (positional) or --prompt-file", file=sys.stderr)
        sys.exit(1)

    if not prompt:
        print("error: prompt is empty", file=sys.stderr)
        sys.exit(1)

    dest = Path(args.out).expanduser().resolve() if args.out else None
    refs = resolve_refs(args.ref) if args.ref else []
    out = run_codex(prompt, dest, args.timeout, refs, verbatim=args.verbatim)

    print(f"\nIMAGE: {out.resolve()}")


if __name__ == "__main__":
    main()
