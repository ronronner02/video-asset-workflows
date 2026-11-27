#!/usr/bin/env bash
# Long-running clip queue: remaining shots in story order, then the rejected redos, then a sweep for anything
# still missing. Needs H3_URL, H3_KEY and HTTP(S)_PROXY in the environment. Appends to work/video.log.
cd "$(dirname "$0")/.."
PY=../../tools/venv/Scripts/python.exe
echo "--- queue start $(date +%T): $*" >> work/video.log
"$PY" -I scripts/gen_video.py "$@" >> work/video.log 2>&1
"$PY" -I scripts/gen_video.py >> work/video.log 2>&1
echo "--- queue finished $(date +%T)" >> work/video.log
