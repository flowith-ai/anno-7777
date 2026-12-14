"""Small procedural scene-building helpers (Blender 5.3)."""
import os, sys, time, math
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector,Matrix

def reset():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.frame_start=0;scene.frame_end=748
    scene.render.fps=24
    return scene

def mat(name,base,metal=0.,rough=.4,emit=None):
    m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*base,1)
    node=m.node_tree.nodes.get('Principled BSDF')
    for k,v in [('Base Color',(*base,1)),('Metallic',metal),('Roughness',rough)]:
        node.inputs[k].default_value=v
    if emit:
        node.inputs['Emission Color'].default_value=(*emit[0],1);node.inputs['Emission Strength'].default_value=emit[1]
    return m,node

class Nodes:
    def __init__(self,tree):self.t=tree; self.ns=tree.nodes
    def nd(self,x):return self.ns.new(x)
    def use(self,value,socket):
        if isinstance(value,bpy.types.NodeSocket):self.t.links.new(value,socket)
        else:socket.default_value=value
    def op(self,k,a,b=0.,c=0.):
        n=self.nd('ShaderNodeMath');n.operation=k
        for s,v in zip(n.inputs,[a,b,c]):self.use(v,s)
        return n.outputs[0]
    def map(self,z,x,y,a,b):
        m=self.nd('ShaderNodeMapRange');m.clamp=True;m.interpolation_type='SMOOTHERSTEP'
        for s,v in zip(m.inputs,[z,x,y,a,b]):self.use(v,s)
        return m.outputs[0]
    def ramp(self,val,stops):
        r=self.nd('ShaderNodeValToRGB');q=r.color_ramp;q.interpolation='EASE'
        for i,(s,c) in enumerate(stops):
            e=q.elements[i] if i<2 else q.elements.new(s)
            e.position=s;e.color=(*c,1)
        self.use(val,r.inputs[0]);return r.outputs[0]
    def vec(self,k,a,b):
        n=self.nd('ShaderNodeVectorMath');n.operation=k;self.use(a,n.inputs[0]);self.use(b,n.inputs['Scale'] if k=='SCALE' else n.inputs[1])
        return n.outputs['Value'] if k=='DOT_PRODUCT' else n.outputs[0]
    def noise(self,pos,scale,detail=3.,rough=.62,dist=0.):
        n=self.nd('ShaderNodeTexNoise')
        for k,v in [('Vector',pos),('Scale',scale),('Detail',detail),('Roughness',rough),('Distortion',dist)]:
            self.use(v,n.inputs[k])
        return n.outputs[0]
    def bump(self,h,node,strength=.28,dist=.12):
        n=self.nd('ShaderNodeBump');n.inputs['Strength'].default_value=strength;n.inputs['Distance'].default_value=dist
        self.use(h,n.inputs['Height']);self.use(n.outputs[0],node.inputs['Normal'])
    def coord(self,typ='Position'):
        return self.nd('ShaderNodeNewGeometry').outputs[typ]
    def separate(self,z):
        n=self.nd('ShaderNodeSeparateXYZ');self.use(z,n.inputs[0]);return n.outputs

def mesh(name,verts,faces,mats,idx=None,coll=None):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);(coll or bpy.context.scene.collection).objects.link(o)
    for a in mats:m.materials.append(a)
    if idx is not None:m.polygons.foreach_set('material_index',np.asarray(idx,dtype=np.int32))
    return o

class Batch:
    """Physically extruded parts grouped into a small number of BVH inputs."""
    def __init__(self,mats):
        self.v=[];self.f=[];self.m=[];self.mats=mats
    def add(self,v,f,m):
        i=len(self.v);self.v.extend(v);self.f.extend([tuple(i+q for q in g) for g in f])
        self.m.extend([m]*len(f) if isinstance(m,int) else m)
    def box(self,c,s,m,bevel=0.):
        x,y,z=c;a,b,d=np.asarray(s)/2
        if bevel:
            g=min(.45*a,.45*b,bevel)
            ring=[(-a+g,-b),(a-g,-b),(a,-b+g),(a,b-g),(a-g,b),(-a+g,b),(-a,b-g),(-a,-b+g)]
            self.add([(x+u,y+v,z+k*d) for k in [-1,1] for u,v in ring],
                  [tuple(range(7,-1,-1)),tuple(range(8,16))]+[(i,(i+1)%8,(i+1)%8+8,i+8) for i in range(8)],m)
        else:
            self.add([(x-a,y-b,z-d),(x+a,y-b,z-d),(x+a,y+b,z-d),(x-a,y+b,z-d),
                      (x-a,y-b,z+d),(x+a,y-b,z+d),(x+a,y+b,z+d),(x-a,y+b,z+d)],
                  [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def beam(self,a,b,thick,m,n=4,width=None):
        a=np.asarray(a);b=np.asarray(b);d=(b-a)/np.linalg.norm(b-a)
        ref=np.array([0.,0.,1.]) if abs(d[2])<.94 else np.array([0.,1.,0.])
        u=np.cross(d,ref);u/=np.linalg.norm(u);v=np.cross(d,u)
        pp=(width or thick)/2;tt=thick/2
        rings=[[p+u*pp*math.cos(math.tau*(i+.5)/n)+v*tt*math.sin(math.tau*(i+.5)/n) for i in range(n)] for p in [a,b]]
        self.add(rings[0]+rings[1],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
    def build(self,name):return mesh(name,self.v,self.f,self.mats,self.m)

def points_instances(name,locations,proto,scales,rotations=None):
    o=mesh(name,locations,[],[])
    a=o.data.attributes.new('anno_scale','FLOAT_VECTOR','POINT')
    a.data.foreach_set('vector',np.asarray(scales,dtype='f').reshape(-1))
    ro=o.data.attributes.new('anno_rotate','FLOAT_VECTOR','POINT')
    ro.data.foreach_set('vector',np.asarray(rotations if rotations is not None else np.zeros((len(locations),3)),dtype='f').reshape(-1))
    t=bpy.data.node_groups.new(name,'GeometryNodeTree')
    for d in ['INPUT','OUTPUT']:t.interface.new_socket(name='Geometry',in_out=d,socket_type='NodeSocketGeometry')
    g=t.nodes.new('NodeGroupInput');out=t.nodes.new('NodeGroupOutput')
    p=t.nodes.new('GeometryNodeInstanceOnPoints')
    i=t.nodes.new('GeometryNodeObjectInfo'); i.inputs['Object'].default_value=proto
    i.inputs['As Instance'].default_value=True
    t.links.new(g.outputs[0],p.inputs['Points']);t.links.new(i.outputs['Geometry'],p.inputs['Instance'])
    for attr,slot in [('anno_scale','Scale'),('anno_rotate','Rotation')]:
        n=t.nodes.new('GeometryNodeInputNamedAttribute');n.data_type='FLOAT_VECTOR';n.inputs['Name'].default_value=attr
        t.links.new(n.outputs['Attribute'],p.inputs[slot])
    t.links.new(p.outputs[0],out.inputs[0])
    o.modifiers.new(name='Procedure • instances',type='NODES').node_group=t
    return o

def world(scene,col,strength=1.):
    w=bpy.data.worlds.new('Procedural ambient');scene.world=w;w.use_nodes=True
    b=w.node_tree.nodes.get('Background');b.inputs[0].default_value=(*col,1);b.inputs[1].default_value=strength
    return w
def sun(name,direction,color,energy,angle):
    ld=bpy.data.lights.new(name,'SUN');ld.color=color;ld.energy=energy;ld.angle=angle
    ob=bpy.data.objects.new(name,ld);bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler=(-Vector(direction)).to_track_quat('-Z','Y').to_euler()
    return ob
def area(name,loc,aim,col,watts,size):
    ld=bpy.data.lights.new(name,'AREA');ob=bpy.data.objects.new(name,ld);bpy.context.scene.collection.objects.link(ob)
    ob.location=loc;ob.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    ld.color=col;ld.energy=watts;ld.shape='DISK';ld.size=size
    return ob
def cam(scene,name='ANNO optical body'):
    d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);scene.camera=o
    d.sensor_width=36.;d.sensor_fit='HORIZONTAL';d.clip_start=.026;d.clip_end=2600.
    return o
def setcam(o,p,fw,r,u,focal):
    o.location=p
    o.rotation_mode='QUATERNION'
    o.rotation_quaternion=Matrix([r,u,-fw]).transposed().to_quaternion()
    o.data.lens=focal

def render_setup(s,w,h,spp,device,dnoise=True):
    s.render.engine='CYCLES';s.cycles.samples=spp
    s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_min_samples=min(16,spp)
    s.cycles.adaptive_threshold=.031;s.cycles.use_denoising=dnoise
    s.cycles.max_bounces=6;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=3
    s.cycles.transmission_bounces=2;s.cycles.transparent_max_bounces=4;s.cycles.volume_bounces=1
    s.cycles.sample_clamp_indirect=8.;s.cycles.seed=7777
    s.cycles.use_animated_seed=False
    s.cycles.volume_step_rate=.56
    s.render.use_persistent_data=True
    s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='8'
    s.render.image_settings.compression=19
    s.view_settings.view_transform='AgX'
    if device!='CPU':
        prefs=bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type=device;prefs.refresh_devices()
        for d in prefs.devices:d.use=d.type==device
        selected=[d.name for d in prefs.devices if d.use]
        if not selected:raise RuntimeError(f'No {device} hardware.')
        print('ANNO_DEVICE',selected,flush=True)
        s.cycles.device='GPU'
        if dnoise:
            try:
                s.cycles.denoiser='OPTIX'
                s.cycles.denoising_use_gpu=True
            except (AttributeError,TypeError):pass
    else:s.cycles.device='CPU'
