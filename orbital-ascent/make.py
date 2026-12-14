#!/usr/bin/env python3
"""Compose the title onto the baked final moments, then copy the locked picture and score."""
import argparse
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time
from PIL import Image
from scripts.film_config import FPS, HEIGHT, ROOT, SHOTS, SPANS, TITLE_START, TOTAL, WIDTH, json_text, public_config
from scripts import end_title
from verify import need, probe, require_tools, run, runtime_check, verified_cache


def ff(*args, **kwargs):
    return run(['ffmpeg','-nostdin','-hide_banner','-v','error','-y',*args],**kwargs)


def fifo_video(plate, dest, masks, roi, colors, threads):
    w,h=masks[0].size
    # Set the title colours in the same Rec.709 YUV basis as the baked picture. Only the title ROI is fed per frame.
    fg='[1:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[layer];'+f'[0:v][layer]overlay=x={roi[0]}:y={roi[1]}:format=yuv420:shortest=1[v]'
    args=['ffmpeg','-nostdin','-hide_banner','-v','error','-y','-threads','3','-i',plate,
          '-f','rawvideo','-pix_fmt','rgba','-video_size',f'{w}x{h}','-framerate',str(FPS),'-i','pipe:0',
          '-filter_complex_threads','2','-filter_complex',fg,'-map','[v]','-frames:v',str(TOTAL-TITLE_START),
          '-c:v','libx264','-threads:v',str(threads),'-preset','medium','-tune','film','-profile:v','high','-level:v','5.1',
          '-crf','16.5','-maxrate','11300k','-bufsize','13200k','-pix_fmt','yuv420p','-colorspace','bt709','-color_range','tv',
          '-color_trc','bt709','-color_primaries','bt709','-video_track_timescale','24000','-movflags','+faststart',dest]
    rgba = end_title.layers(masks, colors)
    blank=bytes(w*h*4)
    finished=end_title.render_alpha(masks,rgba,(1.,1.,.84)).tobytes()
    with sp.Popen([str(x) for x in args],stdin=sp.PIPE) as pipe:
        try:
            for i in range(TITLE_START,TOTAL):
                gain=end_title.opacity(i)
                data=blank if not any(gain) else (finished if gain==(1.,1.,.84) else end_title.render_alpha(masks,rgba,gain).tobytes())
                pipe.stdin.write(data)
        except BrokenPipeError:
            pass
        finally:
            try:pipe.stdin.close()
            except BrokenPipeError:pass
        rc=pipe.wait()
        need(rc==0,f'FFmpeg could not encode the title plate (exit {rc})')


def video_header(file):
    s=probe(file,'-select_streams','v:0','-show_streams','-show_data')['streams'][0]
    return s['extradata']


def with_tail_headers(tail, dest):
    """Inject headers only into the retitled tail. The three original clips remain packet-exact.

    This is needed if the host's libx264 emits different SPS/PPS. The output marks
    that case as avc3, the MP4 sample entry that permits in-band parameter sets.
    """
    temp=dest.parent/'tail_with_headers.ts'
    ff('-i',tail,'-map','0:v:0','-c:v','copy','-bsf:v','h264_mp4toannexb','-mpegts_flags','+resend_headers',temp)
    ff('-i',temp,'-map','0:v:0','-c:v','copy','-tag:v','avc3','-video_track_timescale',24000,dest)


def merge(paths, lengths, audio, title, outpath, scratch, *, in_band=False):
    def quote(path):return "'"+Path(path).resolve().as_posix().replace("'","'\\''")+"'"
    concat=scratch/'picture.ffconcat'
    concat.write_text('ffconcat version 1.0\n'+''.join(f'file {quote(p)}\nduration {n/FPS:.12f}\n' for p,n in zip(paths,lengths)),encoding='utf-8')
    sat='setts=pts=round(PTS/1000)*1000:dts=round(DTS/1000)*1000:duration=1000'
    ff('-f','concat','-safe','0','-auto_convert','0','-i',concat,'-i',audio,'-map','0:v:0','-map','1:a:0','-c','copy',
       '-bsf:v',sat,'-video_track_timescale','24000',*(['-tag:v','avc3'] if in_band else []),'-metadata',f'title={title}',
       '-metadata:s:a:0','title=Orbital Ascent (2)','-movflags','+faststart',outpath)


def build(config, out, *, threads=4, force_titles=False, full_verify=False, approved=None):
    then=time.monotonic(); require_tools(); end_title.validate_titles(config)
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.orbital-',dir=out) as workspace:
        tmp=Path(workspace)
        m,prefix,plate,default,audio=verified_cache(tmp, approved)
        use_default=(config==m['default_controls']) and not force_titles
        masks,roi,colors,layout=end_title.make_masks(config)
        alpha=Image.new('RGBA',(WIDTH,HEIGHT));alpha.paste(end_title.render_alpha(masks,end_title.layers(masks,colors),(1.,1.,.84)),roi[:2]);alpha.save(tmp/'title_overlay.png',compress_level=4)
        tail=default
        if not use_default:
            tail=tmp/'end.mp4';print('Compositing the final 182 frames on CPU…',flush=True)
            fifo_video(plate,tail,masks,roi,colors,threads)
        lengths=[SPANS[s][1]-SPANS[s][0] for s in SHOTS]
        in_band=False
        if video_header(prefix[0])!=video_header(tail):
            updated=tmp/'tail_headers.mp4';with_tail_headers(tail,updated);tail=updated;in_band=True
        master=tmp/'final_2560.mp4'
        merge([*prefix,tail],lengths,audio,config['title'],master,tmp,in_band=in_band)
        proof=tmp/'title_2560.png'
        ff('-ss','116.500000','-threads','3','-i',master,'-map','0:v:0','-frames:v','1','-threads','2','-update','1',proof)
        need(proof.stat().st_size>10000,'The title proof did not decode')
        check=runtime_check(master,prefix,audio,default_tail=default if use_default else None,full=full_verify)
        metadata={'film':config,'used_approved_title':use_default,'opening_frames_copied':TITLE_START,'encoded_title_frames':0 if use_default else TOTAL-TITLE_START,
                  'title_safe_roi_px':list(roi),'runtime_seconds':round(time.monotonic()-then,3),'runtime':'Python + Pillow + CPU FFmpeg', 'in_band_tail_headers':in_band}
        for name,value in [('title_layout.json',layout),('final_build.json',metadata),('final_qc.json',check)]:
            (tmp/name).write_text(json_text(value),encoding='utf-8')
        for name in ['title_overlay.png','title_2560.png','title_layout.json','final_build.json','final_qc.json','final_2560.mp4']:
            (tmp/name).replace(out/name)
    print(f'{out / "final_2560.mp4"} — {TOTAL} frames, {metadata["runtime_seconds"]:.1f} s',flush=True)
    return metadata


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('command',choices=['final'])
    p.add_argument('--config',type=Path,default=ROOT/'film.json');p.add_argument('--output',type=Path,default=ROOT/'out')
    p.add_argument('--threads',type=int,default=min(6,os.cpu_count() or 2));p.add_argument('--cache-only',action='store_true');p.add_argument('--master-only',action='store_true')
    p.add_argument('--approved',type=Path,help='An approved sibling film for a compact canvas package');p.add_argument('--full-verify',action='store_true');p.add_argument('--force-titles',action='store_true',help='Render even the shipped default treatment to compare the CPU layout')
    a=p.parse_args()
    try:
        need(1<=a.threads<=32,'threads must be between 1 and 32');build(public_config(a.config),a.output,threads=a.threads,force_titles=a.force_titles,full_verify=a.full_verify,approved=a.approved)
    except (OSError,ValueError,KeyError,sp.CalledProcessError) as error:p.error(str(error))

if __name__=='__main__':main()
