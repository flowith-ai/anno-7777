#!/usr/bin/env bash
# Authoring only. The community runner never calls Blender.
set -euo pipefail
cd "$(dirname "$0")"
plate=${1:-scratch/plate}
device=${2:-OPTIX}
workers=${3:-8}
mkdir -p "$plate"
blender -b --factory-startup -t "$workers" --python-exit-code 8 -P src/render.py -- \
  --output "$plate" --span 2698:2880 --build-span 2448:2880 --samples 19 --adaptive .050 \
  --threads "$workers" --device "$device" --motion --depth 16 --no-title --skip-existing
