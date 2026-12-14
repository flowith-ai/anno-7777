"""The only public controls are the two lines and a hex accent colour."""
from pathlib import Path
import json
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, FPS, TOTAL = 2560, 1072, 24, 2880
CUTS = (0, 1320, 2448, 2698, TOTAL)
SHOTS = ('S1', 'S2', 'S3', 'S4')
SPANS = dict(zip(SHOTS, zip(CUTS, CUTS[1:])))
TITLE_START = CUTS[-2]
TITLE_KEYS = ('title', 'subtitle', 'accent_color')
DEFAULT = {'title': 'ANNO 7777', 'subtitle': '银河帝国', 'accent_color': '#B89F84'}
CACHE = ROOT / 'assets' / 'master_cache'
AUDIO = ROOT / 'assets' / 'approved_motion_audio.m4a'


def load_json(path):
    with Path(path).open(encoding='utf-8-sig') as file:
        return json.load(file)


def public_config(path=None, overlay=None):
    base = path if isinstance(path, dict) else load_json(path or ROOT / 'film.json')
    if not isinstance(base, dict) or set(base) != set(TITLE_KEYS):
        raise ValueError('film.json must contain exactly title, subtitle, and accent_color')
    cfg = dict(base)
    if overlay is not None:
        if not isinstance(overlay, dict) or not set(overlay) <= set(TITLE_KEYS):
            raise ValueError('inputs.json accepts only title, subtitle, and accent_color')
        cfg.update(overlay)
    for key in TITLE_KEYS[:2]:
        val = cfg[key]
        if not isinstance(val, str):
            raise ValueError(f'{key} must be a text line')
        if any(c in '\r\n\x0b\x0c\u0085\u2028\u2029' for c in val):
            raise ValueError(f'{key} must be on one line')
        val = unicodedata.normalize('NFC', val.strip())
        if not 1 <= len(val) <= 72:
            raise ValueError(f'{key} must contain 1–72 characters')
        cfg[key] = val
    if not isinstance(cfg['accent_color'], str) or not re.fullmatch(r'#[0-9a-fA-F]{6}', cfg['accent_color']):
        raise ValueError('accent_color must be a #RRGGBB colour, for example #B89F84')
    cfg['accent_color'] = cfg['accent_color'].upper()
    return cfg


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + '\n'
