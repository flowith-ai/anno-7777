"""Sill line freighter. Detailed geometry retains the two asymmetric spindles and open spans."""
import math
import numpy as np
import bpy
from bcommon import Batch, Nodes, mat, mesh, sun, area
from geo2 import norm, smooth, view, prism, loft, tube, surface, gradient_world, select_smooth, only_camera
from route import Spline

def pose(c,f):
    views={
        0:((10.1,-9.65,5.9),(-.02,-.44,.06),45.,-.065),
        1:((10.0,-8.2,4.8),(.04,.28,.0),47.,-.22),
        2:((8.4,9.3,5.6),(-.03,.19,.14),47.,.08),
    }
    view(c,*views.get(f,views[0]))
    c.data.clip_start=.025;c.data.clip_end=300.

def mats():
    return [
      surface('A / satin bead-blasted titanium ceramic',(.126,.161,.175),(.48,.525,.512),.61,.36,1.26,108.,(2.8,.47,2.2),.0054,.49,.11),
      surface('B / graphite blue support deck',(.032,.045,.055),(.218,.270,.282),.60,.43,2.1,126.,(2.26,.51,1.3),.0049,.48,.21),
      surface('C / fitted ribs and raw hardpoints',(.118,.121,.123),(.663,.681,.644),.86,.29,4.,150.,(2.8,.52,.63),.0039,.61,.18),
      surface('D / black backplate under service panels',(.011,.018,.022),(.093,.113,.113),.54,.55,4.6,186.,(2.8,.67,.41),.0038,.30,.18),
      surface('E / quiet ceramic body panel',(.069,.089,.093),(.369,.400,.382),.52,.41,1.7,110.,(1.4,.45,1.8),.0049,.24,.29),
      surface('F / oxidation at jet mouth',(.070,.035,.015),(.261,.172,.086),.78,.37,5.6,175.,(2.9,.81,3.6),.0045,.59,.19),
      surface('G / replaced cool cast edge',(.067,.078,.083),(.30,.375,.402),.83,.34,2.7,102.,(2.1,.65,1.1),.00395,.36,.16),
      mat('H / chipped white transport paint',(.593,.571,.492),.16,.47)[0],
      mat('I / muted hazard oxide',(.36,.126,.034),.18,.43)[0],
      mat('J / cool blue service pin',(.089,.153,.17),.21,.28,((.29,.71,1.0),2.6))[0],
      mat('K / red position pin',(.14,.035,.012),.18,.32,((1.,.125,.028),3.8))[0],
      mat('L / warm docking light',(.26,.184,.078),.12,.27,((1.,.62,.244),2.2))[0],
      mat('M / canopy dark tinted silica',(.018,.039,.046),.51,.163)[0],
      mat('N / residual cathode light in nozzle',(.059,.139,.17),.21,.33,((.25,.77,1.),3.3))[0]
    ]

class Spindle:
    def __init__(self,k):
        if k==0:self.a=np.array((-1.36,-4.82,-.12));self.b=np.array((-.91,4.35,.28));self.r=.71;self.h=.66
        else:self.a=np.array((1.1,-4.15,.08));self.b=np.array((1.75,3.17,-.04));self.r=.90;self.h=.61
        self.k=k
        self.pr=Spline([(0,.59),(.05,.78),(.16,.958),(.36,1.04),(.59,.986),(.78,.849),(.88,.665),(1.,.395)])
    def axis(self,t):return self.a+(self.b-self.a)*t
    def radius(self,t):return float(self.pr(t)[0])*(.996 if self.k==0 else 1.04)
    def pt(self,t,phi,height=0.):
        p=self.axis(t);rr=self.radius(t)
        a,b=math.cos(phi),math.sin(phi)
        p+=np.array([math.copysign(abs(a)**.78,a)*(self.r*rr+height),0.,
                     math.copysign(abs(b)**.78,b)*(self.h*rr+height)])
        return p
    def core(self,M):
        b=Batch(M);arr=[]
        for t in np.linspace(0,1,61):
            arr.append([self.pt(t,a,-.030) for a in np.linspace(math.tau,0,49)[:-1]])
        loft(b,arr,3)
        o=b.build(f'Pressure hull / {self.k+1}');select_smooth(o)
        return o

def plate(b,H,t0,t1,a0,a1,rel,idx,jo=0.):
    """Raised shell panel with recessed neighbors and physical bevels at both ends."""
    a=np.linspace(a0,a1,7)
    pts=[]
    for t,taper,h in [(t0,.023,rel-.028),(t0+.003,0.,rel-.008),(t0+.006,.018,rel),
                        (t1-.006,.020,rel),(t1-.003,0.,rel-.008),(t1,.023,rel-.028)]:
        tt=np.linspace(a0+taper+jo*(t-t0),a1-taper+jo*(t-t0),7)
        ring=[H.pt(t,v,h) for v in tt]
        ring += [H.pt(t,v,h-.049) for v in reversed(tt)]
        pts.append(ring)
    loft(b,pts,idx)

def technical_box(b,H,t,phi,dim,idx,e=.08):
    center=H.pt(t,phi,e)
    a=norm(H.axis(min(t+.04,1.))-H.axis(max(0,t-.04)))
    outward=norm(center-H.axis(t));u=norm(np.cross(a,outward));v=np.cross(u,a)
    base=np.array([u,a,v]).T
    tmp=Batch(b.mats);tmp.box((0,0,0),dim,idx,min(dim)*.26)
    b.add(np.array(tmp.v)@base.T+center,tmp.f,idx)
    return center,u,a,v

def collar(b,x,y,z,rx,rz,length,M,ex=.88,tilt=False):
    ang=np.linspace(math.tau,0,49)[:-1]
    rings=[]
    for y0,r in [(y,.90),(y-.08,1.),(y-length*.55,1.),(y-length,.91),
                 (y-length-.012,ex),(y-length+.055,ex*.94),(y-.039,ex*.57),(y+.15,ex*.56)]:
        rings.append(np.c_[x+np.cos(ang)*rx*r,np.full(48,y0),z+np.sin(ang)*rz*r])
    for i,(aa,bb) in enumerate(zip(rings,rings[1:])):
        loft(b,[aa,bb],M[i%len(M)],False)
    return rings

def body(H,M,b,a,d,g):
    H.core(M);r=np.random.default_rng(261270+H.k)
    for j in range(11):
        aa=j/11*math.tau; ww=math.tau/11
        count=9+(j%3)*2; ss=np.linspace(.008,.994,count)
        ss[1:-1]+=r.uniform(-.021,.021,count-2)
        for k in range(count-1):
            a0=aa+.031+(k%3-1)*.023
            a1=aa+ww-.022+(k%3-1)*.015
            # Selected alternating panels expose subframe and stay visually quiet elsewhere.
            if ((j,k,H.k) in [(1,1,0),(2,4,0),(2,5,0),(1,2,1),(0,6,1),(8,1,1),(3,7,0)]):continue
            ii=int(r.choice([0,0,0,4,6,1],p=[.36,.16,.10,.18,.12,.08]))
            plate(b,H,ss[k]+.001,ss[k+1]-.003,a0,a1,.014+r.uniform(.008,.040),ii,jo=.19*(-1 if k%2 else 1))
            if j<7 and (k%3)==0:
                for k0 in [-1,1]:
                    c,u,v,n=technical_box(d,H,ss[k]*.27+ss[k+1]*.73,aa+ww*.45+k0*.15,
                                            (.024,.054,.021),2,.048)
                    d.beam(c+n*.009,c+n*.021,.0169,2,7)
    for q,s in [(.045,1),(.224,0),(.509,4),(.793,1),(.919,2)]:
        for _ in range(2):
            plate(b,H,q,q+.017,.012,math.pi-.013,.036,s)
            plate(b,H,q,q+.017,math.pi+.016,math.tau-.011,.036,s)
            break
    # Recessed machinery under two lifted panel groups, with layered radiator banks.
    for j,(t,m) in enumerate([(.205,.88),(.43,1.26),(.614,.55),(.742,2.16),(.285,2.52)]):
        c,u,v,n=technical_box(b,H,t,m,(.61,.81,.076),3,.048)
        technical_box(b,H,t+.015,m+.12,(.39,.72,.107),1,.091)
        c+=n*.076
        for k in range(24 if j in [1,2] else 15):
            ch=c+v*((k-10.3)*.028)+n*.025*math.cos(k*.28)
            a.beam(ch-u*.21,ch+u*.21,.028,2 if k%5==0 else 3,4,width=.46)
        for s in [-1,1]:
            q=c+u*s*.27
            a.beam(q-v*.32,q+v*.38,.036,5 if s==-1 else 2,7)
            a.beam(q-v*.32,q+u*s*.06-v*.43,.038,2,7)
            a.beam(q+v*.32,q+u*s*.07+v*.41,.035,2,7)
            for j in [-.29,0,.26]:a.beam(q+v*j,q+v*j+u*s*.062,.058,4,6)
    # Larger panel fields carry a seam, sparse latches, and restrained paint.
    for q in [.35,.67,.833]:
        for m in [.28,.76,1.52,2.11,2.87]:
            technical_box(d,H,q,m,(.11,.19,.043),1,.084)
            technical_box(d,H,q+.005,m+.11,(.034,.19,.021),2,.091)
            if m in [.28,2.11]:technical_box(d,H,q-.007,m+.19,(.021,.062,.014),11 if q==.67 else 9,.10)
    for i in range(24):
        z=(.62+i*.003)
        for phi in ([.61,.71,.81,.91] if H.k==1 else [1.64,1.75,1.86,1.97]):
            if i<13 or int(phi*30)%2==1:
                technical_box(g,H,z,phi,(.023,.032,.008),8 if i>18 else 7,.059)
    # Carefully supported elbows for service pipes: follow the hull curve.
    for side0 in [1.12,2.56,5.52]:
        for i in range(3):
            phi=side0+i*.055
            q=[H.pt(t,phi+(.083 if t>.70 else 0),.102+i*.016)
                  for t in [.14,.18,.37,.39,.49,.52,.61,.70,.735,.76,.80,.84]]
            tube(a,q,.011+i*.004,2 if i%2 else 5,8)
            for pt in q[1::3]:
                a.box(pt,(.074,.032,.055),1,.009)
    # Aft nozzle recesses reveal multiple rings, blades and spark lights in depth.
    x,y,z=H.a+(np.array([-.01,-.025,.005]) if H.k==0 else np.array([.02,.01,.016]))
    rad=H.r*.69; rr=H.h*.69
    for i in range(3):
        rr0=collar(b,x,y+i*.126,z,rad*(1.07+i*.12),rr*(1.07+i*.12),.12,[3,1,2,3,5])
    collar(b,x,y-.099,z,rad*.89,rr*.89,.255,[3,2,1,3,5,3,3],ex=.85)
    for j in range(24):
        t=math.tau*j/24
        f=(x+math.cos(t)*rad*.78,y-.326,z+math.sin(t)*rr*.78)
        p=(x+math.cos(t)*rad*.51,y-.11,z+math.sin(t)*rr*.51)
        a.beam(f,p,.022,5 if j%4==0 else 2,4)
        a.beam(f,np.array(f)+(0,.079,0),.036,2,6)
    for j in range(7):
        for i in [-1,0,1]:
            d.box((x+i*.056,y+.06,z+j*.024-.071),(.026,.021,.011),13 if (i+j)%3==0 else 3,.004)
    for dx,dz in [(-.39,-.36),(.34,-.32),(.50,.15)]:
        b.beam((x+dx,y-.055,z+dz),(x+dx*.8,y+.397,z+dz*.81),.159,1,8)
        b.beam((x+dx,y-.065,z+dz),(x+dx,y+.028,z+dz),.083,3,10)

def module(a,b,d,H):
    # Multi-storey bridge and service room in the notch at the freighter's nose.
    root=H.pt(.795,1.69,.17)
    b.box(root+(.02,.09,.040),(.63,1.03,.29),1,.073)
    b.box(root+(.08,-.06,.241),(.44,.81,.154),0,.045)
    b.box(root+(.05,-.46,-.11),(.45,.42,.20),2,.029)
    b.box(root+(.03,.22,.226),(.631,.644,.107),12,.055)
    for i in range(9):
        v=root+(.342,-.084+i*.067,.230)
        d.box(v,(.035,.039,.131),2,.007)
        d.box(v+(0.,.027,.003),(.023,.023,.052),9 if i in [1,6,7] else 12,.005)
    a.beam(root+(.0,-.26,.24),root+(.24,-.48,.57),.047,2,8)
    a.beam(root+(.24,-.48,.57),root+(.41,-.46,.65),.026,5,7)
    a.beam(root+(.41,-.46,.65),root+(.70,-.33,.74),.011,2,6)
    d.box(root+(.70,-.33,.74),(.023,.026,.016),10,.006)
    root=H.pt(.542,.40,.099)
    b.box(root+(.17,.12,.18),(.39,.913,.33),1,.043)
    b.box(root+(.302,.12,.22),(.130,.73,.226),3,.032)
    for i in range(13):
        y=-.228+i*.058
        b.beam(root+(.369,y,.135),root+(.374,y,.304),.030,6 if i%3==0 else 2,5)
    for i in range(2):
        a.beam(root+(.13,-.42+i*.09,.125),root+(.425,-.44+i*.091,.18),.076,5,7)

def spans(M,a,b,d,core):
    r=np.random.default_rng(80)
    for j,y in enumerate([-2.62,-.24,1.91]):
        V=np.array([(-1.19,y,-.08),(-.58,y+.16,.70),(.37,y+.31,.87),(1.35+.15*j,y+.53,.36)])
        for k,q in enumerate([-.23,.23]):
            pts=V+np.array([0,q,0])
            tube(a,pts,[.14,.122,.114,.139],1,8)
            for i in range(len(pts)-1):
                u,w=pts[i:i+2];du=w-u
                a.beam(u+(0,0,-.18),w+(0,0,-.18),.071,2,5)
                for t in np.linspace(.075,.93,6):
                    s=u+du*t;c0=s+(0,0,-.188)
                    a.beam(s,c0,.038,2,5)
                    c1=s+du*.133
                    a.beam(c0,c1,.033,4,5)
                    d.box(s+(0,.042,.07),(.088,.077,.041),11 if r.random()<.23 else 2,.007)
        for i in range(1,len(V)):
            pt=V[i];b.box(pt+(0,0,-.06),(.23,.548,.27),6,.048)
        z=-.41 if j else -.52
        a.beam((-1.2,y-.27,z),(1.48,y+.159,z+.08),.103,1,6,width=.181)
        a.beam((-1.2,y+.26,z),(1.48,y-.179,z+.11),.074,3,5,width=.14)
        for i in range(11):
            q=(-.96+i*.20,y+.04+i*.011,z-.05)
            d.box(q,(.089,.599,.072),3,.014)
            for k in [-1,1]:
                d.box((q[0],q[1]+k*.283,q[2]+.036),(.039,.037,.038),11 if i%5==0 else 2,.005)
    # Cargo pallet is clearly inside the gap, with functional floor framing.
    b.box((-.43,-1.1,-.47),(.65,1.67,.47),1,.065)
    b.box((-.41,-1.19,-.21),(.55,1.34,.147),4,.054)
    for i in range(10):
        y=-1.82+i*.13;d.box((-.42,y,-.13),(.58,.033,.06),2,.009)
        d.box((-.103,y,-.42),(.067,.049,.29),6,.015)

def orbital_context(s,M):
    # The thin planet crescent gives a second scale. No plate, and no light from it.
    m,p=mat('Dark hemisphere',(.01,.016,.026),.04,.83)
    n=Nodes(m.node_tree);pos=n.nd('ShaderNodeTexCoord').outputs['Generated']
    h=n.noise(n.vec('MULTIPLY',pos,(2.,2.,6.)),6.1,5.,.65,.42)
    nu=n.noise(pos,78.,3.5,.67,.49)
    h=n.op('ADD',h,n.op('MULTIPLY',n.op('SUBTRACT',nu,.5),.22))
    n.use(n.ramp(h,[(.23,(.019,.041,.061)),(.78,(.106,.147,.172)),(.56,(.052,.085,.116))]),p.inputs['Base Color'])
    rr=n.op('ABSOLUTE',n.vec('DOT_PRODUCT',n.coord('Normal'),n.coord('Incoming')))
    power=n.op('POWER',n.op('SUBTRACT',1.,rr),4.6)
    n.use(n.op('MULTIPLY',power,.31),p.inputs['Emission Strength'])
    p.inputs['Emission Color'].default_value=(.071,.232,.493,1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=168,ring_count=112,radius=72.,location=(-89.,44.,-64.))
    o=bpy.context.object;o.name='Outer edge of the system planet';o.data.materials.append(m);select_smooth(o)
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False
    # Distant seeded star points. The camera sees a small subset of them.
    cols=[mat('Warm distant points',(.1,.09,.07),0,.75,((1.,.80,.62),.52))[0],
          mat('Cold distant points',(.07,.08,.10),0,.75,((.55,.70,1.),.46))[0]]
    b=Batch(cols);rng=np.random.default_rng(451500)
    for i in range(1770):
        p=norm(rng.normal(size=3));u=norm(np.cross(p,(0,0,1)));v=np.cross(p,u)
        q=p*210.;a=rng.uniform(.021,.071)*(1.6 if i%31==0 else 1.)
        b.add([q+a*u,q+a*v,q-a*u,q-a*v],[(0,1,2,3)],i%2)
    only_camera(b.build('Sparse fixed stars'))

def build(scene):
    m=mats();skin=Batch(m);hard=Batch(m);detail=Batch(m);marks=Batch(m)
    for k in [0,1]:
        H=Spindle(k);body(H,m,skin,hard,detail,marks);module(hard,skin,detail,H)
    spans(m,hard,skin,detail,marks)
    skin.build('Matched skin joints, nacelles, fast pressure lips')
    hard.build('Secondary service frames / exposed plumbing')
    detail.build('Tertiary detail / fasteners, pins and exhaust vanes')
    marks.build('Small painted service identifiers')
    gradient_world(scene,(.25,.308,.394),(.06,.083,.109),(.002,.0035,.006),(.0041,.0061,.008),strength=.53)
    orbital_context(scene,m)
    sun('Daystar, hard off-axis',(-.19,-.56,.806),(1.,.894,.753),3.9,.024)
    area('Large planet bounce',(-3.4,3.7,-3.01),(.21,.12,.0),(.56,.75,1.),264.,8.6)
    area('Secondary reflected sky',(6.7,-1.65,5.8),(.21,.12,.06),(.70,.84,1.),425.,5.75)
    scene.view_settings.exposure=-.19
