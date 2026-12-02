#!/bin/zsh
# rerender.sh <id>...  → rebuild (ไม่เจนเสียงใหม่ ไม่เสียเครดิต) + render ทีละคลิป
cd "${0:A:h}/.."; L=logs; mkdir -p $L
for c in "$@"; do
  if python3 scrapbook/make.py clips/$c build > $L/rr-$c.log 2>&1 && python3 scrapbook/make.py clips/$c render >> $L/rr-$c.log 2>&1; then echo "RR $c"; else echo "RRFAIL $c (ดู factory/$L/rr-$c.log)"; fi
done
