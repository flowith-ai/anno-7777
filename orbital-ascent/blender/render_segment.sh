#!/usr/bin/env bash
set -Eeuo pipefail
cd "$(dirname "$0")"
rg_name=${1:?segment name}; rg_span=${2:?a:b range}; rg_samples=${3:-22}; rg_threads=${4:-8}; rg_adaptive=${5:-.038}
mkdir -p frames log
blender -b --factory-startup -t "$rg_threads" --python-exit-code 83 -P src/render.py -- --output frames --span "$rg_span" --threads "$rg_threads" --adaptive "$rg_adaptive" --samples "$rg_samples" --depth 16 --motion --skip-existing > "log/render_${rg_name}.log" 2>&1
