"""The public title and accent are separate from the protected cut."""
from pathlib import Path
import json
import re
import unicodedata

ROOT=Path(__file__).resolve().parents[1]
FPS=24
SHOTS=tuple(f'S{k}' for k in range(1,9))
CUTS=(0,72,197,310,420,552,564,624,679,749)
SPANS={**dict(zip(SHOTS[:5],zip(CUTS[:5],CUTS[1:6]))),
       **dict(zip(SHOTS[5:],zip(CUTS[6:9],CUTS[7:10])))}
TOTAL=CUTS[-1]
TITLE_KEYS=('title','subtitle','accent_color')
MAX_CHARS={'title':72,'subtitle':72}
AUDIO=ROOT/'assets/approved_motion_audio.m4a'


def public_config(path=None, overlay=None):
    if isinstance(path,dict): raw=path
    else:raw=json.loads((Path(path) if path else ROOT/'film.json').read_text(encoding='utf-8'))
    if not isinstance(raw,dict) or set(raw)!=set(TITLE_KEYS):
        raise ValueError('film.json must contain only title, subtitle and accent_color')
    raw=dict(raw)
    if overlay is not None:
        if not isinstance(overlay,dict) or not set(overlay).issubset(TITLE_KEYS):
            raise ValueError('Make the same accepts only title, subtitle and accent_color')
        raw.update(overlay)
    for field,maxlen in MAX_CHARS.items():
        v=raw[field]
        if not isinstance(v,str):raise ValueError(f'{field} must be text')
        v=unicodedata.normalize('NFC',v.strip())
        if not 1<=len(v)<=maxlen or any(unicodedata.category(c).startswith('C') for c in v):
            raise ValueError(f'{field} must be a single line of 1–{maxlen} visible characters')
        raw[field]=v
    if not isinstance(raw['accent_color'],str) or not re.fullmatch('#[0-9a-fA-F]{6}',raw['accent_color']):
        raise ValueError('accent_color must be a hex colour, e.g. #FFBD76')
    raw['accent_color']=raw['accent_color'].upper()
    return raw


def configuration(path=None):
    return dict(json.loads((ROOT/'scripts/edit_settings.json').read_text(encoding='utf-8')),**public_config(path))


def shot_at(frame):
    if 552<=frame<564:return 'S5'
    return next((s for s,(a,b) in SPANS.items() if a<=frame<b),None)
