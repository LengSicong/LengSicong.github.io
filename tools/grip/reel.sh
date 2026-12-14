#!/bin/bash
# Run after orbit.py, flight.py and rally.sh. No audio, no runtime dependencies.
set -euo pipefail
mkdir -p work/edit work/v8/cuts
ffmpeg -v error -y -i work/rally/packed.mp4 -start_number 0 -threads 5 work/edit/%03d.png
node reel.mjs | ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s 1224x816 -framerate 48 -i pipe:0 \
  -vf 'scale=out_color_matrix=bt709,format=yuv420p' -frames:v 816 -an \
  -c:v libx264 -preset medium -threads 8 -crf 17 -g 24 -movflags +faststart \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 work/v8/reel.mp4
test "$(ffprobe -v error -show_entries stream=nb_frames -of csv=p=0 work/v8/reel.mp4)" = 816
cp work/v8/reel.mp4 ../../public/videos/hand-study.mp4
