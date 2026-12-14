"""Pillow version of the approved Blender title: calibrated outlines and frame curves."""
from functools import lru_cache
from pathlib import Path
import math
import struct
import unicodedata as ud
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont
from .film_config import ROOT, WIDTH, HEIGHT, FPS

FONT_PATH = ROOT / 'assets' / 'fonts'
FACES = {'latin': ('DejaVuSans.ttf', 0), 'sc': ('OrbitalTitleHan-SC.otf', 0), 'tc': ('OrbitalTitleHan-TC.otf', 0)}
FONT_LABEL = {'latin': 'DejaVu Sans', 'sc': 'Noto Sans CJK SC', 'tc': 'Noto Sans CJK TC'}
SS = 3
# The fade is the original Blender smoothstep in its own clock, then converted to film seconds.
CURVES = ((169.64, 171.36, 1.0), (170.46, 172.43, 1.0), (170.46, 171.93, .84))
NEUTRALS = ((195, 198, 201), (188, 192, 194))


@lru_cache(maxsize=3)
def coverage(which):
    """Union the Unicode format 4 and 12 tables of the exact face Pillow will load."""
    filename, face = FACES[which]
    path = FONT_PATH / filename
    data = path.read_bytes()
    def u16(o): return struct.unpack_from('>H', data, o)[0]
    def u32(o): return struct.unpack_from('>I', data, o)[0]
    try:
        if data[:4] == b'ttcf':
            if face >= u32(8): raise ValueError(f'Missing face {face}')
            base = u32(12 + face * 4)
        else:
            if face: raise ValueError(f'Missing face {face}')
            base = 0
        offset = next(u32(o+8) for o in range(base+12, base+12+16*u16(base+4), 16) if data[o:o+4] == b'cmap')
        tabs = {offset+u32(o+4) for o in range(offset+4, offset+4+8*u16(offset+2), 8) if u16(o) in (0,3)}
        cs = set()
        for p in tabs:
            fmt = u16(p)
            if fmt == 12:
                for i in range(p+16,p+16+12*u32(p+12),12):
                    lo,hi,gid = struct.unpack_from('>III',data,i)
                    cs.update(range(lo+int(not gid),hi+1))
            if fmt == 4:
                n = u16(p+6)//2
                end, start = p+14, p+16+2*n
                for i in range(n):
                    delta = u16(start+2*n+2*i)
                    word = start+4*n+2*i
                    r = u16(word)
                    lo,hi = u16(start+2*i),u16(end+2*i)
                    for cp in range(lo, min(hi,65534)+1):
                        g = u16(word+r+2*(cp-lo)) if r else cp
                        if (not r or g) and (g+delta)&65535: cs.add(cp)
        if not cs: raise ValueError('empty Unicode coverage')
    except (ValueError, StopIteration, struct.error) as error:
        raise ValueError(f'{filename}: could not read Unicode character coverage ({error})') from None
    return frozenset(cs)


def can_encode(char, encoding):
    try:
        char.encode(encoding)
        return True
    except UnicodeEncodeError:
        return False


def text_clusters(text):
    han = [c for c in text if 'IDEOGRAPH' in ud.name(c, '')]
    tc = sum(can_encode(c, 'big5') and not can_encode(c, 'gb2312') for c in han)
    sc = sum(can_encode(c, 'gb2312') and not can_encode(c, 'big5') for c in han)
    preferred = ('tc','sc') if tc > sc else ('sc','tc')
    groups = []
    for ch in text:
        if ud.category(ch).startswith('M') and groups: groups[-1] += ch
        else: groups.append(ch)
    chosen = []
    for g in groups:
        world = ord(g[0]) >= 0x2e80
        order = (*preferred,'latin') if world else ('latin',*preferred)
        face = next((f for f in order if all(ord(c) in coverage(f) and not ud.category(c).startswith('C') for c in g)), None)
        if face is None:
            bad = next((c for c in g if ud.category(c).startswith('C') or not any(ord(c) in coverage(f) for f in order)),g[-1])
            raise ValueError(f'Unsupported title character {bad!r} (U+{ord(bad):04X}); choose a glyph in the bundled Latin, SC, or TC fonts')
        chosen.append((g,face))
    return chosen


def validate_titles(config):
    picked = {}
    for field in ('title','subtitle'):
        try: picked[field] = text_clusters(config[field])
        except ValueError as error: raise ValueError(f'{field}: {error}') from None
    return picked


@lru_cache(maxsize=24)
def font(which, size):
    filename, face = FACES[which]
    return ImageFont.truetype(str(FONT_PATH / filename), size, index=face, layout_engine=ImageFont.Layout.BASIC)


def shifts(picked, sizes, tracking):
    x = 0.0
    placed, ink = [], []
    for text, which in picked:
        face = font(which, sizes[which])
        # Align CJK's larger em-box optically with Latin capitals in a mixed line.
        baseline = -round(sizes[which]*.06) if which != 'latin' else 0
        l,t,r,b = face.getbbox(text, anchor='ls')
        if l < r and t < b: ink.append((x+l, baseline+t, x+r, baseline+b))
        placed.append((x, baseline, text, which, face))
        x += face.getlength(text) + tracking
    if not ink: raise ValueError('The title line has no visible glyphs')
    return placed, tuple((min if i < 2 else max)(q[i] for q in ink) for i in range(4))


def tracked_line(picked, *, main):
    cx, cy = (1276,789) if main else (1279,890.4)
    nominal = (115,92,31.5) if main else (55,46,32.0)
    latin, cjk, tracking = nominal
    # Latin second lines have looser tracking than prose, while Han keeps the original measured gap.
    if not main and all(which=='latin' for _,which in picked): tracking = 13.6
    max_width, max_height = (1966,98) if main else (1612,58)
    scale = 1.
    for _ in range(10):
        sizes = {'latin': round(latin*SS*scale), 'sc':round(cjk*SS*scale), 'tc':round(cjk*SS*scale)}
        placed, bounds = shifts(picked, sizes, tracking*SS*scale)
        x1,y1,x2,y2 = bounds
        w,h = (x2-x1)/SS,(y2-y1)/SS
        if w <= max_width+.4 and h <= max_height+.4: break
        scale *= min(max_width/w,max_height/h,.99)*.996
    else: raise ValueError('The title does not fit the safe area')
    X, Y = cx*SS-(x1+x2)/2, cy*SS-(y1+y2)/2
    canvas = Image.new('L',(WIDTH*SS,HEIGHT*SS))
    draw = ImageDraw.Draw(canvas)
    for x,y,ch,_,face in placed:
        draw.text((round(X+x),round(Y+y)),ch,fill=255,font=face,anchor='ls')
    mask = canvas.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)
    return mask, {'ink_bounds_px':list(mask.getbbox()), 'font_sizes_px':{FONT_LABEL[k]:v/SS for k,v in sizes.items() if any(k==j for _,j in picked)},
                  'tracking_px':round(tracking*scale,2), 'font_runs': [{'text':t,'face':FONT_LABEL[w]} for t,w in picked]}


def separator():
    # Width and y coordinates measured from the approved vector render.
    im = Image.new('L',(WIDTH*SS,HEIGHT*SS))
    d=ImageDraw.Draw(im)
    d.polygon([(round(x*SS),round(y*SS)) for x,y in [(1285.6,817.3),(1290.15,817.3),(1274.5,866.6),(1269.85,866.6)]],fill=255)
    for left,right in ((1134.1,1236.45),(1323.55,1425.9)):
        d.rectangle((round(left*SS),round(840.08*SS),round(right*SS)-1,round(840.80*SS)-1),fill=255)
    return im.resize((WIDTH,HEIGHT),Image.Resampling.LANCZOS)


def make_masks(config):
    picked = validate_titles(config)
    main, p0 = tracked_line(picked['title'],main=True)
    sub, p1 = tracked_line(picked['subtitle'],main=False)
    sep=separator()
    # Long custom lines sometimes place a glyph on top of the original slash.
    # Keep the gold mark fixed and lift only the affected line within its title-safe area.
    testarea=(1265,813,1295,868)
    if ImageChops.multiply(main.crop(testarea),sep.crop(testarea)).getbbox():
        new = Image.new('L', main.size)
        dy = min(-1, 812-main.getbbox()[3]);new.paste(main,(0,dy));main=new
        p0['ink_bounds_px']=list(main.getbbox())
        p0['optical_lift_px']=-dy
    testarea=(1265,816,1295,874)
    if ImageChops.multiply(sub.crop(testarea),sep.crop(testarea)).getbbox():
        new=Image.new('L',sub.size);dy=max(1,870-sub.getbbox()[1]);new.paste(sub,(0,dy));sub=new
        p1['ink_bounds_px']=list(sub.getbbox());p1['optical_drop_px']=dy
    for p,s in ((p0,'title'),(p1,'subtitle')):p['text']=config[s]
    bb=[s.getbbox() for s in (main,sub,sep)]
    # Even coordinates keep the chroma sampling grid of the background intact.
    x1=max(0,(min(p[0] for p in bb)-2)//2*2);x2=min(WIDTH,(max(p[2] for p in bb)+3)//2*2)
    y1=max(0,(min(p[1] for p in bb)-2)//2*2);y2=min(HEIGHT,(max(p[3] for p in bb)+3)//2*2)
    roi=(x1,y1,x2,y2)
    colors=(*NEUTRALS,ImageColor.getrgb(config['accent_color']))
    return tuple(m.crop(roi) for m in (main,sub,sep)),roi,colors, [p0,p1]


def opacity(frame):
    t=168.8+1.86*(frame/FPS-112.55)
    results=[]
    for a,b,k in CURVES:
        u=max(0.,min(1.,(t-a)/(b-a)))
        results.append(k*u*u*(3.-2.*u))
    return tuple(results)


def layers(masks, colors):
    return tuple(Image.new('RGBA',m.size,(*c,255)) for m,c in zip(masks,colors))


def render_alpha(masks, rgba_layers, weights):
    base=Image.new('RGBA',masks[0].size)
    for q,r,a in zip(masks,rgba_layers,weights):
        if a <= 0.: continue
        r.putalpha(q if a>=1 else q.point([round(i*a) for i in range(256)]))
        base.alpha_composite(r)
    return base


def make_overlay(config, output):
    masks,roi,colors,report=make_masks(config)
    img=Image.new('RGBA',(WIDTH,HEIGHT))
    img.paste(render_alpha(masks,layers(masks,colors),(1.,1.,.84)),roi[:2])
    img.save(output,compress_level=4)
    return report
