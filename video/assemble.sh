#!/usr/bin/env bash
# Join the AI intro (person puts on the headset) with the first-person video,
# then make the web versions. Run from the repository root after render.js.
set -euo pipefail
cd "$(dirname "$0")/out"

INTRO=../intro/intro_source.mp4
POV=pinterest-visionpro-pov.mp4
CUT=5.0        # seconds of the intro to keep: ends once the headset is on
FADE=0.4       # fade to black at the end of the intro (the "visor" closing)

# Intro: first 5 s, 60 fps, 1080p, fade to black; its own audio is replaced by
# a faint mono breeze (same character as the main video) so both parts match.
ffmpeg -v error -y -t "$CUT" -i "$INTRO" \
  -f lavfi -t "$CUT" -i "anoisesrc=color=pink:amplitude=0.6:seed=7,highpass=f=500,lowpass=f=2600,volume=0.035,aformat=sample_rates=48000:channel_layouts=mono" \
  -filter_complex "[0:v]fps=60,scale=1920:1080:flags=lanczos,setsar=1,fade=t=in:st=0:d=0.3,fade=t=out:st=$(echo "$CUT - $FADE" | bc):d=$FADE[v];\
[1:a]afade=t=in:st=0:d=0.5,afade=t=out:st=$(echo "$CUT - 0.6" | bc):d=0.6,pan=stereo|c0=c0|c1=c0[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k intro_cut.mp4

# Full film: intro + first-person video (which already starts on black).
ffmpeg -v error -y -i intro_cut.mp4 -i "$POV" \
  -filter_complex "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]" -map "[v]" -map "[a]" \
  -c:v libx264 -preset slow -crf 18 -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart pinterest-visionpro-full.mp4

# Web versions of the full film.
ffmpeg -v error -y -i pinterest-visionpro-full.mp4 -c:v libx264 -preset slow -crf 24 -maxrate 5M -bufsize 10M \
  -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart pinterest-visionpro-web-1080p.mp4
ffmpeg -v error -y -i pinterest-visionpro-full.mp4 -vf scale=1280:720:flags=lanczos -r 30 -c:v libx264 -preset slow \
  -crf 24 -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart pinterest-visionpro-web-720p.mp4
ffmpeg -v error -y -ss 17.3 -i pinterest-visionpro-full.mp4 -frames:v 1 -q:v 3 poster-frame.jpg
rm -f intro_cut.mp4
ls -la pinterest-visionpro-*.mp4 poster-frame.jpg
