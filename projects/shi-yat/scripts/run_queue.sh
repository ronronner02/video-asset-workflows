#!/usr/bin/env bash
# Long-running clip queue over both H3 servers: passes in story order until every shot with a key frame (and, for
# anchored shots, an end frame) has a clip, or 12 passes. Needs H3_SERVERS and HTTP(S)_PROXY. Appends to work/video.log.
cd "$(dirname "$0")/.."
PY=../../tools/venv/Scripts/python.exe
echo "--- queue start $(date +%T): $*" >> work/video.log
for pass in $(seq 1 12); do
  "$PY" -I scripts/gen_video.py "$@" >> work/video.log 2>&1
  [ "$#" -gt 0 ] && break
  missing=$("$PY" -I -c "import json,os; s=json.load(open('work/shots.json',encoding='utf-8'))['shots']; print(sum(not os.path.exists(f'work/clips/{x[\"id\"]}.mp4') for x in s))")
  echo "--- pass $pass done $(date +%T), $missing clips missing" >> work/video.log
  [ "$missing" = 0 ] && break
  sleep 60
done
echo "--- queue finished $(date +%T)" >> work/video.log
