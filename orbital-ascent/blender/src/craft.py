"""Code-native materials, mesh batching, light and text helpers."""
import os, sys, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector,Matrix,Quaternion
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE/'legacy'))
from bcommon import Nodes, Batch, mat, mesh, sun, area, cam
from flight import sm,unit
TAU=math.tau

def link_obj(name,data=None,root=None):
    o=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(o);o.parent=root;return o

def root(name): return link_obj(name)
def countobj(): return set(bpy.data.objects)
def wrap(old,parent):
    delta=countobj()-old
    for o in sorted(delta,key=lambda o:o.name):
        if not o.parent and o!=parent:o.parent=parent
    return delta

def knob(tree,name,default):
    k=tree.nodes.new('ShaderNodeValue');k.label=name;k.name=name;k.outputs[0].default_value=default;return k.outputs[0]

def value(sock,a): sock.default_value=a

def col(n,x,y,a,b): return n.ramp(x,[(a,y[0]),(b,y[1])])
def mul(n,*vals):
    x=1.
    for v in vals:
        x=v if isinstance(x,(float,int)) and x==1 else n.op('MULTIPLY',x,v)
    return x

def add(n,*vals):
    x=0.
    for v in vals:
        x=v if isinstance(x,(float,int)) and x==0 else n.op('ADD',x,v)
    return x

def maps(n,x,lo,hi):return n.map(x,lo,hi,0.,1.)
def inv(n,x):return n.op('SUBTRACT',1.,x)
def sub(n,a,b):return n.op('SUBTRACT',a,b)
def pw(n,a,b):return n.op('POWER',a,b)
def expn(n,a):return n.op('EXPONENT',a)
def absn(n,a):return n.op('ABSOLUTE',a)
def length(n,a):
    q=n.nd('ShaderNodeVectorMath');q.operation='LENGTH';n.use(a,q.inputs[0]);return q.outputs['Value']
def normal(n,a):return n.vec('NORMALIZE',a,(0.,0.,0.))
def combine(n,x,y,z):
    k=n.nd('ShaderNodeCombineXYZ');
    for v,s in zip((x,y,z),k.inputs):n.use(v,s)
    return k.outputs[0]
def cell(n,p,scale,kind='F1',output='Distance',randomness=1.):
    v=n.nd('ShaderNodeTexVoronoi');v.feature=kind;n.use(p,v.inputs['Vector']);v.inputs['Scale'].default_value=scale
    v.inputs['Randomness'].default_value=randomness;return v.outputs[output]
def emission(name,color,level=1.):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=Nodes(m.node_tree);n.ns.clear();e=n.nd('ShaderNodeEmission')
    n.use((*color,1.),e.inputs[0]);n.use(level,e.inputs[1]);n.use(e.outputs[0],n.nd('ShaderNodeOutputMaterial').inputs['Surface'])
    # Small lamps and luminous deep field are not sampled as thousands of light sources.
    if hasattr(m,'surface_render_method'): pass
    if hasattr(m,'cycles'):m.cycles.emission_sampling='NONE'
    return m,n,e

def geo_only(o,shadow=False,glossy=False):
    o.visible_shadow=shadow;o.visible_glossy=glossy;o.visible_diffuse=False;o.visible_transmission=False;o.visible_volume_scatter=False
    return o

def metal(name,a,b,met,rough,scale=19.,fine=245.,bump=.001):
    m,p=mat(name,a,met,rough);n=Nodes(m.node_tree);q=n.nd('ShaderNodeTexCoord').outputs['Object']
    grain=n.noise(q,scale,2.5,.65,.25);f=n.noise(q,fine,2.,.64)
    n.use(n.ramp(add(n,grain,mul(n,f,.15)),[(.22,a),(.82,b)]),p.inputs['Base Color'])
    n.use(n.map(f,.20,.80,rough-.075,rough+.08),p.inputs['Roughness'])
    if bump:n.bump(add(n,mul(n,.30,grain),f),p,.25,bump)
    return m

def facet_box(batch,c,axes,dims,face,side=None,bevel=.02):
    """Eight-corner chamfers and a rolled perimeter, within one BVH batch."""
    c=np.asarray(c);M=np.asarray(axes).T;x,y,z=np.asarray(dims)*.5
    k=min(x*.33,y*.33,bevel);q=min(x*.14,y*.14,z*.6,bevel*.51)
    p=np.array([(-x+k,-y),(x-k,-y),(x,-y+k),(x,y-k),(x-k,y),(-x+k,y),(-x,y-k),(-x,-y+k)])
    v=[]
    for z0,inset in [(-z,q),(-z+q,0),(z-q,0),(z,q)]:
        for a,b in p:v.append((a*(1-inset/x),b*(1-inset/y),z0))
    f=[tuple(range(7,-1,-1)),tuple(range(24,32))]; ind=[face if side is None else side,face]
    for j in range(3):
        for i in range(8):
            a=j*8+i;b=j*8+(i+1)%8;f.append((a,b,b+8,a+8));ind.append(face if side is None or j==2 else side)
    batch.add(np.asarray(v)@M.T+c,f,ind)

def uv_sphere(name,r,m,root=None,segs=128,rings=64):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs,ring_count=rings,radius=r)
    o=bpy.context.object;o.name=name;o.parent=root;o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o

def curve(name,paths,rad,m,parent=None,res=0,radii=None):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=rad;data.bevel_resolution=res;data.resolution_u=1
    for j,p in enumerate(paths):
        q=data.splines.new('POLY');q.points.add(len(p)-1)
        for k,(part,pt) in enumerate(zip(q.points,p)):
            part.co=(*pt,1.);part.radius=1. if radii is None else radii[j][k]
    data.materials.append(m); return link_obj(name,data,parent)

def font(path):
    return bpy.data.fonts.load(str(path)) if path and Path(path).exists() else bpy.data.fonts.get('Bfont Regular')

def text(name,body,size,m,parent=None,pos=(0.,0.,0.),align='CENTER',spacing=1.,fontobj=None):
    q=bpy.data.curves.new(name,'FONT');q.body=body;q.align_x=align;q.align_y='CENTER';q.size=size;q.space_character=spacing;q.resolution_u=12
    if fontobj:q.font=fontobj
    if m:q.materials.append(m)
    o=link_obj(name,q,parent);o.location=pos;return o
