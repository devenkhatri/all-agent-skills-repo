#!/bin/bash
# Usage: [NO_TTS=1] make.sh <lesson_dir> [profile_dir]  -- uses audio/ recordings or local TTS, builds, renders, captions, makes the PDF.
set -e
here="$(cd "$(dirname "$0")" && pwd)"; deps="$HOME/.cache/course-video-lesson"
for t in python3 node npm ffmpeg pandoc; do command -v $t >/dev/null || { echo "missing tool: $t"; exit 1; }; done
[ -d "$deps/node_modules/puppeteer-core" ] || npm install --silent --prefix "$deps" puppeteer-core
export NODE_PATH="$deps/node_modules"
voice=()
if [ -n "$NO_TTS" ]; then voice=(--silent)
else  # the presenter's own recordings first, then a local voice, else silent
  set +e
  python3 "$here/recording.py" "$@"; code=$?
  if [ $code = 3 ]; then python3 "$here/tts.py" "$@"; code=$?; fi
  set -e
  if [ $code = 3 ]; then voice=(--silent); elif [ $code != 0 ]; then exit $code; fi
fi
python3 "$here/build.py" "$@" "${voice[@]}"
node "$here/render.cjs" "$1"
python3 "$here/mux.py" "$1"
if [ -f "$1/chapter-guide.md" ]; then node "$here/guide.cjs" "$@"; fi
