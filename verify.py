#!/usr/bin/env python3
"""Decode and verify the finished masters. Point to the affected shot when a video check fails."""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from fractions import Fraction
from scripts.film_config import AUDIO, FPS, ROOT, SHOTS, SPANS, TOTAL, shot_at

FORMATS={'final_2560.mp4': (2560,1072),'final_1920.mp4':(1920,804)}
VIDEO_TB=12288
FRAME_TICKS=VIDEO_TB//FPS


def call(*args, **kw):
    return subprocess.run([str(x) for x in args],check=True,capture_output=True,**kw)


def audio_hash(file):
    return call('ffmpeg','-nostdin','-v','error','-i',file,'-map','0:a:0','-c:a','copy',
                '-f','hash','-hash','sha256','-',text=True).stdout.strip().split('=')[1]


def check_film(path, size=None, approved_hash=None):
    path=Path(path); size=size or FORMATS[path.name]
    failures=[];bad=set(); metrics={}
    def mark(frames):
        for f in frames:
            s=shot_at(f)
            if s:bad.add(s)
    if not path.is_file():
        return {'result':'FAIL','file':path.name,'errors':['file missing'],'failed_shots':[]}
    try:
        v=json.loads(call('ffprobe','-v','error','-show_streams','-show_format','-of','json',path,text=True).stdout)
        video=next(x for x in v['streams'] if x['codec_type']=='video')
        audio=next(x for x in v['streams'] if x['codec_type']=='audio')
        if len(v['streams'])!=2:failures.append('expected one video stream and one audio stream')
        if (video['codec_name'],video['profile'],video['pix_fmt'])!=('h264','High','yuv420p'):
            failures.append('video is not H.264 High yuv420p')
        if (video['width'],video['height'])!=size:failures.append('incorrect video dimensions')
        if Fraction(video['avg_frame_rate'])!=FPS or Fraction(video['r_frame_rate'])!=FPS:
            failures.append('video is not exactly 24 fps')
        duration=float(video['duration']); audio_seconds=float(audio['duration']); container_seconds=float(v['format']['duration'])
        if abs(duration-TOTAL/FPS)>.00015 or abs(container_seconds-TOTAL/FPS)>.0015 or abs(audio_seconds-31.2)>.0015:
            failures.append('incorrect audio, video or container duration')
        if audio['codec_name']!='aac' or int(audio['sample_rate'])!=48000 or audio['channels']!=2:
            failures.append('audio is not AAC 48 kHz stereo')
        packets=json.loads(call('ffprobe','-v','error','-select_streams','v:0','-show_packets',
                             '-show_entries','packet=pts,duration','-of','json',path,text=True).stdout)['packets']
        tb=Fraction(video['time_base']); got=[round(int(x['pts'])*tb*VIDEO_TB) for x in packets]; expected={i*FRAME_TICKS for i in range(TOTAL)}
        absent=expected.difference(got)
        if absent or len(got)!=TOTAL or any(round(int(x['duration'])*tb*VIDEO_TB)!=FRAME_TICKS for x in packets):
            failures.append('missing, doubled or mis-timed video frames');mark(x//FRAME_TICKS for x in absent)
        metrics.update(width=video['width'],height=video['height'],fps=float(Fraction(video['avg_frame_rate'])),
                       frames=len(got),seconds=duration,video_profile=video['profile'],pix_fmt=video['pix_fmt'],
                       audio_seconds=audio_seconds,container_seconds=container_seconds)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.CalledProcessError) as ex:
        failures.append(f'stream probe: {ex}')
    try:
        # blackframe checks every decoded frame, including a single black frame at a cut or at EOF.
        scan=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-loglevel','info','-nostats','-threads','4',
                             '-filter_threads','2','-xerror','-i',str(path),'-map','0:v:0','-vf','blackframe=amount=99:threshold=25',
                             '-an','-progress','pipe:1','-f','null','-'],capture_output=True,text=True)
        black=list(map(int,re.findall(r'frame:(\d+)\s+pblack:',scan.stderr)))
        n=max([0]+[int(x) for x in re.findall(r'^frame=\s*(\d+)',scan.stdout,re.M)])
        metrics.update(decoded_frames=n,black_frames=black)
        if black:
            failures.append(f'{len(black)} black frame(s)');mark(black)
        if scan.returncode or n!=TOTAL:
            failures.append(f'decode did not finish cleanly ({n}/{TOTAL} frames)')
            if not bad and n<TOTAL:mark([n])
    except OSError as ex:
        failures.append(f'video decode: {ex}')
    try:
        m=call('ffmpeg','-nostdin','-hide_banner','-i',path,'-vn','-af',
               'loudnorm=I=-14:TP=-1:LRA=10:print_format=json','-f','null','-',text=True)
        d=json.loads(re.findall(r'\{[^{}]*"input_i"[^{}]*\}',m.stderr)[-1]); loud=float(d['input_i']); peak=float(d['input_tp'])
        pkt=audio_hash(path); expected=approved_hash or audio_hash(AUDIO)
        metrics.update(integrated_lufs=loud,true_peak_dbtp=peak,aac_packet_sha256=pkt,
                       approved_audio_identical=pkt==expected,impacts_seconds=[3.,8.2,23.5,26.])
        if not -14.20<=loud<=-13.80:failures.append(f'loudness {loud:g} LUFS misses -14 ±0.2 LUFS')
        if not peak<=-1.:failures.append(f'true peak {peak:g} dBTP exceeds -1 dBTP')
        if pkt!=expected:failures.append('approved AAC packets do not match')
        # AAC has a codec transition at both endpoints. Test the silent interior, leaving 25 ms at each end.
        raw=call('ffmpeg','-nostdin','-v','error','-ss','23.025','-i',path,'-t','0.45','-map','0:a:0','-c:a','pcm_s16le','-f','s16le','-').stdout
        pcm=array('h',raw); metrics['silence_interior_peak_int16']=max(map(abs,pcm),default=0)
        if len(pcm)<43000 or metrics['silence_interior_peak_int16']>5:failures.append('23.0–23.5 s silence check failed')
    except (ValueError,KeyError,IndexError,OSError,subprocess.CalledProcessError) as ex:
        failures.append(f'audio verification: {ex}')
    return {'result':'FAIL' if failures else 'PASS','file':path.name,**metrics,
            'errors':failures,'failed_shots':sorted(bad)}


def announce(report):
    if report['result']=='PASS':
        print(f"{report['file']}: PASS — {report['decoded_frames']} frames, {report['seconds']:.6f}s, "
              f"0 black frames, {report['integrated_lufs']:.2f} LUFS / {report['true_peak_dbtp']:.2f} dBTP",flush=True)
    else:
        print(f"{report['file']}: FAIL — " + '; '.join(report['errors']),flush=True)
        if report['failed_shots']:
            print('Retry only the affected shot(s): python3 make.py final' + ''.join(' --shot '+s for s in report['failed_shots']),flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('profile',choices=('draft','final'));p.add_argument('--dir',type=Path);p.add_argument('--file',type=Path,action='append');p.add_argument('--report',type=Path);p.add_argument('--master-only',action='store_true');p.add_argument('--stills',action='store_true');p.add_argument('--clips',action='store_true');p.add_argument('--shot',choices=SHOTS,action='append');a=p.parse_args()
    if a.profile=='draft' or a.stills or a.clips:
        from scripts.still_verify_archive import main as verify_older
        return verify_older()
    directory=a.dir or ROOT/'review'; paths=a.file or [directory/f for f in FORMATS if not a.master_only or f=='final_2560.mp4']
    reports=[check_film(f,FORMATS.get(f.name,(2560,1072))) for f in paths]
    for r in reports:announce(r)
    if a.report:a.report.write_text(json.dumps(reports,indent=2)+'\n',encoding='utf-8')
    return any(r['result']=='FAIL' for r in reports)


if __name__=='__main__':sys.exit(main())
