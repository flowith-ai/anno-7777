"""Rift city. One re-based scene unit is 80 m; the rift is around 3.2–3.9 km deep."""
import math
import numpy as np
import bpy
from bcommon import Batch, Nodes, mat, mesh, sun, area, points_instances
from geo2 import norm, blend, smooth, view, prism, loft, tube, braced_arch, surface, gradient_world, select_smooth
from route import Spline

CAM=Spline([(0,-20.2,-90.,9.8,-3.,16.,-10.6,25.,-.090),
            (10,-19.8,-83.,7.15,-.7,20.,-10.8,25.5,-.067),
            (23,-18.7,-74.,3.4,4.,26.,-11.6,25.5,-.025),
            (36,-19.05,-62.4,-.48,5.8,34.,-15.75,25.,.035),
            (47,-18.52,-52.7,-2.27,6.6,46.,-16.8,26.,.049)])

def pose(cam,f):
    x,y,z,a,b,c,l,r=CAM(f);view(cam,(x,y,z),(a,b,c),l,r)

def center(y):
    return 4.7*np.sin(y*.018)+2.6*np.sin(y*.057+.53)+2.3*np.sin(y*.010)

def inner(s,y,z):
    c=center(y)
    yy=np.asarray(y)
    w=24.+5.*np.sin(yy*.017+.4)+2.1*np.sin(yy*.066+.8)+1.1*np.sin(yy*.108)
    w+=np.interp(z,[-41,-31,-22,-15,-9,-3,2,10,17],[.45,1.8,5.7,7.0,8.5,11.2,12.8,14.5,16.1])
    ribs=1.71*np.sin(yy*.134+s+np.sin(z*.148))+1.27*np.sin(yy*.265-z*.15)+.82*np.sin(yy*.367+z*.38)
    folds=.53*np.sin(yy*.86+z*.31)+.34*np.sin(yy*1.17+z*.54)+.59*np.sin(yy*.41-z*.65)
    return c+s*(w+ribs+folds+(1.9 if s>0 else 0.))

def geology(mats):
    ys=np.arange(-202.,381.,1.22);r=np.random.default_rng(600210)
    for sg in [-1,1]:
        rows=[]
        for i,y in enumerate(ys):
            top=5.3+3.1*math.sin(y*.052+sg)+1.46*math.sin(y*.219)
            zvals=np.r_[np.linspace(-40,top,47),top+.64,top+.8,top+1.38,top-.3]
            xx=inner(sg,y,zvals)
            for j in range(47):
                # Interbedded lumps at several scales; not capped box cliffs.
                xx[j]+=sg*(.59*math.sin(i*.38+j*.53)+.29*math.sin(i*2.04-j*.78)+.17*r.uniform(-1,1))
            xx[-4:]+=sg*np.array([2.2,7.,27.,95.])
            rows.append(np.c_[xx,np.full_like(xx,y)+.27*np.sin(zvals*.65+i*.85),zvals])
        n=len(rows[0])
        v=np.concatenate(rows)
        fa=[(i*n+j,i*n+j+1,(i+1)*n+j+1,(i+1)*n+j) for i in range(len(rows)-1) for j in range(n-1)]
        if sg<0:fa=[f[::-1] for f in fa]
        ob=mesh(f'Lithic wall {sg:+}',v,fa,[mats[0]])
        select_smooth(ob)
    # Irregular buttresses carry the distant shoulders beyond the near meshes.
    b=Batch(mats)
    for k in range(52):
        sg=-1 if k%2 else 1;y=r.uniform(139,441);x=inner(sg,y,-17)+sg*r.uniform(3,31)
        h=r.uniform(19,51);z=-38.
        rr=[]
        for a,t in zip([1.1,1.04,.96,.66,.35],[0,.38,.65,.89,1.]):
            ang=np.arange(8)*math.tau/8;rx=r.uniform(3.7,11);ry=r.uniform(4.8,12)
            rr.append(np.c_[x+np.cos(ang)*rx*a,y+np.sin(ang)*ry*a,z+h*t+np.cos(ang)*r.uniform(.9,4)])
        loft(b,rr,0)
    b.build('Far rock shoulders')
    matwater,p=mat('Deep river • filtered reflection',(.021,.041,.039),.23,.225)
    n=Nodes(matwater.node_tree);x=n.coord()
    g=n.noise(n.vec('MULTIPLY',x,(.75,.18,1)),9.,3.1,.68,.30)
    n.bump(g,p,.23,.10)
    qb=Batch([matwater]);qb.box((3,65,-39.4),(102,535,.8),0);qb.build('River at the bottom of the rift')

def metals():
    rock,p=mat('Tilted gneiss • warm fracture / cold strata',(.103,.103,.09),0.,.93)
    n=Nodes(rock.node_tree);x=n.coord();p0=n.separate(x)
    big=n.noise(n.vec('MULTIPLY',x,(.9,.46,1.18)),.205,5.4,.69,.24)
    z=n.op('ADD',p0[2],n.op('MULTIPLY',p0[1],.13))
    z=n.op('ADD',z,n.op('MULTIPLY',big,3.85))
    band=n.op('SINE',n.op('MULTIPLY',z,8.4))
    fines=n.noise(n.vec('MULTIPLY',x,(1.1,.21,3.7)),7.3,3.7,.71,.33)
    v=n.op('ADD',big,n.op('ADD',n.op('MULTIPLY',band,.09),n.op('MULTIPLY',n.op('SUBTRACT',fines,.5),.37)))
    n.use(n.ramp(v,[(.12,(.028,.041,.046)),(.85,(.49,.383,.262)),(.34,(.103,.125,.126)),(.56,(.238,.216,.167))]),p.inputs['Base Color'])
    n.bump(v,p,.59,.31)
    return [rock,
        surface('Board-formed concrete',(.083,.100,.108),(.258,.259,.239),.065,.74,.77,31.,(1.2,.73,.38),.095,accent=.28),
        surface('Warm stone nosing',(.143,.136,.105),(.386,.335,.250),.025,.65,1.,39.,(1.,.83,.5),.053,accent=.20),
        surface('Cold painted structure',(.043,.056,.066),(.163,.181,.177),.43,.54,1.5,39.,(1.,.67,.83),.055,accent=.18),
        surface('Satin edge steel',(.062,.064,.058),(.29,.265,.198),.62,.39,2.1,40.,(1.,.63,1.),.037),
        mat('Unlit recessed glass',(.013,.025,.031),.32,.24)[0],
        surface('Gasket / deep reveals',(.008,.016,.021),(.062,.073,.072),.11,.67,1.2,48.,bump=.02),
        mat('Occupied warm cells',(.16,.137,.087),.08,.37,((1.,.585,.286),1.76))[0],
        mat('Occupied cool cells',(.110,.172,.179),.08,.45,((.52,.80,.90),.92))[0],
        mat('Guide pin / aviation blue',(.075,.108,.12),.21,.30,((.38,.77,1.),3.2))[0],
        mat('Beacon / orange signal',(.11,.056,.015),.18,.41,((1.,.35,.052),4.1))[0]]

class Ward:
    def __init__(self,M):
        self.b=Batch(M);self.t=Batch(M);self.detail=Batch(M)
        self.M=M;self.r=np.random.default_rng(539510)
        self.windows=[([],[]),([],[])];self.occupied=0;self.cells=0
    def box(self,sg,x,y,z,depth,w,h,k,b=.085):
        self.b.box((x-sg*depth*.5,y,z),(depth,w,h),k,b)
    def cantilever(self,s,x,y,z,d,w,k=2):
        self.t.box((x+s*d*.28,y,z),(d*1.45,w,.28),k,.10)
        self.t.box((x+s*d*.84,y,z+.095),(.27,w+.11,.44),3,.06)
        self.t.box((x+s*d*.91,y,z+.385),(.06,w-.16,.065),4,.012)
        for q in np.arange(-w*.49,w*.49,max(.43,w/25)):
            self.detail.box((x+s*d*.9,y+q,z+.23),(.077,.088,.39),4,.013)
        for q in np.linspace(-.32,.32,3):
            a=(x-s*.94,y+q*w,z-1.28);b=(x+s*d*.8,y+q*w,z-.16)
            self.t.beam(a,b,.18,3,5,width=.30)
        for q in np.arange(-.45,.48,.143):
            self.detail.box((x+s*d*.995,y+q*w,z+.004),(.087,.089,.072),9 if int(q*45)%3 else 10)
    def band(self,s,x,y,z,w,h,n,kind,amp=.27):
        step=w/n;glaze=step*(.56 if kind==1 else .75)
        shift=self.r.uniform(.15,2.5)
        color=int(self.r.random()>.74)
        for i in range(n):
            yy=y+(i+.5-n/2)*step
            oc=smooth(.24,.85,.52+.44*math.sin(i*.57+shift+.46*math.sin(z*1.9))) 
            # A section is occupied as a cluster of offices, with gated dark floors.
            p=amp*(.22+1.60*oc)
            hit=self.r.random()<p
            self.cells+=1;self.occupied+=int(hit)
            self.detail.box((x+s*.045,yy,z),(.11,glaze+.065,h+.075),6,.016)
            if hit:
                loc,scale=self.windows[color]
                loc.append((x+s*.115,yy,z));scale.append((.059,glaze,h))
            else:self.detail.box((x+s*.108,yy,z),(.061,glaze,h),5,.015)
            if kind==2:self.detail.box((x+s*.158,yy+glaze*.26,z),(.10,.048,h+.052),3)
    def kit(self,s,x,y,z,w,d,h,k):
        if k==0:self.tower(s,x,y,z,w,d,h)
        elif k==1:self.buttress(s,x,y,z,w,d,h)
        elif k==2:self.terraces(s,x,y,z,w,d,h)
        else:self.archway(s,x,y,z,w,d,h)
    def tower(self,s,x,y,z,w,d,h):
        b=self.b; dd=d*.85
        self.box(s,x,y,z+h*.48,dd,w*.76,h*.96,1,.20)
        self.box(s,x+s*.35,y+w*.08,z+h*.93,d*.73,w*.53,h*.25,3,.19)
        for u in [-.37,.37]:
            x1=x+s*.26
            self.box(s,x1,y+u*w,z+h*.47,d*.91,w*.15,h*.99,2,.12)
            self.detail.beam((x1+s*.04,y+u*w,z+h*.17),(x1+s*.04,y+u*w,z+h*.97),.12,4,6)
        for i in np.arange(1.,h*.83,.61):
            self.band(s,x,y,z+i,w*.61,.23,8,2,.25 if int(i*4)%4 else .12)
            if int(i*5)%4==0:self.box(s,x+s*.22,y,z+i+.25,d*.99,w*.91,.14,3)
        self.cantilever(s,x,y,z+h*.29,1.42,w*.94)
        self.roof(s,x-.40*s,y+w*.13,z+h*1.055,w*.46)
    def buttress(self,s,x,y,z,w,d,h):
        self.box(s,x-s*.24,y,z+h*.51,d,w,h,3,.27)
        for k in [-1,0,1]:
            yy=y+k*w*.325
            a=(x-s*.50,yy,z+h*.91);b=(x+s*1.77,yy,z+h*.04)
            self.t.beam(a,b,w*.144,2,4,width=w*.18)
            self.t.beam((x+s*.42,yy,z+.5),(x+s*.3,yy,z+h*.88),w*.075,3,4,width=w*.11)
        for q in [.20,.51,.79]:
            self.cantilever(s,x,y,z+h*q,d*.42,w*.94,3)
            for center0 in [-.19,.19]:
                self.band(s,x+s*.05,y+center0*w,z+h*q+.51,w*.37,.235,4,1,.32)
        self.roof(s,x-.80*s,y,z+h*1.02,w*.43)
    def terraces(self,s,x,y,z,w,d,h):
        for j in range(3):
            p=x-s*j*.67;zz=z+h*(.18+j*.305);ww=w*(1.-j*.13)
            self.box(s,p,y-j*.38,zz,d,ww,h*.33,2 if j!=1 else 1,.135)
            self.box(s,p+s*.13,y-j*.38,zz-.40,d*1.04,ww*1.007,.10,6)
            self.band(s,p,y-j*.38,zz+h*.034,ww*.91,.34 if j==0 else .26,11 if j==0 else 7,j%3,.24)
            if j!=0:self.band(s,p,y-j*.38,zz-h*.082,ww*.89,.21,13,0,.15)
            self.cantilever(s,p,y-j*.38,zz+h*.162,.8+.26*j,ww*.97,2)
        self.roof(s,x-2.0*s,y-.76,z+.99*h,w*.48)
    def archway(self,s,x,y,z,w,d,h):
        b=self.b;self.box(s,x-s*.65,y,z+h*.5,d,w,h,6,.195)
        hh=h*.62
        n=3 if w>7.6 else 2
        self.box(s,x+.27*s,y,z+h*.855,d,w*1.01,h*.34,1,.12)
        # Tapered lower collars, articulated spandrels and separate top chambers.
        for zz,rise,depth in [(.693,.105,.24),(.764,.088,.45),(.955,.24,.47)]:
            self.box(s,x+depth*s,y,z+h*zz,d*1.07,w*1.045,rise,4 if zz<.9 else 2,.07)
        for j in range(n):
            a=w/n; yy=y+(j+.5-n/2)*a
            braced_arch(b,(x-s*.12,yy,z+hh),a*.371,hh*.38,hh*.63,.73,max(.12,a*.089),2,16,s)
            braced_arch(self.detail,(x+s*.355,yy,z+hh*.975),a*.337,hh*.366,hh*.51,.34,max(.083,a*.041),4,16,s,False)
            self.box(s,x+s*.31,yy-a*.474,z+h*.46,.83,a*.17,h*.92,1,.06)
            self.box(s,x-s*.35,yy,z+h*.303,.20,a*.48,.12,4)
            self.band(s,x-s*.647,yy,z+h*.364,a*.49,.55,3,1,.26)
            self.band(s,x+s*.302,yy,z+h*.974,a*.68,.215,6,2,.28)
            self.box(s,x+s*.309,yy,z+h*.826,.043,a*.88,h*.112,6,.05)
            for k in range(13):
                self.box(s,x+s*.385,yy+(k-6)*a*.063,z+h*.831,.11,.035-a*.002,h*.112,4,.006)
            for k in [0.,.20,.42,.64,.83]:
                self.box(s,x+s*.39,yy-a*.474,z+h*.51*k,.13,a*.181,.14,2,.009)
        self.band(s,x+s*.28,y,z+h*.89,w*.91,.235,13,1,.25)
        self.cantilever(s,x,y,z+h*.683,1.48,w*1.06)
    def roof(self,s,x,y,z,w):
        for m in range(4):
            yy=y+(m-1.3)*w*.20;xx=x-s*self.r.uniform(.25,1.45)
            self.detail.box((xx,yy,z+.21),(self.r.uniform(.36,.9),w*.155,.41),3,.047)
            for k in range(5):
                self.detail.box((xx,yy+(k-2)*w*.026,z+.432),(.36,.054,.056),4,.009)
        p=[(x,y-1.05,z+.07),(x+s*.46,y-1.05,z+.17),(x+s*.62,y-.89,z+.33),(x+s*.62,y+1.02,z+.33)]
        tube(self.detail,p,.057,4,6)
    def risers(self,s,x,y,z,h):
        for i in range(3):
            j=i*.175
            p=[(x-s*.08,y+j,z),(x+s*.41,y+j,z+.47),(x+s*.41,y+j,z+2.32),
               (x+s*.50,y+j+.12,z+2.58),(x+s*.50,y+j+.82,z+3.00),(x+s*.56,y+j+.88,z+h)]
            tube(self.detail,p,.047 if i==1 else .083,4 if i%2==0 else 3,7)
            for k in np.arange(z+2.7,z+h-.1,.81):
                self.detail.box((x+s*.51,y+j+.88,k),(.22,.22,.079),3)
    def done(self):
        self.b.build('Rift structures / rock cut faces and deep window reveals')
        self.t.build('Support concrete, stepped balconies and walkways')
        self.detail.build('Parapets, pipe runs, drains, roof machinery')
        for k,(loc,scale) in enumerate(self.windows):
            p=Batch(self.M);p.box((0,0,0),(1.,1.,1.),7+k,.028)
            proto=p.build('Occupied module '+str(k));proto.location=(0,0,-200.)
            points_instances('GN / grouped occupancy '+str(k),loc,proto,scale)
        print('WINDOWS',self.occupied,self.cells,round(self.occupied/self.cells,4),flush=True)

def boom(b,s,x,y,z,run,dy):
    """Long flying buttress attached to a ledge."""
    for j in [-1,1]:
        p0=(x-s*.7,y+j*dy*.39,z-4.3);p1=(x+s*run*.29,y+j*dy*.38,z-1.25)
        p2=(x+s*run*.94,y+j*dy*.36,z-.16)
        tube(b,[p0,p1,p2],[.77,.43,.28],2,6)
    b.box((x+s*run*.25,y,z),(run*1.57,dy,.35),1,.12)

def bridge(b,d,yg,z,tag,r,style):
    c=center(yg); a=inner(-1,yg,z)+1.4; e=inner(1,yg,z)-1.4
    n=10+int((e-a)/4.); x0=np.linspace(a,e,n+1); width=d
    ycurve=lambda i:yg+tag*(i/n-.5)+math.sin(i/n*math.pi)*.74
    for i in range(n):
        a0=(x0[i],ycurve(i),z); aft=(x0[i+1],ycurve(i+1),z)
        b.beam(a0,aft,.33 if style else .525,2,4,width*math.sqrt(2.))
        for s in [-1,1]:
            y1=ycurve(i)+s*width*.47; y2=ycurve(i+1)+s*width*.47
            h=1.47-(1.13*math.sin(i*math.pi/n)) if style==1 else (.70 if style==2 else 1.26)
            h2=1.47-(1.13*math.sin((i+1)*math.pi/n)) if style==1 else h
            b.beam((x0[i],y1,z-.24),(x0[i+1],y2,z-.24),.14,4,6)
            b.beam((x0[i],y1,z-h),(x0[i+1],y2,z-h2),.24,3,5)
            b.beam((x0[i],y1,z-.22),(x0[i+1],y2,z-h2),.10,3,4)
            if i%3==0:
                b.box((x0[i],y1,z+.45),(.30,.28,.35),3,.024)
                b.box((x0[i],y1,z+.615),(.10,.11,.062),9 if i%2 else 10)
            b.beam((x0[i],y1,z+.44),(x0[i+1],y2,z+.44),.056,4,5)
        for q in range(1,4):
            x=(x0[i+1]-x0[i])*q/4+x0[i]
            if style!=2:b.box((x,ycurve(i+q/4),z+.157),(.035,width*.88,.028),6)
    for a0 in [a,e]:
        b.box((a0,yg,z-.65),(3.1,4.2*width,2.1),1,.3)
        if style==0:
            b.box((a0,yg,z-6.0),(2.46,3.1*width,11.5),3,.23)

def structures(M):
    w=Ward(M);r=w.r
    # Districts and omittances avoid a grid wallpaper. Every layer keys to the cliffs.
    authored=[(-1,-97.,-3.,0,7.,5.,13.0),(-1,-83.,-10.,3,10.1,6.,8.5),
              (-1,-64.,-13.,1,10.,5.2,16.),(-1,-52.,-4.8,2,12.,5.7,10.9),
              (-1,-36.,-11.5,0,6.8,5.6,15.),(1,-52.,-5.,1,10.5,6.5,14.3),
              (1,-25.,-5.,3,12.,6.9,12.7),(1,7.,-1.,0,9.7,7.,13.8),
              (-1,15.,-3.,3,13.9,5.8,11.),(-1,47.,-12.,1,12.,6.9,16.),
              (-1,-6.,-15.4,3,15.1,6.5,12.),(1,34.,-21.,3,14.6,8.7,21.),
              (1,97.,-10.,1,16.6,7.8,23.)]
    for s,y,z,k,ww,d,h in authored:
        x=inner(s,y,z+h*.36)-s*r.uniform(3.4,5.0)
        w.kit(-s,x,y,z,ww,d,h,k);w.risers(-s,x,y+.31*ww,z,h*.89)
    for y0 in np.r_[np.arange(-116,129,9.7),np.arange(136,347,19.8)]:
        for s in [-1,1]:
            for j,z0 in enumerate([-32.,-24.,-17.,-10.,-2.]):
                if r.random()<(.27+(.17 if j in [2,4] else .0)):continue
                yy=y0+r.uniform(-2.5,2.5);z=z0+r.uniform(-1.8,1.8)
                if any(s==sg and abs(y-yy)<7.7 and abs(z-zz)<7.8 for sg,y,zz,*_ in authored):continue
                k=int(r.integers(0,4));h=r.uniform(3.1,8.8)*(1+.18*(k in [0,1]))
                x=inner(s,yy,z+h*.41)-s*r.uniform(1.0,3.2)
                ww=r.uniform(3.7,9.3);d=r.uniform(3.,4.8)
                w.kit(-s,x,yy,z,ww,d,h,k)
                if r.random()<.17:w.risers(-s,x,yy,z,h*.84)
                if r.random()<.11:boom(w.t,-s,x,yy,z+1.34,5.34,ww*.8)
    for k in range(39):
        yy=r.uniform(-40,278);s=-1 if k%2==0 else 1
        xx=inner(s,yy,10)+s*r.uniform(-1.5,11.2)
        zz=5.1+2.05*math.sin(yy*.052+s)
        if k%4==0:
            w.b.box((xx,yy,zz+2.9),(r.uniform(2.1,3.2),r.uniform(2.8,5.0),r.uniform(4.0,8.4)),k%3,.25)
            for j in [0,1,2]:
                w.detail.beam((xx,yy+.4*j,zz+3.4),(xx+.17*j,yy+.4*j,zz+5.8+j*.82),.056,4,5)
        else:
            w.b.box((xx,yy,zz+1.27),(r.uniform(2.4,5.9),r.uniform(2.8,6.8),r.uniform(1.7,3.1)),k%4,.19)
            if k%3==0:w.roof(-s,xx,yy,zz+2.4,2.4)
    for yg,z,d,tag,k in [(-45,-12.1,1.73,7.2,1),(-3,-1.65,1.26,-9.5,1),(9,-24.7,.69,2.2,2),
             (40,-14.2,2.75,-4.81,0),(76,-30.7,.94,10.2,2),(99,-5.,2.53,-8.2,0),
             (163,-10.4,1.52,10.2,1),(217,-23.2,.89,2.1,2),(272,-1.8,1.53,13.,1)]:
        bridge(w.t,d,yg,z,tag,r,k)
    # Runs over adjacent supports tie whole districts together at different depths.
    for s,start,end,z in [(-1,-75,-25,-4.2),(-1,-17,37,-8.3),(1,-47,0,-7.7),(1,68,140,-16.7)]:
        pts=[]
        for yy in np.arange(start,end,2.9):
            xx=inner(s,yy,z)-s*3.85+.46*math.sin(yy*.47)
            pts.append(np.array([xx,yy,z+.26*math.sin(.26*yy)]))
        for j,p in enumerate(pts[:-1]):
            q=pts[j+1]
            w.t.beam(p,q,.29,3,4,width=1.44)
            w.t.beam(p+(-s*.43,0,.26),q+(-s*.43,0,.26),.10,2,4,width=.12)
            if j%2==0:
                w.t.beam(p+(-s*.44,0,0),p+(s*2.24,.08,-2.28),.26,1,4)
                w.detail.box(p+(-s*.43,0,.30),(.16,.076,.094),9 if j%5==0 else 4)
    w.done()

def atmosphere(scene):
    # Ray-traced scattering. Layers are extinction profiles in a common box, not overlays.
    m=bpy.data.materials.new('Rift aerosol · river inversion / lower valley / wall wash / sky haze')
    m.use_nodes=True;n=Nodes(m.node_tree);n.ns.clear();co=n.coord();x,y,z=n.separate(co)
    bubbles=n.noise(n.vec('MULTIPLY',co,(.88,.48,2.41)),.091,3.2,.67,.22)
    bottom=n.map(z,-39.,-27.,.039,.00023)
    lower=n.op('MULTIPLY',n.map(z,-32.,-26.,0.,.009),n.map(z,-22.,-10.,1.,0.))
    mid=n.op('MULTIPLY',n.map(z,-21.,-13.,0.,.0039),n.map(z,-7.,3.,1.,0.))
    high=n.op('MULTIPLY',n.map(z,-5.,5.,0.,.00115),n.map(z,11.,29.,1.,0.))
    cv=n.op('ADD',n.op('ADD',bottom,lower),n.op('ADD',mid,high))
    mod=n.map(bubbles,.17,.79,.43,1.13)
    ends=n.op('MULTIPLY',n.map(y,-167.,-111.,0.,1.),n.map(y,335.,383.,1.,0.))
    # Thin cloud snakes lean across the side ledges at more than one altitude.
    edge=n.map(n.op('ABSOLUTE',n.op('ADD',x,n.op('MULTIPLY',7.9,n.op('SINE',n.op('MULTIPLY',y,.054))))),15.1,35.4,0.,1.)
    stream=n.op('MULTIPLY',edge,n.map(bubbles,.54,.77,0.,.065))
    a1=n.op('MULTIPLY',n.map(z,-13.,-10.,0.,1.),n.map(z,-8.4,-6.1,1.,0.))
    a2=n.op('MULTIPLY',n.map(z,-3.8,-1.7,0.,1.),n.map(z,.33,2.9,1.,0.))
    cv=n.op('ADD',cv,n.op('MULTIPLY',stream,n.op('ADD',a1,a2)))
    v=n.nd('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(.83,.925,1.,1.)
    v.inputs['Anisotropy'].default_value=.28
    n.use(n.op('MULTIPLY',n.op('MULTIPLY',cv,mod),ends),v.inputs['Density'])
    n.use(v.outputs[0],n.nd('ShaderNodeOutputMaterial').inputs['Volume'])
    b=Batch([m]);b.box((0,94,-4.),(201,602,74.),0);b.build('Altitude atmosphere')
    # A heterogeneous, broken deck. Slits leave physical paths from the finite sun.
    m=bpy.data.materials.new('Broken cumulus and low cloud hoods');m.use_nodes=True
    n=Nodes(m.node_tree);n.ns.clear();co=n.coord();x,y,z=n.separate(co)
    v=noise=n.noise(n.vec('MULTIPLY',co,(.91,.74,1.87)),.105,3.5,.65,.43)
    ridge=n.op('ADD',x,n.op('ADD',n.op('MULTIPLY',y,.39),n.op('MULTIPLY',.46,z)))
    holes=0.
    for centerline in [-22.0,1.7,24.4]:
        s=n.op('SUBTRACT',ridge,centerline)
        holes=n.op('MAXIMUM',holes,n.map(n.op('ABSOLUTE',s),1.35,6.1,.43,0.))
    density=n.map(n.op('SUBTRACT',noise,holes),.471,.739,0.,.245)
    cl=n.op('MULTIPLY',n.map(z,10.5,16.6,0.,1.),n.map(z,23.8,34.,1.,0.))
    xedge=n.map(n.op('ABSOLUTE',x),56.,105.,1.,0.)
    yedge=n.op('MULTIPLY',n.map(y,-147.,-101.,0.,1.),n.map(y,147.,238.,1.,0.))
    v=n.nd('ShaderNodeVolumeScatter');v.inputs['Color'].default_value=(.94,.961,1.,1.);v.inputs['Anisotropy'].default_value=.34
    n.use(n.op('MULTIPLY',density,n.op('MULTIPLY',cl,n.op('MULTIPLY',xedge,yedge))),v.inputs['Density'])
    n.use(v.outputs[0],n.nd('ShaderNodeOutputMaterial').inputs['Volume'])
    b=Batch([m]);b.box((0,37,22),(220,390,33.),0);b.build('Procedural cloud deck with transmission gaps')
    sky=gradient_world(scene,(.47,.68,.96),(.104,.191,.278),(.120,.219,.385),(.579,.747,.980),strength=.46)
    n=Nodes(sky.node_tree);bg=[q for q in n.ns if q.type=='BACKGROUND'][-1]
    tc=n.nd('ShaderNodeTexCoord').outputs['Normal']
    t=n.noise(n.vec('MULTIPLY',tc,(1.2,.92,4.1)),5.,4.35,.65,.48)
    cc=n.ramp(t,[(.20,(.064,.160,.339)),(.82,(.76,.86,.96)),(.47,(.201,.333,.518)),(.65,(.366,.426,.510))])
    n.use(cc,bg.inputs[0])
    sun('Daystar through the slits',(.61,.39,.687),(1.,.855,.699),4.1,.016)
    # Two open slits steer the warm beam slightly; the baffles, walls and decks cast its shadows.
    slots=[((8.2,-41.5,15.7),(-14.5,-65.,-24.),295000.,.171),
              ((14.,10.,18.),(-11.,-24.0,-29.),367000.,.191),((22.,69.,23.),(-19.,27.,-30.),337000.,.196)]
    for k,(lc,aim,power,c) in enumerate(slots):
        d=bpy.data.lights.new('Finite cloud opening '+str(k),'SPOT');d.energy=power;d.color=(1.,.82,.59)
        d.spot_size=c;d.spot_blend=.54;d.shadow_soft_size=.86
        o=bpy.data.objects.new(d.name,d);scene.collection.objects.link(o);o.location=lc
        from mathutils import Vector
        o.rotation_euler=(Vector(aim)-Vector(lc)).to_track_quat('-Z','Y').to_euler()
    # Thin aerosol streams beneath three cloud slots. No emission: these go
    # dark wherever the real bridges and cliff balconies shadow the source.
    m=bpy.data.materials.new('Resolved pockets of wet air below the cloud slots');m.use_nodes=True
    n=Nodes(m.node_tree);n.ns.clear();co=n.coord()
    r=n.noise(n.vec('MULTIPLY',co,(.65,.77,.29)),.78,3.2,.65,.22)
    cfd=n.map(r,.26,.78,.62,1.30)
    density=0.
    for k,(lc,aim,power,c) in enumerate(slots):
        a=np.asarray(lc);b=np.asarray(aim);v=norm(b-a)
        x=n.vec('SUBTRACT',co,lc)
        depth=n.vec('DOT_PRODUCT',x,tuple(v))
        res=n.vec('SUBTRACT',x,n.vec('SCALE',tuple(v),depth))
        dl=n.nd('ShaderNodeVectorMath');dl.operation='LENGTH';n.use(res,dl.inputs[0])
        rr=n.op('DIVIDE',dl.outputs['Value'],n.op('ADD',.47,n.op('MULTIPLY',n.op('MAXIMUM',depth,0.),.059)))
        side=n.map(rr,.47,2.06,1.,0.)
        end=n.op('MULTIPLY',n.map(depth,2.,10.,0.,1.),n.map(depth,39.,67.,1.,0.))
        density=n.op('ADD',density,n.op('MULTIPLY',n.op('MULTIPLY',side,end),.0088 if k==0 else .0109))
    st=n.nd('ShaderNodeVolumeScatter');st.inputs['Color'].default_value=(.83,.902,1.,1.)
    st.inputs['Anisotropy'].default_value=.31
    n.use(n.op('MULTIPLY',density,cfd),st.inputs['Density'])
    n.use(st.outputs[0],n.nd('ShaderNodeOutputMaterial').inputs['Volume'])
    b=Batch([m]);b.box((2.,22.,-4.5),(88.,197.,59.),0);b.build('Three uneven illuminated aerosol pockets')

def traffic(M):
    r=np.random.default_rng(6780)
    b=Batch(M);b.box((0.,0.,0.),(.082,.255,.059),3,.016)
    b.box((-.031,.131,-.002),(.025,.023,.022),9);b.box((.031,.131,-.002),(.025,.023,.022),9)
    b.box((0.,-.137,.00),(.056,.024,.025),10)
    proto=b.build('Traffic glider prototype');proto.location=(0,0,-200)
    for j in range(46):
        sg=-1 if j%2 else 1
        y0=r.uniform(-62,185)
        x0=center(y0)+sg*r.uniform(6.1,14.);z=r.uniform(-31,-8)
        o=bpy.data.objects.new('Traffic signal pair',proto.data);bpy.context.scene.collection.objects.link(o)
        vv=r.uniform(.040,.24)*sg
        o.rotation_euler[2]=0. if sg>0 else math.pi
        for f in (-2,50):
            o.location=(x0+f*.017,y0+vv*f,z+math.sin(j)*f*.005)
            o.keyframe_insert('location',frame=f)

def build(scene):
    m=metals();geology(m);structures(m);traffic(m);atmosphere(scene)
    scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=80.0
    scene.view_settings.exposure=.04
    scene.cycles.volume_max_steps=280
    scene.cycles.volume_step_rate=1.2
