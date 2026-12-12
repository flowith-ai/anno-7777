"""Native two-line titles, with local Inter and CJK subsets and pixel-fit text."""
from functools import lru_cache
from pathlib import Path
import struct
import unicodedata
from PIL import Image, ImageColor, ImageDraw, ImageFont
from .film_config import ROOT

FONTS=ROOT/'assets/fonts'
FONT_NAMES=('Inter-Light.otf','Inter-Regular.otf','AnnoCJK-SC.ttf','AnnoCJK-TC.ttf')
FONT_LABELS={'latin':'Inter','sc':'Anno CJK SC','tc':'Anno CJK TC'}
CREDIT_LINES=('Made with Codex · GPT-6.3 Astra on Flowith','Matte paintings: Nano Banana 3')


@lru_cache
def cmap(path):
    """Read format 4/12 from these SFNT OpenType files; never rely on synthetic tofu glyphs."""
    b=Path(path).read_bytes()
    h=lambda p:struct.unpack_from('>H',b,p)[0]
    i=lambda p:struct.unpack_from('>I',b,p)[0]
    offset=next(i(t+8) for t in range(12,12+16*h(4),16) if b[t:t+4]==b'cmap')
    tables=sorted({offset+i(t+4) for t in range(offset+4,offset+4+8*h(offset+2),8) if h(t) in (0,3)},key=h,reverse=True)
    for p in tables:
        if h(p)==12:
            c=set()
            for t in range(p+16,p+16+12*i(p+12),12):
                first,last,gid=struct.unpack_from('>III',b,t);c.update(range(first+(gid==0),last+1))
            return c
        if h(p)==4:
            n=h(p+6)//2;end=p+14;start=end+2*n+2;delta=start+2*n;off=delta+2*n;c=set()
            for k in range(n):
                t=off+2*k;d,r=h(delta+2*k),h(t);a,z=h(start+2*k),h(end+2*k)
                for cp in range(a,z+1):
                    if cp==65535:continue
                    if r:
                        glyph=h(t+r+2*(cp-a));gid=(glyph+d)&65535 if glyph else 0
                    else:gid=(cp+d)&65535
                    if gid:c.add(cp)
            return c
    raise ValueError(f'{path.name} has no supported Unicode cmap')


def font_maps():
    return {'latin':cmap(FONTS/FONT_NAMES[0]),'sc':cmap(FONTS/FONT_NAMES[2]),'tc':cmap(FONTS/FONT_NAMES[3])}


def preferred_cjk(text,maps):
    # A line with more Traditional-only ideographs uses the Traditional forms.
    # Mixed text and tied lines have both fonts available, defaulting to SC.
    score=0
    for c in text:
        cp=ord(c)
        if 0x3400<=cp<=0x9FFF or cp>=0x20000:
            score+=(cp in maps['tc'])-(cp in maps['sc'])
    return 'tc' if score>0 else 'sc'


def unsupported(c):
    return ValueError(f'Unsupported title character {c!r} (U+{ord(c):04X}): the bundled fonts do not contain it. Choose a supported character.')


def text_faces(text,maps):
    primary=preferred_cjk(text,maps)
    cjk=(primary,'tc' if primary=='sc' else 'sc')
    clusters=[]
    for ch in text:
        if unicodedata.category(ch).startswith('M') and clusters:clusters[-1]+=ch
        else:clusters.append(ch)
    picked=[]
    for cluster in clusters:
        order=(*cjk,'latin') if ord(cluster[0])>=0x2e80 else ('latin',*cjk)
        which=next((f for f in order if all(ord(c) in maps[f] for c in cluster)),None)
        if which is None:
            bad=next((c for c in cluster if not any(ord(c) in maps[f] for f in order)),cluster[-1])
            raise unsupported(bad)
        picked.append((cluster,which))
    return picked


def validate_titles(cfg):
    maps=font_maps()
    for key in ('title','subtitle'):
        try:text_faces(cfg[key],maps)
        except ValueError as exc:raise ValueError(f'{key}: {exc}') from None


def layout(picked,n,tracking,base,faces):
    runs=[];x=0.;left=float('inf');right=float('-inf')
    for ch,which in picked:
        f=faces[which]
        # The CJK text sits above Inter's baseline by a small optical correction.
        y=base-round(n*.055) if which!='latin' else base
        l,t,r,b=f.getbbox(ch,anchor='ls')
        if l!=r and t!=b:left=min(left,x+l);right=max(right,x+r)
        runs.append((x,y,ch,which,f));x+=f.getlength(ch)+tracking
    if left==float('inf'):raise ValueError('Title line has no visible glyphs')
    return runs,left,right


def make_overlay(cfg,out):
    im=Image.new('RGBA',(2560,1072));d=ImageDraw.Draw(im)
    il,ir,sc,tc=(FONTS/name for name in FONT_NAMES)
    maps=font_maps(); report=[]
    def face(path,n,weight=340):
        f=ImageFont.truetype(str(path),n)
        if path in (sc,tc):f.set_variation_by_axes([weight])
        return f
    def line(text,size,base,tracking,color,path,max_width,weight=350):
        n=size; picked=text_faces(text,maps)
        while n>=10:
            faces={f:face({'latin':path,'sc':sc,'tc':tc}[f],n,weight) for f in {x[1] for x in picked}}
            runs,left,right=layout(picked,n,tracking*n/size,base,faces)
            if right-left<=max_width:break
            n=min(n-1,max(10,int(n*max_width/(right-left))))
        else:raise ValueError(f'Title too wide: {text}')
        shift=1280-(left+right)/2; bounds=[];glyphs=[]
        for x,y,ch,which,font in runs:
            d.text((round(x+shift),y),ch,font=font,fill=color,anchor='ls')
            l,t,r,b=font.getbbox(ch,anchor='ls')
            if l!=r and t!=b:bounds.append((round(x+shift)+l,y+t,round(x+shift)+r,y+b))
            glyphs.append({'text':ch,'font':FONT_LABELS[which],'baseline':y})
        report.append({'text':text,'size_px':n,'ink_bounds':[min(q[0] for q in bounds),min(q[1] for q in bounds),max(q[2] for q in bounds),max(q[3] for q in bounds)],'glyphs':glyphs})
    accent=ImageColor.getrgb(cfg['accent_color'])
    tinted=tuple(round(.30*c+.70*k) for c,k in zip(accent,(226,225,222)))
    line(cfg['title'],120,291,15.,(244,240,231,255),il,2112,335)
    line(cfg['subtitle'],45,378,12.5,(*tinted,252),il,2112,365)
    d.rectangle((1224,422,1335,423),fill=(*accent,211))
    line(CREDIT_LINES[0],23,464,.76,(179,185,193,255),ir,2112)
    line(CREDIT_LINES[1],21,496,.87,(155,165,177,255),ir,2112)
    im.save(out,compress_level=3)
    return report
