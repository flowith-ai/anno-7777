"""R5's lithic rift, terrace architecture and avenue, rendered in Cycles."""
from craft import *
from bcommon import points_instances
from flight import AZ,CO,CB,CU,CP,RPLAN,SURF_T,old,pose
import canyon2 as rift
import city as source_city
from avenue import avenue


def structures(parent):
    was=countobj();m=rift.metals();rift.geology(m);rift.structures(m);avenue(m)
    raw,protos,lots=source_city.local_city()
    # Provinces above the rim. Preserve the original R5 district layout and roof caps.
    tri=raw[:,:3].reshape(-1,3,3); flat=tri.reshape(-1,3)
    verts,iv=np.unique(np.around(flat,5),axis=0,return_inverse=True)
    verts[:,2]-=0.5*(verts[:,0]**2+verts[:,1]**2)/(RPLAN/CU)
    ground=metal('Ecumenopolis • pavement and silt',(.029,.042,.046),(.123,.143,.143),.16,.61,.053,.56,.094)
    base=mesh('Outer urban shelf and curved ground',verts,iv.reshape(-1,3),[ground]);
    for p in base.data.polygons:p.use_smooth=True
    for g,row in enumerate(lots):
        if not len(row):continue
        bg=Batch([urban(g)]);facet_box(bg,(0.,0.,0.),np.eye(3),(1,1,1),0,bevel=.07 if g in (1,2) else .013)
        proto=bg.build(f'R5 city archetype {g}');proto.location=(0,0,-12000)
        # Object space is always the R5 coordinate system, including at the planetary chart handoffs.
        pt=row[:,:3].copy();pt[:,2]-=.5*(pt[:,0]**2+pt[:,1]**2)/(RPLAN/CU)
        # Upper city lights subtly vary between offset streets.
        rot=np.zeros_like(pt);rot[:,2]=np.sin(row[:,0]*.002+row[:,1]*.015)*(.023 if g else .003)
        obj=points_instances(f'Native city district {g} ({len(row)} blocks)',pt,proto,row[:,4:7],rot)
        proto.visible_camera=False;proto.visible_shadow=False
    groups=wrap(was,parent)
    return groups


def urban(kind):
    if kind==4:return emission('Rift tram warm guides',(.91,.43,.13),1.8)[0]
    m,p=mat(f'Urban facade {kind}',(.22,.24,.255) if kind in (1,2) else (.105,.134,.151),.29,.52)
    n=Nodes(m.node_tree);tc=n.nd('ShaderNodeTexCoord').outputs['Generated']; x,y,z=n.separate(tc);world=n.nd('ShaderNodeNewGeometry');co=world.outputs['Position'];X,Y,Z=n.separate(co)
    wi=n.noise(co,.15,4.,.67,.41);gr=n.noise(co,5.3,2.7,.62,.10)
    shade=add(n,mul(n,wi,.58),mul(n,gr,.42)); tint=n.ramp(shade,[(.15,(.066,.095,.122)),(.87,(.45,.428,.371)),(.50,(.216,.245,.265))]);
    if kind in (1,2):
        nx,ny,nz=n.separate(world.outputs['Normal']);
        face=n.op('GREATER_THAN',absn(n,nx),absn(n,ny)); st=add(n,mul(n,Y,face),mul(n,X,inv(n,face)))
        ww=n.op('FRACT',add(n,mul(n,st,1.64),mul(n,w_i(n,co),.035)))
        hh=n.op('FRACT',add(n,mul(n,Z,1.14),.37));ax=absn(n,sub(n,ww,.50));ay=absn(n,sub(n,hh,.47))
        vertical=inv(n,maps(n,absn(n,nz),.20,.60));
        win=mul(n,vertical,inv(n,maps(n,ax,.29,.335)),inv(n,maps(n,ay,.20,.28)))
        shell=n.nd('ShaderNodeMixRGB');n.use(mul(n,win,.92),shell.inputs[0]);n.use(tint,shell.inputs[1]);n.use((.010,.019,.024,1.),shell.inputs[2]);tint=shell.outputs[0]
        wnoise=n.nd('ShaderNodeTexWhiteNoise'); pw0=combine(n,n.op('FLOOR',mul(n,st,1.64)),n.op('FLOOR',add(n,mul(n,Z,1.14),.37)),n.op('FLOOR',mul(n,add(n,X,Y),.4)));n.use(pw0,wnoise.inputs['Vector']);occ=maps(n,wnoise.outputs['Value'],.75,.91)
        wcolor=n.ramp(wi,[(.12,(.43,.72,1.0)),(.85,(1.,.529,.213)),(.51,(1.,.83,.59))]); n.use(wcolor,p.inputs['Emission Color']);n.use(mul(n,win,occ,1.37),p.inputs['Emission Strength'])
        n.bump(add(n,mul(n,gr,.27),mul(n,win,-1.)),p,.35,.071)
    else:n.bump(gr,p,.33,.096)
    n.use(tint,p.inputs['Base Color']);return m

def w_i(n,co):return n.noise(co,.011,2.,.6)


def cloud_material(name,ref,in_air):
    m=bpy.data.materials.new(name);m.use_nodes=True;n=Nodes(m.node_tree);n.ns.clear()
    t=n.nd('ShaderNodeTexCoord');t.object=ref; q=t.outputs['Object'];x,y,z=n.separate(q)
    A=n.noise(n.vec('MULTIPLY',q,(1.0,.75,2.75)),.0064 if not in_air else .020,4.3,.61,.44)
    B=n.noise(n.vec('MULTIPLY',q,(1.0,1.22,2.4)),.022 if not in_air else .071,3.,.67,.28)
    C=n.noise(n.vec('MULTIPLY',q,(.83,.96,3.22)),.083 if not in_air else .31,3.15,.66,.22)
    s=add(n,mul(n,A,.61),mul(n,B,.282),mul(n,C,.108)); noise=maps(n,s,.46 if in_air else .475,.731 if in_air else .641)
    if in_air:
        h=add(n,z,mul(n,A,48.));mask=mul(n,maps(n,h,18.,44.),inv(n,maps(n,h,95.,169.)))
        floor=mul(n,maps(n,z,-46.,-31.),inv(n,maps(n,z,-27.,13.)),add(n,.55,mul(n,B,.52)),.0036)
        dens=add(n,mul(n,noise,mask,.033),floor,.00018)
        # Feather the finite low deck on the way out, avoiding a visible volume-box edge.
        exit_gate=knob(m.node_tree,'Ascent bank edge softness',0.)
        xyz=mul(n,inv(n,maps(n,absn(n,sub(n,x,4.)),232.,322.)),
                inv(n,maps(n,absn(n,sub(n,y,90.)),332.,527.)),
                inv(n,maps(n,z,76.,111.)))
        dens=mul(n,dens,inv(n,mul(n,exit_gate,inv(n,xyz))))
    else:
        h=add(n,z,mul(n,A,143.),mul(n,B,39.))
        mask=mul(n,maps(n,h,38.,101.),inv(n,maps(n,h,212.,334.)))
        dens=mul(n,noise,mask,.061)
        # The tangent chart is finite; taper into the surrounding planetary layer with an
        # irregular curved weather boundary, whose influence vanishes below the deck.
        rad=length(n,combine(n,mul(n,x,.000328),mul(n,add(n,y,450.),.000281),0.))
        fringe=inv(n,maps(n,add(n,rad,mul(n,sub(n,B,.5),.118)),.62,.975))
        feather=knob(m.node_tree,'Orbital fringe visibility',0.)
        dens=mul(n,dens,inv(n,mul(n,feather,inv(n,fringe))))
    k=knob(m.node_tree,'physical density calibration',1.);dens=mul(n,dens,k)
    scatter=n.nd('ShaderNodeVolumeScatter');scatter.inputs['Color'].default_value=(.94,.96,1.,1.);scatter.inputs['Anisotropy'].default_value=.44 if not in_air else .33
    n.use(dens,scatter.inputs['Density']);absorb=n.nd('ShaderNodeVolumeAbsorption');absorb.inputs['Color'].default_value=(.88,.85,.80,1.);n.use(mul(n,dens,.15),absorb.inputs['Density']);a=n.nd('ShaderNodeAddShader');n.use(scatter.outputs[0],a.inputs[0]);n.use(absorb.outputs[0],a.inputs[1]);n.use(a.outputs[0],n.nd('ShaderNodeOutputMaterial').inputs['Volume']);return m,k


def weather(parent):
    oldset=countobj();clouds,k=cloud_material('Layered cumulus over the rift',parent,False);mist,k2=cloud_material('Low rift atmosphere and slits',parent,True)
    g=Batch([clouds]);g.box((0,-750,128),(6400,7400,400.),0);g.build('Outer cloud deck / glancing sun');
    ga=Batch([mist]);ga.box((4.,90.,32.0),(650.,1060.,160.),0);ga.build('Rift haze and low clouds')
    # Irregular spotlight shafts come from genuine openings in the cloud canopy.
    lamps=[]
    for i,(lc,aim,power,c) in enumerate([((6.2,-48.5,18.5),(-16.5,-79.,-26.),108400.,.209),((14.,9.,24.),(-18.5,-34.,-33.),145000.,.237),((24.,98.,16.),(-19.,49.,-30.),184000.,.24),((-2.,169.,21.),(17.,102.,-36.),98000.,.225)]):
        d=bpy.data.lights.new('Cloud slot '+str(i),'SPOT');d.energy=power;d.color=(1.,.79,.56);d.spot_size=c;d.spot_blend=.69;d.shadow_soft_size=1.45
        o=link_obj(d.name,d);o.location=lc;o.rotation_euler=(Vector(aim)-Vector(lc)).to_track_quat('-Z','Y').to_euler();lamps.append((d,power))
    for j,y in enumerate((-107.,-21.,79.,176.,275.,382.)):
        p=(19. if j%2 else -15.,y,27.+(j%3)*7.);a=area('Wide cloud skylight '+str(j),p,(0.,y+8,-29.),(.64,.76,1.) if j%2 else (1.,.82,.66),64000.,101.)
        lamps.append((a.data,64000.))
    day=sun('Canyon low sun',(.56,.29,.73),(1.,.87,.734),4.18,.036)
    bounce=sun('Cool upper atmosphere',(-.34,-.25,.91),(.52,.69,1.),.64,.55)
    wrap(oldset,parent)
    return lamps,day,bounce,k,k2,clouds.node_tree.nodes['Orbital fringe visibility'].outputs[0],mist.node_tree.nodes['Ascent bank edge softness'].outputs[0]


def build(parent):
    structures(parent);lights,day,bounce,k,k2,feather,exit_gate=weather(parent)
    def tick(t,unit,enable):
        scale=CU/unit
        for h,P in lights:h.energy=P*scale*scale if enable else 0.
        day.data.energy=4.18 if enable else 0.;bounce.data.energy=.94 if enable else 0.
        feather.default_value=sm(23.0,23.51,t)*(1.-sm(26.09,26.95,t))
        # The high scattered sky takes over once there is no visible city below.
        # Reduce both local volume densities before the camera reaches their bounds.
        takeoff=sm(48.89,49.77,t)*(1.-sm(51.68,52.10,t))
        clear_mist=sm(48.88,49.67,t)*(1.-sm(51.68,52.10,t))
        exit_gate.default_value=clear_mist
        interior=sm(27.16,31.45,t)*(1.-sm(49.05,50.56,t))
        k.default_value=(sm(20.95,24.21,t)*(1.-.94*interior)*(1.-takeoff)/scale) if enable else 0.
        k2.default_value=((1.-clear_mist)/scale) if enable else 0.
    return tick
