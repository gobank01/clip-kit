---
name: gpt-image-gen
description: >
  Generate an image from a text prompt using the Codex CLI's built-in imagegen
  tool (runs under your logged-in ChatGPT account — no API key, no OpenAI Images
  API, no OpenRouter, no per-image billing). Use this whenever the user wants to
  create, generate, draw, make, or render a picture/image/illustration/icon/
  thumbnail/logo/poster/artwork from a description — e.g. "generate an image of
  a mountain at sunset", "make me a flat-vector server icon", "create a thumbnail
  background", "draw a cat in watercolor". Reusable for any subject and any style;
  the user can describe size, aspect, palette, and mood in plain language and it
  flows straight into the prompt. Trigger even when the user doesn't say "GPT" or
  "codex" — any free-form image-generation request that doesn't already specify a
  different tool (e.g. Gemini, DALL-E API, Midjourney, Stable Diffusion) belongs
  here. Do NOT use for editing an existing image file, removing backgrounds, or
  pure HTML/CSS-rendered graphics.
---

# GPT Image Gen

Generate an image from a text prompt using the **Codex CLI's `imagegen` tool**.
Codex runs the image model under the user's logged-in ChatGPT account, so this
path uses **no API key and incurs no per-image API billing** — it draws on the
user's existing ChatGPT/codex usage, exactly as if they typed the prompt into the
codex TUI themselves.

## When to use

Any time the user wants a raster image generated from a description: photos,
illustrations, icons, thumbnails, posters, logos, diagrams-as-art, backgrounds.
The prompt is fully reusable — pass whatever the user describes (subject, style,
aspect ratio, palette, mood) straight through.

Skip this skill when the user wants to **edit** an existing image, remove a
background (use a dedicated background-removal tool), render text/UI as an image
(use HTML→screenshot), or explicitly names a different generator (Gemini, the
OpenAI Images API, Midjourney, Stable Diffusion).

## How it works

```
your prompt  →  codex exec --skip-git-repo-check "<instruction + prompt>"
             →  codex's imagegen tool (model from ~/.codex/config.toml, e.g. gpt-5.5)
             →  PNG in ~/.codex/generated_images/ig_*.png  (copied to --out if given)
```

There is no seed and dimensions are model-chosen, so output is not reproducible.
If a result is unusable, just rerun — it's cheap.

## Prompt gallery (optional)

`references/` holds 34 curated GPT-Image-2 prompt galleries (posters, UI mockups,
anime, data-viz, product/food, typography, Chinese text, etc.) plus `craft.md`.
For a polished or ambiguous request, skim `references/gallery.md`, open the closest
`references/gallery-<category>.md`, and adapt its `**Prompt**` text before calling
the script. Skip for quick "generate now" requests — the script self-enriches.

## Usage

Run the bundled script. It only needs a prompt; everything else is optional.

```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py "<prompt>"
```

- **Subject + style go in the prompt.** Be specific — medium, lighting, palette,
  composition, aspect ratio. The model honors detail. Example:
  `"isometric 3D illustration of a coffee shop, warm pastel palette, soft shadows, 16:9"`.
- **`--out <path>`** — where to save the PNG. **Ask the user where they want it
  if they haven't said.** If they don't care, omit `--out` — the script reports
  the absolute path of codex's own file under `~/.codex/generated_images/`.
- **ChatGPT-like by default.** The script tells codex to (a) enrich the prompt
  itself — short brief → expand richly, already-detailed → keep every specific and
  only fill gaps — and (b) render at the highest quality / largest resolution the
  imagegen tool supports. This mirrors what the ChatGPT app silently does, so a
  one-line request like `"ถนนเยาวราชตอนกลางคืน"` returns a vivid 1536×1024 image.
- **`--verbatim`** — disable the auto-enrichment and make codex use the prompt
  EXACTLY as written. Use this for brand/CI work where Claude has already authored
  the precise prompt (e.g. a product on a mockup with a strict-CI clause) and no
  drift is acceptable. The quality/resolution push still applies.
- **`--ref <file-or-url>`** — attach a **reference / mockup image** for the model
  to base the result on. Pass a local path OR an `http(s)` URL (URLs are
  auto-downloaded). Repeat the flag for several references. Codex attaches them to
  the prompt via its `-i` flag and is told to match the product, angle, lighting,
  and framing shown, then apply what the PROMPT describes. This is how you do
  product-on-mockup, style-match, or "same product, new scene" work — the user can
  just paste a mockup link. (Pair with `--verbatim` for strict brand fidelity.)
- **`--prompt-file <path>`** — for long prompts, read from a file instead of the
  positional argument (avoids shell-quoting pain).
- **`--timeout <sec>`** — default 600. Image gen usually finishes in under a minute.

The script prints the final location on its last line as `IMAGE: <abs-path>`.
Parse that to know where the file is.

**ALWAYS show the image after generating it — every time, no exceptions:**

1. **Display it inline** — call the `Read` tool on the saved PNG path so the
   image renders visually in the conversation.
2. **Open it in the system viewer** — run `open "<abs-path>"` (macOS) so the
   file pops up in Preview for the user to inspect at full size.

Do both on every successful generation, then give the user the clickable path.

### Examples

**1 — quick, let codex keep the file:**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  "a red panda astronaut floating in space, cinematic, photorealistic"
# -> IMAGE: /Users/.../.codex/generated_images/<session>/ig_xxxx.png
```

**2 — save to a chosen path:**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  "minimalist line-art mountain logo, single weight stroke, black on white" \
  --out ~/Desktop/mountain-logo.png
# -> IMAGE: /Users/.../Desktop/mountain-logo.png
```

**3 — long prompt from a file:**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  --prompt-file /tmp/bento_prompt.txt --out ./thumbnail.png
```

**4 — product on a mockup (reference image, local or URL):**
```bash
python3 ~/.claude/skills/gpt-image-gen/scripts/gen_image.py \
  "place this product on a marble kitchen counter, soft morning light, lifestyle photo" \
  --ref https://example.com/my-bottle-mockup.png \
  --out ~/Desktop/product-scene.png
# add more --ref flags to attach several references
```

## Prerequisites

Verify once if a run fails:

```bash
codex login status              # must be authenticated (ChatGPT login)
grep '^model' ~/.codex/config.toml   # should be a model that supports imagegen, e.g. gpt-5.5
```

Do **not** override the model with `-m gpt-5` / `gpt-5-codex` — ChatGPT-account
auth rejects those and the run fails. Let codex pick its configured default.

## Failure handling

The script exits non-zero and explains itself:

- **exit 2** — codex CLI missing or not logged in → run `codex login status`.
- **exit 3** — codex ran but no PNG appeared, or it timed out → usually a model
  that lacks imagegen, or a transient backend hiccup. Re-run once; if it persists,
  report the stderr codex printed.

Don't fall back to another image API silently — the whole point of this skill is
the no-API-key ChatGPT path. If codex genuinely can't produce an image, tell the
user what failed rather than routing through a billed endpoint.
