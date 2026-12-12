# ANNO 7777 · 银河帝国

![ANNO 7777 · Galactic Empire](review/poster.jpg)

An original 31-second, eight-shot sci-fi film made by **Codex · GPT-6.3 Astra on Flowith**. Nano Banana 3 painted the matte plates. Every camera move, the fleets, haze, shell panels, star fields and the end title are code.

31 秒、八个镜头的原创科幻短片，由 **Codex · GPT-6.3 Astra 在 Flowith 上**做成。Nano Banana 3 画底板，运镜、舰队、雾、戴森球壳片、星点和片名全部用代码合成。

- **Watch / 看片:** [1920 preview](review/final_1920.mp4) · 2560 master in [Releases](../../releases)
- **Make your own on Flowith / 做同款:** [flowith.io/community/anno-7777](https://flowith.io/community/anno-7777-galactic-empire-a-31-second-sci-fi-fil). Type two title lines and an accent color, and the cached shots are reused, so only the title is re-encoded (about 10 s on a laptop).
- **Rights / 授权:** code MIT · artwork and renders CC BY 4.0 · fonts OFL · music for use inside this film only. Details in [CREDITS.md](CREDITS.md).

![Stills](docs/stills.jpg)

An eight-shot science-fiction film: **2560 × 1072, 24 fps, 749 frames, 31.208 seconds**. The 1920 × 804 preview includes the original soundtrack.

## Make a version with your title

1. Edit `film.json`. Change only `title`, `subtitle`, and `accent_color` (`#RRGGBB`). Each line accepts up to 72 characters and shrinks to fit. Inter handles Latin text; the two Anno CJK faces cover GB2312 Han and Big5/CP950 Han, including Simplified and Traditional Chinese. An unsupported character is reported by name and Unicode code point before rendering.
2. From the project folder, run:

   ```sh
   python3 kit/make_same.py
   python3 verify.py final --dir out --master-only
   ```

   If Flowith supplies `inputs.json`, `kit/make_same.py` applies its three values to `film.json` first. The build writes `out/final_2560.mp4`, `out/title_2560.png`, and `out/final_qc.json`. It joins the checked 2560 shot clips, encodes the new S8 title, and copies the approved AAC stream. The default title is available as a preserved render. A missing or changed clip produces an error listing the affected shot; a fork never tries to rebuild a plate.

The fork only needs Python 3.11+, Pillow, and FFmpeg/FFprobe with libx264. All media and fonts are local. It needs no OpenCV, OpenColorIO, Blender, or plate assets. Actual clean-fork timings and media checks are in `review/template_test.json` in the source project.

## Package a fork or rebuild a shot

- **Fork.** `python3 kit/export_fork.py /path/to/empty-folder` copies exactly the files listed in [TEMPLATE_FILES.txt](TEMPLATE_FILES.txt), including the preview film and poster. It is the smallest package that makes the same film. See [CREDITS.md](CREDITS.md) for the terms of the artwork, fonts and audio.
- **Rebuild.** [REBUILD_FILES.txt](REBUILD_FILES.txt) lists the extra source files and their rights status. Use NumPy, OpenCV, PyOpenColorIO, and Blender's AgX configuration for plate work. Set `ANNO_OCIO` to the path to `datafiles/colormanagement/config.ocio` if Blender is installed outside `/opt/blender`. In a copy of the full project, `python3 make.py final --shot S4 --output my_review` rebuilds S4 and reuses the other segments. Omit `--shot` and point `--cache` to an empty directory to render every shot from its plate. Run `python3 verify.py final --dir my_review` for the two exports.
- **Source review.** The polished 2560 master, contact sheet, S4 comparison, both title tests, and the master QC are in the source project's `review/` directory. The fork only includes the preview and poster from that directory.
