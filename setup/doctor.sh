#!/bin/bash
# doctor.sh — ตรวจว่าเครื่องพร้อมทำคลิปไหม (ไม่ติดตั้ง ไม่แก้อะไร แค่ตรวจ)
# ใช้: setup/doctor.sh          ตรวจทุกข้อ
#      setup/doctor.sh --quick  ข้ามข้อที่ช้า (hyperframes/Chrome)
# ผล: บรรทัดละข้อ  ✓ ผ่าน / ✗ ยังไม่ผ่าน (+ คำสั่งแก้) / ! เตือน   · exit code = จำนวนข้อที่ไม่ผ่าน
K="$(cd "$(dirname "$0")/.." && pwd)"
QUICK=0; [ "$1" = "--quick" ] && QUICK=1
HF="hyperframes@0.8.144"   # ต้องตรงกับ factory/scrapbook/make.py
FAIL=0
. "$K/setup/env.sh"
FIX="bash $K/setup/fix.sh"

ok()   { printf '✓ %s — %s\n' "$1" "$2"; }
bad()  { printf '✗ %s — %s\n    → แก้: %s\n' "$1" "$2" "$3"; FAIL=$((FAIL+1)); }
warn() { printf '! %s — %s\n' "$1" "$2"; }
has()  { command -v "$1" >/dev/null 2>&1; }

echo "== ตรวจเครื่องสำหรับทำคลิป (clip-kit) =="
echo "ชุดเครื่องมือ: $K"
echo

# 1) ระบบ
case $OS in
  mac) ok "ระบบ" "macOS $(sw_vers -productVersion 2>/dev/null) ($(uname -m))";;
  win) ok "ระบบ" "Windows (Git Bash) $(uname -r | cut -d. -f1-2)";;
  *)   warn "ระบบ" "$(uname) — ชุดนี้รองรับ Mac และ Windows";;
esac
case "$K" in *" "*) bad "ที่อยู่โฟลเดอร์" "มีเว้นวรรค: $K" "ย้ายไปไว้ที่ ~/clip-kit แล้วรัน install.sh ใหม่";; *) ok "ที่อยู่โฟลเดอร์" "ไม่มีเว้นวรรค";; esac
if [ $OS = mac ]; then
  if xcode-select -p >/dev/null 2>&1; then ok "Command Line Tools" "มีแล้ว"
  else bad "Command Line Tools" "ยังไม่มี (git/python3 ต้องใช้)" "xcode-select --install  (กด Install ในหน้าต่างที่เด้งขึ้น)"; fi
fi

# 2) โปรแกรมพื้นฐาน
if [ $OS = mac ]; then
  if has brew; then ok "Homebrew" "$(brew --version 2>/dev/null | head -1)"
  else bad "Homebrew" "ยังไม่มี" 'เปิดแอป Terminal แล้ววาง: /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'; fi
elif [ $OS = win ]; then
  if has winget; then ok "winget" "มีแล้ว"
  else bad "winget" "ยังไม่มี" "เปิด Microsoft Store ค้นหา App Installer แล้วกด Install/Update"; fi
fi
if has node; then
  NV=$(node -v | sed 's/^v//'); NM=${NV%%.*}
  if [ "$NM" -ge 22 ] 2>/dev/null; then ok "Node.js" "v$NV"; else bad "Node.js" "v$NV (ต้อง 22 ขึ้นไป)" "$FIX"; fi
else bad "Node.js" "ยังไม่มี (hyperframes ต้องใช้)" "$FIX"; fi
if has npx; then ok "npx" "มีแล้ว"; else bad "npx" "ยังไม่มี" "$FIX"; fi
if has ffmpeg && has ffprobe; then ok "ffmpeg + ffprobe" "$(ffmpeg -version 2>/dev/null | head -1 | awk '{print $3}')"
else bad "ffmpeg + ffprobe" "ยังไม่มี (ตัดต่อเสียง/วิดีโอ)" "$FIX"; fi
if [ -n "$PY" ]; then
  PV=$($PY -c 'import sys;print("%d.%d"%sys.version_info[:2])' 2>/dev/null)
  if $PY -c 'import PIL, numpy' >/dev/null 2>&1; then ok "Python + Pillow/numpy" "$PY $PV"
  else bad "Python + Pillow/numpy" "$PY $PV แต่ยังไม่มี Pillow/numpy" "$FIX"; fi
else bad "Python 3" "ยังไม่มี" "$FIX"; fi
if has curl; then ok "curl" "มีแล้ว"; else bad "curl" "ยังไม่มี" "$FIX"; fi

# 3) AI CLI
if has claude; then ok "Claude Code CLI" "$(claude --version 2>/dev/null | head -1)"
else bad "Claude Code CLI" "ไม่เจอคำสั่ง claude" "ติดตั้ง Claude Code ใหม่จาก https://claude.com/claude-code"; fi
if has codex; then
  CV=$(codex --version 2>/dev/null | head -1)
  if codex login status >/dev/null 2>&1; then
    ST=$(codex login status 2>&1 | head -1)
    case "$ST" in *ChatGPT*|*chatgpt*) ok "Codex CLI + ล็อกอิน" "$CV · $ST";;
      *) warn "Codex CLI + ล็อกอิน" "$CV · $ST — ควรล็อกอินด้วยบัญชี ChatGPT (ไม่ใช่ API key) ถึงจะเจนภาพฟรี";; esac
  else bad "Codex ล็อกอิน" "$CV แต่ยังไม่ล็อกอิน" "codex login  (เลือก Sign in with ChatGPT)"; fi
else bad "Codex CLI" "ยังไม่มี (เจนภาพผ่าน ChatGPT)" "$FIX   แล้ว   codex login"; fi

# 4) hyperframes + Chrome (เรนเดอร์วิดีโอ)
if [ $QUICK = 1 ]; then warn "hyperframes" "ข้าม (--quick)"
elif has npx; then
  if HV=$(npx --yes $HF --version 2>/dev/null | tail -1) && [ -n "$HV" ]; then
    if BP=$(npx --yes $HF browser path 2>/dev/null | tail -1) && [ -n "$BP" ] && [ -e "$BP" ]; then ok "hyperframes + Chrome" "$HV · $BP"
    else bad "Chrome สำหรับเรนเดอร์" "hyperframes $HV ยังไม่มี Chrome" "npx --yes $HF browser ensure"; fi
  else bad "hyperframes" "โหลดไม่ได้" "npx --yes $HF --version   (ต้องต่อเน็ต)"; fi
else bad "hyperframes" "ต้องมี Node ก่อน" "$FIX"; fi

# 5) สกิล Claude Code
S="$HOME/.claude/skills"
for sk in scrapbook-clip gpt-image-gen clip-kit-setup; do
  f="$S/$sk/SKILL.md"
  if [ ! -f "$f" ]; then bad "สกิล $sk" "ยังไม่ได้ติดตั้ง" "bash $K/install.sh"
  elif grep -q "__KIT__" "$f"; then bad "สกิล $sk" "path ยังไม่ถูกแทน" "bash $K/install.sh"
  elif [ "$sk" = scrapbook-clip ] && ! grep -qF "$K" "$f"; then bad "สกิล $sk" "ชี้ไปโฟลเดอร์อื่น (ย้าย repo มา?)" "bash $K/install.sh"
  else ok "สกิล $sk" "ติดตั้งแล้ว"; fi
done

# 5b) ตัวละครผู้เล่า
n=$(ls "$K"/character/poses/costume-*.png 2>/dev/null | wc -l | tr -d ' ')
if [ -f "$K/character/poses/ref.png" ] && [ "$n" -ge 9 ]; then ok "ตัวละครผู้เล่า" "$n ท่า"
else bad "ตัวละครผู้เล่า" "ท่าไม่ครบ ($n/9)" "git -C $K pull  (หรือเจนท่าเองด้วย factory/studio/pose.py)"; fi

# 6) .env (แค่ดูว่ามีค่า — ทดสอบจริงด้วย setup/keys.py test)
E="$K/.env"
if [ -f "$E" ]; then
  for v in ELEVENLABS_API_KEY NARRATOR_VOICE_ID OPENROUTER_API_KEY; do
    val=$(grep "^$v=" "$E" | tail -1 | cut -d= -f2- | tr -d "\"' ")
    if [ -n "$val" ]; then ok "$v" "ใส่แล้ว (ทดสอบ: $PY setup/keys.py test)"
    elif [ $v = OPENROUTER_API_KEY ]; then warn "$v" "ยังว่าง (ไม่บังคับ — สำรองเจนภาพเมื่อโควตา ChatGPT หมด)"
    else bad "$v" "ยังว่าง" "$PY $K/setup/keys.py set $v <ค่า>"; fi
  done
else bad ".env" "ยังไม่มีไฟล์" "bash $K/install.sh"; fi

echo
if [ $FAIL = 0 ]; then echo "🎉 ผ่านครบทุกข้อ พร้อมทำคลิปแล้ว"; else echo "ยังไม่ผ่าน $FAIL ข้อ (ดูบรรทัด ✗ ด้านบน)"; fi
exit $FAIL
