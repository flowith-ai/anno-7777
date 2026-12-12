#!/usr/bin/env python3
"""Flowith Make the same: apply the fork's three values and run one offline master build."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.film_config import public_config


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=ROOT/'inputs.json')
    p.add_argument('--out',type=Path,default=ROOT/'out')
    a=p.parse_args()
    try:
        cfgpath=ROOT/'film.json';base=public_config(cfgpath);given=None
        if a.inputs.is_file():given=json.loads(a.inputs.read_text(encoding='utf-8'))
        cfg=public_config(base,overlay=given)
        # Reject unsupported glyphs before modifying film.json or starting a render.
        from scripts.end_title import validate_titles
        validate_titles(cfg)
        if cfg!=base:
            dest=ROOT/'.film.tmp';dest.write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');dest.replace(cfgpath)
        return subprocess.run([sys.executable,'make.py','final','--cache-only','--master-only','--output',str(a.out.resolve())],cwd=ROOT).returncode
    except (OSError,ValueError) as exc:
        p.error(str(exc))


if __name__=='__main__':sys.exit(main())
