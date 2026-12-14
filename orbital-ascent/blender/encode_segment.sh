#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
rg_name=${1:?label}; a=${2:?first index}; b=${3:?end index}; vf='format=gbrp16le,zscale=matrixin=gbr:transferin=iec61966-2-1:primariesin=709:rangein=full:matrix=709:transfer=709:primaries=709:range=limited:dither=error_diffusion,format=yuv420p,setsar=1'
mkdir -p encoded log
for ((i=a;i<b;++i)); do f=$(printf 'frames/%05d.png' "$i"); [[ -s "$f" ]] || { echo "Missing $f"; exit 95; }; done
ffmpeg -nostdin -loglevel warning -stats -y -framerate 24 -start_number "$a" -threads 3 -i frames/%05d.png -filter_threads 4 -frames:v "$((b-a))" -vf "$vf" -c:v libx264 -threads "${4:-8}" -preset medium -tune film -profile:v high -level:v 5.1 -crf 16.5 -maxrate 11300k -bufsize 13200k -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -an -video_track_timescale 24000 -movflags +faststart "encoded/$rg_name.tmp.mp4" > "log/encode_${rg_name}.log" 2>&1
mv "encoded/$rg_name.tmp.mp4" "encoded/$rg_name.mp4"
