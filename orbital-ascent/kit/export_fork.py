#!/usr/bin/env python3
"""Copy the exact portable template payload to a new folder."""
import argparse
import tempfile
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.film_config import json_text,load_json
from verify import digest, need

INVENTORY=ROOT/'TEMPLATE_FILES.txt'
MAX_FILE=90_000_000
MAX_PACKAGE=400_000_000


def inventory_text(files):
    intro='# Orbital Ascent — exact community template inventory (decimal byte counts).\n# Copy with python3 kit/export_fork.py /path/to/empty-folder.\n'
    head=f'# Files: {len(files):04d}; total bytes: {sum(files.values()):012d}; largest file: {max(files.values()):012d} bytes.\n# bytes\trelative path\n'
    return intro+head+''.join(f'{n:012d}\t{p.as_posix()}\n' for p,n in sorted(files.items(),key=lambda q:q[0].as_posix()))


def export_fork(destination, approved=None):
    dest=Path(destination).expanduser().resolve()
    if dest.is_relative_to(ROOT): raise ValueError('Choose a destination outside the template')
    if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
        raise ValueError('The destination must be an empty directory')
    entries={}
    for row in INVENTORY.read_text(encoding='utf-8').splitlines():
        if not row or row.startswith('#'):continue
        size,name=row.split('\t',1);p=Path(name);n=int(size)
        if p.is_absolute() or '..' in p.parts or p in entries or not (0<=n<=MAX_FILE):
            raise ValueError(f'Invalid template inventory entry: {name}')
        entries[p]=n
    need(entries and sum(entries.values())<=MAX_PACKAGE,'Template inventory is missing or larger than 400 MB')
    metadata=Path('assets/master_cache/segments.json')
    with tempfile.TemporaryDirectory(prefix='orbital-export-') as name:
        src={p:ROOT/p for p in entries}
        missing={p for p,x in src.items() if not x.is_file()}
        if missing:
            spec=ROOT/'canvas_source.json'
            need(spec.is_file(),'Missing portable assets. Restore an intact copy of the package.')
            source=approved or ROOT.parent / load_json(spec)['approved_sibling']; m=load_json(ROOT/metadata)
            from scripts.hydrate import materialize,restored_assets
            cache=materialize(source,Path(name)/'restored',m)
            warmed=restored_assets(cache,m)
            need(missing<=set(warmed),f'Missing packaged file: {next(iter(missing-set(warmed)), "unknown")}')
            for p in missing:src[p]=warmed[p]
            # Different FFmpeg versions can write different MP4 containers around the same packets.
            # Sign the bytes actually exported while preserving the original named packet digests.
            records={Path(m['segments'][f'S{i}']['file']):m['segments'][f'S{i}'] for i in range(1,4)}
            records.update({Path('assets/master_cache/title_default/S4_2560.mp4'):m['approved_title'],Path('assets/approved_motion_audio.m4a'):m['audio']})
            for p in missing:
                x=src[p];records[p].update(bytes=x.stat().st_size,sha256=digest(x))
                entries[p]=x.stat().st_size
            revised=Path(name)/'segments.json';revised.write_text(json_text(m),encoding='utf-8');src[metadata]=revised;entries[metadata]=revised.stat().st_size
        if Path('film.json') in src: entries[Path('film.json')]=src[Path('film.json')].stat().st_size
        for p,n in entries.items():
            q=src[p];need(q.resolve().is_relative_to(ROOT) or q.resolve().is_relative_to(Path(name)),f'Invalid asset path: {p}')
            need(q.is_file() and q.stat().st_size==n,f'Missing or incomplete template file: {p}')
        entries[Path('TEMPLATE_FILES.txt')]=len(inventory_text(entries).encode())
        now=inventory_text(entries).encode();sizes=list(entries.values());gross=sum(sizes)
        need(len(now)==entries[Path('TEMPLATE_FILES.txt')] and max(sizes)<=MAX_FILE and gross<=MAX_PACKAGE,'Export exceeds a package size limit')
        for p in entries:
            q=dest/p;q.parent.mkdir(parents=True,exist_ok=True)
            if p==Path('TEMPLATE_FILES.txt'):q.write_bytes(now)
            else:shutil.copyfile(src[p],q)
    return len(entries),gross

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('destination',type=Path);a.add_argument('--approved',type=Path);x=a.parse_args()
    try:
        n,bytes_=export_fork(x.destination,x.approved);print(f'Exported {n} files, {bytes_:,} bytes to {x.destination}')
    except (OSError,ValueError) as err:a.error(str(err))
