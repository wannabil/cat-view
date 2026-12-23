#!/bin/bash
# Builds cat_view.mp4 from the code in src/. Needs Blender 5.2, ffmpeg, and a python3 with numpy and scipy (or set PY).
# Safe to stop and start again: finished frames stay in build/frames.
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-python3}
mkdir -p build

"$PY" src/audio.py build/sound.wav
for try in {1..20}; do          # film.py ends with status 3 when a frame comes out with black patches; a fresh Blender clears it
  status=0
  blender -b --factory-startup --python-exit-code 1 -P src/film.py -- "$PWD/build/frames" --spp "${SPP:-48}" --width "${WIDTH:-1920}" || status=$?
  [ "$status" -eq 3 ] || break
done
[ "$status" -eq 0 ]
blender -b --factory-startup --python-exit-code 1 -P src/post.py -- "$PWD/build/frames" "$PWD/build/picture.mp4"
ffmpeg -v error -y -i build/picture.mp4 -i build/sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 256k -t 30 -movflags +faststart cat_view.mp4
echo "cat_view.mp4 is ready"
