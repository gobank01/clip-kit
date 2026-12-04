#!/bin/bash
# rerender.sh <id>...  → rebuild (ไม่เจนเสียงใหม่ ไม่เสียเครดิต) + render ทีละคลิป
K="$(cd "$(dirname "$0")/../.." && pwd)"; . "$K/setup/env.sh"
cd "$K/factory"; L=logs; mkdir -p $L
for c in "$@"; do
  if $PY scrapbook/make.py clips/$c build > $L/rr-$c.log 2>&1 && $PY scrapbook/make.py clips/$c render >> $L/rr-$c.log 2>&1; then echo "RR $c"; else echo "RRFAIL $c (ดู factory/$L/rr-$c.log)"; fi
done
