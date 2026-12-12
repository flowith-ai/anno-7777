"""Render one independently cacheable ANNO shot, at draft or native final resolution."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

from . import render as photo
from . import master_assets
from .prepare import ROOT


def load_shot(shot, cfg, width, height, source=None):
    photo.configure(width,height,source,final=width==2560)
    # These modules are also used by the archived v3 reproducibility script.
    sys.modules['render']=photo
    from scripts.review_v3 import fleet,reveal
    for mod in (fleet,reveal):
        for k in ('W','H','X','Y','U'):
            setattr(mod,k,getattr(photo,k))

    class MasterShot(photo.Shot):
        def prepare_fleet(self):
            fleet.prepare(self, source if width==2560 else None)

        def prepare_shell(self):
            self.plate_scale=photo.SS
            reveal.prepare(self)

        def maps(self,u,n):
            return reveal.projection(self,n/24.) if self.i==5 else super().maps(u,n)

        def fleet(self,a,u):
            return fleet.draw(self,a,u*109/24,air_depth=True)

        def shell(self,a,fx,u):
            return reveal.draw(self,a,fx,u*reveal.END)
    return MasterShot(shot,cfg)


def video_options(threads,crf=16):
    args=['-an','-c:v','libx264','-threads',str(threads),'-crf',str(crf),'-preset','veryfast',
          '-pix_fmt','yuv420p','-color_range','tv','-color_primaries','bt709','-color_trc','bt709',
          '-colorspace','bt709','-video_track_timescale','12288','-g','48','-sc_threshold','0']
    if crf: args+=['-profile:v','high']
    return args


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--shot',type=int,choices=range(1,9),required=True)
    p.add_argument('--width',type=int,choices=(960,2560),required=True)
    p.add_argument('--frames',type=int,required=True)
    p.add_argument('--preroll',type=int,default=0)
    p.add_argument('--hold',type=int,default=0)
    p.add_argument('--threads',type=int,default=2)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--samples',type=int,nargs='+')
    a=p.parse_args();h=a.width*402//960
    photo.cv.setNumThreads(a.threads)
    if a.width==2560:
        # This work folder is outside the shared project; it can be cleared without losing the release caches.
        if not (a.source/f'S{a.shot}_plate.png').exists() or (a.shot==6 and not (a.source/'S6_lights.png').exists()):
            master_assets.prepare(a.shot,a.source)
        if a.shot==4 and not all((a.source/f'fleet_{j}.png').exists() for j in range(4)):
            master_assets.native_fleet(a.source)
    s=load_shot(a.shot,{'tone_preset':'reference'},a.width,h,a.source if a.width==2560 else None)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    if a.samples is not None:
        from PIL import Image
        for f in a.samples:
            im=s.frame(f,a.frames,0.)
            Image.fromarray(im).save(a.output.parent/f'S{a.shot}_{f:03}.jpg',quality=94,subsampling=0)
        return
    crf=0 if a.shot==8 and a.width==2560 else 16  # title-free base; the title encoder is always CRF 16
    opts=video_options(a.threads,crf)
    cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-filter_threads','1',
         '-f','rawvideo','-pixel_format','rgb24','-video_size',f'{a.width}x{h}','-framerate','24','-i','-',
         '-vf','scale=out_color_matrix=bt709:out_range=tv',*opts,str(a.output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        try:
            for f in range(a.frames):
                q=float(photo.np.clip((f-(a.frames-a.preroll)+.15)/max(1,a.preroll-1),0,1)) if a.preroll else 0.
                im=s.frame(f,a.frames,q)
                proc.stdin.write(im.tobytes())
            for _ in range(a.hold):
                proc.stdin.write(im.tobytes())
        finally:
            proc.stdin.close()
            if proc.wait():raise RuntimeError(f'S{a.shot} encoder failed')


if __name__=='__main__':main()
