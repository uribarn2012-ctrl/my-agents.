#!/bin/sh
# Rebuild VIVID from source. Needs the Lemo-Opuscar library (core tools, three.js, Kokoro voice).
set -e
LIB=${LIB:-$HOME/lemo-opuscar}
P=$(cd "$(dirname "$0")" && pwd)
cd "$P"
"$LIB/.venv/bin/python" "$LIB/core/tts/tts.py" lines.json voices
"$LIB/.venv/bin/python" "$LIB/core/tts/asr_check.py" lines.json voices --lang en
"$LIB/.venv/bin/python" audio.py "$LIB"
"$LIB/.venv/bin/python" -c "import json;json.dump(json.load(open('timeline.json',encoding='utf8'))['subs'],open('cues.json','w',encoding='utf8'))"
"$LIB/.venv/bin/python" "$LIB/core/render/srt.py" cues.json subtitles_en.srt
(cd "$LIB" && node core/render/video.mjs "$P" --fps 24 --workers 3 --out "$P/out/video.mp4")
sh "$LIB/core/render/mux.sh" out/video.mp4 mix.wav vivid.mp4 24 1.5
(cd "$LIB" && node core/render/still.mjs "$P" 30.6 --out "$P/out/poster") && cp out/poster/t_30.6.jpg poster.jpg
