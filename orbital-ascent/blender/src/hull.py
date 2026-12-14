"""The Sill freighter, and its engraved fastener and armoured service cassette."""
from craft import *
from flight import SCREW
import ship2


def hardware_surface(name,base,alt,metallic,rough,brushed=False):
    m,p=mat(name,base,metallic,rough);n=Nodes(m.node_tree)
    tc=n.nd('ShaderNodeTexCoord').outputs['Object']; fine=n.noise(tc,1180,2.5,.66,.19)
    stains=n.noise(tc,19,4,.69,.34)
    coords=n.vec('MULTIPLY',tc,((96,1.3,2.2) if not brushed else (20.,306.,3.2)))
    sr=n.noise(coords,109.,2.2,.63,.20);sc=maps(n,sr,.602,.761)
    if brushed:
        dx,dy,_=n.separate(tc)
        rad=pw(n,add(n,mul(n,dx,dx),mul(n,dy,dy)),.5)
        dr=n.op('SINE',add(n,mul(n,rad,29070),mul(n,fine,4.4)))
    else: dr=n.noise(tc,9100,1.,.57)
    grit=maps(n,n.noise(tc,1880,2.4,.68),.621,.79)
    n.use(n.ramp(add(n,stains,mul(n,sc,.24),mul(n,grit,.24)),[(.19,base),(.91,alt)]),p.inputs['Base Color'])
    n.use(n.map(add(n,fine,mul(n,grit,.31),mul(n,sc,-.39)),.16,.89,rough-.085,rough+.17),p.inputs['Roughness'])
    n.bump(add(n,mul(n,fine,.36),mul(n,stains,.09),mul(n,sc,-.87),mul(n,grit,.41),mul(n,dr,.16)),p,.43,.00090 if not brushed else .00019)
    p.inputs['Anisotropic'].default_value=.28 if not brushed else .49
    t=n.nd('ShaderNodeTangent'); t.axis='Z';n.use(t.outputs[0],p.inputs['Tangent']);return m


def ring_of_revolution(b,rings,matids,n=160):
    v=[]
    for rad,z in rings:
        for i in range(n):
            a=i/n*TAU;r=rad(a) if callable(rad) else rad;v.append((r*np.cos(a),r*np.sin(a),z))
    faces=[];idx=[]
    for j,mi in enumerate(matids):
        for i in range(n):
            a=j*n+i;c=j*n+(i+1)%n;faces.append((a,c,c+n,a+n));idx.append(mi)
    b.add(v,faces,idx)


def engrave_part(o,cutter):
    bpy.context.view_layer.objects.active=o;m=o.modifiers.new('CNC tool path','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
    try: bpy.ops.object.modifier_apply(modifier=m.name)
    finally: bpy.data.objects.remove(cutter,do_unlink=True)

def slot_seven(b,cx,cy,z,s,mi):
    outline=[(-.52,.61),(.52,.61),(.52,.35),(-.09,-.62),(-.46,-.62),(.141,.34),(-.52,.34)]
    vs=[(cx+x*s,cy+y*s,z+k) for k in [-.0022,.002] for x,y in outline]; l=len(outline)
    return b.add(vs,[tuple(range(l)),tuple(range(2*l-1,l-1,-1))]+[(i,i+l,(i+1)%l+l,(i+1)%l) for i in range(l)],mi)


def macro(parent):
    origin=root('Cassette A-17 | real etched number');origin.parent=parent;origin.location=SCREW
    paint=hardware_surface('Ceramic armour • blast abrasion and oxide pits',(.102,.125,.130),(.45,.472,.455),.54,.38)
    zinc=hardware_surface('Fastener • nickel cobalt with lathe marks',(.17,.188,.195),(.55,.596,.592),.79,.235,True)
    body=hardware_surface('Dull vat gasket and cup',(.019,.025,.027),(.12,.15,.158),.71,.39,True)
    oxide=metal('Oxide wash under scratches',(.12,.104,.083),(.31,.269,.20),.78,.38,75.,650.,.0007)
    white=metal('Worn grey field-mark paint',(.26,.275,.242),(.50,.51,.44),.22,.48,122.,1400.,.00031)
    cyan=emission('A-17 live cyan capillary',(.21,.72,1.),1.55)[0]
    amber=emission('A-17 signal amber', (1.,.475,.115),3.2)[0]
    deep=mat('Dry phosphate, inside engraving',(.019,.026,.029),.7,.49)[0]
    mats=[paint,zinc,body,oxide,white,cyan,amber,deep]
    # Main panel interrupted by milled seams and stacked shock pads.
    b=Batch(mats);v=np.eye(3);c=np.array((.029,.16,-.096))
    facet_box(b,c,v,(.71,1.44,.057),0,2,.048)
    facet_box(b,(.028,.158,-.073),v,(.67,1.362,.034),0,2,.040)
    for x in [-.26,.31]:
        facet_box(b,(x,.175,-.055),v,(.049,1.20,.017),2,1,.018)
        for y in [-.36,.07,.26,.72]:facet_box(b,(x,y,-.045),v,(.073,.116,.018),0,2,.014)
    for y in [-.49,.84]:
        facet_box(b,(.027,y,-.051),v,(.538,.049,.042),0,2,.012)
        facet_box(b,(.027,y,-.027),v,(.43,.012,.010),1,2,.004)
    for x in [0.,.11,.193]:
        facet_box(b,(x,-.252,-.052),v,(.070,.359,.016),2,1,.020)
        for j in range(8):b.box((x,-.386+j*.035,-.042),(.055,.011,.009),1 if j%3 else 2,.004)
    for x in [.132,.194]:
        facet_box(b,(x,.10,-.048),v,(.034,.081,.013),2,1,.009)
        for j in range(3):b.box((x,.080+.021*j,-.039),(.015,.008,.005),4 if j==1 else 0,.002)
    for y in [.243,.291,.341]:
        facet_box(b,(-.108,y,-.047),v,(.210,.029,.017),2,1,.010)
        b.box((-.121,y-.003,-.036),(.148,.010,.004),5 if y<.3 else 6,.003)
    facet_box(b,(-.136,-.075,-.048),v,(.167,.106,.018),2,1,.013)
    for j in range(5):
        a=.020*j-.046;b.box((-.141+a,-.073,-.036),(.009,.017,.006),6 if j==3 else 2,.003)
    mobj=b.build('Exterior TiC service plate and indicators');mobj.parent=origin
    ret=Batch(mats);ret.add([(-.110,-.077,-.035),(.104,-.077,-.035),(.11,.066,-.035),(-.11,.066,-.035)],[(0,1,2,3)],2) if False else None
    ring_of_revolution(ret,[(.001,-.057),(.059,-.053),(.061,-.049),(.061,-.035),(.057,-.022),(.054,-.017),(.046,-.017),(.042,-.023),(.041,-.038),(.001,-.038)],[2,2,2,0,1,3,2,7,7])
    q=ret.build('Compression collar • dark gasket • seating cup');q.parent=origin
    # Turned cap with a genuine recessed six-lobe drive and three depth levels.
    h=Batch(mats); lobe=lambda a:.0119+.0030*math.cos(a*6)+.00045*math.cos(a*12)
    lobe2=lambda a:lobe(a)*1.10
    ring_of_revolution(h,[(.0001,-.030),(.0418,-.030),(.0432,-.023),(.0432,-.0063),(.0401,-.0014),(.0369,0.0),
       (.0341,0.),(.0333,-.00036),(.0326,0.),(lobe2,0.),(lobe,-.0012),(lobe,-.0067),(.0083,-.011),(.00012,-.012)],
       [2,2,1,1,1,1,3,1,1,0,2,1,7],n=144)
    # Fill the tiny last opening to make the cap watertight for Boolean machining.
    h.f.extend([tuple(range(143,-1,-1)),tuple(range(13*144,14*144))]); h.m.extend([2,7]); bolt=h.build('Serial 7777 | machined drive screw')
    c=Batch([deep]);inlay=Batch([deep]);s=.0081
    for i in range(4):
        x=(i-1.5)*.0091; y=-.0233+.00037*abs(i-1.5)
        slot_seven(c,x,y,.00021,s,0)
        v0=len(inlay.v); f0=len(inlay.f)
        slot_seven(inlay,x,y,-.00414,s*.997,0)
        # Follow cutter outline to line its recessed floor, at z=-.00194.
        inlay.v[v0:]=[(a,b,d+.000205) for a,b,d in inlay.v[v0:]]
    tool=c.build('Laser cutting paths');engrave_part(bolt,tool);bolt.parent=origin
    inlay.build('Oxide of the laser-cut serial').parent=origin
    # Calibrated metal flecks and fibres occupy different focal planes.
    rng=np.random.default_rng(7777); d=Batch(mats);gr_sc=[];rast=[]
    for j in range(2300):
        a=float(rng.uniform(0,TAU)); rr=float(rng.uniform(.014,.16))
        x,y=rr*math.cos(a),rr*math.sin(a);p=np.array((x,y,(-.00015 if rr<.039 else (-.018 if rr<.062 else -.055))))
        if rr<.038 and (abs(x)<.022 and -.031<y<-.016):continue
        sc=float(np.clip(rng.lognormal(-8.58,.68),.00004,.00137));e=np.array((sc,sc,.40*sc))
        p+=np.r_[rng.normal(0.,sc*.08,2),rng.uniform(-.13,1.1)*sc]
        d.add(np.array(((1,0,0),(0,1,0),(-1,-.28,0),(0,0,1.2),(0,0,-.28)))*e+p,
          [(0,1,3),(1,2,3),(2,0,3),(1,0,4),(2,1,4),(0,2,4)],3 if rng.random()<.67 else 4)
    d.build('Seed 7777 | dust grit').parent=origin
    for j in range(79):
        a=float(rng.uniform(0,TAU));rr=float(rng.uniform(.025,.31));x,y=rr*math.cos(a),rr*math.sin(a)
        if abs(x)<.029 and -.033<y<-.013:continue
        if not (.027<rr<.037 or rr>.073):continue
        le=float(rng.uniform(.0011,.018))*(.41 if rr<.05 else 1.);dr=float(rng.uniform(-.51,.19)+.81*(j%4==0));
        z=.000022 if rr<.039 else -.05565
        p=np.array((x,y,z)); di=np.array((np.cos(dr),np.sin(dr),0.));norm=np.cross(di,(0,0,1.))
        pts=[p+di*(le*t)+norm*(le*.072)*np.sin(t*2.1+1) for t in np.linspace(0,1,6)]
        gr_sc.append(pts);rast.append(np.asarray((.06,.56,1.,.75,.39,.02))*float(rng.uniform(.20,1.6)))
    curve('Chipped, tapered directional abrasion',gr_sc,.00022,oxide,origin,radii=rast)
    scar=metal('Worn exposed alloy under long scoring',(.080,.109,.118),(.53,.58,.59),.89,.298,121.,1050.,.00018)
    sps=[];srad=[]
    for i,(sx,sy,dx,dy,arc) in enumerate([(-.026,-.010,-.007,.033,.005),(.031,-.013,.001,.027,-.0014),(.024,.004,-.005,.022,.0027),(-.026,.021,.021,.012,.003)]):
        t=np.linspace(0.,1.,17)
        for z0 in range(3 if i==0 else 2):
            x=sx+dx*t+np.sin(t*3.82+.4)*arc+z0*.00052
            y=sy+dy*t+np.sin(t*5+.6)*arc*.50
            vals=[(xa,ya,.000035 if xa*xa+ya*ya<.0330**2 else -.0035) for xa,ya in zip(x,y)]
            sps.append(vals);srad.append((.03+.97*np.sin(t*np.pi)**.81)*(.54 if z0 else 1.))
    curve('Four long nicks and their scored edges',sps,.000135,scar,origin,radii=srad)
    # Repeating index paint leaves the serial as the only legible text in macro.
    bb=Batch(mats)
    for i in range(23):
        a=math.radians(-30+i*9.2);s0=.070 if i%3 else .067;r0=np.array((np.cos(a),np.sin(a),0.));tan=np.cross((0,0,1),r0)
        facet_box(bb,r0*s0+(0,0,-.0555),(r0,tan,(0,0,1)),(.007 if i%3 else .012,.00155,.0012),4,bevel=.0003)
    bb.build('Worn polar service marks').parent=origin
    text('Cassette stencil','A–17  /  PRESSURE SERVICE',.0263,white,origin,(-.19,.452,-.055),align='LEFT',spacing=1.11)
    text('Stencilled operation number','07',.101,white,origin,(-.107,.555,-.054),spacing=.96)
    return origin


def build(parent):
    old=countobj();m=ship2.mats(); bodies=[Batch(m) for _ in range(4)];skin,hard,detail,marks=bodies
    for k in (0,1):
        h=ship2.Spindle(k); ship2.body(h,m,skin,hard,detail,marks);ship2.module(hard,skin,detail,h)
    ship2.spans(m,hard,skin,detail,marks)
    for name,b in zip(['SILL • porcelain titanium segmented armor','SILL • pipes and exposed load chassis',
                       'SILL • thermal exhaust and position lamps','SILL • cargo registration stencil'],bodies):b.build(name)
    # Tie material noise to the object's original metres across world-scale rebases.
    for q in m:
        nt=q.node_tree
        g=nt.nodes.get('Geometry')
        if g:
            tex=nt.nodes.new('ShaderNodeTexCoord')
            for l in list(g.outputs['Position'].links):
                dest=l.to_socket;nt.links.remove(l);nt.links.new(tex.outputs['Object'],dest)
    wrap(old,parent)
    macro(parent)
