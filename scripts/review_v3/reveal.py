"""S5: project the original open Dyson painting; retain the v3 prominence and flare timing."""
import math
import cv2 as cv
import numpy as np
from render import X, Y, W, H, U, OUT, LUMA, img, smooth

END = 131 / 24
# Seconds within S5, camera centre in coordinates of the source crop, and magnification.
TIMES = (0., .50, 1.17, 1.94, 2.52, 3.08, 4.25, END)
CENTRE_X = (219., 248., 338., 441., 468., 480., 480., 480.)
CENTRE_Y = (304., 299., 274., 237., 214., 201., 201., 201.)
ZOOM = (2.23, 2.14, 1.82, 1.405, 1.195, 1.105, 1.037, 1.)


def spline(values,t):
    # Monotone C1 Hermite, with a soft start and a lens that comes to rest at the end.
    delta = np.diff(values) / np.diff(TIMES)
    tang = [0.]+[2*a*b/(a+b) if a*b>0 else 0. for a,b in zip(delta,delta[1:])]+[0.]
    j = min(len(TIMES)-2,np.searchsorted(TIMES,t,side='right')-1)
    d = TIMES[j+1]-TIMES[j]; u = (t-TIMES[j])/d
    return (2*u**3-3*u**2+1)*values[j]+(u**3-2*u**2+u)*d*tang[j]+(-2*u**3+3*u**2)*values[j+1]+(u**3-u**2)*d*tang[j+1]


def prepare(shot):
    fg = img(OUT/'S5_foreground.png').astype('f4')/255.
    shot.foreground = fg
    # The depth is blended into the one inverse map along the existing girders. This
    # moves the real scaffold faster but never exposes a hole or a duplicate grid.
    small=cv.resize(fg,(960,402),interpolation=cv.INTER_AREA)
    near=cv.dilate(small,np.ones((17,17),'u1'))
    shot.scaffold_depth = np.minimum(1.,cv.GaussianBlur(near,(0,0),13.5)*1.18)
    yy,xx=np.mgrid[:402,:960].astype('f4');shot.shell_xy=(xx,yy)
    angles=np.linspace(-np.pi,np.pi,4097,dtype='f4'); table=np.zeros_like(angles)
    for j,v in enumerate((-2.85,-2.52,-2.17,-1.36,-.92,-.47,.17,.57,1.02,1.59,2.06,2.66)):
        table+=np.exp(-(1-np.cos(angles-v))*(184+19*(j%4)))*(1. if j in (1,4,6,9) else .46)
    shot.rays = table


def projection(shot,t):
    cx,cy,z=(spline(v,t) for v in (CENTRE_X,CENTRE_Y,ZOOM))
    # Keep the lens inside the actual photograph even between control points.
    cx=float(np.clip(cx,480/z,960-480/z));cy=float(np.clip(cy,201/z,402-201/z))
    mx=np.ascontiguousarray((X-480.)/z+cx,dtype='f4')
    my=np.ascontiguousarray((Y-201.)/z+cy,dtype='f4')
    if t<3.45:
        d=cv.remap(shot.scaffold_depth,mx,my,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        v=1-float(smooth(0.,3.45,t));mx-=13.*v*d;my+=4.5*v*d
    return np.clip(mx,0,959.99),np.clip(my,0,401.99)


def draw(shot,a,fx,t):
    if t>=END-1e-7:
        return
    x,y=shot.find(554,201)
    front=shot.warp(shot.foreground,s=2)
    decay=1-float(smooth(4.12,END,t))
    if t>1.54:
        # Optical shimmer only on the photographed prominence, with real steel held out.
        mx,my=shot.mx,shot.my
        region=np.exp(-(((mx-551)/109)**2+((my-207)/100)**2))
        z=smooth(.13,.68,region)*(1-smooth(.60,.94,region))*smooth(1.64,2.25,t)*(1-smooth(4.75,END,t))*(1-.98*front)
        dm=z*(1.03*np.sin(my*.11-t*3.4)+.56*np.sin(mx*.083+t*2.8))
        dn=z*(1.31*np.sin(mx*.079+t*3.1))
        a[:]=cv.remap(shot.p,np.float32((mx+dm)*shot.plate_scale),np.float32((my+dn)*shot.plate_scale),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE).astype('f4')/255.
    if t<.62:
        return
    edge=float(smooth(.62,1.98,t)); opened=float(smooth(1.72,3.,t)); pulse=math.exp(-((t-3.)/.127)**2) if t>2.63 else 0.
    l=a@LUMA
    # Same lens pulse and ray directions as v3, attached to the real aperture instead of generated cell seams.
    xx,yy=shot.shell_xy; r=np.hypot(xx-x,yy-y)
    idx=np.clip(((np.arctan2(yy-y,xx-x)+np.pi)*(4096/(2*np.pi))+.5).astype('i4'),0,4096)
    ray=shot.rays[idx]*np.exp(-r/(75+49*pulse))*smooth(14,39,r)*decay*(.010*edge+.018*opened+.56*pulse)
    if U!=1:ray=cv.resize(ray,(W,H),interpolation=cv.INTER_LINEAR)
    ray*= (.53+.47*smooth(.09,.67,l))*(1.-.84*front)
    fx+=ray[...,None]*np.float32([1.,.84,.65])
    shot.optical(fx,x,y,112.,decay*(.010*edge+.029*opened+.78*pulse),1.03,warm=(1.,.85,.65),clip=1.-.77*front)
    shot.optical(fx,x,y,51.,decay*(.042*edge+.118*opened+1.39*pulse),1.02,warm=(1.,.95,.88),clip=smooth(.25,.84,l)*(1.-.94*front))
