#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
rg_dir=${1:-encoded};rg_score=${2:-Orbital Ascent (2).mp3}; rg_out=${3:-ANNO_7777_Orbital_Ascent.mp4};
printf 'ffconcat version 1.0\nfile A.mp4\nfile B.mp4\nfile C.mp4\nfile D.mp4\nfile E.mp4\n' > "$rg_dir/concat.ffconcat"
ffmpeg -nostdin -hide_banner -v warning -y -f concat -safe 0 -i "$rg_dir/concat.ffconcat" -i "$rg_score" -map 0:v:0 -map 1:a:0 -c:v copy -af 'asetpts=N/SR/TB,volume=-0.9dB' -c:a aac -b:a 320k -ar 48000 -ac 2 -video_track_timescale 24000 -movflags +faststart -metadata 'title=ANNO 7777 / 银河帝国 — Orbital Ascent' -metadata:s:a:0 'title=Orbital Ascent (2)' "${rg_out%.mp4}.tmp.mp4"
mv "${rg_out%.mp4}.tmp.mp4" "$rg_out"
