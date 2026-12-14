"""Native-scale urban extension wrapped onto the planet by the vertex renderer."""
import numpy as np
from math import sin,cos,tau,pi
from route import EPS

V=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],'f')*.5
BOXF=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def tri(verts,faces,mat):
    v=np.asarray([np.asarray(verts)[list((q[0],q[i],q[i+1]))] for q in faces for i in range(1,len(q)-1)])
    n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-5)
    return np.c_[v.reshape(-1,3),np.repeat(n,3,axis=0),np.full(v.shape[0]*3,mat)].astype('f')

def box(mat):return tri(V,BOXF,mat)

def bevel(mat):
    b=.12
    v=np.array([[-.5+b,-.5],[.5-b,-.5],[.5,-.5+b],[.5,.5-b],[.5-b,.5],[-.5+b,.5],[-.5,.5-b],[-.5,-.5+b]])
    r=[np.c_[v,np.full(8,z)] for z in [-.5,.37]]
    r.append(np.c_[v*.9,np.full(8,.5)])
    f=[tuple(range(7,-1,-1)),tuple(range(16,24))]
    f +=[(k*8+i,k*8+(i+1)%8,k*8+(i+1)%8+8,k*8+i+8) for k in [0,1] for i in range(8)]
    return tri(np.concatenate(r),f,mat)

def land(x,y):return -.61+1.15*np.sin(y*.006+x*.008)+.65*np.cos(x*.015-y*.005)+.47*np.sin(y*.099+x*.076)
def slot(x,y):
    a=34.5+5*np.sin(y*.015)+4*np.sin(y*.046)
    c=4.7*np.sin(y*.018)+2.6*np.sin(y*.057+.53)+2.3*np.sin(y*.01)
    return (y>-203)&(y<384)&(abs(x-c)<a)

def base_mesh():
    xy=np.unique(np.r_[np.arange(-2400,2401,21),np.arange(-154,155,2.5)]).astype('f')
    ys=np.unique(np.r_[np.arange(-2500,1501,24),np.arange(-207,392,4)])
    x,y=np.meshgrid(xy,ys)
    z=land(x,y)
    p=np.stack([x,y,z],axis=-1)
    A,B,C,D=p[:-1,:-1],p[:-1,1:],p[1:,1:],p[1:,:-1]
    skip=slot((A[:,:,0]+C[:,:,0])*.5,(A[:,:,1]+C[:,:,1])*.5)
    P=np.stack([A,B,C,A,C,D],axis=2)[~skip].reshape(-1,3,3)
    g=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);g/=np.linalg.norm(g,axis=1,keepdims=True)
    return np.c_[P.reshape(-1,3),np.repeat(g,3,axis=0),np.full(len(P)*3,40.)].astype('f')

def blocks():
    rng=np.random.default_rng(88193);arrays=[[],[],[],[],[]]
    def row(k,x,y,z,dx,dy,dz,seed=0.):
        arrays[k].append([x,y,z,1.,dx,dy,dz,seed])
    # Stroke the street network with deck height and physical sets in each neighborhood.
    for y in np.arange(-1760.,1062.,26.5):
        step=28.5 if abs(y)>1100 else 20.5
        for x in np.arange(-1520.,1521.,step):
            wx=x+4.2*sin(y*.004)+1.4*sin(x*.006-y*.009)
            wy=y+2.7*sin(x*.005)
            if (wx/1440)**2+(wy/1670)**2>1.37 or bool(slot(wx,wy)):continue
            w=rng.random()
            reservoir=sin(wx*.010+wy*.004)*.43+sin(wx*.019-wy*.007)*.25+.22*cos(wy*.013)
            if w<.145 or (.12<w<.83 and reservoir<-.57):continue
            z0=land(wx,wy);hx=step*.88;hy=24.3
            row(0,wx,wy,z0+.06,hx,hy,1.18,w)
            lively=(1.+.65*max(reservoir,0.))*(1.47 if abs(wx)<380 and -590<wy<120 else .90)
            for j in range(5 if abs(wx)<800 and -1100<wy<640 else 3):
                bx=((j%3)-1)*hx*.275+rng.uniform(-1.2,1.2)
                by=((j//3)-.50)*hy*.48+rng.uniform(-1.4,1.6)
                if bool(slot(wx+bx,wy+by)):continue
                hh=rng.uniform(1.6,5.2)*(1.+4.1*rng.random()**5)*lively
                g=1 if j%3==0 else 2
                dx=rng.uniform(2.55,5.1);dy=rng.uniform(4.8,8.2)
                if abs(wx)<290 and -355<wy<84 and rng.random()<.16:hh+=rng.uniform(7.,27.)
                row(g,wx+bx,wy+by,z0+hh*.50,dx,dy,hh,rng.random())
                if hh>10:
                    row(2,wx+bx,wy+by,z0+hh+.45,dx*.72,dy*.78,.93,rng.random())
                    row(3,wx+bx-dx*.18,wy+by-1.0,z0+hh+1.05,dx*.39,dy*.44,.55,rng.random())
                if j%2==0 and rng.random()<.74:
                    row(4,wx+bx,wy+hy*.47,z0+.37,.27,1.7,.21,w)
    # Landmark towers carry structural fins, recessed crowns and terraces.
    for i,(x,y,h) in enumerate([(-86,-348,55.),(48,-255,62.),(137,-310,39.),(-148,-271,45.),
      (-32,-471,71.),(103,-485,59.),(243,-222,45.),(-253,-194,48.),(38,-146,44.),
      (-72,-226,55.),(163,-149,64.),(272,-406,47.),(-244,-369,53.),(193,-525,40.),
      (-430,-404,58.),(-325,-246,43.),(.0,-303,48.)]):
        z=land(x,y)
        row(2,x,y,z+2.1,17.2,17.5,4.8,.78)
        row(1,x,y,z+h*.454,9.,9.8,h*.9,.54)
        row(1,x,y,z+h*.91,7.8,7.0,h*.19,.44)
        row(2,x+.54,y-.87,z+h*1.04,5.2,4.3,h*.081,.57)
        row(3,x+.34,y,z+h*1.10,.6,.86,h*.106,.61)
        row(4,x+.34,y,z+h*1.165,.55,.8,.76,.76)
        for sg in (-1,1):
            row(2,x+sg*4.4,y,z+h*.397,.61,6.8,h*.778,.41)
            row(1,x,y+sg*4.5,z+h*.368,6.8,.85,h*.704,.41)
    return [np.asarray(a,'f') for a in arrays]

def local_city():
    return base_mesh(),[box(43),bevel(41),bevel(42),box(44),box(45)],blocks()
