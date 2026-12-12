# ANNO 7777 · 银河帝国

八镜头原创科幻短片 / Original eight-shot science-fiction film. Fixed cut at 24 fps, 2560 × 1072 (160:67), 31.208 seconds.

- [1920 preview](review/final_1920.mp4) · [Poster](review/poster.jpg) · [Title still](review/title_2560.png) · [Instructions](README.md) · [Credits](CREDITS.md)
- Edit `film.json` and run `python3 kit/make_same.py` for a 2560 master with your title. No plate render or generative call is needed. The complete fork inventory is [TEMPLATE_FILES.txt](TEMPLATE_FILES.txt).
- The plates, mattes and scripts listed in [REBUILD_FILES.txt](REBUILD_FILES.txt) are included. To change footage, tell Codex on your canvas which shot to change; it runs `python3 make.py final --shot <S#>` (needs NumPy, OpenCV, PyOpenColorIO and Blender's AgX config). Rights: [CREDITS.md](CREDITS.md).
