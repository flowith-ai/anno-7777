"""ANNO 7777 / orbital ascent. Blender Cycles driver, no external pictures."""
from pathlib import Path
import sys,os,argparse,math,time,json
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));
import bpy, numpy as np
from mathutils import Vector,Matrix
from craft import *
import flight as f

def opts():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',default='frames');p.add_argument('--width',type=int,default=2560);p.add_argument('--height',type=int,default=1072);p.add_argument('--threads',type=int,default=8)
    p.add_argument('--samples',type=int,default=22);p.add_argument('--adaptive',type=float,default=.038);p.add_argument('--device',default='OPTIX');p.add_argument('--span',default='0:2880');p.add_argument('--times',default='')
    p.add_argument('--no-title',action='store_true',help='Omit the camera lettering from a clean plate.');p.add_argument('--build-span',default='',help='Build and bake the camera as for this enclosing frame range, a:b.');
    p.add_argument('--segments',default='');p.add_argument('--depth',choices=['8','16'],default='16');p.add_argument('--skip-existing',action='store_true');p.add_argument('--motion',action='store_true');p.add_argument('--no-glare',action='store_true');p.add_argument('--no-denoise',action='store_true');p.add_argument('--save-blend',default=''); p.add_argument('--comp',choices=['CPU','GPU'],default='CPU');p.add_argument('--parts',default='ship,ring,globe,city,dyson,galaxy')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def setup(s,a):
    s.render.engine='CYCLES'; s.cycles.samples=a.samples;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_min_samples=min(6,a.samples);s.cycles.adaptive_threshold=a.adaptive
    s.cycles.use_denoising=not a.no_denoise;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=a.device!='CPU';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
    s.cycles.max_bounces=5;s.cycles.diffuse_bounces=1;s.cycles.glossy_bounces=2;s.cycles.transmission_bounces=2;s.cycles.transparent_max_bounces=9;s.cycles.volume_bounces=0
    s.cycles.volume_step_rate=1.0;s.cycles.volume_max_steps=360;s.cycles.sample_clamp_indirect=5.5;s.cycles.sample_clamp_direct=47.;s.cycles.seed=7777
    s.render.use_persistent_data=True;s.render.threads_mode='FIXED';s.render.threads=a.threads;s.render.resolution_x=a.width;s.render.resolution_y=a.height;s.render.resolution_percentage=100
    s.render.fps=24;s.render.fps_base=1.;s.render.dither_intensity=.3 if a.depth=='8' else .035;s.frame_start=0;s.frame_end=f.F-1
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth=a.depth;s.render.image_settings.compression=0
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.14;s.render.compositor_device=a.comp
    if a.device!='CPU':
        pp=bpy.context.preferences.addons['cycles'].preferences;pp.compute_device_type=a.device;pp.refresh_devices();chosen=[]
        for d in pp.devices:
            d.use=d.type==a.device
            if d.use:chosen.append(d.name)
        if not chosen:raise RuntimeError(f'No {a.device} device')
        s.cycles.device='GPU';print('DEVICE',chosen,flush=True)
    if not a.no_glare:
        nt=bpy.data.node_groups.new('Optical finish','CompositorNodeTree');s.compositing_node_group=nt
        nt.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor');no=nt.nodes;ri=no.new('CompositorNodeRLayers');end=no.new('NodeGroupOutput')
        g=no.new('CompositorNodeGlare');g.name='Optical bloom';g.inputs['Type'].default_value='Bloom';g.inputs['Quality'].default_value='Medium';g.inputs['Threshold'].default_value=2.05;g.inputs['Smoothness'].default_value=.61;g.inputs['Strength'].default_value=.25;g.inputs['Size'].default_value=.40
        nt.links.new(ri.outputs['Image'],g.inputs['Image']);nt.links.new(g.outputs['Image'],end.inputs['Image']);s.render.use_compositing=True

class Shot:
    def __init__(self,s,a):
        self.s=s;self.a=a;self.groups={};self.flags={};self.parts=set(a.parts.split(','));self.unit=None
        import sky,titles
        self.ambient,self.stars,self.air,self.skyrot=sky.build(s); self.camera=cam(s,'A-17 survey lens'); self.camera.rotation_mode='QUATERNION';self.title=(lambda *_:None) if a.no_title else titles.build(self.camera,a.width,a.height)
        self.stock=None
        self.key=sun('Daystar / neutral broad rake',(-.77,.44,.48),(1.,.930,.832),3.04,.041)
        self.fill=sun('Cold starlight',(.52,-.40,.746),(.68,.815,1.),.66,.43)
        self.spill=sun('Collector flared light',(-.21,.34,-.92),(1.,.709,.424),.11,.185)
        self.original=[(q,q.rotation_quaternion.copy() if q.rotation_mode=='QUATERNION' else q.rotation_euler.to_quaternion()) for q in (self.key,self.fill,self.spill)]
    def group(self,k,name,o,sc,B=None):
        w=root(name);w.rotation_mode='QUATERNION'; self.groups[k]=(w,np.array(o),float(sc),np.eye(3) if B is None else B);return w
    def build(self,lo,hi):
        self.lo,self.hi=lo,hi; base=set(self.parts)
        if 'ship' in base and lo<54.75:
            import hull
            g=self.group('ship','01 Sill // same hero freighter',f.BERTH_OFFSET,f.U); hull.build(g)
            self.lamps=[]
            for name,off,tint,power,sz in [
              ('Macro cool fill',(-.196,-.215,.118),(.67,.79,.92),.91,.187),('Macro tungsten glint',(.236,.047,.128),(1.,.826,.68),1.44,.084),('Macro cyan rebound',(-.052,.186,.115),(.40,.75,1.),.65,.085),('Wide deck rake',(.91,-1.18,2.60),(.73,.86,1.),40.,2.7)]:
                q=area(name,f.SCREW+np.array(off),f.SCREW,tint,power,sz);q.parent=g;self.lamps.append((q,np.array(off),power))
        if ('ring' in base and lo<103.5) or ('dyson' in base and hi>75.0):
            import dock
            self.stock=dock.vessel_meshes()
            if 'ring' in base and lo<103.5:
                g=self.group('ring','02 Orbital exchange',np.zeros(3),1.);self.ring=dock.build(g,self.stock)
        if 'globe' in base and lo<117.0 and hi>=17.4:
            import globe
            p=self.group('globe','03 Ecumenopolis / entire city world',f.CP,f.RPLAN)
            self.globe=globe.build(p)
        if 'city' in base and lo<57.05 and hi>=20.9:
            import city_stage
            g=self.group('city','03A R5 / engineering rift and atmosphere',f.CO,f.CU,f.CB); self.city=city_stage.build(g)
        if 'dyson' in base and lo<118.1 and hi>=75.:
            import dyson
            g=self.group('dyson','04 Layered Helios array and escort wings',f.CD,f.RD);self.dyson=dyson.build(g,self.stock)
        if 'galaxy' in base and hi>=99.8:
            import galaxy
            g=self.group('galaxy','05 Galactic spiral',f.CG,f.RG,f.GROT);self.galaxy=galaxy.build(g)
        self.families={k:list(w.children_recursive) for k,(w,*__) in self.groups.items()}
        self.protos={o:o.hide_render for o in bpy.context.scene.objects if o.name.startswith(('R5 city archetype','GN / template','Sample /'))}
        if self.a.motion:self.bake()
        print('BUILT',list(self.groups),len(bpy.data.objects),flush=True)
    def bake(self):
        c=self.camera;last=None
        times=set(range(max(-2,math.floor(self.lo*24)-4),min(f.F+3,math.ceil(self.hi*24)+5)))
        for i in sorted(times):
            t=i/24.;p,F,R,V,l,d=f.pose(t);C,Q,L=f.chart(t)
            r=Matrix([Q.T@R,Q.T@V,-Q.T@F]).transposed().to_quaternion()
            if last is not None and last.dot(r)<0:r.negate()
            last=r.copy();c.location=Q.T@(p-C)/L;c.rotation_quaternion=r;c.data.lens=l
            c.keyframe_insert('location',frame=i);c.keyframe_insert('rotation_quaternion',frame=i);c.data.keyframe_insert('lens',frame=i)
        self.s.render.motion_blur_shutter=.29;self.s.render.motion_blur_position='CENTER'
    def show(self,k,on):
        if k not in self.groups or self.flags.get(k)==on:return
        self.flags[k]=on
        for o in self.families[k]:o.hide_render=not on or self.protos.get(o,False)
    def transform(self,k,C,Q,L,pose=None):
        if k not in self.groups:return
        g,org,sz,B=self.groups[k]
        if pose is not None:org,B,sz=pose
        g.location=Q.T@(org-C)/L;g.scale=(sz/L,)*3;g.rotation_quaternion=Matrix(Q.T@B).to_quaternion()
    def frame(self,t,fr):
        s=self.s;c=self.camera; C,Q,L=f.chart(t);p,F,R,V,l,d=f.pose(t)
        sq=fr+t*24.-round(t*24.); s.frame_set(int(math.floor(sq+1e-6)),subframe=max(0.,sq-math.floor(sq+1e-6)))
        if self.unit!=L:
            self.unit=L
            for k in self.groups:self.transform(k,C,Q,L)
            rot=Matrix(Q.T).to_quaternion();self.skyrot.default_value=Matrix(Q).to_euler()
            for a,ori in self.original:a.rotation_mode='QUATERNION';a.rotation_quaternion=rot@ori
        local=(L==f.CU); landphase=sm(22.2,28.8,t)*(1.-sm(50.9,56.64,t));
        if 'ship' in self.groups:
            fly= t>=26.4
            self.transform('ship',C,Q,L,f.hero_city(t) if fly else f.hero_open(t)); self.show('ship',t<21.9 or 27.2<t<53.25)
        self.show('ring',t<26.28 or t>53.9); self.show('city',20.95<t<55.58);self.show('globe',t>17.6 and not local)
        self.show('dyson',t>76.88);self.show('galaxy',t>100.42)
        if self.a.motion:s.render.use_motion_blur=all(f.chart(t+q/24.)[2]==L for q in (-1.4,1.4))
        c.location=Q.T@(p-C)/L;c.rotation_quaternion=Matrix([Q.T@R,Q.T@V,-Q.T@F]).transposed().to_quaternion(); c.data.lens=l
        t0=float(f.OPEN_T(t)[0]);
        c.data.clip_start=(.065 if local else (.00031 if t<20.05 else .00016));c.data.clip_end=180000. if local else 13500.
        c.data.dof.use_dof=t0<20.0 and t<20.05;c.data.dof.aperture_blades=9;c.data.dof.aperture_fstop=8.5+7*sm(7,16,t0)+30*sm(17.0,19.8,t0);c.data.dof.focus_distance=d/L
        if hasattr(self,'lamps'):
            for i,(q,off,P) in enumerate(self.lamps):
                x=off.copy();x[0]+=.040*math.sin(t0*.085+i*.93);x[1]+=.027*math.cos(t0*.133+i*.95)
                q.location=f.SCREW+x;q.rotation_euler=(-Vector(x)).to_track_quat('-Z','Y').to_euler()
                strength=(.83+.31*sm(2.55,3.10,t0))*(1.-sm(10.5,22.2,t0)) if i<3 else sm(10.9,16.4,t0)*(1.-sm(20,27.25,t0))
                q.data.energy=P*strength*(f.U/L)**2 if t<20.05 else 0.
        s.view_settings.exposure=-.62+.51*sm(5.1,13.6,t)+.26*landphase-.18*sm(88.,96.,t)+.20*sm(100.5,108.2,t)
        self.air.default_value=landphase
        s.cycles.volume_step_rate=2.25 if self.flags.get('city') else 1.0
        s.cycles.volume_max_steps=190 if self.flags.get('city') else 400
        self.stars.default_value=(.93-.53*sm(25,28,t)*(1-sm(51,57.5,t))-.19*sm(66.55,72.,t)-.55*sm(87.8,96.8,t)+.27*sm(102,112,t))
        self.ambient.default_value=.56+.27*landphase-.115*sm(78.,85.,t)
        self.key.data.energy=3.04*(1.-.93*landphase)*(1.-.45*sm(76.5,83.6,t));self.fill.data.energy=.64*(1.-.73*landphase)*(1.-.31*sm(74,86,t));self.spill.data.energy=.115+1.7*sm(f.STAR_OPEN,97.2,t)
        if hasattr(self,'ring'):self.ring(t)
        if hasattr(self,'globe'):
            self.globe(90.38+max(-28.,t-f.IGNITE)*1.17,.64*(sm(20.98,22.65,t)*(1.-sm(24.20,25.68,t))+sm(54.89,55.7,t)*(1.-sm(57.2,58.4,t))))
        if hasattr(self,'city'):self.city(t,L,self.flags['city'])
        if hasattr(self,'dyson'):self.dyson(t)
        if hasattr(self,'galaxy') and t>=100.42:self.galaxy(float(f.OUT_T(t)[0]),L)
        if t>110.5:self.title(168.8+1.86*(t-112.55),l,max(.005,min(.33,d/L*.05)))
        else:self.title(0,l,.10)
        if not self.a.no_glare:
            s.compositing_node_group.nodes['Optical bloom'].inputs['Strength'].default_value=.25-.112*sm(90.,100.6,t)+.08*sm(100.6,113.1,t)


def main():
    a=opts();dst=Path(a.output).resolve();dst.mkdir(exist_ok=True,parents=True)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);s=bpy.context.scene;setup(s,a);shot=Shot(s,a)
    if a.times:
        frames=[(int(round(float(x)*24.)),float(x),'t'+f'{float(x):07.3f}'.replace('.','p')) for x in a.times.split(',')]
    else:
        frames=[]
        for sp in (a.segments or a.span).split(','):
            u,v=map(int,sp.split(':'));frames.extend((i,i/24.,f'{i:05d}') for i in range(u,v))
    first,last=min(t for _,t,_ in frames),max(t for _,t,_ in frames)
    if a.build_span:
        i,j=map(int,a.build_span.split(':'));lo,hi=i/24.,(j-1)/24.
        if not (0<=i<j<=f.F and lo<=first<=last<=hi):raise ValueError('Build span must enclose all requested frames')
    else:lo,hi=first,last
    shot.build(lo,hi);st=time.time()
    for i,t,n in frames:
        out=dst/(n+'.png');
        if a.skip_existing and out.exists() and out.stat().st_size>10000:continue
        d=time.time();shot.frame(t,i)
        if a.save_blend:bpy.ops.wm.save_as_mainfile(filepath=a.save_blend);a.save_blend=''
        s.render.filepath=str(out.with_name('tmp_'+out.name));bpy.ops.render.render(write_still=True);Path(s.render.filepath).replace(out)
        print(f'TIMING {i:04d} t={t:.4f} {time.time()-d:.3f}s total={time.time()-st:.2f}s',flush=True)
if __name__=='__main__':main()
