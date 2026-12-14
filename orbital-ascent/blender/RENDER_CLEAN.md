# Recreate the clean ending

This is the authoring path for making a new background. Title changes use the separate CPU runner in the parent folder.

`bash clean_plate.sh /path/to/scratch OPTIX 8` renders native frames 2698–2879 in Blender 5.3 with the Orbital Ascent finish. Use `CPU` in place of `OPTIX` if needed. The script bakes the camera as for the original final span, frames 2448–2879, then renders the last 182 frames with the lettering removed. Frame 2698 is the last existing picture keyframe before the original title fades in. Rendered frames are 16-bit PNG; choose an empty scratch folder for a different version.

The bundled `src/` is the approved procedural film source. `src/render.py` adds the authoring flags `--no-title` and `--build-span`. The supplied font subsets in `src/fonts/` are sufficient to reproduce the original Blender title. The parent template's broader font coverage is used when rendering replacement lettering on the CPU.

The baked clean clip was encoded with FFmpeg using an sRGB-to-Rec.709 conversion, H.264 High, yuv420p, 2560 × 1072, 24 fps, and an MP4 time base of 1/24000. See `encode_segment.sh` for the source render's conversion. To change only the two title lines and accent, leave the protected plate and packet caches as shipped.
