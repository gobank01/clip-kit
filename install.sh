#!/bin/bash
# ติดตั้งสกิลเข้า Claude Code (~/.claude/skills) + เตรียม .env — รันซ้ำได้ · ใช้ได้ทั้ง Mac และ Windows (Git Bash)
set -e
K="$(cd "$(dirname "$0")" && pwd)"; S="$HOME/.claude/skills"; mkdir -p "$S"
rm -rf "$S/gpt-image-gen" "$S/scrapbook-clip" "$S/clip-kit-setup"
cp -R "$K/skills/gpt-image-gen" "$S/"
for sk in scrapbook-clip clip-kit-setup; do mkdir -p "$S/$sk"; sed "s|__KIT__|$K|g" "$K/skills/$sk/SKILL.md" > "$S/$sk/SKILL.md"; done
[ -f "$K/.env" ] || cp "$K/.env.example" "$K/.env"
chmod 600 "$K/.env" 2>/dev/null || true
chmod +x "$K"/factory/studio/*.sh "$K/factory/scrapbook/rerender.sh" "$K"/setup/*.sh 2>/dev/null || true
echo "✓ ติดตั้งสกิล scrapbook-clip + gpt-image-gen + clip-kit-setup ที่ $S"
echo "→ ต่อไป: ใส่ key ด้วย setup/keys.py แล้วตรวจด้วย bash setup/doctor.sh"
