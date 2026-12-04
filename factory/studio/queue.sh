#!/bin/bash
# queue.sh <queue file: id|hook per line>  → runs clips one by one; stops voicing when ElevenLabs credit < 900 chars (assets only, WAITVOICE)
K="$(cd "$(dirname "$0")/../.." && pwd)"; . "$K/setup/env.sh"
Q="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"; M="$K/factory"; D="$M/studio"; mkdir -p $M/logs; LOG=$M/logs/queue.txt
KEY=$(grep "^ELEVENLABS_API_KEY=" "$K/.env" | head -1 | cut -d= -f2- | tr -d "\"' \r")
left() { curl -s -H "xi-api-key: $KEY" https://api.elevenlabs.io/v1/user/subscription | $PY -c "import sys,json;d=json.load(sys.stdin);print(d['character_limit']-d['character_count'])"; }
i=1
while true; do
  line=$(sed -n ${i}p "$Q" | tr -d '\r'); [ -z "$line" ] && { [ -f "$Q.end" ] && break; sleep 60; continue; }
  id=${line%%|*}; hook=${line#*|}
  until [ -f "$M/clips/$id/spec.json" ]; do sleep 30; done
  if [ -f "$M/renders/scrapbook/$id.mp4" ]; then i=$((i+1)); continue; fi
  L=$(left); echo "$(date +%H:%M) START $id credit=$L" >> $LOG
  if [ "${L:-0}" -lt 900 ]; then
    $PY -u "$D/assets.py" "$M/clips/$id" "$hook" > $M/logs/$id.log 2>&1 && echo "$(date +%H:%M) WAITVOICE $id" >> $LOG || echo "$(date +%H:%M) FAIL assets $id" >> $LOG
  else
    bash "$D/run.sh" $id "$hook" </dev/null >> $LOG 2>&1; echo "$(date +%H:%M) end $id" >> $LOG
  fi
  i=$((i+1))
done
echo "$(date +%H:%M) QUEUE END" >> $LOG
