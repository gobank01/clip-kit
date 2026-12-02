#!/bin/zsh
# run.sh <id> '<cover hook [red]>'  → check → gpt images+cover (฿0) → narrator voice + build + render. log: factory/logs/<id>.log
K="${0:A:h:h:h}"; M="$K/factory"; cd "$M"; C=$1; mkdir -p logs; L=logs/$C.log
[ -f "$K/.env" ] && { set -a; source "$K/.env"; set +a; }
python3 scrapbook/check.py clips/$C/spec.json || exit 1
python3 -u studio/assets.py clips/$C "$2" > $L 2>&1 || { echo "FAIL assets $C" | tee -a $L; exit 2; }
CHAR_DIR="$K/character/poses" python3 -u scrapbook/make.py clips/$C all >> $L 2>&1 && echo "DONE $C → factory/renders/scrapbook/$C.mp4" || { echo "FAIL make $C (ดู $M/$L)"; exit 3; }
