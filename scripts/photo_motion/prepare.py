"""Original matte work; these files are derived exclusively from the approved canvas assets."""
from pathlib import Path
import json, argparse
import cv2 as cv
import numpy as np
from PIL import Image,ImageOps
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'assets/photo_motion'
NAMES=['Extreme close view along the dark…','Low aerial shot skimming above the…','Breaking out beneath a vast cloud deck…','Looking down a ceremonial avenue lined…','A partially built Dyson shell around a…','From high orbit, a planet completely…','A spiral galaxy seen at an angle from…','Minimal dark frame for a title card-…']
FLEET=['One colossal original capital starship….png','One colossal original capital starship… (2).png','A loose formation of about twelve….png','A loose formation of about twelve… (2).png']
W,H=1920,804; SS=2; Y,X=np.mgrid[0:H,0:W].astype('f4');X/=SS;Y/=SS
LUMA=np.float32([.2126,.7152,.0722]);
def smooth(a,b,v):
 t=np.clip((v-a)/(b-a),0.,1.);return t*t*(3.-2.*t)
def blur(a,s):return cv.GaussianBlur(a,(0,0),s)
def u8(a):return np.uint8(np.clip(a+.5,0,255))
def read(p):return np.array(Image.open(p).convert('RGB'))
def write(p,a):Image.fromarray(a).save(p,compress_level=3)
def fit(p,size=(W,H)):
 with Image.open(p) as im:return np.array(ImageOps.fit(im.convert('RGB'),size,method=Image.Resampling.LANCZOS))
def polygon(pts):return cv.fillPoly(np.zeros((H,W),np.uint8),[np.int32(np.array(pts)*SS)],255)
def ellipse(x,y,rx,ry):return ((X-x)/rx)**2+((Y-y)/ry)**2
def nearest(mask):return cv.distanceTransformWithLabels((mask==0).astype('u1'),cv.DIST_L2,5,labelType=cv.DIST_LABEL_PIXEL)[1]
def insp(a,m,r=5):return cv.inpaint(a,m.astype('u1'),r,cv.INPAINT_TELEA)

def part1(a):
 ed=np.interp(X[0],[0,285,457,574,688,762,848,959],[-101,-15,37,68,99,123,144,156])[None,:]
 zone=smooth(1.46,.48,ellipse(762,119,164,129));a1=a.astype('f4')
 donor=cv.remap(a,((X-761)*.70+828)*SS,((Y-123)*.62+43)*SS,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101).astype('f4');
 # Rebuild the broad halo with adjacent clear-sky source texture. Feather according to the traced silhouette.
 sky=donor*.79+np.array([.85,1.13,1.69]);mix=zone*smooth(ed+2.,ed-1.7,Y);a1=a1*(1-mix[...,None])+sky*mix[...,None]
 core=(ellipse(760,122,24,21)<1)&(Y>=ed-1)&(Y<ed+8);
 a1=np.where(core[...,None],insp(u8(a1),core*255,7),a1)

 return u8(a1)

SKY=[[(2,0),(53,0),(57,39),(64,71),(74,102),(73,142),(54,125),(39,117),(31,102),(22,83)],[(93,0),(137,0),(133,65),(125,79),(98,76),(92,70)],[(183,0),(231,0),(226,36),(218,66),(207,76),(199,96),(189,95),(184,79)],[(276,0),(680,0),(678,65),(665,100),(648,107),(632,97),(621,103),(610,108),(594,120),(590,139),(579,155),(558,166),(539,190),(515,184),(492,181),(472,182),(453,197),(434,186),(417,174),(401,166),(384,143),(372,155),(357,143),(349,134),(338,113),(328,124),(316,116),(307,104),(299,106),(293,104),(286,84),(280,80)],[(735,0),(775,0),(781,66),(773,88),(766,92),(753,76),(745,79),(742,66)],[(815,0),(883,0),(880,84),(865,97),(854,102),(832,88),(822,74),(817,31)]]
def tinyships(a,dst):
 sky=np.maximum.reduce([polygon(z) for z in SKY])>0; gray=a.astype('f4')@LUMA; img=a.copy(); total=np.zeros(gray.shape,'u1'); patches=[]; detections=[]
 k=[(25,9),(15,7.2),(9,5.8)]
 for size,th in k:
  y=img.astype('f4')@LUMA; ref=cv.morphologyEx(y,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(size,size))); dy=ref-y; q=(dy>th)&sky&(y>59)
  n,labels,stat,cen=cv.connectedComponentsWithStats(q.astype('u1'),8);sel=np.zeros(n,bool)
  for j,(x,b,w,h,s) in enumerate(stat[1:],1):
   if not(4<=s<=480 and 2<=w<=37 and 2<=h<=23 and w/h>.48 and b<353):continue
   # Reject obvious cloud contour chains; ship marks sit inside brighter soft sky.
   if dy[labels==j].max()<th*1.32:continue
   xc,yc=cen[j]/SS
   if any((xc-u)**2+(yc-v)**2<11 for u,v in detections):continue
   detections.append((xc,yc));sel[j]=True
  mask=cv.dilate(sel[labels].astype('u1'),cv.getStructuringElement(cv.MORPH_ELLIPSE,(7,7)));total=np.maximum(total,mask);img=insp(img,mask*255,5)
 diff=np.clip((img.astype('f4')-a.astype('f4'))@LUMA,0,255)
 # Keep only conservative localized silhouettes, not rectangular patches of original sky.
 n,l,st,ce=cv.connectedComponentsWithStats(total,8); records=[]
 (dst/'tiny').mkdir(exist_ok=True)
 for j,(x,y,w,h,area) in enumerate(st[1:],1):
  if not (6<=area<=1060 and w<53 and h<31):continue
  x0=max(0,x-3);y0=max(0,y-3);x1=min(W,x+w+3);y1=min(H,y+h+3)
  d=diff[y0:y1,x0:x1];m=l[y0:y1,x0:x1]==j
  if d.max()<11.25:continue
  alpha=blur(smooth(2.8,max(13,float(np.quantile(d[m],.88))),d)*m,.48);c=a[y0:y1,x0:x1];fi=f'{len(records):03}.png';write(dst/'tiny'/fi,np.dstack([c,u8(255*alpha)]));records.append([fi,x0/SS,y0/SS,w/SS,h/SS])
 (dst/'ships.json').write_text(json.dumps(records));write(dst/'S4_old_ship_mask.png',total*255);
 # Sky holdout: use hand-cut architecture silhouettes and a soft boundary to suppress matte chatter.
 hold=sky.copy()
 cutout=[[(275,176),(282,0),(306,0),(306,72),(314,87),(321,93),(328,102),(331,143),(343,150),(348,237),(276,235)],[(590,197),(596,95),(599,48),(611,42),(613,24),(619,29),(621,42),(638,43),(649,51),(649,91),(659,103),(676,120),(679,198)],[(677,190),(680,0),(734,0),(738,148),(753,166),(749,222),(672,227)],[(766,148),(772,0),(814,0),(822,97),(827,142),(832,250),(760,246)]]
 for p in cutout:hold &= polygon(p)==0
 co=img.astype('f4')@LUMA;hold_img=blur(hold.astype('f4'),1.33)*(.85+.15*smooth(69,149,co));write(dst/'S4_sky.png',u8(hold_img*255));
 print(f'S4: isolated {len(records)} source silhouettes',flush=True)
 return img

def key_asset(a):
 h,w=a.shape[:2]; M=1240/w; d=cv.resize(a,(1240,round(h*M)),interpolation=cv.INTER_AREA);h,w=d.shape[:2];y,x=np.mgrid[:h,:w].astype('f4');x=x/(w-1)*2-1;y=y/(h-1)*2-1
  # Low-order sky surface fitted to a frame-edge band; the matte does not assume a single sky RGB.
 design=np.stack([x*0+1,x,y,x*x,x*y,y*y],-1); b=(abs(x)>.956)|(abs(y)>.934); t=design[b]; f=d[b];good=np.ones(len(t),bool)
 for _ in range(5):
  c=np.linalg.lstsq(t[good],f[good],rcond=None)[0]; delta=np.linalg.norm(t@c-f,axis=-1);good=delta<max(4.8,np.quantile(delta,.72)*2.8)
 sky=design@c; dr=d.astype('f4')-sky; dist=np.linalg.norm(dr,axis=-1); lum=dr@LUMA
 mask=np.full((h,w),cv.GC_PR_BGD,'u1'); mask[dist>17]=cv.GC_PR_FGD;mask[dist<7]=cv.GC_BGD;mask[(dist>35)&((lum<-13)|(dist>56))]=cv.GC_FGD
 mask[(abs(x)>.987)|(abs(y)>.986)]=cv.GC_BGD
 bg=np.zeros((1,65),np.float64);fg=bg.copy();cv.grabCut(cv.cvtColor(d,cv.COLOR_RGB2BGR),mask,None,bg,fg,4,cv.GC_INIT_WITH_MASK);
 blob=(mask%2).astype('u1');n,l,st,cent=cv.connectedComponentsWithStats(blob,8);ok=st[:,4]>65;ok[0]=False;blob=ok[l].astype('u1');
 # Remove the former sky from edge pixels, retaining real engine bloom only very close to the silhouette.
 edge=cv.distanceTransform(blob,cv.DIST_L2,5)-cv.distanceTransform(1-blob,cv.DIST_L2,5);alpha=smooth(-1.62,2.2,edge);rgb=(d.astype('f4')-sky*(1-alpha[...,None]))/np.maximum(.22,alpha[...,None]);rgb=np.where(alpha[...,None]>.12,rgb,0)
 ys,xs=np.where(alpha>.02);pad=9;b=(max(0,ys.min()-pad),min(h,ys.max()+pad+1),max(0,xs.min()-pad),min(w,xs.max()+pad+1));return np.dstack([u8(rgb),u8(alpha*255)])[b[0]:b[1],b[2]:b[3]]

# Trace the original aperture (including the main chromatic prominences) and use real panel atlas crops to cover it.
APERTURE=[(353,73),(384,59),(444,68),(470,86),(498,78),(542,94),(585,82),(633,72),(657,100),(682,132),(664,161),(655,185),(660,203),(663,222),(647,249),(672,284),(686,305),(668,325),(640,341),(595,332),(566,354),(530,343),(519,322),(508,299),(499,282),(493,257),(478,238),(463,219),(459,195),(446,173),(414,151),(386,128),(367,113)]
# Centers and pitch of the actual engraved cells on the left/right sections.
CLONES=[(163,68,12,13),(184,75,12,13),(204,80,12,13),(218,103,12,13),(240,109,12,13),(263,118,12,13),(282,127,12,13),(304,132,12,13),(320,143,12,13),(309,164,12,13),(287,155,13,13),(265,148,12,13),(244,144,12,13),(221,140,12,13),(203,152,12,13),(183,152,12,13),(181,166,12,13),(201,173,12,13),(221,178,12,13),(244,184,12,13),(263,192,12,13),(280,199,12,13),(299,208,12,13),(319,215,12,13)]
def aperture(a,dst):
 mask=polygon(APERTURE); light=(a.astype('f4')@LUMA); scene=a.copy();th=blur(mask.astype('f4')/255,8)
 # Obtain the dark, continuous backing from the independent clean shell side, not a flat procedural shader.
 mirror=cv.remap(a,np.clip((300.+(X-420)*.60)*SS,35,W-1),np.clip((Y+12)*SS,0,H-1),cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
 back=u8(mirror.astype('f4')*.61); scene=u8(scene*(1-th[...,None])+back*th[...,None]); write(dst/'S5_closed.png',scene);write(dst/'S5_aperture.png',u8(th*255));
 tiles=[];(dst/'cells').mkdir(exist_ok=True)
 for j,(x,y,rx,ry) in enumerate(CLONES):
  crop=cv.getRectSubPix(a,(int(2*rx*SS),int(2*ry*SS)),(x*SS,y*SS));h,w=crop.shape[:2];yy,xx=np.mgrid[:h,:w].astype('f4');
  tiles.append(crop)
  write(dst/'cells'/f'{j:02}.png',crop)
 # Keep real foreground scaffolding above the movable photo cells. Segment dark beams from the source.
 fore=np.maximum.reduce([polygon(z) for z in [[(4,380),(274,303),(459,218),(528,193),(558,224),(523,255),(455,278),(275,347),(129,392),(89,403),(0,403)],[(653,166),(772,115),(924,64),(954,78),(927,111),(801,164),(697,225),(668,214)],[(417,164),(486,130),(507,131),(553,232),(568,262),(558,273),(526,251),(486,164),(462,164),(432,180)]]]).astype('f4')/255.;
 fore=blur(fore,2.2)*smooth(118,41,light);write(dst/'S5_foreground.png',u8(fore*255));
 # Grid pitch and shape follow the original shell cells, with slight perspective shear – no generated solid artwork.
 loc=[];m=blur(mask.astype('f4')/255,4)
 for j in range(14):
  for k in range(13):
   x=347+k*26.1+13.05*(j%2)+.036*(j-6)**2;y=56+j*21.6-.033*(x-527)-.00019*(x-526)**2;
   if 0<x<960 and 0<y<402 and m[int(y*SS),int(x*SS)]>.06:loc.append([round(x,3),round(y,3),(j*7+k*11)%len(CLONES),round(13.90+.7*np.sin(j*.77+k*.21),3),round(13.70+.65*np.cos(j*.65+k*.30),3)])
 (dst/'cells.json').write_text(json.dumps(loc));return scene

NODES=[(479,185),(394,223),(555,145),(535,71),(690,81),(773,191),(753,318),(647,264),(565,278),(399,320),(333,249),(225,298),(265,137),(277,183),(396,102),(153,111),(100,275),(189,179),(818,103),(895,220),(267,371),(625,349),(738,240)]
EDGES=[(0,1),(0,2),(0,3),(0,4),(0,8),(0,9),(0,13),(0,14),(0,17),(0,11),(0,5),(1,10),(1,13),(1,8),(1,9),(2,4),(2,5),(2,8),(3,4),(3,14),(3,18),(4,5),(4,18),(5,6),(5,18),(5,19),(5,22),(6,7),(6,19),(6,21),(7,8),(7,9),(7,22),(8,9),(8,21),(9,10),(9,11),(9,20),(10,11),(10,13),(11,16),(11,17),(11,20),(12,13),(12,14),(12,15),(12,17),(13,14),(13,17),(14,15),(15,17),(16,17),(18,19)]
def gal(a,dst):
 a=a.astype('f4');r,g,b=a.transpose(2,0,1);l=a@LUMA; mag=smooth(2,26,(r+b)*.5-g)*smooth(4,33,b-g);a[:,:,0]-=(r-g)*mag*.88;a[:,:,1]+=(b-g)*mag*.37
 # Suppress the recognizable circular UI marks, keep the luminous nodes and straight painted routes.
 marked=np.zeros((H,W),np.float32); lines=np.zeros((H,W),np.uint8)
 for j,(x,y) in enumerate(NODES):
  if j in (16,19,20,21):continue
  sizes={0:(62,35,-.035),1:(18,10,-.12),2:(21,9,-.13),3:(21,10,-.16),4:(30,16,-.135),5:(32,16,-.18),6:(33,20,-.10),7:(23,12,-.03),8:(22,12,.03),9:(24,18,-.30),10:(23,12,-.17),11:(37,21,-.34),12:(22,12,-.13),13:(23,13,-.17),14:(17,11,-.10),15:(22,11,-.14),17:(19,12,-.07),18:(23,12,-.14),22:(20,12,-.16)}
  rx,ry,angle=sizes.get(j,(15,9,0));qx=X-x;qy=Y-y;cs=np.cos(angle);sn=np.sin(angle); xx=qx*cs+qy*sn; yy=-qx*sn+qy*cs;d=np.sqrt((xx/rx)**2+(yy/ry)**2); rings=smooth(.37,.62,d)*(1-smooth(1.05,1.53,d));marked=np.maximum(marked,rings)

 for k,j in EDGES:cv.line(lines,tuple(np.int32(np.array(NODES[k])*SS)),tuple(np.int32(np.array(NODES[j])*SS)),255,5,cv.LINE_AA)
 top=cv.morphologyEx(l,cv.MORPH_OPEN,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9))); residual=np.maximum(l-top,0);bright=smooth(2.4,18,residual);warm=smooth(-14,17,r-b)
 strong=blur(smooth(.10,.78,marked)*(.82+.18*bright)*(1-.77*lines/255),1.1); subdued=blur(a,8.4); donor=cv.remap(a,(X+13.1)*SS,(Y-9.3)*SS,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101);micro=donor-blur(donor,4.5);subdued+=np.clip(micro,-25.,26.)*.36; a=a*(1-strong[...,None])+subdued*strong[...,None];
 color=u8(a); residual=np.maximum((color.astype('f4')@LUMA)-top,0); line=blur(smooth(2.5,19,residual)*(.25+.75*warm)*(lines/255),.51);write(dst/'S7_routes.png',u8(line*255));
 high=u8(color.astype('f4')*line[...,None]);write(dst/'S7_route_rgb.png',high);
 return color

ROAD=[[(0,328),(88,339),(208,337),(297,321),(396,313),(468,308),(524,282),(581,249),(619,222),(649,185),(666,155),(650,143)],[(206,338),(205,370),(192,405)],[(398,312),(387,361),(378,408)],[(521,281),(569,306),(640,337),(690,352)],[(516,283),(480,251),(433,228),(379,190),(345,163)],[(616,219),(596,205),(549,165)],[(669,157),(691,188),(735,222)],[(646,147),(616,128),(576,102)],[(651,145),(719,131),(788,105),(845,75)]]
def lights(a,dst):
 l=a.astype('f4')@LUMA;r,g,b=a.transpose(2,0,1).astype('f4');road=np.zeros((H,W),'u1')
 for p in ROAD:cv.polylines(road,[np.int32(np.array(p)*SS)],False,255,47,cv.LINE_AA)
 region=np.maximum(smooth(170,262,Y),blur(road.astype('f4')/255,14));warm=smooth(3,36,r-b);hot=smooth(21,164,l);keep=np.maximum(.93*np.exp(-2.35*ellipse(279,67,129,90)),(Y<80)*.93);m=np.clip(warm*(hot*.70+.59)*region*(1-keep),0,.99);neu=np.minimum(l*(1-.63*m),(.19*r+.22*g+.59*b)*(1-.46*m));q=np.dstack([neu*.88,neu*.96,neu*1.07]);night=u8(a*(1-m[...,None])+q*m[...,None]);lmp=u8(np.maximum(0,a.astype('f4')-night));write(dst/'S6_lights.png',lmp);
 # Reuse the street-distance solution from the accepted motion test. It is registered to the same source gate.
 return night

def masks(i,dst):
 z0=cv.imread(str(ROOT/f'assets/depth/S{i}.png'),cv.IMREAD_UNCHANGED).astype('f4')/65535; z=cv.resize(z0,(960,402),interpolation=cv.INTER_CUBIC);lo,hi=np.quantile(z,[.035,.955]);z=np.clip((z-lo)/max(.05,hi-lo),0,1); yy,xx=np.mgrid[:402,:960].astype('f4');
 if i==1:z=blur(z,5.4)
 if i==2:
  # Foreground rooftops converge toward a stable horizon; the arch is always distant.
  geo=1-smooth(105,403,yy);z=z*.47+geo*.53;z=np.maximum(z,1-smooth(100,154,yy));z=blur(z,7.7)
 if i==3:z=blur(z*.72+(1-smooth(150,540,abs(xx-531)))*.28,9.)
 if i==4:z=blur(z*.64+(1-smooth(245,725,abs(xx-481)+.94*np.maximum(0,yy-100)))*.36,9.5)
 if i>=5:z=blur(z,7.)
 # Five nested, feathered projection zones. Store front weights as four independent channels.
 m=[]
 for v in [.79,.61,.44,.26]:m.append(u8(blur(smooth(v+.084,v-.084,z),2.2)*255))
 write(dst/f'S{i}_planes.png',np.dstack(m))

def prep(dst=OUT):
 dst.mkdir(exist_ok=True,parents=True);cv.setNumThreads(3)
 for i,name in enumerate(NAMES,1):
  a=fit(ROOT/'assets/upscaled'/(name+' · upscaled.png'))
  if i==1:a=part1(a)
  if i==4:a=tinyships(a,dst)
  if i==5:aperture(a,dst)
  if i==6:a=lights(a,dst)
  if i==7:a=gal(a,dst)
  write(dst/f'S{i}_plate.png',a);masks(i,dst);print(f'S{i}: working clean plate / five soft strata',flush=True)
 for j,n in enumerate(FLEET):
  a=read(ROOT/'assets/fleet'/n);f=key_asset(a);write(dst/f'fleet_{j}.png',f);print(f'Fleet {j}: {f.shape}, matte',flush=True)
 with Image.open(ROOT/'assets/textures/Top-down view of a vast deck of cumulus….png') as im:write(dst/'cloud.png',np.array(im.convert('RGB').resize((1200,1200),Image.Resampling.LANCZOS)))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,default=OUT);prep(ap.parse_args().out)
