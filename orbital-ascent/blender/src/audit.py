"""Geometry-to-geometry clearance on the actual Blender render assets (triangle overlap, with AABB culling)."""
import argparse,bpy,sys,json,math,itertools
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector,Matrix
from craft import *
import flight as f
import render


def array(o):
    m=o.data;m.calc_loop_triangles();x=np.empty((len(m.vertices),3),np.float32);ix=np.empty((len(m.loop_triangles),3),np.int32)
    m.vertices.foreach_get('co',x.ravel());m.loop_triangles.foreach_get('vertices',ix.ravel());return x,ix


def fetch(o,base):
    p,ix=array(o);M=np.asarray(o.matrix_world,np.float64);p=(p@M[:3,:3].T+M[:3,3])@base[:3,:3].T+base[:3,3]
    return p,ix


def tree(p,ix):return BVHTree.FromPolygons(p,ix,all_triangles=True)
def rangebox(v):return (v.min(0),v.max(0))
def occupies(a,b,extra=0):return np.all(a[1]+extra>=b[0]) and np.all(b[1]+extra>=a[0])

def box_gap(a,b):
    """Positive values prove separation; a non-positive value needs triangle checks."""
    return float(np.max(np.maximum(a[0]-b[1],b[0]-a[1])))


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--case',default='berth',choices=['berth','city','fleet']);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--quick',action='store_true');a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);
    import dock, hull
    s=bpy.context.scene;bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    out={'case':a.case,'geometry_test':'Mesh bounds and triangle overlap for berth and rift. Swept bounds for foreground and midground fleet ships.'}
    if a.case in ('berth','city'):
        h=root('Freighter / model coordinates');hull.build(h);bpy.context.view_layer.update()
        H=[(o.name,*fetch(o,np.eye(4))) for o in h.children_recursive if o.type=='MESH']
        allH=np.concatenate([x for _,x,_ in H]); eb=rangebox(allH)
        if a.case=='berth':
            target=root('Ring / fixed structure');
            anchor=dock.build(target,dock.vessel_meshes());times=np.r_[np.arange(0.,18.5,.5),np.arange(18.5,22.5,1/((6 if a.quick else 24)))];division=1.
            anchor(0.);bpy.context.view_layer.update()
            buildf=f.hero_open
            def get_transform(t):return buildf(t)
            extra_sweep=(np.array((-.044,-.048,-.035))+f.BERTH_OFFSET,np.array((.044,.053,.046))+f.BERTH_OFFSET)
            ix=0
        else:
            import city_stage
            target=root('R5 / canyon mesh coordinates');city_stage.structures(target);bpy.context.view_layer.update()
            times=np.arange(math.ceil(27.2*(5 if a.quick else 24)),math.floor(53.25*(5 if a.quick else 24)))/(5 if a.quick else 24);division=f.CU
            def get_transform(t):
                v,B,L=f.hero_city(t);return f.tocity(v),f.CB.T@B,L/f.CU
            anchor=None
            extra_sweep=(np.array((-83.,-2234.,-31)),np.array((129.,1770.,2330.)))
        moving=[]; K=[]; bounds=[]
        for o in target.children_recursive:
            if o.type!='MESH' or len(o.data.polygons)==0 or o.name.startswith(('GN / template','R5 city archetype')):continue
            v,ix=fetch(o,np.eye(4));b=rangebox(v)
            if not occupies(extra_sweep,b):continue
            if str(o.name).startswith('A-17 telescoping'):
                moving.append(o);continue
            t=v[ix];b0=t.min(1);b1=t.max(1);mask=np.all(b0<=extra_sweep[1],axis=1)&np.all(b1>=extra_sweep[0],axis=1)
            if not np.any(mask):continue
            t1=ix[mask];K.append((o.name,tree(v,t1)));bounds.append(rangebox(v[t1].reshape(-1,3)))
        wrong=[]; no=0; min_clear=(float('inf'),None,None); samples=0
        def record_gap(name,t,a,b):
            nonlocal min_clear
            gap=box_gap(a,b)
            if gap<min_clear[0]:min_clear=(gap,float(t),name)
            return gap
        for t in times:
            org,R,L=get_transform(t);v=allH@R.T*L+org;b0=rangebox(v);BV=[];errs=[]
            if moving:
                anchor(t);bpy.context.view_layer.update()
            for i,(n,T) in enumerate(K):
                if record_gap(n,t,bounds[i],b0)>0:continue
                # Only build actual moving triangle BVH when a static box is close enough.
                if not BV:BV=[(h0,tree(x@R.T*L+org,ix)) for h0,x,ix in H]
                for h0,Z in BV:
                    q=len(T.overlap(Z));no+=1
                    if q:errs.append((n,h0,q))
            for o in moving:
                w,i=fetch(o,np.eye(4));bd=rangebox(w)
                if record_gap(o.name,t,bd,b0)>0:continue
                if not BV:BV=[(h0,tree(x@R.T*L+org,ix)) for h0,x,ix in H]
                tt=tree(w,i)
                for h0,Z in BV:
                    q=len(tt.overlap(Z));no+=1
                    if q:errs.append((o.name,h0,q))
            if errs:wrong.append([float(t),errs]);
            samples+=1
            if samples%144==0:print('AUDIT',a.case,samples,float(t),len(wrong),flush=True)
        if a.case=='berth':
            # Additional static station pair broad phase: one tractor or transporter is a separate rigid mesh.
            objs=[o for o in target.children_recursive if o.name.startswith('Berthed vessel') and o.type=='MESH'];bb=[];data=[]
            for o in objs:
                v,p=fetch(o,np.eye(4));bb.append(rangebox(v));data.append((v,p))
            b0,b1=map(np.array,zip(*bb));pairs=np.argwhere(np.triu(np.all((b1[:,None,:]>=b0[None,:,:])&(b1[None,:,:]>=b0[:,None,:]),axis=2),1));ip=[]
            for i,j in pairs:
                z=len(tree(*data[i]).overlap(tree(*data[j])))
                if z:ip.append((objs[i].name,objs[j].name,z))
            out['other_berthed_vessels']=len(objs);out['docked_vessel_pairs_surface_intersections']=ip;out['docked_vessel_pairs_broadphase']=len(pairs)
            out['minimum_axis_gap_ring_radii']=min_clear[0]
            out['minimum_axis_gap_at_seconds']=min_clear[1]
            out['closest_bounding_mesh']=min_clear[2]
            out['sample_schedule']='Parked ship at 2 Hz, then departure at 24 Hz.' if not a.quick else 'Parked ship at 2 Hz, then departure at 6 Hz.'
        out['times_sampled']=samples;out['sample_rate_hz']=24 if not a.quick else (5 if a.case=='city' else 6);out['hero_surface_intersecting_times']=wrong;out['actual_bvh_pairs_checked']=no;out['local_objects_in_broadphase']=len(K)+len(moving)
    else:
        import fleet
        target=root('Fleet parent');_,_,objects,inv=fleet.form(target,fleet.factory());p=np.array([x[1] for x in objects]);v=np.array([x[2] for x in objects]);L=np.array([x[3] for x in objects]);
        bounds=np.array([max(q.length for q in x[0].bound_box) if False else max(np.linalg.norm(q) for q in x[0].bound_box) for x in objects]);
        x=p[:,None]-p[None];y=v[:,None]-v[None];t=-np.sum(x*y,axis=-1)/np.maximum(np.sum(y*y,axis=-1),1e-15);t=np.clip(t,76.88-86.8,110.-86.8)
        d=np.linalg.norm(x+y*t[...,None],axis=-1)-bounds[:,None]*L[:,None]-bounds[None]*L[None];ii,jj=np.triu_indices(len(p),1); potential=[(int(i),int(j),round(float(d[i,j]),5)) for i,j in zip(ii,jj) if d[i,j]<0.];
        out.update(inv);out['checked_pair_count']=len(ii);out['minimum_envelope_clearance_collector_radii']=float(d[ii,jj].min());out['potential_overlaps']=potential
        # Hull-to-collector check across each swept trajectory, with an outer shell 1.31-radius cage.
        T=np.clip(-np.sum(p*v,axis=1)/np.sum(v*v,axis=1),76.88-86.8,110.-86.8);m=np.linalg.norm(p+v*T[:,None],axis=1)-bounds*L-1.31
        out['minimum_clearance_to_shell_sweep']=float(min(m));out['shell_near_indices']=np.flatnonzero(m<0.).tolist()
    a.output.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:(len(v) if isinstance(v,list) else v) for k,v in out.items()}),flush=True)
if __name__=='__main__':main()
