#!/bin/bash
# Rebuild with bash rally.sh /path/to/8053314-hd.mp4 [--pack-only].
# Original from https://www.pexels.com/video/8053314/ by SHVETS production.
# The 1080 x 1920 source must be 25 fps. See README.md for Blender setup.
set -eu
source_clip=${1:?Provide the full 1080x1920 SHVETS 8053314 clip}
[[ -r "$source_clip" ]] || { echo "Cannot read the source clip" >&2; exit 1; }

if [[ ${2:-} != --pack-only ]]; then
  "${PYTHON:-python}" -B rally.py --width 852 --samples 24 $(seq 0 96)
fi

# Repeat each source exposure twice without interpolation. Render a
# half-step pose between adjacent samples on the right. Hold the last pose
# one extra frame on the right so both sides run for exactly 1.96 seconds.
ffmpeg -v error -threads 4 -i "$source_clip" -framerate 50 -start_number 0 -i 'work/rally/motion%03d.png' \
  -filter_complex_threads 4 -filter_complex \
  '[0:v]trim=start_frame=72:end_frame=121,setpts=PTS-STARTPTS,crop=1080:1400:0:50,scale=852:1104:flags=lanczos,setsar=1,fps=50,format=yuv420p[left];
   [1:v]scale=out_color_matrix=bt709,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop=1[right];
   [left][right]hstack=inputs=2:shortest=1[v]' \
  -map '[v]' -an -frames:v 98 -c:v libx264 -threads 6 -g 8 -crf 16 -preset slow \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -movflags +faststart \
  -y work/rally/packed.mp4
