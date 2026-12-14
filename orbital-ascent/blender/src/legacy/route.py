"""One camera. Surface, space and galaxy charts use one continuous world trajectory."""
from math import sin,cos,asin,atan2,exp,pi
import numpy as np

FPS=24
FRAMES=1152
TITLE_FRAME=1056
M_PER_UNIT=6.42e6
EPS=80./M_PER_UNIT
P_RADIUS=1.
P=np.zeros(3)
O=np.array([0.,0.,1.])
RING_R=1.118
RING_TILT=.248
SUN=np.array([.58,.813,.058]);SUN/=np.linalg.norm(SUN)
SHDIR=np.array([.53,.498,-.686]);SHDIR/=np.linalg.norm(SHDIR)
SH=SHDIR*8880.
SHELL_R=689.
SIDE=np.cross(SHDIR,[0.,0.,1.]);SIDE/=np.linalg.norm(SIDE)
POLE=np.cross(SIDE,SHDIR)
SB=np.stack([SIDE,SHDIR,POLE],axis=1)
GR=2.7e13
GX=np.array([.936,.351,.0]);GX/=np.linalg.norm(GX)
GZ=np.array([-.235,.626,.743]);GZ/=np.linalg.norm(GZ)
GY=np.cross(GZ,GX);GY/=np.linalg.norm(GY);GX=np.cross(GY,GZ)
GB=np.stack([GX,GY,GZ],axis=1)
G=SH+GR*(GB@np.array([-.48,.25,-.024]))
EXIT=GB@np.array([.33,-.83,.92]);EXIT/=np.linalg.norm(EXIT)
HITS=(71,313,761,924)
IGNITION=31.705
OPENING=38.515
MARKS={0:'Ring / sunrise',71:'Scale reveal',211:'Dawn city',313:'Through cloud',324:'Rift',
    446:'Fleet overhead',558:'Sill',650:'Ascent',761:'Ignition',912:'Silence',924:'Dyson opens',1044:'Title on picture'}

def clamp(x):return min(max(float(x),0.),1.)
def norm(x):
    a=np.asarray(x,dtype=float)
    return a/max(1.e-14,np.linalg.norm(a))
def blend(a,b,t):return a+(b-a)*t
def smoother(a,b,x):
    v=clamp((x-a)/(b-a));return v**3*(10.-15.*v+6.*v*v)
smooth=smoother
def unit(yaw,pitch):
    a,b=np.deg2rad([yaw,pitch]);return np.array([sin(a)*cos(b),cos(a)*cos(b),sin(b)])
def arc(a,b,t):
    if t<=0:return a
    if t>=1:return b
    angle=np.arccos(np.clip(a@b,-.9999999,.9999999))
    return norm((sin((1.-t)*angle)*a+sin(t*angle)*b)/sin(angle))

class Spline:
    def __init__(self,rows,start=None,end=None):
        p=np.asarray(rows,dtype=float);self.t=p[:,0];self.y=p[:,1:];d=np.diff(self.t)
        m=np.diff(self.y,axis=0)/d[:,None]
        a=np.zeros_like(self.y);a[0]=m[0] if start is None else start;a[-1]=m[-1] if end is None else end
        for j in range(1,len(a)-1):
            ok=m[j-1]*m[j]>0;w1=2*d[j]+d[j-1];w2=d[j]+2*d[j-1]
            a[j,ok]=(w1+w2)/(w1/m[j-1,ok]+w2/m[j,ok])
        self.m=a
    def __call__(self,t):
        j=min(len(self.t)-2,max(0,np.searchsorted(self.t,t)-1))
        h=self.t[j+1]-self.t[j];u=clamp((t-self.t[j])/h)
        a,b=self.y[j:j+2];c,d=self.m[j:j+2]*h
        return (1.+2.*u)*(1.-u)**2*a+u*(1.-u)**2*c+u*u*(3.-2.*u)*b+u*u*(u-1.)*d

def ring_pos(a,y,r):
    return np.array([r*sin(a),r*cos(a)*sin(RING_TILT)+y*cos(RING_TILT),
                    r*cos(a)*cos(RING_TILT)-y*sin(RING_TILT)])
def local(x,y,z):
    return O+EPS*np.array([x,y,z-.5*EPS*(x*x+y*y)])
def L(t,x,y,z):return (t,*local(x,y,z))

PTH=Spline([
 (0,*ring_pos(-.041,-.0118,1.124)),(1.25,*ring_pos(-.029,-.013,1.1249)),
 (1.70,*ring_pos(-.012,-.0215,1.141)),(2.23,-.72,-.21,1.40),
 (2.93,-2.79,-1.86,.92),(3.62,-2.96,-1.98,.82),
 (4.87,-2.99,-2.03,.86),(6.42,-2.86,-2.05,.95),
 (6.91,-2.52,-1.72,1.07),(7.50,-1.51,-.95,1.12),
 (8.02,-.43,-.55,1.068),(8.53,-.039,-.089,1.015),
 L(8.91,-120.,-712.,191.),L(9.87,-112.,-648.,182.),
 L(10.8,-97.,-572.,174.),L(11.76,-81.,-502.,163.),
 L(12.24,-60.,-357.,126.),L(12.60,-31.,-203.,75.),
 L(12.86,-24.,-133.,34.),L(13.055,-20.,-93.,10.5),
 L(14.4,-19.5,-84.,7.7),L(16.0,-18.7,-73.,4.9),L(17.64,-17.8,-57.,.4),
 L(18.12,-10.,-20.,-8.8),L(18.63,-1.8,29.,-19.3),
 L(19.50,-1.7,48.,-21.),L(20.71,.72,72.,-21.),
 L(21.91,2.1,104.,-20.),L(22.76,3.0,128.,-18.9),
 L(23.45,2.72,151.,-15.5),L(24.56,3.91,187.,-9.8),
 L(25.65,7.4,226.,-2.7),L(26.82,13.6,275.,12.4),
 L(27.38,22.,361.,56.),L(27.94,51.,545.,177.),
 L(28.44,93.,880.,610.),L(28.9,138.,1580.,1601.),
 (29.43,.045,.016,1.074),(29.91,-.032,-.055,1.209),
 (30.37,-.19,-.47,1.57),(30.86,-.92,-1.88,2.63),
 (31.40,-1.69,-3.50,4.08),(32.28,-1.729,-3.56,4.13),
 (33.45,-1.776,-3.59,4.15),(34.68,-1.83,-3.62,4.19),
 (35.73,-1.91,-3.69,4.36),(36.17,-1.99,-3.97,4.59),
 (36.58,-2.17,-4.36,4.75),(37.1,-2.60,-4.91,5.02)])

STAR=Spline([(36.51,0.,-12.87,0.),(36.76,.0009,-12.861,.001),
 (37.00,.009,-12.56,.0050),(37.17,.093,-10.0,.015),
 (37.40,.161,-4.35,.036),(37.64,.106,-2.33,.058),(37.92,.070,-1.84,.053),
 (38.5,.053,-1.795,.05),(39.58,.016,-1.734,.043),(40.82,-.020,-1.663,.055),
 (41.74,-.052,-1.590,.060),(42.72,-.114,-1.487,.097),
 (43.13,.12,-1.09,.29),(43.41,.66,-.19,.611),(43.83,1.41,.23,1.04)])
EJECT=Spline([(42.53,-12.),(42.88,-5.9),(43.14,-1.1),(43.31,7.2),
 (43.61,20.67),(43.84,22.03),(44.16,22.54),(44.65,22.81),(45.87,22.91),(48.,22.97)],
 end=[.018])

ATT=Spline([
 (0,68,-17,-13,20.5),(1.55,69,-16,-11,21.4),(2.13,59,-11,-10,23.),
 (2.9,58,-9,-7,23.7),(4.9,57,-8,-4,24.2),(6.45,48,-11,-5,24.4),
 (7.4,40,-22,-6,27.),(8.5,29,-16,-6,28.6),(9.55,26,-17,-5,28.5),
 (11.2,23,-16,-2,29.5),(12.45,14,-21,-9,29.),
 (13.05,3,-13,-6,29.),(14.75,7,-12,-5,29.7),(17.61,8,-11,-2,30.2),
 (18.54,2,1.8,0,27.8),(19.95,1,4,1,29.3),(22.8,-3,5,-1,32.5),
 (24.5,1,5,4,33.6),(26.8,9,11,7,34.3),(27.95,15,11,11,32.),
 (28.7,19,5,8,32.2),(29.65,34,-8,4,32.6),(30.52,39,-28,1,32.5),
 (31.48,37,-39,0,40.2),(34.7,34,-39,1.2,42.),(35.93,37,-36,1.2,41.0),
 (37.9,39,-38,-7,37.1),(40.2,39,-38,-7,36.8),(42.0,39,-39,-8,36.3),
 (43.08,39,-39,-8,33.9),(43.75,39,-39,-5,33.6),(44.4,39,-39,-5,37.1),
 (48.,39,-39,-5,38.1)],end=[0.,0.,0.,0.])

def position(t):
    c=PTH(t)
    if t>36.51:c=blend(c,SH+SHELL_R*(SB@STAR(t)),smoother(36.51,37.45,t))
    if t>42.53:c+=EXIT*4460.*exp(float(EJECT(t)[0]))*smoother(42.53,43.06,t)
    return c

def camera(f):
    t=f/FPS;c=position(t)
    a,b,roll,lens=ATT(t);fw=unit(a,b)
    if 1.54<t<8.3:
        aim=norm(np.array([.035,.071,.18])-c)
        wt=smoother(1.54,2.85,t)*(1.-smoother(6.35,8.3,t))*.74
        fw=arc(fw,aim,wt)
    if 12.44<t<18.46:
        cv=norm(local(1.1,42.,-19.)-c)
        fw=arc(fw,cv,smoother(12.44,13.04,t)*(1.-smoother(17.47,18.46,t))*.89)
    if t>30.14:
        v=norm(np.array([-.028,-.039,.035])-PTH(t))
        fw=arc(fw,v,smoother(30.14,31.38,t))
    if t>35.43:
        u=t if t<=42.57 else blend(t,42.71,smoother(42.57,43.16,t))
        v=norm(SH+SHELL_R*(SB@np.array([.004,0.,-.022]))-position(u))
        wt=.40*smoother(35.43,36.30,t)+.60*smoother(36.56,37.66,t)
        fw=arc(fw,v,wt)
    if t>42.66:
        v=norm(G+GR*(GB@np.array([.140,.31,.021]))-c)
        fw=arc(fw,v,smoother(42.66,44.03,t))
    r=norm(np.cross(fw,(0.,0.,1.)));u=np.cross(r,fw)
    a=np.deg2rad(roll);co,si=cos(a),sin(a)
    return c,fw,r*co+u*si,u*co-r*si,float(lens)

def canyon(y):
    # Compatibility with the inherited parts; round-two geology has its own section.
    return 4.7*sin(y*.018),27.,-39.

def hero_anchor(t,x,y,z):
    a,b,c,d,_=camera(t*FPS)
    return (t,*(a+c*x+d*y+b*z))
def A(t,x,y,z):return hero_anchor(t,x*EPS,y*EPS,z*EPS)
HERO=Spline([A(*p) for p in [
 (17.0,-108.,-4,127.),(18.2,-77.,4,78.),(20.,-51.,5,57.),
 (21.7,-29.,4.7,43.),(22.65,-12.,2.,32.),(23.35,-4.2,.85,20.7),
 (24.45,-3.68,1.12,20.9),(25.46,-3.20,1.62,20.1),(26.55,-2.6,2.91,22.9),
 (27.45,1.8,12.0,29.),(28.43,18.9,34.3,93.2),
 (29.42,89.,164.,315.),(30.22,305.,462.,760.)]])
def close_ship(t):return HERO(t)
