#!/bin/bash
# fix.sh — ติดตั้งของที่ขาดให้อัตโนมัติ — รันซ้ำได้ ไม่ลงซ้ำของที่มีแล้ว · Mac (Homebrew) และ Windows (winget)
# สิ่งที่สคริปต์นี้ "ไม่" ทำ (ต้องให้คนทำเอง): ติดตั้ง Homebrew (Mac), Command Line Tools (Mac), codex login, ใส่ API key
K="$(cd "$(dirname "$0")/.." && pwd)"; . "$K/setup/env.sh"
HF="hyperframes@0.8.144"
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1
has() { command -v "$1" >/dev/null 2>&1; }
step() { echo; echo "── $1"; }
reload() { . "$K/setup/env.sh"; hash -r; }
ERR=0
NM=0; has node && NM=$(node -v | sed 's/^v//; s/\..*//')

if [ "$OS" = win ]; then
  if ! has winget; then
    echo "✗ ไม่เจอ winget — เปิด Microsoft Store ค้นหา \"App Installer\" กด Update/Install แล้วรันสคริปต์นี้ใหม่"
    exit 1
  fi
  step "โปรแกรมจาก winget (อาจมีหน้าต่างถามสิทธิ์ ให้กด Yes)"
  W="winget install -e --silent --accept-package-agreements --accept-source-agreements --scope user"
  [ "$NM" -ge 22 ] 2>/dev/null || { echo "ติดตั้ง Node.js"; $W --id OpenJS.NodeJS.LTS || winget install -e --silent --accept-package-agreements --accept-source-agreements --id OpenJS.NodeJS.LTS || ERR=1; }
  { has ffmpeg && has ffprobe; } || { echo "ติดตั้ง ffmpeg"; $W --id Gyan.FFmpeg || winget install -e --silent --accept-package-agreements --accept-source-agreements --id Gyan.FFmpeg || ERR=1; }
  [ -n "$PY" ] || { echo "ติดตั้ง Python"; $W --id Python.Python.3.12 || ERR=1; }
  reload
  # ให้ Python อ่านไฟล์ภาษาไทยถูกทุกหน้าต่าง (ถาวร)
  setx PYTHONUTF8 1 >/dev/null 2>&1 || true
else
  if [ "$OS" = mac ] && ! has brew; then
    echo "✗ ยังไม่มี Homebrew — ต้องติดตั้งเองก่อน (ต้องใส่รหัสผ่านเครื่อง):"
    echo '  เปิดแอป Terminal แล้ววาง: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    echo "  เสร็จแล้วทำตามที่มันบอกตอนท้าย (Next steps: เพิ่ม brew เข้า PATH) แล้วรันสคริปต์นี้ใหม่"
    exit 1
  fi
  step "โปรแกรมจาก Homebrew"
  NEED=""
  [ "$NM" -ge 22 ] 2>/dev/null || NEED="$NEED node"
  { has ffmpeg && has ffprobe; } || NEED="$NEED ffmpeg"
  has git || NEED="$NEED git"
  [ -n "$PY" ] || NEED="$NEED python"
  if [ -n "$NEED" ]; then echo "ติดตั้ง:$NEED"; brew install $NEED || ERR=1; reload
  else echo "✓ มีครบแล้ว (node, ffmpeg, python)"; fi
fi

step "Python: Pillow + numpy"
if [ -z "$PY" ]; then echo "✗ ยังไม่เจอ Python — ปิดแล้วเปิด Claude Code ใหม่ แล้วรันสคริปต์นี้อีกครั้ง"; ERR=1
elif $PY -c 'import PIL, numpy' >/dev/null 2>&1; then echo "✓ มีแล้ว"
else
  $PY -m pip install --user --quiet pillow numpy 2>/dev/null \
  || $PY -m pip install --user --quiet --break-system-packages pillow numpy \
  || ERR=1
  $PY -c 'import PIL, numpy' && echo "✓ ติดตั้งแล้ว"
fi

step "Codex CLI (เจนภาพผ่าน ChatGPT)"
if has codex; then echo "✓ มีแล้ว $(codex --version 2>/dev/null | head -1)"
elif has npm; then
  npm install -g @openai/codex || { [ "$OS" = mac ] && brew install codex; } || ERR=1
  reload; has codex && echo "✓ ติดตั้งแล้ว $(codex --version | head -1)"
else echo "✗ ยังไม่มี npm (มากับ Node.js) — ปิดแล้วเปิด Claude Code ใหม่ แล้วรันสคริปต์นี้อีกครั้ง"; ERR=1; fi
has codex && { codex login status >/dev/null 2>&1 || echo "! ยังไม่ได้ล็อกอิน Codex → รัน: codex login   (เลือก Sign in with ChatGPT)"; }

step "hyperframes + Chrome สำหรับเรนเดอร์"
if has npx; then
  npx --yes $HF --version >/dev/null 2>&1 || ERR=1
  npx --yes $HF browser ensure || ERR=1
else echo "✗ ยังไม่มี npx (มากับ Node.js)"; ERR=1; fi

step "ติดตั้งสกิลเข้า Claude Code"
bash "$K/install.sh" || ERR=1

echo
[ $ERR = 0 ] && echo "✓ fix.sh เสร็จ — รัน bash setup/doctor.sh เพื่อตรวจอีกรอบ" || echo "✗ มีบางขั้นล้ม (ดูข้อความด้านบน) — รัน bash setup/doctor.sh เพื่อดูว่าเหลืออะไร"
exit $ERR
