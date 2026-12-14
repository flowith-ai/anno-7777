# ANNO 7777 · 银河帝国 — Orbital Ascent

![Orbital Ascent title above the galaxy](review/poster.jpg)

[1920 × 804 preview](review/final_1920.mp4) · [Blender source](blender/PROJECT.md) · [Exact package inventory](TEMPLATE_FILES.txt) · [Credits and asset terms](CREDITS.md)

The approved two-minute Blender film, with an editable final title. Play in any player that supports H.264 and AAC. The output is **2560 × 1072, 24 fps, 2,880 frames, 2:00**. The camera move and the full *Orbital Ascent (2)* score are fixed.

1. Open [`film.json`](film.json). Edit `title`, `subtitle` and `accent_color` (`#RRGGBB`). Use one line of Latin text, Simplified Chinese, Traditional Chinese, or a mix for each title. Each line allows 1–72 characters and is sized to fit. The two Chinese fonts cover GB2312 and Big5/CP950 Han plus common punctuation. An unsupported glyph fails with its `U+` code point before any output is made. The accent changes the slash and the two rules.
2. From the package folder, run `python3 kit/make_same.py`. Flowith forks can supply the same three values in `inputs.json`; they override `film.json`. The command saves the applied settings after a successful build.
3. Open `out/final_2560.mp4`. The folder also contains `title_2560.png` (a still from the finished title), `title_overlay.png` (transparent title art), `title_layout.json`, and the build and QC reports.

You need Python 3.11 or newer, Pillow, and FFmpeg/FFprobe with the libx264 encoder. The standalone export bundles all fonts, sound and rendered plates for offline use. The title runner does not use a GPU or import Blender. `python3 kit/make_same.py --full-verify` also decodes the complete film. On the four-core Linux test host, both language tests completed within a minute including that check; runtime varies with CPU and storage.

If you are working from the **compact canvas folder**, keep the approved `ANNO 7777 · 银河帝国 — Orbital Ascent.mp4` beside the template folder. That copy saves space by reading the shared approved file and creating temporary packet copies locally. If it lives somewhere else, pass `--approved /path/to/approved.mp4` to either command. `TEMPLATE_FILES.txt` describes the portable payload, including the files restored from the approved master.

To create a **standalone community folder**, run `python3 kit/export_fork.py /path/to/empty-folder` from the template. The exporter copies the inventory, including the preview and Blender source, and restores any shared clips and score in the destination. The exported folder needs no sibling film. The three early clips contain the original H.264 packets for frames 0–2697. The only rendered cache made for this template is `S4_clean.mp4`, the 182-frame galaxy ending with no title. An edited title re-encodes that end span and copies the first 2,698 video packets and all 5,626 AAC packets as-is. The default configuration copies the approved title ending as well.

The public interface follows the [original Flowith ANNO 7777 template](https://github.com/flowith-ai/anno-7777/tree/4c3ccc3698d2994e9bebdecac25ac6478c433ce5). Blender is included **as source** in `blender/` for footage changes. To recreate the clean cache, see `blender/clean_plate.sh` and `blender/RENDER_CLEAN.md`; these authoring steps are entirely separate from changing a title.

## 使用方法

修改 `film.json` 里的两行片名和点缀色，然后运行 `python3 kit/make_same.py`。成片在 `out/final_2560.mp4`。支持英文、简体和繁体；字体缺字时会报告具体字符和 Unicode 编码。换片名只需 CPU、Python、Pillow 和 FFmpeg，不用安装 Blender。配乐整首原样保留。画布精简版会复用同级的原片；运行 `python3 kit/export_fork.py 目标文件夹` 可导出不依赖原片的独立模板。
