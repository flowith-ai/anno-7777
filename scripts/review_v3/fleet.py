"""S4 v3 formation, silhouettes and shadow receivers, with final aerial perspective."""
import math
import cv2 as cv
import numpy as np
from render import Shot, W,H,X,Y,U,affine,mix,img,blend_rect,smooth,OUT,LUMA

MATTE_SCALE=2  # The hand-traced holdouts are defined in 960×402 coordinates.
S4_IN=310/24  # Cut frame in the fixed 24 fps master.
POST_HAZE=.42


def hero_rgb(rgba, haze, fill, finish):
 # Apply aerial colour to premultiplied RGB. The same coverage is always used
 # for the foreground, plate and column holdouts; no alpha or edge filtering.
 rgb=rgba[:,:,:3]; coverage=rgba[:,:,3:]
 sky=coverage*fill
 if not finish:return rgb*(1-haze)+sky*haze
 l=(rgb@LUMA)/np.maximum(coverage[:,:,0],.0001)
 shadows=1.-smooth(.19,.57,l)
 lift=np.maximum(sky-rgb,0)*(POST_HAZE*haze*shadows[...,None])
 return rgb+(sky-rgb)*haze*(1-finish)+lift*finish



def sprite(x,y,w,a,im):
 return affine(x,y,w,a,im.shape[:2])*U

def poly(pts):
 m=np.zeros((402*MATTE_SCALE,960*MATTE_SCALE),np.uint8);cv.fillPoly(m,[np.round(np.array(pts)*MATTE_SCALE).astype('i4')],255,cv.LINE_AA);return m
# Columns and piers physically in front of the two large ships. These are source-image coordinates.
LEFT=[(-3,-5),(52,-5),(56,36),(67,68),(73,103),(78,151),(75,193),(67,239),(84,246),(83,289),(106,292),(101,323),(-3,360)]
LC=[(129,-5),(186,-5),(182,46),(180,95),(173,163),(170,220),(171,233),(175,239),(182,244),(184,253),(198,260),(196,294),(178,307),(112,315),(104,300),(105,252),(116,246),(119,232),(120,190),(124,110)]
RC=[(768,-5),(820,-5),(821,32),(825,70),(829,128),(831,197),(839,231),(845,240),(845,249),(856,255),(864,265),(866,299),(834,322),(769,304),(761,267),(771,254),(779,241),(779,221),(776,151),(772,64)]
RIGHT=[(867,-5),(963,-5),(963,402),(883,367),(884,307),(889,277),(878,250),(869,224),(870,169),(864,123),(865,87)]


# Local source-plate patches over the old tiny-ship removal at the tower rims.
# Guides include the adjacent sky where those inpaints spread masonry colour.
SKYLINE_RESTORE=(
 ((303,74),(345,72),(352,83),(349,104),(339,116),(339,129),(308,123),(311,103),(302,93)),
 ((342,81),(360,79),(370,89),(370,117),(368,136),(371,167),(361,175),(347,168),(345,106)),
 ((367,138),(379,128),(397,128),(403,140),(402,163),(393,174),(371,171),(363,153)),
 ((548,132),(565,126),(578,128),(585,138),(598,147),(592,162),(584,173),(546,170),(545,149)),
 ((586,32),(612,28),(629,36),(641,45),(633,76),(621,92),(616,112),(619,130),(607,139),(585,130),(587,108),(588,81),(581,65)),
)


def restore_skyline(plate):
 from PIL import Image, ImageOps
 from scripts.photo_motion.master_assets import SIZE, plate_path
 with Image.open(plate_path(4)) as im:
  source=ImageOps.fit(im.convert('RGB'),SIZE,Image.Resampling.LANCZOS)
 scale=SIZE[0]/960
 for shape in SKYLINE_RESTORE:
  xy=np.float32(shape)*scale
  pad=int(scale*6)
  x0,y0=np.maximum(0,np.floor(xy.min(axis=0)).astype(int)-pad)
  x1,y1=np.minimum(SIZE,np.ceil(xy.max(axis=0)).astype(int)+pad)
  alpha=np.zeros((y1-y0,x1-x0),'u1')
  cv.fillPoly(alpha,[np.round(xy-[x0,y0]).astype('i4')],255,cv.LINE_AA)
  m=cv.GaussianBlur(alpha.astype('f4')/255,(0,0),scale*1.35)[...,None]
  part=plate[y0:y1,x0:x1]
  raw=np.asarray(source.crop((int(x0),int(y0),int(x1),int(y1))))
  part[:]=np.rint(part+(raw.astype('f4')-part)*m).astype('u1')

def prepare(self,native=None):
 Shot.prepare_fleet(self)
 if native:restore_skyline(self.p)
 self.pillars=cv.GaussianBlur(np.maximum.reduce([poly(p) for p in (LEFT,LC,RC,RIGHT)]).astype('f4')/255,(0,0),1.13)
 self.capital=[]
 for j in range(2):
  a=img((native or OUT)/f'fleet_{j}.png').astype('f4')/255.; matte=a[:,:,3].copy();rgb=a[:,:,:3]; l=rgb@LUMA
  # Tighten neutral sky around the hull, preserving the thin resolved rim. Tame the baked engine whites.
  hard=(matte>.55).astype('u1');dist=cv.distanceTransform(hard,cv.DIST_L2,5); ds=a.shape[1]/(img(OUT/f'fleet_{j}.png').shape[1] if native else a.shape[1]); shellrim=smooth(.0,1.5,dist/ds)*(1-smooth(3.,15.,dist/ds));sat=np.max(rgb,axis=2)-np.min(rgb,axis=2)
  pale=smooth(.65,.92,l)*smooth(.08,.018,sat);alpha=matte*(1-.29*pale)*(1-.13*(1-smooth(.02,.76,matte)))
  nl=l*(.65-.19*smooth(.22,.76,l));cool=np.dstack([nl*.89+.004,nl*.985+.009,nl*1.09+.014]); warm=np.float32([1.,.72,.46]);
  tint=mix(cool,rgb*.62,.28); tint+=warm*(shellrim*smooth(.28,.64,l)*.121)[...,None]
  tint=np.minimum(tint,.68);a=np.dstack([tint*alpha[...,None],alpha]).astype('f4');
  if j: a=a[:,::-1,:].copy()
  self.capital.append(a)

def pose(k,t):
 # At t=0 and t=1.02 the two keels cross overhead. Three seconds later each is 25–26% of the gate.
 local=t-(0.03 if k==0 else 1.26)
 g=np.clip(local/3.,-.37,1.24);
 w=(674. if k==0 else 657.)*math.exp(-1.036*g)
 yc=(-49. if k==0 else -45.)+125.*(1.-math.exp(-2.0*g))/(1.-math.exp(-2.0))
 xc=482.+((122. if k==0 else -153.)*math.exp(-2.0*g));
 an=(-.15+.105*g if k==0 else .22-.122*g)
 return xc,yc,w,an,float(g)

def matrix(im,k,t):
 x,y,w,an,g=pose(k,t);a=affine(x,y,w,an,im.shape[:2]);a[1,:2]*=.835;a[1,2]=y+(a[1,2]-y)*.835;return a

def blurred(im,k,t):
 w=im.shape[1];h=im.shape[0];corners=np.float32([[0,0,1],[w,0,1],[0,h,1],[w,h,1]])
 dt=1./96. # 180 degree, full interval is 1/48 s at 24 fps.
 def smear(x):return float(np.linalg.norm(corners@(matrix(im,k,t+x)-matrix(im,k,t-x)).T,axis=1).max())
 if smear(dt)>14.4:
  dt*=14.39/smear(dt)
  while smear(dt)>14.4:dt*=.997
 transforms=[matrix(im,k,t+q)*U for q in np.linspace(-dt,dt,7)]
 border=np.concatenate([corners@m.T for m in transforms]); x0=max(0,math.floor(border[:,0].min())-2);x1=min(W,math.ceil(border[:,0].max())+2); y0=max(0,math.floor(border[:,1].min())-2);y1=min(H,math.ceil(border[:,1].max())+2)
 if x1<=x0 or y1<=y0:return None,None,smear(dt)
 rgba=np.zeros((y1-y0,x1-x0,4),'f4')
 for m in transforms:
  m[:,2]-=[x0,y0];rgba+=cv.warpAffine(im,m,(x1-x0,y1-y0),flags=cv.INTER_LINEAR)*np.float32(1/7)
 return (slice(y0,y1),slice(x0,x1)),rgba,smear(dt)

def receiver(im,k,t):
 # Ground projection from the same time/distance as the flight, with solar shear toward camera-left.
 x,y,w,an,g=pose(k,t); f=float(smooth(-.32,.02,g)); sc=math.exp(-1.53*g);cy=408.-148.*(1.-sc)/(1.-math.exp(-1.53));cx=476+((x-482)*.26-56.)*sc
 # Wider than the avenue while overhead; the receiving pavement constrains the silhouette.
 shadow=affine(cx,cy,1060.*sc,(-.17+.06*g if k==0 else -.09+.05*g),im.shape[:2]);shadow[1,:2]*=.237;shadow[1,2]=cy+(shadow[1,2]-cy)*.237;shadow[0,:2]+=shadow[1,:2]*.44
 p=cv.warpAffine(im[:,:,3],shadow,(960,402),flags=cv.INTER_LINEAR);mask=cv.GaussianBlur(p,(0,0),max(4.5,18.2*sc));
 if U!=1:mask=cv.resize(mask,(W,H),interpolation=cv.INTER_CUBIC)
 strength=f*(.49 if k==0 else .42)*(1-.30*float(smooth(.74,1.04,g)));
 return mask*strength,cy,f

def draw(self,a,t,air_depth=False):
 u=t/(109/24); shadow=np.zeros((H,W),'f4'); shadow_rows=[]
 for k,im in enumerate(self.capital):
  z,newy,amt=receiver(im,k,t);shadow=1-(1-shadow)*(1-z);shadow_rows.append(round(float(newy),3) if amt>.015 else None)
 xx=abs(X-480);edge=36+np.maximum(0,Y-262)*3.34;street=smooth(259.,281.,Y)*(1-smooth(edge*.78,edge+43,xx));
 foot=smooth(249.,281.,Y)*(1-smooth(311.,390.,Y))*smooth(edge*.74,edge+54,xx)*(1-smooth(397.,471.,xx)); receive=np.clip(street+.46*foot,0,1)
 # Stone in shade retains cool sky fill and the baked contact shadows.
 effect=shadow*receive;a*=1-effect[...,None]*np.float32([1.,.97,.89]);base=a.copy()
 for n,(im,x,y,w,h0) in enumerate(self.little):
  z=.6+((n*23)%17)/22.;sx,sy=self.find(x+(3.8+z*5)*u,y-(1.5+z*.8)*u);blend_rect(a,im,sprite(sx+w*.5,sy+h0*.5,max(2.8,(w+3)*self.avg),.015*(u-.5),im),alpha=.58,haze=.22,tint=(.59,.66,.70))
 swarm=[(2,461,105,207,-266,-.13,.20),(3,547,64,188,-194,.14,.32),(2,761,54,166,-159,-.10,.38),(3,298,73,131,154,.03,.45),(2,547,32,113,112,-.10,.47),(3,707,103,245,-165,.15,.13)]
 for k,(j,x,y,width,speed,tilt,mist) in enumerate(swarm):
  cx,cy=self.find(x+speed*(u-.46),y-31*u+(k%3)*6*u);im=self.ships[j];c=.83 if k<3 else .94;blend_rect(a,im,sprite(cx,cy,width*(1.+.17*u),tilt+.055*u,im),alpha=c,haze=mist,tint=(.64,.70,.74))
 sky=self.warp(self.sky,s=MATTE_SCALE)*smooth(163.5,159.5,self.my);a[:]=mix(base,a,sky[...,None]);
 fore=self.warp(self.pillars,s=MATTE_SCALE); limit=smooth(171.5,169.,self.my); space=np.clip((1.-fore)*limit,0,1); metric=[]
 for k in (0,1):
  im=self.capital[k];area,rgba,trail=blurred(im,k,t);g=pose(k,t)[-1];haze=.045+.205*float(smooth(.07,1.15,g));fill=np.float32([.40,.48,.55])
  if air_depth:
   # Scale is set by the original flight curve. Raising the fill while reducing transmission
   # approaches the exact palette of the formation's existing light blue-grey atmosphere.
   distance=float(smooth(.15,.79,g));haze+=.397*distance
   fill=mix(fill,np.float32([.635,.684,.727]),float(smooth(.11,.76,g)))
  finish=float(smooth(15.3,15.60,t+S4_IN)) if air_depth else 0.
  if area:
   space_crop=space[area][...,None];alfa=rgba[:,:,3:]*space_crop
   ship=hero_rgb(rgba,haze,fill,finish)
   a[area]=a[area]*(1-alfa)+ship*space_crop
  metric.append({'width':round(pose(k,t)[2],2),'blur_px':round(trail,3),'shadow_y':shadow_rows[k],'haze':round(haze*(1-finish+POST_HAZE*finish),4)})
 self.fleet_qc=metric
