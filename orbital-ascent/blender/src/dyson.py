"""A three-shell stellar collector. 12,160 tiled mirror segments ride edge-hinged cassettes."""
from craft import *
from flight import CD,RD,pose
import fleet

def photosphere():
    m,n,e=emission('Convective photosphere / line of sight limb falloff',(1.,.7,.34));q=normal(n,n.nd('ShaderNodeTexCoord').outputs['Object']);v=n.nd('ShaderNodeTexNoise');n.use(q,v.inputs['Vector']);v.inputs['Scale'].default_value=46.;v.inputs['Detail'].default_value=3.2
    p=n.vec('ADD',q,n.vec('SCALE',n.vec('SUBTRACT',v.outputs['Color'],(.5,.5,.5)),.021));c=maps(n,cell(n,p,126.,'DISTANCE_TO_EDGE'),.003,.118); fine=n.noise(p,187.,4.,.67,.40); a=n.noise(n.vec('MULTIPLY',q,(1.,1.5,2.1)),4.18,5.3,.71,.98); broad=maps(n,n.noise(p,15.5,5.,.71,.85),.503,.719)
    h=add(n,mul(n,c,.29),mul(n,fine,.32),mul(n,a,.38),.09,mul(n,broad,-.51));
    temp=n.ramp(h,[(.08,(.23,.039,.009)),(.89,(1.,.911,.767)),(.37,(.91,.30,.069)),(.54,(.99,.611,.272)),(.71,(1.,.83,.561))]);
    z=absn(n,n.vec('DOT_PRODUCT',n.coord('Normal'),n.coord('Incoming')));power=mul(n,n.map(h,.18,.825,.12,6.1),n.map(z,.02,1.,.25,1.25))
    n.use(temp,e.inputs[0]);n.use(power,e.inputs[1]);return m

def atlas(a,b,c,s):
    out=[]
    def v(i,j):return unit(a+(b-a)*i/s+(c-a)*j/s)
    for i in range(s):
        for j in range(s-i):
            out.append(np.array((v(i,j),v(i+1,j),v(i,j+1))))
            if i+j<s-1:out.append(np.array((v(i+1,j),v(i+1,j+1),v(i,j+1))))
    return out

def mats():
    out=[]
    for i,(c,r) in enumerate([((.76,.797,.82),.111),((.51,.59,.63),.145),((.73,.70,.63),.173),((.45,.51,.56),.183),((.84,.87,.89),.036)]):
        m,p=mat(f'Helios optical coating {i}: polished rhodium',c,.974,r);n=Nodes(m.node_tree);q=n.nd('ShaderNodeTexCoord').outputs['Object'];d=n.noise(n.vec('MULTIPLY',q,(1.6,1.,3.1)),207.,2.5,.63,.24)
        n.use(n.map(d,.16,.82,r*.79,r*1.21),p.inputs['Roughness']);out.append(m)
    out.extend([metal('Helios high polish bevel',(.13,.16,.179),(.33,.40,.46),.81,.338,84.,460.,.00014),
                mat('Radiation-shadowed steel',(.033,.046,.055),.71,.48)[0],mat('Silicon collectors on backside',(.115,.086,.064),.44,.44)[0],
                mat('Amber cermet truss boot',(.30,.150,.064),.63,.481)[0],emission('Helios cyan lock',(.22,.69,1.),1.7)[0],
                emission('Helios signal 7777',(1.,.48,.14),2.27)[0],mat('Helios dull interior',(.15,.17,.17),.33,.54)[0]])
    return out

def inner_shield(parent,heat,R,V):
    # An electro-optical light trap closes the aligned axial gaps until the leaves clear.
    # It absorbs photosphere rays on a physically separate inner radius, with a sector opening.
    m,p=mat('Inner light trap • graphite honeycomb',(.019,.022,.024),.22,.63);n=Nodes(m.node_tree)
    q=normal(n,n.nd('ShaderNodeTexCoord').outputs['Object']);c=n.vec('DOT_PRODUCT',q,heat)
    sx=n.vec('DOT_PRODUCT',q,R);sy=n.vec('DOT_PRODUCT',q,V);ww=n.op('ARCTAN2',sy,sx)
    az=n.op('COSINE',add(n,mul(n,ww,3.0),.66))
    rad=add(n,sub(n,1.,c),mul(n,az,.106,maps(n,c,.32,.72)),mul(n,sub(n,n.noise(q,13.2,3.15,.62,.41),.50),.096))
    pulse=knob(m.node_tree,'Clearance signal',-.14)
    visibility=maps(n,sub(n,pulse,rad),-.036,.065)
    tb=n.nd('ShaderNodeBsdfTransparent');sm0=n.nd('ShaderNodeMixShader');n.use(visibility,sm0.inputs[0]);n.use(p.outputs[0],sm0.inputs[1]);n.use(tb.outputs[0],sm0.inputs[2]);n.use(sm0.outputs[0],n.ns.get('Material Output').inputs['Surface'])
    o=uv_sphere('Interlocked optical baffle inside the third ring',.718,m,parent,128,64);geo_only(o,False,True)
    return pulse

def build(parent,unused_stock):
    rng=np.random.default_rng(1777312); ms=mats();ships=fleet.factory();move,targets,hulls,cnts=fleet.form(parent,ships)
    P,F,R,V,l,_=pose(86.9);C=(P-CD)/RD;nview=unit(C);heat=unit(nview-.32*R+.095*V)
    gate=inner_shield(parent,heat,R,V)
    sun=geo_only(uv_sphere('HELIO 7777 rotating star',.680,photosphere(),parent,200,112),False,True)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3,radius=1.0);tmp=bpy.context.object
    vert=np.array([np.array(q.co) for q in tmp.data.vertices]);inds=np.array([tuple(q.vertices) for q in tmp.data.polygons]);bpy.data.objects.remove(tmp,do_unlink=True)
    msfix=Batch(ms); rotations=[]; counts=[]; mirrors=0
    for layer,(rad,subdiv,offset,delay,buffer) in enumerate([(1.070,5,0.,0.,.025),(.914,3,.38,1.48,.021),(.759,2,-.35,2.89,.016)]):
        Rt=Matrix.Rotation(offset,3,'Z')@Matrix.Rotation(offset*.56,3,'Y');v=vert@np.asarray(Rt).T
        sectors=[]; painted=0
        for j,(a,b,c) in enumerate(v[inds]):
            face=unit(a+b+c); facex=float(face@nview); incline=face@R; pol=face@V; distance=math.acos(np.clip(face@heat,-1.,1.))
            A0,B0,C0=a,b,c
            # Every independent plate rides fully inside its own angular wedge.
            # All tiles, spars, and hinge pins share the same flat projected triangular keep-out.
            shrink=.754 if layer==0 else (.767 if layer==1 else .778)
            a,b,c=[unit(face+(unit(v0)-face)*shrink) for v0 in (a,b,c)]
            # All three concentric layers use independent seams, and aligned front-sector swing clearance.
            facing=abs(face@V)<.95
            nrm=np.cross(b-a,c-a)
            if nrm@face<0:b,c=c,b
            hinge=unit(b-a); origin=unit(a+b)*(rad-.009)
            panel=Batch(ms); tris=atlas(a,b,c,subdiv); painted+=len(tris)
            pivot=unit(a+b)*rad
            for k,t in enumerate(tris):
                q=unit(t.mean(0));ht=.0025+.0016*rng.random()
                v0=np.array([unit(q+(x-q)*(.897 if layer==0 else .902))*(rad+ht)-origin for x in t]);
                v1=np.array([unit(q+(x-q)*.877)*(rad+ht+.0016)-origin for x in t]);
                v2=v0-face*(.0044-.0011*layer)
                ix=int(rng.choice(4,p=(.34,.36,.14,.16))) if layer<2 else (6 if (j+k)%3 else 7)
                panel.add(np.vstack((v2,v0,v1)),[(2,1,0),(6,7,8)]+[(d,(d+1)%3,(d+1)%3+3,d+3) for d in range(3)]+[(d+3,(d+1)%3+3,(d+1)%3+6,d+6) for d in range(3)],[7,ix,6,6,6,5,5,5]);
                if (j*3+k*5)%17==0:
                    bt=v1[0]*.30+v1[1]*.35+v1[2]*.35;q0=bt+(v1[1]-v1[0])*.105
                    panel.beam(bt+face*.0017,q0+face*.0019,.00145,9 if (j+k)%7 else 10,4)
            # Perimeter spars physically reveal the depth of the trenches as the rows lift.
            for i,(aa,bb) in enumerate(((a,b),(b,c),(c,a))):
                q0=aa*(rad-buffer*.64);q1=bb*(rad-buffer*.64)
                panel.beam(q0-origin+face*.005,q1-origin+face*.005,.0062 if not layer else .0045,6 if i else 5,5,width=.0080)
                if (j+i)%3 and facex>-.28:
                    msfix.beam(q0,q1,.0028,6,4)
                    us=q0*.29+q1*.71; msfix.beam(us,us*(1.-.024/rad),.0043,8 if i%2==0 else 6,5)
            for sign in [-1,1]:
                pt=hinge*sign*.019;panel.beam(pt-hinge*.012,pt+hinge*.013,.0093 if layer==0 else .0075,6,8)
            # Some larger steering mirrors reflect actual detailed ships even as the smaller tiles open.
            if layer==0 and facex>.56 and (j%4!=2):
                pos=face*(rad+.007); Vd=unit(C-pos); win=None;smax=0.
                for o0,vel,L0,_ in targets:
                    N=unit(unit(o0+vel*(86.9-86.8)-pos)+Vd);delta=N@face
                    if delta>.974 and L0*2+delta>smax:smax=L0*2+delta;win=N
                if win is not None:
                    mirrors+=1;U0=unit(hinge-win*(hinge@win));U1=np.cross(win,U0);mid=pos-origin+face*.0108
                    facet_box(panel,mid,(U0,U1,win),(.073,.048,.010),4,5,.0072)
                    for zz in [-.33,.33]:
                        aa=mid+U0*zz*.073+win*.0053;panel.beam(aa-U1*.021,aa+U1*.021,.00123,6,5)
            A=(a+face*.18)*(rad/(1.18));B=(b+face*.18)*(rad/(1.18));C1=(c+face*.18)*(rad/(1.18));
            sign=1 if np.dot(face,np.cross(hinge,((C1-origin))))>0 else -1
            hold=(facex<.25 or (incline>.30 and pol<.34))
            onset=86.40+delay+max(0.,distance-.19)*5.9+.47*np.sin(j*2.42)+rng.uniform(-.51,.79)+.62*max(0.,incline)
            # The radial separation is larger than the hinge envelope; inner leaves open in place.
            mag=(1.48 if layer==0 else 1.12 if layer==1 else 1.04)*rng.uniform(.91,1.10)
            if hold:mag*=.13 if facex>.29 else 0.07
            # Limit the outer arc of inner decks to their own slot, including wiring and reflectors.
            if layer:
                from mathutils import Quaternion
                xx=np.array(panel.v);hi=(1.052 if layer==1 else .899)
                for maxA in np.linspace(abs(mag),0.,36):
                    Q=np.asarray(Quaternion(hinge,sign*maxA).to_matrix());
                    if np.max(np.linalg.norm(xx@Q.T+origin,axis=1))<hi:
                        mag=float(maxA);break
            q=panel.build(f'{["Outer","Middle","Inner"][layer]} cassette {j+1:03d}');q.parent=parent;q.location=origin;q.rotation_mode='AXIS_ANGLE'
            rotations.append((q,hinge,sign*mag,onset,rng.uniform(3.43,6.21)+layer*.45))
        counts.append(painted)
    msfix.build('Three radii of fixed interlock spars').parent=parent
    # Rooted thermal streamers through the aperture. Inner strand geometry follows field lines into the vacuum.
    plasma=[];pvals=[]
    for i,(tone,level) in enumerate([((1.0,.400,.123),2.5),((1.,.63,.28),3.12),((.94,.263,.065),1.4)]):
        m,n,e=emission(f'Stellar streamer plasma {i}',tone);v=knob(m.node_tree,'Field excitation',level);n.use(v,e.inputs[1]);plasma.append(m);pvals.append((v,level))
    structures=[]
    for j,(sx,sy) in enumerate([(-.65,.48),(-.44,.14),(-.65,-.22),(-.30,-.47),(-.11,.59),(.10,.31),(-.24,.01),(-.02,-.32),(-.11,-.67),(.27,.51),(.13,-.1)]):
        h=unit(nview*.73+R*sx+V*sy); d0=unit(np.cross(h,nview));d1=np.cross(h,d0)
        phi=j*.86;e0=d0*math.cos(phi)+d1*math.sin(phi);e1=np.cross(h,e0);paths=[];thicks=[]
        for k in range(20):
            a=float(rng.uniform(0,TAU)); L=rng.uniform(.124,.262)*(1.38 if j in (0,6,8) else 1.);w=rng.uniform(.21,.41);U=np.linspace(0,1,47); rr=[];vv=[]
            for x in U:
                b=math.sin(x*math.pi);p=unit(h+e0*((x-.5)*w+.010*math.cos(a))+e1*(.118*b+.031*b*math.sin(x*5.3+a)))
                vv.append(p*(.678+L*b**.89));rr.append((.09+.91*b**.59)*rng.uniform(.32,1.27))
            paths.append(vv);thicks.append(rr)
        a=geo_only(curve(f'Stellar active region {j+1:02}',paths,.00105 if j%3 else .00185,plasma[j%3],parent,radii=thicks),False,True);structures.append(a)
    print('COLLECTOR',counts,'STEERING_MIRRORS',mirrors,flush=True)
    def tick(t):
        sun.rotation_euler[2]=.0058*(t-77.)
        gate.default_value=-.17+.288*sm(88.25,91.84,t)+.610*sm(91.3,95.2,t)+.263*sm(94.8,97.86,t)
        move(t)
        for o,h,m,at,dur in rotations:o.rotation_axis_angle=(float(m*sm(at,at+dur,t)),*h)
        for i,(k,k0) in enumerate(pvals):k.default_value=k0*sm(87.2,93.5,t)*(.87+.13*math.sin(t*.51+i))
    tick.fleet_objects=hulls;tick.patches=rotations;tick.inventory={'panels':counts,'mirrors':mirrors,**cnts};return tick
