#!/usr/bin/env bash
# render one shot (same shots.py as on the laptop) on a GitHub runner, then pack the frames into a near-lossless mp4
VIDEO="$1"; SID="$2"; TAG="$3"
set -u
mkdir -p out
echo "blender: $(ls -la blender/blender 2>&1)"; ./blender/blender --version 2>&1 | head -3
START=$(date +%s)
export TIE_SAMPLES=8
xvfb-run -a -s "-screen 0 1280x720x24" ./blender/blender -b --python "Videos/$VIDEO/production/blender/shots.py" -- "$SID" 2>&1 | tee "out/log.txt" | grep -E "Saved:|DONE|FAIL|Error" | tail -40
END=$(date +%s)
DIR="Videos/$VIDEO/production/renders/$SID"
N=$(ls "$DIR"/f_*.png 2>/dev/null | wc -l)
echo "shot=$SID frames=$N seconds=$((END-START)) s_per_frame=$(python3 -c "print(round(($END-$START)/max(1,$N),1))") cores=$(nproc)" | tee "out/${TAG}_${SID}_timing.txt"
grep -E "FAIL|Traceback" -A 15 out/log.txt | head -60 >> "out/${TAG}_${SID}_timing.txt" || true
[ "$N" -gt 0 ] || exit 1
ffmpeg -v error -y -framerate 30 -i "$DIR/f_%04d.png" -c:v libx264 -preset slow -crf 10 -pix_fmt yuv420p "out/${TAG}_${SID}.mp4"
ls -la out
