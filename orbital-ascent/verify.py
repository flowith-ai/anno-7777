#!/usr/bin/env python3
"""Packet, clock and continuity checks for the protected Orbital Ascent template."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess as sp
from scripts.film_config import AUDIO, CACHE, ROOT, FPS, HEIGHT, SHOTS, SPANS, TOTAL, TITLE_START, WIDTH, json_text, load_json


class CheckError(ValueError):
    pass


def need(ok, message):
    if not ok:
        raise CheckError(message)


def digest(file):
    with Path(file).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def run(cmd, **kwargs):
    return sp.run([str(s) for s in cmd], check=True, **kwargs)


def probe(path, *args):
    return json.loads(run(['ffprobe','-v','error',*args,'-of','json',path],stdout=sp.PIPE).stdout)


def packet_rows(path, slot='v:0'):
    return probe(path,'-select_streams',slot,'-show_packets','-show_entries','packet=pts,dts,duration,flags,data_hash',
                 '-show_data_hash','SHA256')['packets']

def packet_digest(path, slot='v:0'):
    h=hashlib.sha256()
    for r in packet_rows(path, slot):
        h.update(f"{r.get('pts')} {r.get('dts')} {r.get('duration')} {r['data_hash']}\n".encode('ascii'))
    return h.hexdigest()


def require_tools():
    for t in ('ffmpeg','ffprobe'):
        need(shutil.which(t), f'{t} is required and must be on PATH')


def verified_cache(workspace=None, approved=None):
    """The signed size and digest are checked before any encoding takes place."""
    m=load_json(CACHE/'segments.json')
    def checked(path, spec):
        need(path.is_file(),f'Missing protected asset: {path.name}. Copy the complete template first.')
        need(path.stat().st_size==spec['bytes'] and digest(path)==spec['sha256'],f'Protected asset changed: {path.name}. Restore it from the template.')
        return path
    sources=[(CACHE/'2560'/f'{s}.mp4', m['segments'][s], 'v:0') for s in SHOTS[:-1]]
    sources.extend([(CACHE/'title_default'/'S4_2560.mp4',m['approved_title'],'v:0'), (AUDIO,m['audio'],'a:0')])
    unavailable=[p for p,_,_ in sources if not p.is_file()]
    restored=None
    if unavailable and workspace is not None:
        from scripts.hydrate import materialize
        compact=ROOT/'canvas_source.json'
        need(compact.is_file(),'Missing a protected file in the portable template. Re-extract the full package.')
        source=approved or ROOT.parent / load_json(compact)['approved_sibling']
        restored=materialize(source, Path(workspace)/'reuse', m)
    def pick(path, row, slot):
        if path.is_file() or restored is None:
            return checked(path,row)
        candidate=restored/path.relative_to(ROOT)
        need(packet_digest(candidate,slot)==row['packet_sha256'],f'The restored packets for {path.name} do not match the approved film')
        return candidate
    prefix=[]
    for name in SHOTS[:-1]:
        row=m['segments'][name]
        need((row['start'],row['end'])==SPANS[name],f'Invalid frame span for {name}')
        prefix.append(pick(CACHE/'2560'/f'{name}.mp4',row,'v:0'))
    s4=m['segments']['S4']
    need((s4['start'],s4['end'])==(TITLE_START,TOTAL),'Invalid title cache span')
    clean=checked(CACHE/'2560'/'S4_clean.mp4',s4)
    default=pick(CACHE/'title_default'/'S4_2560.mp4',m['approved_title'],'v:0')
    audio=pick(AUDIO,m['audio'],'a:0')
    return m, prefix, clean, default, audio


def runtime_check(path, prefix, audio, *, default_tail=None, full=False):
    info=probe(path,'-show_streams','-show_format')
    streams=info.get('streams',[])
    need(len(streams)==2 and streams[0]['codec_type']=='video' and streams[1]['codec_type']=='audio','Expected a picture and one stereo score')
    v,a=streams
    need((v.get('codec_name'),v.get('width'),v.get('height'),v.get('r_frame_rate'),v.get('time_base'),v.get('pix_fmt'))==('h264',WIDTH,HEIGHT,'24/1','1/24000','yuv420p'),'Expected 2560×1072 H.264 yuv420p at 24 fps')
    need(all(v.get(k)=='bt709' for k in ('color_space','color_transfer','color_primaries')) and v.get('color_range')=='tv','Expected limited-range Rec.709')
    need((a.get('codec_name'),a.get('time_base'),a.get('sample_rate'),a.get('channels'))==('aac','1/48000','48000',2),'Expected AAC stereo at 48 kHz')
    need(int(a['duration_ts'])==120*48000,'Audio duration changed')
    need(float(info['format']['duration'])==TOTAL/FPS,'Film duration changed')
    vx=packet_rows(path)
    need(len(vx)==TOTAL,'Unexpected number of video packets')
    need(sorted(int(r['pts']) for r in vx)==list(range(0,TOTAL*1000,1000)),'Video is missing a frame or does not have even 24 fps timestamps')
    nd=[]; nx=0
    for p,n in zip(prefix,[SPANS[s][1]-SPANS[s][0] for s in SHOTS[:-1]]):
        rows=packet_rows(p)
        need(len(rows)==n and len(rows)==len(vx[nx:nx+n]),f'Unexpected cache length: {p.name}')
        need([r['data_hash'] for r in rows]==[r['data_hash'] for r in vx[nx:nx+n]],f'Locked picture packets changed: {p.name}')
        for r,q in zip(rows,vx[nx:nx+n]):
            need(int(r['pts'])+nx*1000==int(q['pts']),f'Locked picture timing changed: {p.name}')
        nd.append({'clip':p.name,'start_frame':nx,'frames':n,'passed':True})
        nx+=n
    if default_tail:
        need([r['data_hash'] for r in packet_rows(default_tail)]==[r['data_hash'] for r in vx[nx:]],'Approved ending changed')
    ora=packet_rows(audio,'a:0'); got=packet_rows(path,'a:0')
    need(len(ora)==len(got) and all(tuple(x.get(k) for k in ('data_hash','pts','duration'))==tuple(y.get(k) for k in ('data_hash','pts','duration')) for x,y in zip(ora,got)),'The locked AAC packets or timeline changed')
    if full:
        frames=probe(path,'-select_streams','v:0','-show_frames','-show_entries','frame=best_effort_timestamp').get('frames',[])
        need([int(f['best_effort_timestamp']) for f in frames]==list(range(0,TOTAL*1000,1000)),'The full decode did not return 2,880 evenly timed frames')
    return {'checks':'passed','file':Path(path).name,'width':WIDTH,'height':HEIGHT,'fps':FPS,'frames':TOTAL,'duration_seconds':TOTAL/FPS,
            'codec':'H.264 / Rec.709','reused_clips':nd,'identical_locked_picture_packets':nx if not default_tail else TOTAL,
            'retitled_frames':0 if default_tail else TOTAL-TITLE_START,'identical_original_aac_packets':len(ora),
            'full_frame_decode_verified':full,'file_bytes':Path(path).stat().st_size,'sha256':digest(path)}


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('command',choices=['final']);a.add_argument('--dir',default='out',type=Path);a.add_argument('--master-only',action='store_true')
    x=a.parse_args()
    try:
        from tempfile import TemporaryDirectory
        require_tools();prior=x.dir/'final_build.json'
        cfg=load_json(prior) if prior.is_file() else {}
        with TemporaryDirectory(prefix='orbital-check-') as tmp:
            _,p,_,d,s=verified_cache(tmp)
            check=runtime_check(x.dir/'final_2560.mp4',p,s,default_tail=d if cfg.get('used_approved_title') else None,full=True)
        (x.dir/'final_qc.json').write_text(json_text(check),encoding='utf-8');print(json_text(check),end='')
    except (OSError,ValueError,sp.CalledProcessError,KeyError) as err: a.error(str(err))

if __name__=='__main__':main()
