#!/bin/bash
# fix.sh — ติดตั้งของที่ขาดให้อัตโนมัติ (เฉพาะที่ทำได้โดยไม่ต้องใส่รหัสผ่าน/กดล็อกอิน) — รันซ้ำได้ ไม่ลงซ้ำของที่มีแล้ว
# สิ่งที่สคริปต์นี้ "ไม่" ทำ (ต้องให้คนทำเอง): ติดตั้ง Homebrew, Command Line Tools, codex login, ใส่ API key
K="$(cd "$(dirname "$0")/.." && pwd)"
HF="hyperframes@0.8.144"
for p in /opt/homebrew/bin /usr/local/bin "$HOME/.local/bin"; do
  case ":$PATH:" in *":$p:"*) ;; *) [ -d "$p" ] && PATH="$p:$PATH";; esac
done
export PATH HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1
has() { command -v "$1" >/dev/null 2>&1; }
step() { echo; echo "── $1"; }
ERR=0

if ! has brew; then
  echo "✗ ยังไม่มี Homebrew — ต้องติดตั้งเองก่อน (ต้องใส่รหัสผ่านเครื่อง):"
  echo '  เปิดแอป Terminal แล้ววาง: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  echo "  เสร็จแล้วทำตามที่มันบอกตอนท้าย (Next steps: เพิ่ม brew เข้า PATH) แล้วรันสคริปต์นี้ใหม่"
  exit 1
fi

step "โปรแกรมจาก Homebrew"
NEED=""
NM=0; has node && NM=$(node -v | sed 's/^v//; s/\..*//')
[ "$NM" -ge 22 ] 2>/dev/null || NEED="$NEED node"
{ has ffmpeg && has ffprobe; } || NEED="$NEED ffmpeg"
has git || NEED="$NEED git"
if [ -n "$NEED" ]; then
  echo "ติดตั้ง:$NEED"
  brew install $NEED || ERR=1
  hash -r
else echo "✓ มีครบแล้ว (node, ffmpeg, git)"; fi

step "Python: Pillow + numpy"
if python3 -c 'import PIL, numpy' >/dev/null 2>&1; then echo "✓ มีแล้ว"
else
  python3 -m pip install --user --quiet pillow numpy 2>/dev/null \
  || python3 -m pip install --user --quiet --break-system-packages pillow numpy \
  || ERR=1
  python3 -c 'import PIL, numpy' && echo "✓ ติดตั้งแล้ว"
fi

step "Codex CLI (เจนภาพผ่าน ChatGPT)"
if has codex; then echo "✓ มีแล้ว $(codex --version 2>/dev/null | head -1)"
else
  npm install -g @openai/codex || brew install codex || ERR=1
  hash -r; has codex && echo "✓ ติดตั้งแล้ว $(codex --version | head -1)"
fi
codex login status >/dev/null 2>&1 || echo "! ยังไม่ได้ล็อกอิน Codex → พิมพ์ใน Claude Code:  ! codex login   (เลือก Sign in with ChatGPT)"

step "hyperframes + Chrome สำหรับเรนเดอร์"
npx --yes $HF --version >/dev/null 2>&1 || ERR=1
npx --yes $HF browser ensure || ERR=1

step "ติดตั้งสกิลเข้า Claude Code"
chmod +x "$K/install.sh" "$K"/setup/*.sh
/bin/zsh "$K/install.sh" || ERR=1

echo
[ $ERR = 0 ] && echo "✓ fix.sh เสร็จ — รัน setup/doctor.sh เพื่อตรวจอีกรอบ" || echo "✗ มีบางขั้นล้ม (ดูข้อความด้านบน) — รัน setup/doctor.sh เพื่อดูว่าเหลืออะไร"
exit $ERR
