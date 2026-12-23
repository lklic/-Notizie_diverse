#!/bin/bash
# Cron wrapper for drive.py (every 30 min). Create work/PAUSE to stop submitting new jobs.
set -u
ROOT=/home/vitadmin/Notizie_diverse
exec 9>"$ROOT/work/drive.lock"; flock -n 9 || exit 0
export PATH=/home/vitadmin/.local/bin:/usr/local/bin:/usr/bin:/bin:$PATH
cd "$ROOT/work/tools"
# pull any new HTR output from the GPU host (best effort)
timeout 120 rsync -a fmgpu:notizie-htr/work/htr/ "$ROOT/work/htr/" 2>/dev/null
if [ -e "$ROOT/work/PAUSE" ]; then python3 drive.py --no-submit > /dev/null 2>> "$ROOT/work/drive.log"
else python3 drive.py > /dev/null 2>> "$ROOT/work/drive.log"; fi
