"""The single camera trajectory, in units of one orbital-ring radius.
The renderer changes the arithmetic unit, never the projected camera or object positions.
"""
import math, numpy as np
from bisect import bisect_right
U=.00445
SCREW=np.array((-1.193,-1.470,.841))
E0=np.array((.598,.390,.701)); E0/=np.linalg.norm(E0)
E1=np.array((E0[1],-E0[0],0.)); E1/=np.linalg.norm(E1)
EN=np.cross(E0,E1)
CP=-1.161*E0+.038*EN
RPLAN=.745
CD=np.array((10.60,16.82,-26.66)); RD=6.24
RG=500.

def rot(a,x):
    a=np.deg2rad(a); u=np.zeros(3);u[x]=1.; I=np.eye(3)
    K=np.array(((0,-u[2],u[1]),(u[2],0,-u[0]),(-u[1],u[0],0)))
    return I*np.cos(a)+K*np.sin(a)+(1-np.cos(a))*np.outer(u,u)
GROT=rot(-19,2)@rot(44,0)@rot(13,1)
CG=CD+RG*(GROT@np.array((-.530,.115,-.068)))
# Dominant key seen by the ship and the globe, both mostly on the night side of the world.
SUN=np.array((-0.83,.46,.17)); SUN/=np.linalg.norm(SUN)

def unit(x): return x/np.linalg.norm(x)
def clamp(x): return min(max(0.,float(x)),1.)
def sm(a,b,x):
    q=clamp((x-a)/(b-a));return q*q*(3.-2.*q)
def mix(a,b,v): return a*(1.-v)+b*v
def polar(phi,r=1.,h=0.): return CP+r*(math.cos(phi)*E0+math.sin(phi)*E1)+h*EN

class Spline:
    """Shape-preserving C1 cubic; handles scalar and vector values."""
    def __init__(self, rows):
        data=np.array(rows,dtype='d');self.t=data[:,0]; self.y=y=data[:,1:]; w=np.diff(self.t)
        m=np.diff(y,axis=0)/w[:,None];self.d=d=np.zeros_like(y)
        for i in range(1,len(y)-1):
            a,b=m[i-1],m[i]; ok=a*b>0.; k1=2*w[i]+w[i-1];k2=2*w[i-1]+w[i]
            d[i,ok]=(k1+k2)/(k1/a[ok]+k2/b[ok]);
        d[0]=m[0]*.55;d[-1]=m[-1]*.55
    def __call__(self,t):
        i=min(max(bisect_right(self.t,t)-1,0),len(self.t)-2); h=self.t[i+1]-self.t[i]; f=clamp((t-self.t[i])/h);g=1-f
        return (1+2*f)*g*g*self.y[i]+f*g*g*h*self.d[i]+f*f*(3-2*f)*self.y[i+1]+f*f*(f-1)*h*self.d[i+1]

Z=Spline([(t,math.log(d)) for t,d in [(0,.00053),(6,.00068),(14.27,.00175),(21,.0053),(25.21,.0145),(33,.073),(41,.128),
 (47.02,.209),(55,.410),(64,1.14),(70.63,1.91),(79,2.84),(90.38,3.64),(100,4.27),(108,5.16),(118.1,7.36),(126,9.16),
 (133.99,10.3),(140.5,16.9),(145.5,38.),(151,122),(155.7,363),(160.27,885),(167,1470),(179.67,1810)]])
# xy is lateral displacement in units of instantaneous setback, so movement is scale-aware.
SIDE=Spline([(0,-.39,-.60),(6,-.46,-.62),(14.27,-.44,-.62),(25.21,-.52,-.62),(37,-.61,-.59),
 (47,-.46,-.40),(55,-.39,-.32),(65,-.30,-.23),(76,-.16,-.18),(90,-.11,-.16),(102,-.06,-.15),
 (115,-.24,-.13),(127,-.20,-.085),(138,-.062,-.025),(147,.045,.045),(157,.12,.13),(179.67,.17,.155)])
ANCH=Spline([(0,*list(SCREW*U)),(7,*list(SCREW*U)),(14.27,-.0049,-.0062,.0031),
 (21,-.0026,-.0021,.0004),(25.21,-.0002,-.0007,0.),(38,0.,-.001,0.),(179,0.,-.001,0.)])
# Composition is built by keeping successive real anchors in frame while their predecessors shrink.
CUES=[(0,SCREW+np.array((.002,-.013,0)),U),(4.8,SCREW+np.array((.001,-.004,-.001)),U),
 (13.7,SCREW+np.array((.062,.055,-.011)),U),(20.7,(-.8,-.93,.44),U),(27.1,(-.04,-.34,.05),U),
 (33.2,(-.0012,-.0004,-.005),1),(39.4,(-.0042,-.0027,-.011),1),(47.02,(-.040,-.029,-.062),1),(55,(-.117,-.093,-.170),1),
 (64,(-.31,-.185,-.444),1),(74.3,CP+np.array((.02,.045,.0)),1),(89,CP+np.array((.058,.019,.0)),1),
 (99.5,CP+np.array((.23,.023,.0)),1),(106,(-.066,-.014,-1.70),1),(111, (.38,.80,-3.18),1),
 (118.1, (5.15,7.59,-15.73),1),(127,CD+np.array((-.40,.15,0)),1),(133.99,CD+np.array((-.45,-.17,.0)),1),
 (139.6,CD+np.array((.20,.015,.0)),1),(145.5, (6.9,9.9,-31.1),1),(151.3,CD+(CG-CD)*.34,1),
 (156.0,CG+np.array((46.,-17,0)),1),(161.3,CG+np.array((34.,-37,0)),1),
 (168.1,CG+np.array((19.,-65,0)),1),(179.67,CG+np.array((12.,-71,0)),1)]
AIM=Spline([(t,*list(np.asarray(a)*s)) for t,a,s in CUES])
OPT=Spline([(0,47,-8),(7,52,-5),(14,50,-2),(25,44,8),(33,42,12),(46,38,-1),(59,40,-8),(71,38,-13),
 (82,36,-12),(99,36,-8),(108,42,-2),(117,40,6),(132,39,8),(143,40,6),(153,39,2),(162,35,-2),(180,35,-2)])

def pose(t):
    z=math.exp(Z(t)[0]); p=ANCH(t)+np.r_[SIDE(t),1.]*z
    # Lift the macro camera over the service bus rather than emerging through it.
    bump=.00400*sm(10.65,18.40,t)*(1.-sm(21.,27.8,t))
    p+=bump*np.array((-.24,-.28,1.0))
    center=AIM(t); f=unit(center-p)
    lens,roll=OPT(t); c,s=np.cos(np.deg2rad(roll)),np.sin(np.deg2rad(roll))
    if t>140.0 and t<163.5:
        # Hold the physically shrinking collector in the same corner while the galactic disk
        # enters the opposite side of the gate. Limits below are fractions of a screen half-width.
        K=unit(CD-p); R0=unit(np.cross(K,(0.,1.,0.))); U0=np.cross(R0,K);K1=float(f@K)
        R0,U0=R0*c+U0*s,U0*c-R0*s
        a=2*lens/36.;b=a*2560/1072
        px=-a*(f@R0)/K1; py=-b*(f@U0)/K1
        def damp(n,lim,l):
            return n if n<lim else lim+l*math.tanh((n-lim)/l)
        x=damp(px,.49,.18); y=-damp(-py,.40,.185)
        if py>0.:y=damp(py,.31,.18)
        gate=sm(140,145.5,t)*(1.-sm(159.,163.5,t))
        f=unit(K-(mix(px,x,gate)/a)*R0-(mix(py,y,gate)/b)*U0)
    r=unit(np.cross(f,(0.,1.,0.))); u=np.cross(r,f)
    r,u=r*c+u*s,u*c-r*s
    return p,f,r,u,lens,float(np.linalg.norm(center-p)),z
