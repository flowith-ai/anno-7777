"""Compare independent moving collector cassettes using actual panel triangles."""
from pathlib import Path
import argparse,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy,numpy as np
from mathutils import Quaternion
from craft import root,sm
from audit import array,tree
import dyson


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--times',default='82,87.5,89.25,91,92.75,94.5,96.25,98')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    p=root('Collector test origin');run=dyson.build(p,None)
    geometry=[array(x[0]) for x in run.patches];labels=[x[0].name for x in run.patches];results=[]
    for t in map(float,args.times.split(',')):
        shapes=[];bounds=[]
        for (ob,axis,mag,start,duration),(v,i) in zip(run.patches,geometry):
            R=np.asarray(Quaternion(axis,float(mag*sm(start,start+duration,t))).to_matrix());x=v@R.T+np.asarray(ob.location)
            shapes.append((x,i));bounds.append((x.min(0),x.max(0)))
        a,b=map(np.array,zip(*bounds));may_touch=np.argwhere(np.triu(np.all((b[:,None,:]>=a[None,:,:])&(b[None,:,:]>=a[:,None,:]),axis=2),1));bvh={};bad=[]
        def cached(i):
            if i not in bvh:bvh[i]=tree(*shapes[i])
            return bvh[i]
        for j,k in may_touch:
            overlap=len(cached(j).overlap(cached(k)))
            if overlap:bad.append([labels[j],labels[k],overlap])
        results.append({'t':t,'candidates':len(may_touch),'overlaps':bad});print('COLLECTOR',t,len(may_touch),len(bad),flush=True)
    args.output.write_text(json.dumps({'layers':3,'cassettes':len(geometry),'samples':results},indent=2)+'\n')
if __name__=='__main__':main()
