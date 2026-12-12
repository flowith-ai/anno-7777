#!/usr/bin/env python3
"""Copy the exact template inventory into a new empty folder."""
import argparse
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]


def export(dest):
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError(f'Destination must be an empty directory: {dest}')
    if dest.resolve().is_relative_to(ROOT):
        raise ValueError('Choose a destination outside the source project')
    entries={}
    for row in (ROOT/'TEMPLATE_FILES.txt').read_text(encoding='utf-8').splitlines():
        if not row or row.startswith('#'):continue
        size,name=row.split('\t',1);p=Path(name)
        if p.is_absolute() or '..' in p.parts or p in entries:
            raise ValueError(f'Invalid inventory path: {name}')
        entries[p]=int(size)
    if not entries:raise ValueError('The template inventory is empty')
    for p,size in entries.items():
        origin=ROOT/p
        if not origin.resolve().is_relative_to(ROOT) or not origin.is_file() or origin.stat().st_size!=size:
            raise ValueError(f'Listed file is missing or has the wrong size: {p}')
    for p in entries:
        target=dest/p;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/p,target)
    return len(entries),sum(entries.values())


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('destination',type=Path);a=ap.parse_args()
    try:
        count,size=export(a.destination)
        print(f'Exported {count} files, {size:,} bytes: {a.destination}')
    except (OSError,ValueError) as err:ap.error(str(err))
