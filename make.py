#!/usr/bin/env python3
"""Build ANNO 7777 from local assets; a title change only encodes S8."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from scripts.film_config import AUDIO,FPS,ROOT,SHOTS,SPANS,TOTAL,configuration,public_config
from verify import FORMATS,announce,audio_hash,check_film

ASSETS=ROOT/'assets'; REVIEW=ROOT/'review'; DEFAULT_CACHE=ASSETS/'master_cache'


def run(*args,**kw):
    return subprocess.run([str(x) for x in args],check=True,**kw)


def ff(*args,**kw):
    return run('ffmpeg','-nostdin','-hide_banner','-v','error','-y',*args,**kw)


def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def atomic_text(path, data):
    temp=path.with_name('.'+path.name+'.tmp');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');temp.replace(path)


def ends(shot):
    a,b=SPANS[shot];return a,b+12*(shot=='S5')


def key_for(shot):
    # Shape and source hashes are independent of film.json and independent for each shot's assets.
    common=['scripts/photo_motion/'+n+'.py' for n in ('render','shot','master_assets','prepare')]
    names=['Extreme close view along the dark…','Low aerial shot skimming above the…','Breaking out beneath a vast cloud deck…','Looking down a ceremonial avenue lined…','A partially built Dyson shell around a…','From high orbit, a planet completely…','A spiral galaxy seen at an angle from…','Minimal dark frame for a title card-…']
    i=int(shot[-1]); name=names[i-1]
    f= common+['assets/upscaled/'+name+' · upscaled.png',f'assets/photo_motion/{shot}_planes.png']
    if i in (1,4,6,7):f+=[f'assets/photo_motion/{shot}_plate.png']
    if i in (2,3):f+=['assets/photo_motion/cloud.png']
    if i==4:
        f+=['scripts/review_v3/fleet.py', 'assets/photo_motion/ships.json','assets/photo_motion/S4_sky.png','assets/photo_motion/S4_old_ship_mask.png']
        for pattern in ('assets/photo_motion/fleet_*.png','assets/photo_motion/tiny/*.png','assets/fleet/*.png'):
            f += [str(p.relative_to(ROOT)) for p in sorted(ROOT.glob(pattern))]
    if i==5:f+=['scripts/review_v3/reveal.py','assets/photo_motion/S5_foreground.png']
    if i==6:f+=['assets/motion/S6_distance.png','assets/photo_motion/S6_lights.png']
    if i==7:f+=['assets/photo_motion/S7_routes.png','assets/photo_motion/S7_route_rgb.png']
    h=hashlib.sha256(str((shot,ends(shot),FPS,'native-6x-rec709-v1-crf16')).encode())
    for file in f:
        h.update(file.encode());h.update(bytes.fromhex(digest(ROOT/file)))
    return h.hexdigest()


def encoding(threads=3):
    return ['-an','-c:v','libx264','-threads',str(threads),'-crf','16','-preset','veryfast','-profile:v','high','-pix_fmt','yuv420p',
            '-color_range','tv','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',
            '-video_track_timescale','12288','-g','48','-sc_threshold','0']


def cache_paths(cache,shot):
    if shot=='S8':return {'2560':cache/'2560'/'S8_clean.mp4'}
    return {w:cache/w/(shot+'.mp4') for w in ('2560','1920')}


def valid(meta, cache, shot, key, widths):
    info=meta.get(shot,{})
    if not key or info.get('input_sha256')!=key:return False
    ps=cache_paths(cache,shot)
    return all(ps[w].is_file() and info.get('clips',{}).get(w)==digest(ps[w]) for w in widths if w in ps)


def encode_shot(shot, widths, cache, src, key, threads):
    a,b=SPANS[shot];start=time.monotonic();ps=cache_paths(cache,shot)
    for p in ps.values():p.parent.mkdir(parents=True,exist_ok=True)
    target=ps['2560'];tmp=target.with_name('.'+target.stem+'.working.mp4')
    env={**os.environ,'OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
    # The same shot is always projected from the bundled source plates, regardless of previous drafts.
    run(sys.executable,'-m','scripts.photo_motion.shot','--shot',shot[-1],'--width','2560',
        '--frames',b-a,'--hold',12 if shot=='S5' else 0,'--preroll',14 if shot=='S2' else 0,
        '--threads',threads,'--source',src,'--output',tmp,cwd=ROOT,env=env)
    tmp.replace(target)
    if '1920' in ps and '1920' in widths:
        sm=ps['1920'];sm_tmp=sm.with_name('.'+sm.stem+'.working.mp4')
        ff('-filter_threads','1','-threads',threads,'-i',target,'-vf','scale=1920:804:flags=lanczos',*encoding(threads),sm_tmp)
        sm_tmp.replace(sm)
    info={'input_sha256':key,'clips':{w:digest(ps[w]) for w in widths if w in ps},'frames':ends(shot)[1]-a}
    print(f'{shot}: rendered from the upscaled plate in {time.monotonic()-start:.1f}s',flush=True)
    return info


def title_clip(cfg, base, work, widths):
    from scripts.end_title import make_overlay
    overlay=work/'title_overlay.png'; proof=make_overlay(cfg,overlay)
    pieces={w:work/('S8_'+w+'.mp4') for w in widths}
    # S8 starts at frame 679. Fade from 28.600s and reach zero at 30.958s.
    graph=('[1:v]format=rgba,fade=t=in:st=0.308333333:d=0.375:alpha=1,'
           'fade=t=out:st=2.108333333:d=0.558333333:alpha=1[text];'
           '[0:v][text]overlay=shortest=1:format=yuv420[v]')
    ff('-filter_complex_threads','2','-threads','3','-i',base,'-loop','1','-framerate','24','-i',overlay,
       '-filter_complex',graph,'-map','[v]','-frames:v',70,*encoding(),pieces['2560'])
    if '1920' in widths:
        ff('-filter_threads','2','-threads','3','-i',pieces['2560'],'-vf','scale=1920:804:flags=lanczos',*encoding(),pieces['1920'])
    return pieces,proof



def title_cache_key(cfg,clean):
    from scripts.end_title import FONTS,FONT_NAMES
    only_title_version='fade28.60-30.958-crf16-a1'
    parts=[json.dumps(cfg,sort_keys=True),digest(clean),digest(ROOT/'scripts/end_title.py'),only_title_version]
    return hashlib.sha256(('\n'.join(parts+[digest(FONTS/f) for f in FONT_NAMES])).encode()).hexdigest()


def get_titled(cfg,cache,work,widths,force=False):
    base=cache_paths(cache,'S8')['2560'];key=title_cache_key(cfg,base)
    slot=cache/'.titles'/key;shipped=cache/'title_default';names={w:f'S8_{w}.mp4' for w in widths}
    if not force:
        for folder in (slot,shipped):
            try:
                info=json.loads((folder/'title.json').read_text(encoding='utf-8'))
                paths={w:folder/name for w,name in names.items()}
                if info['key']==key and all(digest(path)==info['clips'][w] for w,path in paths.items()):
                    print('S8: reused the matching end title',flush=True)
                    return paths,info['layout']
            except (OSError,ValueError,KeyError):pass
    print('S8: encoding the title treatment',flush=True)
    files,layout=title_clip(cfg,base,work,widths)
    slot.mkdir(parents=True,exist_ok=True)
    previous={}
    if not force:
        try:previous=json.loads((slot/'title.json').read_text())['clips']
        except (OSError,ValueError,KeyError):pass
    paths={w:slot/name for w,name in names.items()}
    for w,path in paths.items():shutil.copyfile(files[w],path)
    atomic_text(slot/'title.json',{'key':key,'clips':{**previous,**{w:digest(p) for w,p in paths.items()}},'layout':layout})
    return paths,layout

def assemble(clip_files, path, title):
    li=path.with_suffix('.ffconcat')
    def line(s):return "file '"+str(clip_files[s].resolve()).replace("'","'\\''")+"'\nduration "+f'{(ends(s)[1]-ends(s)[0])/FPS:.12f}'+'\n'
    li.write_text('ffconcat version 1.0\n'+''.join(line(s) for s in SHOTS),encoding='utf-8')
    # ffconcat uses microseconds. Snap any one-tick rounding error to the original CFR grid.
    snap='setts=pts=round(PTS/512)*512:dts=round(DTS/512)*512:duration=512'
    ff('-f','concat','-safe','0','-i',li,'-i',AUDIO,'-map','0:v:0','-map','1:a:0','-c','copy',
       '-bsf:v',snap,'-video_track_timescale','12288','-movflags','+faststart','-metadata','title='+title,path)


def title_still(master,target):
    ff('-ss',f'{713/FPS:.12f}','-i',master,'-frames:v',1,'-threads','2','-update','1',target)


def sheet(master,out):
    from PIL import Image, ImageDraw, ImageFont
    path=ASSETS/'fonts/Inter-Regular.otf';h1=ImageFont.truetype(str(path),41);h2=ImageFont.truetype(str(path),23);label=ImageFont.truetype(str(path),18)
    w,h=352,148;pad=35;cols=7;stride=w+14;dy=h+38;nt=(TOTAL-1)//12+1
    img=Image.new('RGB',(2*pad+cols*stride-14,134+((nt+cols-1)//cols)*dy+pad),'#101720');d=ImageDraw.Draw(img)
    d.text((pad,21),'ANNO 7777   /   MASTER CONTACT SHEET',font=h1,fill='#F3EFE6')
    d.text((pad,78),'2560 × 1072   /   24 FPS   /   ONE FRAME EVERY 0.5 S',font=h2,fill='#B5C4CF')
    data=ff('-threads','4','-i',master,'-filter_threads','2','-vf',f'select=not(mod(n\\,12)),scale={w}:{h}:flags=lanczos',
            '-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-',stdout=subprocess.PIPE).stdout
    unit=w*h*3
    if len(data)!=nt*unit:raise ValueError(f'Contact sheet: expected {nt} frames, got {len(data)//unit}')
    from scripts.film_config import shot_at
    for i in range(nt):
        x=pad+i%cols*stride;y=134+i//cols*dy;fr=i*12; t=f'{i/2:04.1f}';shot='HOLD' if 552<=fr<564 else shot_at(fr)
        img.paste(Image.frombytes('RGB',(w,h),data[i*unit:(i+1)*unit]),(x,y));d.text((x,y+h+6),f'{t} S   /   {shot}',font=label,fill='#FFBD76' if shot=='HOLD' else '#CFD8DE')
    img.save(out,quality=94,subsampling=0,optimize=True)


def final(args):
    for tool in ('ffmpeg','ffprobe'):
        if not shutil.which(tool):raise RuntimeError(f'{tool} is required')
    then=time.monotonic();out=args.output.resolve();cache=args.cache.resolve();cfg=public_config(args.config)
    out.mkdir(parents=True,exist_ok=True);cache.mkdir(parents=True,exist_ok=True)
    cache_only=args.cache_only or not (ROOT/'scripts/photo_motion/shot.py').is_file()
    if cache_only and args.shot:raise ValueError('--shot needs the full rebuild package')
    widths=('2560',) if args.master_only or (cache_only and not (cache/'1920').is_dir()) else ('2560','1920')
    manifest=cache/'segments.json'
    try:meta=json.loads(manifest.read_text(encoding='utf-8'))
    except (OSError,ValueError):meta={}
    if not isinstance(meta,dict):raise ValueError('Invalid segment index')
    stale=[];runs=[];reused=[]
    # Forks only ship verified video segments. No plate or rebuild-code digest is needed to play them.
    keys={s:(meta.get(s,{}).get('input_sha256') if cache_only else key_for(s)) for s in SHOTS}
    available={s:valid(meta,cache,s,keys[s],widths) for s in SHOTS}
    for s in SHOTS:
        if (args.shot and s in args.shot) or (not args.shot and not available[s]):stale.append(s)
        elif available[s]:reused.append(s);print(f'{s}: reused'+(' (title-free base)' if s=='S8' else ''),flush=True)
    if cache_only and stale:
        raise RuntimeError('Missing or invalid cached shots: '+', '.join(stale)+'. Restore the listed clips and index from the template package.')
    audio=audio_hash(AUDIO)
    with tempfile.TemporaryDirectory(prefix='anno7777-build-') as td:
        work=Path(td);src=work/'photo';jobs=args.jobs
        def render(need):
            if not need:return
            with ThreadPoolExecutor(max_workers=min(jobs,len(need))) as pool:
                futures={s:pool.submit(encode_shot,s,widths,cache,src,keys[s],max(1,min(2,(os.cpu_count() or 4)//jobs))) for s in need}
                for s,f in futures.items():
                    try:meta[s]=f.result()
                    except Exception:
                        atomic_text(manifest,meta)
                        raise
                    available[s]=True;runs.append(s)
            atomic_text(manifest,meta)
        render(stale)
        missing=[s for s in SHOTS if not available[s]]
        if missing:raise RuntimeError('Other cache segments missing: '+', '.join(missing)+'. Run make.py final to restore them.')
        titled=layout=None
        for attempt in range(2):
            if titled is None:titled,layout=get_titled(cfg,cache,work,widths,force=attempt>0)
            paths={w:work/f'final_{w}.mp4' for w in widths}
            for w,target in paths.items():
                clips={s:cache_paths(cache,s)[w] for s in SHOTS[:-1]};clips['S8']=titled[w]
                assemble(clips,target,cfg['title'])
            reports=[]
            for w,path in paths.items():
                r=check_film(path,FORMATS[path.name],audio);announce(r);reports.append(r)
            if all(r['result']=='PASS' for r in reports):break
            bad=sorted({s for r in reports for s in r['failed_shots']})
            if attempt or not bad or cache_only:
                atomic_text(out/'final_qc_failed.json',reports)
                raise RuntimeError('Master failed verification. See final_qc_failed.json; no failed master was published.')
            print('Repairing only: '+', '.join(bad),flush=True)
            render(bad)
            if 'S8' in bad:titled=None
        title_still(paths['2560'],work/'title_2560.png')
        if not args.master_only:sheet(paths['2560'],work/'final_sheet.jpg')
        for k in (*[p.name for p in paths.values()],'title_2560.png',*(() if args.master_only else ('final_sheet.jpg',))):shutil.copyfile(work/k,out/k)
        atomic_text(out/'final_qc.json',reports);atomic_text(out/'title_layout.json',layout)
    elapsed=round(time.monotonic()-then,2)
    atomic_text(out/'final_build.json',{'elapsed_seconds':elapsed,'rendered_from_plates':runs,'reused_segments':reused,
        'title_composite':'S8 only','profiles':list(widths),'encoded_video':'libx264 High CRF 16 yuv420p','audio':'approved AAC-LC, 320 kb/s encoder target, packets copied','film':cfg})
    print(f'Complete in {elapsed:.2f}s → {out}',flush=True)
    return 0


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('profile',choices=('draft','final'),nargs='?',default='final');p.add_argument('--output',type=Path,default=REVIEW)
    p.add_argument('--config',type=Path);p.add_argument('--cache',type=Path);p.add_argument('--master-only',action='store_true')
    p.add_argument('--cache-only',action='store_true',help='Validate and reuse the shipped clips without loading rebuild assets')
    p.add_argument('--shot',choices=SHOTS,action='append');p.add_argument('--jobs',type=int,choices=range(1,9),default=max(1,min(4,(os.cpu_count() or 4)//2)))
    p.add_argument('--resume',action='store_true',help='Final always reuses valid cache segments');p.add_argument('--legacy-v1',action='store_true');p.add_argument('--stills',action='store_true')
    args,rest=p.parse_known_args()
    if args.stills:
        return run(sys.executable,ROOT/'scripts/make_stills.py',args.profile,*(['--resume'] if args.resume else []),*(['--output',args.output] if args.output!=REVIEW else []),*[y for s in args.shot or [] for y in ('--shot',s)],*rest).returncode
    if rest:p.error('unrecognized arguments: '+' '.join(rest))
    try:
        if args.profile=='draft':
            from scripts.draft_archive import render
            return render(configuration(args.config),args.output,args.shot,args.resume,args.cache or Path(tempfile.gettempdir())/'anno7777-draft',not args.legacy_v1)
        args.cache=args.cache or DEFAULT_CACHE
        return final(args)
    except (OSError,ValueError,RuntimeError,subprocess.CalledProcessError) as exc:
        print(f'ANNO: {exc}',file=sys.stderr);return 1


if __name__=='__main__':sys.exit(main())
