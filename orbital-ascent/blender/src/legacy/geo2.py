"""Round 2 modeling utilities. All vertices are derived from dimensions or sampled functions."""
import math
import numpy as np
import bpy
from mathutils import Vector
from bcommon import Batch, Nodes, mat, mesh, setcam, world

def norm(v):
    v=np.asarray(v,dtype=float)
    return v/max(1e-10,np.linalg.norm(v))

def blend(a,b,t):return a+(b-a)*t

def smooth(a,b,x):
    s=np.clip((x-a)/(b-a),0.,1.);return s*s*(3.-2.*s)

def view(camera,at,target,focal,roll=0.):
    at=np.asarray(at,dtype=float);fw=norm(np.asarray(target)-at);r=norm(np.cross(fw,(0.,0.,1.)));u=np.cross(r,fw)
    c=math.cos(roll);s=math.sin(roll)
    setcam(camera,at,fw,r*c+u*s,u*c-r*s,focal)

def prism(batch,verts,shift,material,top=None):
    n=len(verts);points=np.asarray(verts,dtype=float)
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces +=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    batch.add(np.r_[points,points+shift],faces,
              material if top is None else [material,top]+[material]*n)

def loft(batch,rings,m,caps=True):
    n=len(rings[0]); l=len(rings)
    fs=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(l-1) for i in range(n)]
    if caps:fs.extend([tuple(reversed(range(n))),tuple(range(n*(l-1),n*l))])
    batch.add(np.concatenate(rings,axis=0),fs,m)

def tube(batch,points,r,material,n=8,patch=False):
    pp=[np.asarray(x,dtype=float) for x in points];rr=([r]*len(pp) if isinstance(r,(int,float)) else r)
    rings=[]
    for i,p in enumerate(pp):
        d=norm(pp[min(i+1,len(pp)-1)]-pp[max(0,i-1)])
        ref=(0,0,1.) if abs(d[2])<.92 else (0,1.,0)
        u=norm(np.cross(d,ref));v=np.cross(d,u)
        rings.append([p+rr[i]*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n)) for j in range(n)])
    loft(batch,rings,material)

def braced_arch(batch,apex,halfwidth,spring,dy,depth,thick,m,seg=14,sign=1,extra=True):
    """yz arch extruded along x; apex is the crown of the clear opening."""
    x,y,z=apex
    for i in range(seg):
        t0=i*math.pi/seg;t1=(i+1)*math.pi/seg
        def pts(a,w,h):return (x,y+math.cos(a)*w,z-spring+math.sin(a)*h)
        v=[pts(t0,halfwidth,spring),pts(t1,halfwidth,spring),
           pts(t1,halfwidth+thick,spring+thick),pts(t0,halfwidth+thick,spring+thick)]
        prism(batch,v,(sign*depth,0.,0.),m)
        if extra and i%2==0:
            vv=np.array(v);vv[:,0]+=sign*depth
            prism(batch,vv,(sign*.05,0.,0.),m)
    for y0 in [y-halfwidth-thick*.42,y+halfwidth+thick*.42]:
        batch.box((x+sign*depth*.48,y0,z-spring-dy*.5),(depth,thick*1.33,dy),m,.06)

def surface(name,dark,light,metal=.0,rough=.5,scale=1.,micro=30.,streak=(1.,1.,1.),
            bump=.035,aniso=0.,accent=0.,local=False):
    m,p=mat(name,dark,metal,rough);n=Nodes(m.node_tree)
    co=n.nd('ShaderNodeTexCoord').outputs['Object'] if local else n.coord()
    st=n.vec('MULTIPLY',co,streak)
    wide=n.noise(st,scale,4.,.66,.28)
    f=n.noise(st,micro,2.4,.69,.18)
    rub=n.noise(n.vec('MULTIPLY',co,(2.7,1.9,.12)),3.1*scale,2.5,.67)
    u=n.op('ADD',wide,n.op('ADD',n.op('MULTIPLY',n.op('SUBTRACT',f,.5),.22),
                              n.op('MULTIPLY',n.op('SUBTRACT',rub,.5),accent)))
    n.use(n.ramp(u,[(.19,dark),(.80,light)]),p.inputs['Base Color'])
    n.use(n.map(f,.12,.88,max(.06,rough-.12),min(.93,rough+.15)),p.inputs['Roughness'])
    n.bump(n.op('ADD',n.op('MULTIPLY',f,.52),n.op('MULTIPLY',wide,.48)),p,.26,bump)
    p.inputs['Anisotropic'].default_value=aniso
    if aniso:
        ta=n.nd('ShaderNodeTangent');ta.direction_type='RADIAL';ta.axis='Y'
        n.use(ta.outputs['Tangent'],p.inputs['Tangent'])
    return m

def gradient_world(scene,lit,down,camera_low=None,camera_high=None,strength=1.):
    w=world(scene,lit,1.)
    n=Nodes(w.node_tree)
    bg=w.node_tree.nodes.get('Background')
    tc=n.nd('ShaderNodeTexCoord').outputs['Normal']
    z=n.separate(tc)[2]
    sky=n.map(z,-.27,.92,0.,1.)
    n.use(n.ramp(sky,[(0.,down),(1.,lit)]),bg.inputs[0]);bg.inputs[1].default_value=strength
    if camera_low is not None:
        col=n.ramp(sky,[(0.,camera_low),(1.,camera_high)])
        b=n.nd('ShaderNodeBackground');n.use(col,b.inputs[0])
        ray=n.nd('ShaderNodeLightPath')
        m=n.nd('ShaderNodeMixShader');n.use(ray.outputs['Is Camera Ray'],m.inputs[0])
        n.use(bg.outputs[0],m.inputs[1]);n.use(b.outputs[0],m.inputs[2])
        n.use(m.outputs[0],w.node_tree.nodes.get('World Output').inputs[0])
    return w

def select_smooth(o):
    for f in o.data.polygons:f.use_smooth=True

def transform(batch,origin,basis):
    """Move a completed engineering part; columns of basis are its local axes."""
    v=np.asarray(batch.v)@np.asarray(basis).T+np.asarray(origin)
    batch.v=list(v);return batch

def only_camera(o):
    for k in ['diffuse','glossy','transmission','volume_scatter','shadow']:
        setattr(o,'visible_'+k,False)
