#!/bin/zsh
# ติดตั้งสกิลเข้า Claude Code (~/.claude/skills) + เตรียม .env  — รันซ้ำได้
set -e
K="${0:A:h}"; S="$HOME/.claude/skills"; mkdir -p "$S"
rm -rf "$S/gpt-image-gen" "$S/scrapbook-clip" "$S/clip-kit-setup"
cp -R "$K/skills/gpt-image-gen" "$S/"
for sk in scrapbook-clip clip-kit-setup; do mkdir -p "$S/$sk"; sed "s|__KIT__|$K|g" "$K/skills/$sk/SKILL.md" > "$S/$sk/SKILL.md"; done
[ -f "$K/.env" ] || cp "$K/.env.example" "$K/.env"
chmod +x "$K"/factory/studio/*.sh "$K/factory/scrapbook/rerender.sh" "$K"/setup/*.sh
echo "✓ ติดตั้งสกิล scrapbook-clip + gpt-image-gen + clip-kit-setup ที่ $S"
chmod 600 "$K/.env"
echo "→ ต่อไป: python3 $K/setup/keys.py set ELEVENLABS_API_KEY <key> แล้ว $K/setup/doctor.sh"
