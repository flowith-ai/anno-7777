"""One 120 s physical flight, expressed in orbit units and local city coordinates."""
import numpy as np,math
import orbit_base as b
from orbit_base import U,SCREW,E0,E1,EN,CP,RPLAN,CD,RD,RG,CG,GROT,SUN,unit,sm,mix,polar,Spline
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('canyon_route',Path(__file__).resolve().parent/'legacy'/'route.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
F=2880
BERTH_OFFSET=.104*E0-.027*EN
# The approach heads toward the sunrise-facing tangent of the same planet the ring encloses.
AZ=unit(np.array((.26,-.36,.89)))
AX=unit(np.cross(np.array((-.56,.81,.14)),AZ));AY=np.cross(AZ,AX)
CB=np.stack((AX,AY,AZ),axis=1)
CU=RPLAN*old.EPS
CO=CP+AZ*RPLAN
CLOUD_IN=24.80;CLOUD_OUT=54.90
STAR_RISE=77.75;STAR_OPEN=89.97;IGNITE=66.54;GAL_WAVE=101.50

OPEN_T=Spline([(0,0),(2.6,3.2),(6.7,8.9),(10.4,21),(14.16,32.8),(17.25,38.2),(19.15,43.4),(21.2,50.7)])
SURF_T=Spline([(26.60,8.91),(28.10,10.58),(29.55,12.16),(31.70,13.13),(34.15,15.3),
  (37.90,17.83),(39.64,18.8),(42.46,20.75),(44.7,22.75),(46.15,24.15),(48.8,26.42),(50.22,27.40),(51.7,28.20),(53.45,28.92)])
OUT_T=Spline([(57.0,65.6),(60.02,80.0),(66.54,89.6),(73.9,98.75),(78.5,105.0),
 (82.2,116.6),(86.15,125.0),(94.65,134.0),(100.5,140.9),(103.54,148.9),(106.6,155.0),(109.85,161.0),(113.8,168.9),(120.,179.62)])


def fromcity(q): return CO+CB@np.asarray(q)*CU

def tocity(q):return CB.T@(q-CO)/CU

def sidecam(p,lens,fw,ref):
    fw=unit(fw);r=unit(np.cross(fw,ref));u=np.cross(r,fw);return p,fw,r,u,lens

def blendpose(a,b,h):
    pa,fa,ra,ua,la=a;pb,fb,rb,ub,lb=b
    p=mix(pa,pb,h);v=unit(mix(fa,fb,h));r0=unit(mix(ra,rb,h));r=unit(r0-(r0@v)*v);u=np.cross(r,v)
    return p,v,r,u,mix(la,lb,h)

def early(t):
    x=b.pose(OPEN_T(t)[0]); p,fw,r,u,l,*_=x
    return p+BERTH_OFFSET,fw,r,u,float(l)

def outer(t):
    x=b.pose(OUT_T(t)[0]);return x[:5]

def surface(t):
    st=float(SURF_T(t)[0]);c,fw,r,u,l=old.camera(st*24.);q=(c-old.O)/old.EPS
    sight=sm(41.0,44.84,t)*(1.-sm(50.32,52.9,t)); drift=.098*sight+.071*sm(48.2,50.5,t)*(1.-sm(51.05,53.,t))
    fw=unit(fw+u*drift-r*.067*sight);r=unit(r-(r@fw)*fw);u=np.cross(r,fw)
    return fromcity(q),CB@fw,CB@r,CB@u,float(l)

def sphere_bridge(a,b,t,t0,t1,lens=None,reverse=False):
    s=(t-t0)/(t1-t0);s=np.clip(s,0,1)
    pa,fa,ra,ua,la=a;pb,fb,rb,ub,lb=b
    da=pa-CP;db=pb-CP;ha=max(3.e-4,np.linalg.norm(da)-RPLAN);hb=max(3.e-4,np.linalg.norm(db)-RPLAN)
    r=RPLAN+math.exp(mix(math.log(ha),math.log(hb),s))
    p=CP+unit(mix(unit(da),unit(db),sm(0,1,s)))*r
    aim=sidecam(p,mix(la,lb,s),mix(fa,fb,sm(0,1,s)),mix(ua,ub,sm(0,1,s)))
    # The low atmospheric frames aim forward toward the city lights, the first orbit frames into the rim.
    x=blendpose((p,fa,ra,ua,la),(p,fb,rb,ub,lb),sm(0,1,s))
    if reverse:
        # The curved atmosphere enters from the lit limb while the lens pans down from the sky.
        toward=unit(CP-p);day=unit(np.array((-.84,.42,-.345)));T=unit(day-(day@toward)*toward)
        g=math.asin(min(.9999,RPLAN/np.linalg.norm(CP-p)))*.88
        F1=unit(toward*math.cos(g)+T*math.sin(g));fw=unit(mix(x[1],F1,.41*sm(.08,.62,s)*(1.-sm(.77,1.,s))))
        r=unit(x[2]-(x[2]@fw)*fw);x=(p,fw,r,np.cross(r,fw),x[4])
    return x

# Run-in stays high over the city outskirts before joining the measured R5 descent.
Q0=tocity(surface(26.60)[0]);Q1=tocity(surface(53.45)[0])
PRE_P=Spline([(24.4,-500.,-4180.,1185.),(24.8,-423.,-3570.,944.),(25.41,-287.,-2230.,673.),
    (25.97,-171.,-1270.,358.),(26.60,*Q0)])
POST_P=Spline([(53.45,*Q1),(54.14,172.,2200.,2330.),(54.90,292.,2970.,3430.),(55.62,432.,3810.,5430.)])

def city_pre(t):
    q=PRE_P(t);c=fromcity(q);p=surface(26.60)
    a=sidecam(c,31., CB@unit(np.array((.037,.98,-.245))),AZ)
    return blendpose(a,(c,*p[1:]),sm(24.55,26.6,t))

def city_post(t):
    q=POST_P(t);c=fromcity(q);p=surface(53.45)
    B=sidecam(c,36.,CB@unit(np.array((.25,.67,.22))),AZ)
    return blendpose((c,*p[1:]),B,sm(53.45,55.6,t))

def pose(t):
    if t<20.05: now=early(t)
    elif t<24.8:
        a=early(20.05);o=city_pre(24.8);now=sphere_bridge(a,o,t,20.05,24.8)
    elif t<26.60:now=city_pre(t)
    elif t<53.45:now=surface(t)
    elif t<54.90:now=city_post(t)
    elif t<57.0:now=sphere_bridge(city_post(54.9),outer(57.),t,54.9,57.,reverse=True)
    else:now=outer(t)
    p,fw,r,u,l=now
    t0=float(OPEN_T(t)[0]); focus=b.pose(t0)[5] if t<19.4 else float(np.linalg.norm(p-CP))
    return p,fw,r,u,l,focus

def chart(t):
    'Coordinates relative to a physically meaningful scale; pose is unchanged by the change of units.'
    if CLOUD_IN<=t<CLOUD_OUT:return CO,CB,CU
    if t<20.05:return np.zeros(3),np.eye(3),U
    if t<101.91:return np.zeros(3),np.eye(3),1.
    if t<107.35:return np.zeros(3),np.eye(3),16.
    return np.zeros(3),np.eye(3),250.

def hero_open(t):
    move=sm(18.55,23.60,t); move2=max(0,t-23.6)
    return BERTH_OFFSET+U*(np.r_[.0,3.40,1.91]*move+np.r_[.15,.77,.36]*move2),np.eye(3),U

CORRIDOR=Spline([(8.91,-30.,-433.,180.),(10.55,-17.,-354.,108.),(12.27,-11.,-222.,38.),(13.93,-5.,-70.,11.),
 (15.80,-7.4,12.,8.35),(17.11,-7.3,48.,.55),(18.21,-6.15,75.,-10.50),(19.67,-6.8,108.,-12.58)])

def hero_city(t):
    st=float(SURF_T(t)[0]);cp,fw,r,u,l=old.camera(st*24.)
    # R5 held Sill against the rift's negative side. Rise through a verified flight lane.
    q=(old.close_ship(st)-old.O)/old.EPS
    # Do not approach the dawn city as an enormous foreground object; it comes through the haze ahead.
    if st<19.67:q=CORRIDOR(st)
    # Corridor is safer above old bridge decks and on the side clear of terraced facades.
    if st>=19.67:
        q[2]+=3.7*sm(19,22,st)-.4
        # Centre lane, verified against exact R5 bridge and balcony meshes; dip under the Y=163 deck.
        w=sm(17.1,19.43,st)*(1.-sm(23.85,25.2,st));q[0]=mix(q[0],-6.8+3.7*sm(22.,24.0,st),w)
        q[2]-=5.2*sm(21.62,22.4,st)*(1.-sm(23.91,24.8,st))
    v=np.array((.043+.073*sm(20.,25.,st),.98,.065+.21*sm(24.,28.2,st)))
    v=unit(v);u=unit(np.cross(v,(0.,0.,1.)));w=np.cross(u,v)
    spin=np.deg2rad(8.-14.*sm(20.,28.,st)); co,si=np.cos(spin),np.sin(spin)
    M=np.stack((u*co+w*si,v,w*co-u*si),axis=1)
    return fromcity(q),CB@M,CU*.91
