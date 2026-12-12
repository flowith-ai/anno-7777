"""Register approved mattes to the upscaled plates at six samples per draft pixel."""
from pathlib import Path
import os

import cv2 as cv
import numpy as np
from PIL import Image, ImageOps
from .prepare import ROOT, OUT, NAMES, FLEET, LUMA, u8, smooth

SS = 6
SIZE = (960 * SS, 402 * SS)
OUT_SIZE = (960 * 2, 402 * 2)


def plate_path(shot):
    return ROOT / 'assets/upscaled' / (NAMES[shot - 1] + ' · upscaled.png')


def load(path):
    with Image.open(path) as im:
        return np.array(im)


def output(path, array):
    tmp = path.with_suffix('.working.png')
    Image.fromarray(array).save(tmp, compress_level=1)
    os.replace(tmp, path)


def prepare(shot, folder):
    """The 1920 plates provide cleanup deltas and mattes only, never the final source raster."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f'S{shot}_plate.png'
    with Image.open(plate_path(shot)) as src:
        photo = src.convert('RGB')
        high = np.asarray(ImageOps.fit(photo, SIZE, Image.Resampling.LANCZOS))
        raw = np.asarray(ImageOps.fit(photo, OUT_SIZE, Image.Resampling.LANCZOS)) if shot in (1, 4, 6, 7) else None
    if raw is None:
        output(path, high)
        return
    clean = load(OUT / f'S{shot}_plate.png')
    delta = clean.astype('f4') - raw
    strength = None
    if shot == 1:
        # Blend out source detail only where the old light was directly retouched.
        yy, xx = np.ogrid[:804, :1920]
        edge = np.interp(xx / 2, [0,285,457,574,688,762,848,959], [-101,-15,37,68,99,123,144,156])
        strength = smooth(1.46,.48,((xx/2-762)/164)**2+((yy/2-119)/129)**2) * smooth(edge+2.,edge-1.7,yy/2)
    elif shot == 4:
        mask = load(OUT / 'S4_old_ship_mask.png').astype('f4') / 255
        strength = cv.GaussianBlur(cv.dilate(mask, np.ones((3, 3), 'u1')), (0, 0), .75)
    elif shot == 6:
        strength = smooth(2., 68., np.maximum(0., -delta @ LUMA)) * .79
    elif shot == 7:
        # The old suppression includes the recognizable circular UI; keep the real lanes.
        strength = smooth(1.7, 21., np.max(abs(delta), axis=2)) * .72
    # Work channel by channel, keeping the native high frequencies outside the repaired area.
    result = np.empty_like(high)
    if strength is not None:
        strength = cv.resize(strength.astype('f4'), SIZE, interpolation=cv.INTER_LINEAR)
    for c in range(3):
        hi = high[:,:,c].astype('f4')
        if strength is not None:
            lo = cv.resize(raw[:,:,c].astype('f4'), SIZE, interpolation=cv.INTER_CUBIC)
            hi += (lo-hi)*strength
        hi += cv.resize(delta[:,:,c], SIZE, interpolation=cv.INTER_CUBIC)
        result[:,:,c] = u8(hi)
    output(path, result)
    if shot == 6:
        # This retains the high-resolution texture in the warm street lights as they turn back on.
        out = np.empty_like(high)
        old = load(OUT / 'S6_lights.png').astype('f4')
        for c in range(3):
            weight = cv.resize(smooth(0., 14., old[:,:,c]), SIZE, interpolation=cv.INTER_LINEAR)
            out[:,:,c] = u8(np.maximum(0, high[:,:,c].astype('f4')-result[:,:,c]) * weight)
        output(folder / 'S6_lights.png', out)


def native_fleet(folder):
    """Keep the approved alpha and its exact framing; recover hull texture from original photography."""
    for j, name in enumerate(FLEET):
        src = load(ROOT / 'assets/fleet' / name)[:,:,:3]
        matte = load(OUT / f'fleet_{j}.png')
        h0,w0 = matte.shape[:2]
        ref = cv.resize(src,(1240,round(src.shape[0]*1240/src.shape[1])),interpolation=cv.INTER_AREA)
        # The foreground alpha zeroes the sky. Match only resolved interior hull pixels.
        binary = np.uint8(matte[:,:,3]>251)
        score = cv.matchTemplate(ref,matte[:,:,:3],cv.TM_SQDIFF_NORMED,mask=binary)
        _,_,(x,y),_=cv.minMaxLoc(score)
        if not np.isfinite(score[y,x]) or score[y,x]>.028:
            # Approved decoded matte is always packaged and remains the fail-safe.
            output(folder / f'fleet_{j}.png', matte)
            continue
        size=(2*w0,2*h0); big=cv.resize(matte,size,interpolation=cv.INTER_LINEAR)
        p=cv.resize(src,(ref.shape[1]*2,ref.shape[0]*2),interpolation=cv.INTER_LANCZOS4)[2*y:2*y+2*h0,2*x:2*x+2*w0]
        low=cv.resize(ref[y:y+h0,x:x+w0],size,interpolation=cv.INTER_CUBIC)
        k=smooth(204.,251.,big[:,:,3].astype('f4'))
        big[:,:,:3]=u8(big[:,:,:3]+(p.astype('f4')-low)*k[...,None]);output(folder / f'fleet_{j}.png',big)
