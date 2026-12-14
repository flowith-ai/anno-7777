#!/usr/bin/env python3
"""Apply the Flowith fork's three title values and build out/final_2560.mp4 on CPU."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    from scripts.film_config import json_text,load_json,public_config
    from scripts.end_title import validate_titles
    from make import build
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--inputs',type=Path,default=ROOT/'inputs.json');ap.add_argument('--out',type=Path,default=ROOT/'out')
    ap.add_argument('--approved',type=Path,help='The approved film if using a compact canvas copy')
    ap.add_argument('--threads',type=int,default=min(6,os.cpu_count() or 2));ap.add_argument('--full-verify',action='store_true')
    args=ap.parse_args()
    try:
        path=ROOT/'film.json';base=public_config(path)
        raw=load_json(args.inputs) if args.inputs.is_file() else None
        if args.inputs.is_file() and not isinstance(raw,dict):raise ValueError('inputs.json must contain a JSON object')
        cfg=public_config(base,overlay=raw);validate_titles(cfg)
        if not 1<=args.threads<=32:raise ValueError('threads must be between 1 and 32')
        build(cfg,args.out,threads=args.threads,full_verify=args.full_verify,approved=args.approved)
        if cfg!=base:
            with tempfile.NamedTemporaryFile('w',encoding='utf-8',dir=ROOT,prefix='.film-',delete=False) as target:
                target.write(json_text(cfg)); saved=Path(target.name)
            saved.replace(path)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as err:ap.error(str(err))

if __name__=='__main__':main()
