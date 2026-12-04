# env.sh — ใช้ร่วมกันทุกสคริปต์ (source ไฟล์นี้) · รองรับ macOS และ Windows (Git Bash ที่มากับ Claude Code)
# ตั้งค่า: OS=mac|win|linux · PY=คำสั่ง python ที่ใช้ได้จริง · PATH รวมที่ที่โปรแกรมมักติดตั้ง
case "$(uname -s)" in
  Darwin) OS=mac ;;
  MINGW*|MSYS*|CYGWIN*) OS=win ;;
  *) OS=linux ;;
esac
export PYTHONUTF8=1 PYTHONIOENCODING=utf-8   # Windows: อ่าน/เขียนไฟล์ภาษาไทยเป็น UTF-8 เสมอ
if [ "$OS" = win ]; then
  # ดึง PATH ล่าสุดจาก registry (โปรแกรมที่ winget เพิ่งลงจะได้ใช้ได้ทันทีโดยไม่ต้องเปิดหน้าต่างใหม่)
  WP=$(powershell.exe -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')" 2>/dev/null | tr -d '\r')
  [ -n "$WP" ] && PATH="$PATH:$(cygpath -p "$WP" 2>/dev/null)"
  for p in "$LOCALAPPDATA/Microsoft/WinGet/Links" "$APPDATA/npm" "$PROGRAMFILES/nodejs"; do
    [ -n "$p" ] && [ -d "$(cygpath -u "$p" 2>/dev/null)" ] && PATH="$PATH:$(cygpath -u "$p")"
  done
else
  for p in /opt/homebrew/bin /usr/local/bin "$HOME/.local/bin"; do
    case ":$PATH:" in *":$p:"*) ;; *) [ -d "$p" ] && PATH="$p:$PATH";; esac
  done
fi
export PATH
PY=""
for c in python3 python py; do
  # ข้าม python3 ปลอมของ Microsoft Store (รันแล้วไม่ทำอะไร)
  if command -v $c >/dev/null 2>&1 && $c -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then PY=$c; break; fi
done
# กันเครื่องหลับระหว่างรันนาน (Mac เท่านั้น — Windows ให้ตั้ง Power เอง)
nosleep() { if [ "$OS" = mac ]; then caffeinate -i "$@"; else "$@"; fi; }
