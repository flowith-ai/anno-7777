"""Photo-based 2.5D remaster: source projections, cutout cards and restricted optical effects."""
from pathlib import Path
import argparse,glob,json,math,os,subprocess,sys
import cv2 as cv
import numpy as np
from PIL import Image
if __package__:
 from .prepare import ROOT,OUT,SS,NODES,EDGES,APERTURE,LUMA,smooth,u8,blur,read
else:
 from prepare import ROOT,OUT,SS,NODES,EDGES,APERTURE,LUMA,smooth,u8,blur,read
W,H=960,402
Y,X=np.mgrid[:H,:W].astype('f4')
U=1.0
SOURCE=OUT
FINAL=False

def _configuration():
 if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
 from scripts.film_config import configuration
 return configuration()

def configure(width,height,source=None,final=False):
 global W,H,Y,X,U,SS,SOURCE,FINAL
 W,H=width,height;U=W/960.;Y,X=np.mgrid[:H,:W].astype('f4');X/=U;Y/=U
 SOURCE=source or OUT;FINAL=final;SS=6 if final else 2

def raster(p):return tuple(round(x*U) for x in p)
def stroke(n):return max(1,round(n*U))
def grainblur(a,s):return blur(a,s*U)

RING=[(470,413),(586,383),(713,347),(822,287),(900,219),(934,158),(928,119),(895,81),(835,58),(773,46),(698,41),(622,41),(547,46),(471,55),(385,75)]

def img(path):
 with Image.open(path) as q:return np.array(q)
def ease(t):return float(smooth(0,1,t))
def affine(cx,cy,w,a,sz):
 h0,w0=sz; h=w*h0/w0; c=math.cos(a);s=math.sin(a);return np.float32([[w/w0*c,-h/h0*s,cx-w*.5*c+h*.5*s],[w/w0*s,h/h0*c,cy-w*.5*s-h*.5*c]])
def mix(a,b,k):return a+(b-a)*k

def blend_rect(dst,tex,mat,alpha=1.,haze=0., tint=(.49,.56,.62),shadow=None):
 h,w=tex.shape[:2]; A=mat
 C=np.array([[0,0],[w,0],[0,h],[w,h]])@A[:,:2].T+A[:,2]; x0=max(0,math.floor(C[:,0].min())-5);y0=max(0,math.floor(C[:,1].min())-5);x1=min(W,math.ceil(C[:,0].max())+5);y1=min(H,math.ceil(C[:,1].max())+5)
 if x0>=x1 or y0>=y1:return
 M=A.copy();M[:,2]-=[x0,y0];q=cv.warpAffine(tex,M,(x1-x0,y1-y0),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT);a=np.clip(q[:,:,3:]*alpha,0,1)
 if shadow is None:
  rgb=q[:,:,:3]*alpha*(1-haze)+np.array(tint,dtype='f4')*(a*haze);dst[y0:y1,x0:x1]=dst[y0:y1,x0:x1]*(1-a)+rgb
 else:dst[y0:y1,x0:x1]=np.maximum(dst[y0:y1,x0:x1],a[:,:,0]*shadow)

class AgX:
 def __init__(self,seed):
  import PyOpenColorIO as ocio
  fn=os.environ.get('ANNO_OCIO') or next(iter(glob.glob('/opt/blender/*/datafiles/colormanagement/config.ocio')),None)
  if fn is None:raise FileNotFoundError('Set ANNO_OCIO to Blender’s datafiles/colormanagement/config.ocio')
  c=ocio.Config.CreateFromFile(fn)
  def proc(d):
   t=ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX',direction=d);t.setLooksBypass(True);return c.getProcessor(t).getDefaultCPUProcessor()
  self.forward=proc(ocio.TRANSFORM_DIR_FORWARD);self.inverse=proc(ocio.TRANSFORM_DIR_INVERSE);rng=np.random.default_rng(seed);self.grains=np.float32([np.clip(rng.normal(0,1,(H,W)),-3.,3.) for _ in range(9 if FINAL else 15)]);self.stillgrain=np.float32(rng.normal(0,1,(H,W)))
 def output(self,a,fx,n,bias=0.):
  z=np.ascontiguousarray(np.clip(a,.0024,.993),dtype='f4'); self.inverse.applyRGB(z);np.maximum(z,0,out=z)
  y=z@LUMA; light=np.minimum(1,y*.34)
  z*=np.dstack([1.026+.036*light,1.011+.009*light,1.002-.028*light]).astype('f4')*(1.+bias)
  z+=fx;self.forward.applyRGB(z);l=z@LUMA; grain=(.6*self.stillgrain+.52*self.grains[n%len(self.grains)])*(.00245+.0015*np.sqrt(np.clip(l,0,1)));z+=grain[...,None];return u8(z*255)

class Shot:
 def __init__(self,i,c):
  self.i=i;self.cfg=c;self.srgb=AgX(38395+i);self.p=img(SOURCE/f'S{i}_plate.png');a=img(OUT/f'S{i}_planes.png').astype('f4')/255
  if FINAL:a=cv.resize(a,(W,H),interpolation=cv.INTER_LINEAR)
  # One inverse lookup, compositing continuous weights as a stitched reprojection. No stacked RGB ghosting.
  self.layers=np.dstack([1-a[:,:,0],a[:,:,0]-a[:,:,1],a[:,:,1]-a[:,:,2],a[:,:,2]-a[:,:,3],a[:,:,3]]).astype('f4')
  self.depth=np.ascontiguousarray(self.layers@np.float32([0,.25,.5,.75,1.]));self.rng=np.random.default_rng(777+i);self.phase=0.;self.tex={}
  if i in (2,3):self.cloud=img(OUT/'cloud.png').astype('f4')/255; self.cloud_soft=blur(self.cloud@LUMA,4.8)
  if i==4:self.prepare_fleet()
  if i==5:self.prepare_shell()
  if i==6:
   self.light=img(SOURCE/'S6_lights.png');self.dist=img(ROOT/'assets/motion/S6_distance.png').astype('f4')/65535.;self.ring=np.array(RING,'f4')
  if i==7:
   self.rout=img(OUT/'S7_routes.png').astype('f4')/255
   self.route_rgb=img(OUT/'S7_route_rgb.png').astype('f4')/255
   self.source_route_ss=2
   self.path=[(np.array(NODES[a],dtype='f4'),np.array(NODES[b],dtype='f4')) for a,b in EDGES]; r=self.rng; self.stars=np.column_stack([r.uniform(0,960,540),r.uniform(0,402,540),r.uniform(.15,1.1,540),r.uniform(.12,1.,540)])
 def prepare_fleet(self):
  self.ships=[];self.little=[];self.sky=img(OUT/'S4_sky.png').astype('f4')/255
  for j in range(4):
   a=img(OUT/f'fleet_{j}.png').astype('f4')/255.;a[:,:,:3]*=a[:,:,3:];self.ships.append(a)
  for name,x,y,w,h in json.loads((OUT/'ships.json').read_text()):
   if max(w,h)<3.0:continue
   a=img(OUT/'tiny'/name).astype('f4')/255.;a[:,:,:3]*=a[:,:,3:];self.little.append((a,x,y,w,h))
 def prepare_shell(self):
  self.closed=img(OUT/'S5_closed.png'); self.aperture=img(OUT/'S5_aperture.png').astype('f4')/255;self.foreground=img(OUT/'S5_foreground.png').astype('f4')/255
  self.cells=[]
  for z in sorted((OUT/'cells').glob('*.png')):self.cells.append(img(z).astype('f4')/255.)
  self.place=json.loads((OUT/'cells.json').read_text());self.celltex=[]
  for j,(cx,cy,k,rx,ry) in enumerate(self.place):
   a=self.cells[k];h,w=a.shape[:2];xx,yy=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h)); m=np.zeros((h,w),'u1'); pv=[(-.50,-.87),(.50,-.87),(.99,-.02),(.50,.87),(-.50,.87),(-.99,-.02)]
   # Point-up pitch; art is sampled from the original left/right hull and naturally varies tile by tile.
   pts=np.int32([(w*(.5+.465*x),h*(.5+.47*y)) for x,y in [(0,-1),(.866,-.50),(.866,.5),(0,1),(-.866,.50),(-.866,-.50)]]);cv.fillPoly(m,[pts],255,cv.LINE_AA); alpha=blur(m.astype('f4')/255,.62);
   ys,xs=slice(h//4,3*h//4),slice(w//4,3*w//4);mid=np.median((a@LUMA)[ys,xs]); target=.24+.030*np.sin(cx*.016+cy*.012)+.021*np.cos(cy*.025)+.02*np.sin(j*.67);rgb=np.clip((a-mid)*.61+target,0,1); near=cv.erode(m,np.ones((4,4),'u1')); rim=(m-near).astype('f4')/255.;rgb=rgb*(1-.31*rim[...,None]);self.celltex.append(np.dstack([rgb*alpha[...,None],alpha]).astype('f4'))
 def maps(self,u,n):
  i=self.i; depth=self.depth;u1=ease(u); sx=1.; dx=dy=0.;
  if i==1:
   cx,cy=686.,121.;v=(u*.65+u1*.35);sx=1.024+v*(.181+.047*depth);dx=6.*v-7.2*depth*v;dy=-.9*v+2.7*depth*v
  elif i==2:
   cx,cy=493.,126.;sx=1.003+u*(.130+.070*depth);dx=-3.2*u+5.6*depth*u;dy=-.5*u+4.*depth*u
  elif i==3:
   cx,cy=546.,150.;sx=1.014+u*(.097+.045*depth);dx=2.2+7.1*u-5.2*depth*u;dy=-4.2*u
  elif i==4:
   cx,cy=480.,229.;sx=1.015+u*(.067+.081*depth);dx=-2.0*u+3.7*depth*u;dy=-1.4*u
  elif i==5:
   cx,cy=549.,200.;sx=1.014+u*(.102+.064*depth);dx=3.1*u-3.45*depth*u;dy=.7*u-1.*depth*u
  elif i==6:
   cx,cy=514.,209.;sx=1.008+u*(.093+.038*depth);dx=2*u;dy=-.9*u
  elif i==7:
   k=1-ease(min(1,u/.98));cx,cy=480.,201.; sx=1.+1.2*k;dx=(480.-555.)*sx*k;dy=(201.-145.)*sx*k
  else:
   cx,cy=493.,201.;sx=1.+.119*u1;dx=0;dy=0;
  xm=np.ascontiguousarray((cx+(X-cx-dx)/sx),dtype='f4');ym=np.ascontiguousarray((cy+(Y-cy-dy)/sx),dtype='f4')
  return xm,ym
 def find(self,x,y):
  # Invert the display→source mapping locally. The same surface motion is shared with moving picture elements.
  a,b=float(x),float(y)
  for _ in range(13):
   outx=max(0,min(round(a*U),W-1));outy=max(0,min(round(b*U),H-1));xd=self.mx[outy,outx]+(a-outx/U)/self.avg;yd=self.my[outy,outx]+(b-outy/U)/self.avg;a+=(x-xd)*.88;b+=(y-yd)*.88
  return a,b
 def warp(self,t,s=None,linear=cv.INTER_LINEAR):
  s=SS if s is None else s
  return cv.remap(t,self.mx*s,self.my*s,linear,borderMode=cv.BORDER_REFLECT_101)
 def optical(self,t,x,y,rad,strength,aspect=1.,warm=(1.,.84,.64),clip=None):
  d=((X-x)/rad)**2+((Y-y)/(rad*aspect))**2; a=np.exp(-d*2.3).astype('f4')*strength
  if clip is not None:a*=clip
  t+=a[:,:,None]*np.array(warm,dtype='f4');return a
 def streak(self,t,x,y,strength,length=220):
  h=np.exp(-((Y-y)/.76)**2)*np.exp(-abs(X-x)/length);h+=np.exp(-((Y-y)/2.48)**2)*np.exp(-abs(X-x)/(length*.56))*.18;h*=strength;t+=h[...,None]*np.float32([.82,.94,1.]);
 def carlight(self,u):
  y=np.zeros((H,W),'f4');road=[[(27,391),(140,343),(219,300),(285,264)],[(449,394),(471,358),(467,327),(450,279)],[(541,296),(577,270),(632,251),(681,230)],[(797,357),(803,322),(818,287),(839,256)]]
  for j,path in enumerate(road):
   p=np.array(path,'f4');
   for k in range(13):
    q=(k/13+u*(.49+.097*j)+.17*j)%1*(len(p)-1);z=int(q);v=mix(p[z],p[z+1],q-z);x,b=self.find(*v);a=1. if k%3 else .66;shade=.62+min(1.,v[1]/400)*.60;cv.line(y,raster((x-1,b)),raster((x+1,b-1)),float(a*shade),stroke(1),cv.LINE_AA)
  return grainblur(y,.71)
 def cloudcard(self,a,u,pre=0):
  if self.i==2 and pre>.0001:
   # This is the last fourteen pre-roll frames. A textured cloud bank first crosses the foreground, then fills it.
   n=float(pre); tc=cv.remap(self.cloud,545.+X*.86+n*197.,480.+Y*1.13-n*152,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
   l=tc@LUMA; fil=grainblur(l,4+6*n);cloud=np.dstack([.54+fil*.45,.60+fil*.42,.64+fil*.39]); rim=(X*(.63/960)+Y*(.38/402)+.18*(fil-.5));m=n*(.63+.37*smooth(1.28,.32,rim+.77-1.79*n));a[:]=mix(a,cloud,m[...,None]);return
  if self.i!=3:return
  # Hold the photographed shaft geometry; thin edge cloud fragments use the cloud atlas and travel independently.
  dense=self.cloud_soft;tc=cv.remap(dense,200.+X*.73+324.*u,278.+Y*1.21-108*u,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
  left=np.exp(-((X+27-7*np.sin(5*u)) /160.)**2-((Y-75+76*u)/27.)**2);right=np.exp(-(((X-998)/173.)**2+((Y-(332-70*u))/19.)**2));m=np.clip((left+right)*smooth(.48,.75,tc)*.30,0,.27)
  a[:]=mix(a,np.dstack([.55+tc*.28,.61+tc*.26,.67+tc*.24]),m[...,None]);
  if u<.035:
   cov=(1-smooth(0,.035,u))*.22;sweep=smooth(.46,.94,tc+(1-Y/402)*.22);a[:]=mix(a,np.float32([.75,.80,.83]),(cov*sweep)[...,None]);
  light=np.exp(-((X-(635.-.78*Y))/103.)**2-(Y/185.)**2);a[:]*=1+(.013+.026*math.sin(6.2*u))*light[...,None]
 def fleet(self,a,u):
  # Source photographs are alpha cards. Near subjects have physical shutter sample blur; alpha drives their shadows.
  h=np.zeros((H,W),'f4'); q=[]
  for k,img,x,y,w,vel,offset in [(0,self.ships[0],414,415,558,-.105,0.0),(1,self.ships[1],683,474,486,.225,.13)]:
   def pose(t,vel=vel,x=x,y=y,w=w,k=k):
    g=np.clip((t-vel)/.82,-.24,1.30);g=.79*g+.21*g*g;return x-116*g,y-574*g,w*(1-.42*g),(-.08 if k==0 else .01)-.13*g
   bx,by,bw,an=pose(u);q.append((img,pose,bx,by,bw,an,k))
   A=affine(bx,by,bw,an,img.shape[:2]); S=np.float32([[.75,.51,111+32*k],[.05,.30,271-9*k]]); A=S@np.vstack([A,[0,0,1]]); blend_rect(h,img,A,shadow=.8)
  h=blur(h,8.2);yy=Y/H;xx=abs(X/W-.5);ground=smooth(.64,.88,yy)*(1-smooth(.055+yy*.19,.12+yy*.35,xx));feet=smooth(.62,.78,yy)*(1-smooth(.72,.965,yy))*smooth(.235,.395,xx);a*=1-(h*(.39*ground+.18*feet))[...,None]
  base=a.copy();
  for n,(im,x,y,w,h0) in enumerate(self.little):
   z=.6+((n*23)%17)/22.;sx,sy=self.find(x+(3.8+z*5)*u,y-(1.5+z*.8)*u);blend_rect(a,im,affine(sx+w*.5,sy+h0*.5,max(2.8,(w+3)*self.avg),.015*(u-.5),im.shape[:2]),alpha=.58,haze=.22,tint=(.59,.66,.70))
  for k,(j,x,y,width,speed,tilt,mist) in enumerate([(2,461,105,207,-266,-.13,.20),(3,547,64,188,-194,.14,.32),(2,761,54,166,-159,-.10,.38),(3,298,73,131,154,.03,.45),(2,547,32,113,112,-.10,.47),(3,707,103,245,-165,.15,.13)]):
   x0,y0=self.find(x+speed*(u-.46),y-31*u+(k%3)*6*u);im=self.ships[j]; c=.83 if k<3 else .94;blend_rect(a,im,affine(x0,y0,width*(1.+.17*u),tilt+.055*u,im.shape[:2]),alpha=c,haze=mist,tint=(.64,.70,.74))
  a[:]=mix(base,a,self.warp(self.sky)[...,None]);
  for im,pose,bx,by,bw,an,k in q:
   # Recompute averaged alpha alone, avoiding an opaque/unpremultiplied fringe.
   alpha=np.zeros((H,W),'f4')
   for t in np.linspace(-.0054,.0054,5):
    x,y,w,ang=pose(u+t);x1=cv.warpAffine(im[:,:,3],affine(x,y,w,ang,im.shape[:2]),(W,H),flags=cv.INTER_LINEAR);alpha+=x1*.20
   # Accumulate fixed weights instead of five translucent whole passes (whose opacity would only reach .67).
   cm=np.zeros_like(a)
   for t in np.linspace(-.0054,.0054,5):
    x,y,w,ang=pose(u+t);M=affine(x,y,w,ang,im.shape[:2]);m=cv.warpAffine(im,M,(W,H),flags=cv.INTER_LINEAR);cm+=m[:,:,:3]*.20
   a[:]=a*(1-alpha[...,None])+cm*.956+alpha[...,None]*np.float32([.018,.025,.029]);
 def shell(self,a,fx,u):
  sr=blur(np.clip((self.aperture-.16)*2.33,0,1),3.1); mx,my=self.mx,self.my;ann=np.exp(-(((mx-551)/106)**2+((my-205)/103)**2));in_ring=smooth(.17,.73,ann)*(1-smooth(.64,.95,ann))
  # Subpixel noise modulation acts only where the original plate contains the solar prominences.
  wig=in_ring*(.8+.3*u);dx=wig*(2.6*np.sin(my*.077+u*6.3)+1.1*np.sin(mx*.19-u*4.7));dy=wig*(2.8*np.sin(mx*.063-u*6.8)+1.25*np.cos(my*.158+u*2.8)); a[:]=cv.remap(self.p,(mx+dx)*SS,(my+dy)*SS,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101).astype('f4')/255
  orig=a.copy();progress=float(smooth(.08,.92,u)); sring=self.warp(sr); xx,yy=self.find(552,205);d=np.sqrt(((X-xx)/130)**2+((Y-yy)/143)**2)
  shut=sring*(1-smooth(progress*.99+.09,progress*.99+.37,d));shut=sring*(1.-progress)**2.9*(.55+.45*shut)
  b=self.warp(self.closed).astype('f4')/255.;a[:]=mix(a,b,shut[...,None]);
  opacity=0.; moving=[]
  for j,(cx,cy,k,rx,ry) in enumerate(self.place):
   a0=.72+.23*np.sin(j*.62); b0=np.sqrt(((cx-550)/146)**2+((cy-202)/127)**2); step=float(smooth(.044+.13*b0,.70+.17*b0,u));d0=max(20,math.hypot(cx-551,cy-203));ccx=cx+(cx-551)/d0*step*(56+39*(1-min(1.,b0)));ccy=cy+(cy-203)/d0*step*(52+37*(1-min(1.,b0))); x,y=self.find(ccx,ccy); a1=self.celltex[j]; ang=step*(.30*math.sin(j*1.7)+.23*np.cos(j*.82)); amp=1.-float(smooth(.64,.99,step))*.93; moving.append((j,x,y,rx,ang,a1,amp,step))
  for j,x,y,rx,ang,t,amp,step in moving:
   width=(2*rx+2.8)*self.avg*(1+.05*step);blend_rect(a,t,affine(x,y,width,ang,t.shape[:2]),alpha=amp,haze=.14*step,tint=(.045,.058,.068))
  a[:]=mix(a,orig,self.warp(self.foreground)[...,None]);
  # Optical highlight happens behind the panel edges. Preserve panel texture and highlight the painted aperture.
  lum=a@LUMA; gap=smooth(.50,.86,lum); f=progress**1.75;self.optical(fx,xx,yy,74.,f*1.15,.87,clip=gap); self.optical(fx,xx,yy,128.,f*.082,1.1,warm=(1.0,.78,.52));
  ang=np.arctan2(Y-yy,X-xx); rr=np.hypot(X-xx,Y-yy); fans=(.5+.5*np.cos(ang*11+.4+.27*math.sin(5*u)))**15; beam=fans*np.exp(-rr/65)*f*.34;beam*=np.clip(.33+.77*gap,0,1); fx+=beam[...,None]*np.float32([1.,.83,.62]);
 def ignite(self,a,fx,u):
  # Pixel-registered difference plate and the reviewed distance map. Remove remaining amber before propagation.
  circle=np.sqrt(((self.mx-206)/128)**2+((self.my-345)/74)**2); dist=cv.remap(self.dist,self.mx,self.my,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101);lit=self.warp(self.light).astype('f4')/255.
  raw=u**.82*1.115; k=1.-smooth(raw-.050,raw+.014,dist);f=np.exp(-((raw-dist)/.038)**2)*.24
  a[:]+=lit*(k+f)[...,None]
  x,y=self.find(206,345);p=math.exp(-u*27.);self.optical(fx,x,y,14.,3.5*p,.84,warm=(1,.85,.68));self.optical(fx,x,y,56.,.37*p,.72,warm=(1.,.70,.40));self.optical(fx,x,y,123.,.054*p,.66);self.streak(fx,x,y,.235*p,190)
  if u>.052:
   d=(u-.052)/.948*(len(self.ring)-1);m=int(min(d,len(self.ring)-2));e=mix(self.ring[m],self.ring[m+1],min(1.,d-m));xx,yy=self.find(*e)
   self.optical(fx,xx,yy,18.,.40,.69)
   trail=np.zeros((H,W),'f4');p0=self.find(*self.ring[max(0,m-1)]);p1=self.find(*self.ring[m]);cv.polylines(trail,[np.int32([raster(v) for v in [p0,p1,(xx,yy)]])],False,.68,stroke(1),cv.LINE_AA);fx+=grainblur(trail,1.1)[...,None]*np.float32([.71,.45,.20]);
 def galaxy(self,a,fx,u):
  ph=1.-ease(min(1.,u/.98));bx=(480.-555.)*(1.+1.2*ph)*ph;by=(201.-145.)*(1.+1.2*ph)*ph
  m0=cv.remap(self.rout,self.mx,self.my,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101);m1=cv.remap(self.rout,self.mx+.42*ph,self.my-.31*ph,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
  outline=self.warp(self.route_rgb,s=2).astype('f4')/255 if self.route_rgb.dtype!=np.float32 else self.warp(self.route_rgb,s=2)
  # Separate, subtly raised line/node pass from the painted galaxy; move brightness along the extracted lanes only.
  a+=outline*((m1-m0)*.36)[...,None];puls=np.zeros((H,W),'f4')
  for j,(v,w) in enumerate(self.path):
   t=(.13*u*(5+j%5)+j*.197)%1; r=mix(v,w,t); q=mix(v,w,max(0,t-.11)); xx,yy=self.find(*r);x2,y2=self.find(*q);cv.line(puls,raster((xx,yy)),raster((x2,y2)),.8 if j%4 else 1.,stroke(5),cv.LINE_AA)
  beam=grainblur(puls,3.5)*(m0**.63);thin=grainblur(beam,1.7);fx+=(beam*.248+thin*.058)[...,None]*np.float32([1.,.78,.54]);
  # Fine foreground dust with true relative screen displacement; no geometric icons.
  dust=np.zeros((402,960),'f4')
  for x,y,z,v in self.stars:
   k=1+ph*(1.22+.49*z);xx=(x-480)*k+480+bx*(.92+.08*z)+u*(2.4*z);yy=(y-201)*k+201+by+u*.5*z
   if 2<xx<958 and 2<yy<400:
    qx,qy=int(xx),int(yy);ax,ay=xx-qx,yy-qy;val=(.005+.020*v)*(.5+.5*z);dust[qy:qy+2,qx:qx+2]+=np.float32([[1-ax,ax],[1-ax,ax]])*np.float32([[1-ay],[ay]])*val
  dust=blur(dust,.59)
  if FINAL:dust=cv.resize(dust,(W,H),interpolation=cv.INTER_CUBIC)
  fx+=dust[...,None]*np.float32([.54,.73,1.]);
 def frame(self,n,N,pre):
  i=self.i;u=n/max(1,N-1);self.mx,self.my=self.maps(u,n);q=round(501*U);self.avg=float(1/(U*(self.mx[H//2,q+1]-self.mx[H//2,q])));a=self.warp(self.p).astype('f4')/255;fx=np.zeros_like(a)
  if i==1:
   raw=float(smooth(.66,.999,u));sx,sy=self.find(760+7*raw,141-26*raw);ed=np.interp(self.mx,[0,285,457,574,688,762,848,959],[-101,-15,37,68,99,123,144,156]);mask=smooth(ed+1.1,ed-1.5,self.my);
   self.optical(fx,sx,sy,57.,.55*raw,.73,warm=(1.,.95,.86),clip=mask);self.optical(fx,sx,sy,19.,7.0*raw,.92,warm=(1.,.93,.84),clip=mask);self.optical(fx,sx,sy,7.2,32.*raw,.94,warm=(1.,.985,.96),clip=mask);
   self.optical(fx,sx,sy,89.,.048*raw,.61,warm=(1.,.84,.63));self.streak(fx,sx,sy,.285*raw,222); 
  if i==2:
   q=self.carlight(u);fx+=q[...,None]*np.float32([.08,.043,.017]);self.cloudcard(a,u,pre)
   if pre:fx*=1.-pre
  if i==3:self.cloudcard(a,u)
  if i==4:self.fleet(a,u)
  if i==5:self.shell(a,fx,u)
  if i==6:self.ignite(a,fx,u)
  if i==7:self.galaxy(a,fx,u)
  if i==8:
   sx=285+389*u;sy=200+.000286*(sx-493)**2;x,y=self.find(sx,sy);self.optical(fx,x,y,15.,.31,.25,warm=(1.,.75,.48));self.optical(fx,x,y,50.,.045,.41,warm=(1.,.69,.49));
  bias={'reference':0.,'warm':.034,'noir':-.09,'pale':.11}.get(self.cfg['tone_preset'],0.)
  if i in [2,4] and pre<.01:bias-=.004
  return self.srgb.output(a,fx,n,bias)

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--shot',type=int,choices=range(1,9),required=True);ap.add_argument('--count',type=int,required=True);ap.add_argument('--pre',type=int,default=0);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--samples-only',action='store_true');a=ap.parse_args();
 cfg=_configuration();fps=cfg['fps'];cv.setNumThreads(3);s=Shot(a.shot,cfg);a.output.parent.mkdir(exist_ok=True,parents=True);p=None
 if not a.samples_only:p=subprocess.Popen(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x402','-framerate',str(fps),'-i','-','-an','-c:v','libx264','-threads','3','-crf','16','-preset','veryfast','-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',str(a.output)],stdin=subprocess.PIPE)
 nframes=a.count; frames=sorted(set([0,(nframes-1)//4,(nframes-1)//2,3*(nframes-1)//4,nframes-1])) if a.samples_only else range(nframes)
 try:
  for n in frames:
   pre=float(np.clip((n-(nframes-a.pre)+.15)/max(1,a.pre-1),0,1)) if a.pre else 0
   im=s.frame(n,nframes,pre)
   if a.samples_only:Image.fromarray(im).save(a.output.parent/f'S{a.shot}_{n:03}.jpg',quality=93,subsampling=0)
   else:
    p.stdin.write(im.tobytes());
    if n%48==0:print(f'S{a.shot} {n}/{nframes}',flush=True)
 finally:
  if p:
   p.stdin.close()
   if p.wait():raise RuntimeError('ffmpeg encoder error')
if __name__=='__main__':main()
