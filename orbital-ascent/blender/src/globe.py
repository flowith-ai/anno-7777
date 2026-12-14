"""An ecumenopolis: curved, topographic districts and a causal night-light front."""
from craft import *
from flight import SUN

# Direction to the illuminated limb. Separate from the broad hull bounce.
STARWARD=unit(np.array((-.84,.42,-.345)))
IGN=unit(np.array((-.06,-.29,.955)))

def shade(n,q):
    return n.vec('DOT_PRODUCT',normal(n,q),STARWARD)

def base(parent):
    m,n,e=emission('Ecumenopolis // lithosphere and power grid',(.11,.1,.1)); p=normal(n,n.nd('ShaderNodeTexCoord').outputs['Object']);
    qi=n.nd('ShaderNodeTexNoise');n.use(p,qi.inputs['Vector']);qi.inputs['Scale'].default_value=6.7;qi.inputs['Detail'].default_value=3.;qi.inputs['Roughness'].default_value=.65
    x=n.vec('ADD',p,n.vec('SCALE',n.vec('SUBTRACT',qi.outputs['Color'],(.5,.5,.5)),.158))
    landmass=n.noise(x,2.65,5.7,.64,.33)
    coast=maps(n,landmass,.436,.51); wet=n.noise(p,24.1,5.3,.74,.28);grain=n.noise(x,184.,3.6,.677)
    vein=n.noise(n.vec('MULTIPLY',x,(.71,1.34,2.05)),57.,4.,.63,.31)
    rock=n.ramp(add(n,mul(n,wet,.56),mul(n,grain,.24),mul(n,vein,.20)),[(.24,(.047,.055,.059)),(.78,(.230,.213,.177)),(.46,(.105,.128,.129)),(.59,(.154,.171,.160))])
    ocean=n.ramp(wet,[(.21,(.012,.020,.033)),(.83,(.029,.073,.087))]); geom=n.nd('ShaderNodeNewGeometry')
    mixr=n.nd('ShaderNodeMixRGB');n.use(coast,mixr.inputs[0]);n.use(ocean,mixr.inputs[1]);n.use(rock,mixr.inputs[2]);tone=mixr.outputs[0]
    daylight=shade(n,p); limb_fill=knob(m.node_tree,'Terminator air and city reflection',0.); n0=add(n,n.map(daylight,-.073,1.,.034,1.64),mul(n,limb_fill,.151,maps(n,dot_cap(n,p),-.39,.82)))
    tone=n.vec('SCALE',tone,n0)
    # Clouds obscure lights, but the ground below still casts a faint, local response through thin haze.
    cloud=cloudfield(n,p)
    cloudshadow=mul(n,maps(n,cloud,.54,.76),.65)
    tone=n.vec('SCALE',tone,inv(n,cloudshadow))
    deform=n.vec('ADD',p,n.vec('SCALE',n.vec('SUBTRACT',qi.outputs['Color'],(.5,.5,.5)),.069))
    # Substrate transport corridors between civic reservoirs; fine routes are separate from district positions.
    dma=maps(n,n.noise(x,9.6,4.7,.69,.28),.36,.69); local=maps(n,n.noise(deform,34.9,3.8,.72),.43,.72)
    urb=mul(n,add(n,.23,mul(n,dma,.77)),add(n,.16,mul(n,coast,.84)))
    Q=n.vec('MULTIPLY',deform,(1.05,1.07,.78)); dis0=cell(n,Q,23.6,'DISTANCE_TO_EDGE');dis1=cell(n,x,91.5,'DISTANCE_TO_EDGE');dis2=cell(n,Q,225.0,'DISTANCE_TO_EDGE')
    main=mul(n,inv(n,maps(n,dis0,.007,.041)),.51,maps(n,n.noise(p,48.5,3.5,.649),.343,.57))
    mids=mul(n,inv(n,maps(n,dis1,.012,.063)),.33,local)
    # Rectilinear stamps, warped into each district; no UV seam around the world.
    X,Y,Z=n.separate(deform)
    gridx=absn(n,sub(n,n.op('FRACT',mul(n,add(n,X,mul(n,Y,.43),mul(n,Z,.33)),542.)),.5))
    gridy=absn(n,sub(n,n.op('FRACT',mul(n,add(n,Y,mul(n,X,-.51),mul(n,Z,.14)),644.)),.5))
    blocks=n.op('MAXIMUM',inv(n,maps(n,gridx,.052,.22)),inv(n,maps(n,gridy,.061,.24)))
    fine=mul(n,inv(n,maps(n,dis2,.006,.062)),.21,local,blocks)
    speck=mul(n,maps(n,n.noise(deform,194.,2.6,.65),.51,.72),maps(n,n.noise(p,593.,2.,.70),.39,.74),.58,add(n,.11,mul(n,blocks,.89)))
    hubspots=mul(n,maps(n,cell(n,deform,103.),.27,.010),maps(n,n.noise(x,55.7,3.,.65),.39,.67),1.59)
    hubs=add(n,main,mids,fine,speck,hubspots,mul(n,local,.025))
    cov=mul(n,urb,hubs,add(n,.23,mul(n,dma,.77)),n.map(daylight,-.08,.32,1.,.027))
    clock=knob(m.node_tree,'map extent',-.10); inputflash=knob(m.node_tree,'seed impact',0.)
    dist=length(n,n.vec('SUBTRACT',p,IGN)); rid=add(n,dist,mul(n,local,.062),mul(n,wet,.064))
    lead=sub(n,clock,rid)
    fire=maps(n,lead,-.03,.085); moving=mul(n,maps(n,lead,-.07,-.022),inv(n,maps(n,lead,.012,.032)))
    lightOn=add(n,.0032,fire,mul(n,moving,1.6)); color=n.ramp(wet,[(.14,(.79,.275,.052)),(.95,(1.,.75,.421)),(.55,(1.,.533,.226))])
    coal=n.vec('SCALE',color,mul(n,cov,lightOn,2.95,inv(n,mul(n,.80,cloudshadow))))
    sparse=mul(n,inv(n,maps(n,hubspots,.39,.71)),maps(n,n.noise(p,87.,2.,.59),.61,.78),cov,lightOn,.87)
    c2=n.vec('SCALE',(.17,.50,.73),sparse)
    strike=mul(n,inputflash,expn(n,mul(n,-2200.,dist,dist)),6.1)
    c3=n.vec('SCALE',(1.,.60,.29),strike)
    both=n.vec('ADD',n.vec('ADD',tone,coal),n.vec('ADD',c2,c3));n.use(both,e.inputs[0]);
    o=uv_sphere('City world • raised continental basins',1.,m,parent,192,96);o.visible_diffuse=False
    return clock,inputflash,limb_fill


def dot_cap(n,p):
    from flight import AZ
    return n.vec('DOT_PRODUCT',p,AZ)


def cloudfield(n,p):
    pp=n.vec('MULTIPLY',p,(1.2,1.15,2.95));q=n.nd('ShaderNodeTexNoise');n.use(pp,q.inputs['Vector']);q.inputs['Scale'].default_value=7.72;q.inputs['Detail'].default_value=4.4;q.inputs['Roughness'].default_value=.64
    q1=n.vec('ADD',p,n.vec('SCALE',n.vec('SUBTRACT',q.outputs['Color'],(.5,.5,.5)),.105))
    large=n.noise(q1,18.3,4.8,.7,.14); small=n.noise(q1,80.5,5.,.72,.20)
    return add(n,mul(n,q.outputs['Fac'],.43),mul(n,large,.35),mul(n,small,.22))


def clouds(parent):
    m,n,e=emission('Advection decks • thin stratospheric clouds',(.1,.1,.1)); o0=next(q for q in n.ns if q.type=='OUTPUT_MATERIAL')
    p=normal(n,n.nd('ShaderNodeTexCoord').outputs['Object']); val=cloudfield(n,p); d=shade(n,p)
    day=n.map(d,-.10,1.,0.,1.0); stip=n.noise(p,172.,3.6,.68); daylight=n.ramp(day,[(0.,(.014,.022,.035)),(1.,(.70,.704,.655)),(.15,(.285,.244,.191)),(.55,(.489,.518,.547))]);
    light=knob(m.node_tree,'late city scatter',0.)
    ambient=n.vec('SCALE',(.078,.043,.022),mul(n,light,maps(n,n.noise(p,16.,5.,.63),.4,.726),n.map(d,-.1,.11,1.,0.)))
    n.use(n.vec('ADD',n.vec('SCALE',daylight,add(n,.61,mul(n,stip,.39))),ambient),e.inputs[0]);
    k=mul(n,maps(n,val,.482,.702),.82,inv(n,n.coord('Backfacing')))
    tv=n.nd('ShaderNodeBsdfTransparent');ms=n.nd('ShaderNodeMixShader');n.use(k,ms.inputs[0]);n.use(tv.outputs[0],ms.inputs[1]);n.use(e.outputs[0],ms.inputs[2]);n.use(ms.outputs[0],o0.inputs['Surface'])
    c=geo_only(uv_sphere('Cloud deck 14 km',1.0042,m,parent,192,96));return c,light


def atmosphere(parent):
    m,n,e=emission('Rayleigh / Mie extinction • actual outer limb',(.3,.6,1.)); out=next(q for q in n.ns if q.type=='OUTPUT_MATERIAL')
    p=normal(n,n.nd('ShaderNodeTexCoord').outputs['Object']); sun=shade(n,p);mu=absn(n,n.vec('DOT_PRODUCT',n.coord('Normal'),n.coord('Incoming')))
    edge=mul(n,maps(n,mu,.002,.105),expn(n,mul(n,-11.,mu)),1.3)
    inner=mul(n,maps(n,mu,.135,.229),expn(n,mul(n,-7.35,mu)),.56)
    tint=n.ramp(n.map(sun,-.26,.53,0.,1.),[(0.,(.064,.145,.283)),(1.,(.32,.62,1.)),(.35,(.54,.284,.167)),(.73,(.234,.437,.71))])
    s=mul(n,add(n,edge,inner),n.map(sun,-.35,.51,.074,5.9),inv(n,n.coord('Backfacing')))
    n.use(tint,e.inputs['Color']);n.use(s,e.inputs['Strength']); tr=n.nd('ShaderNodeBsdfTransparent');a=n.nd('ShaderNodeAddShader');n.use(tr.outputs[0],a.inputs[0]);n.use(e.outputs[0],a.inputs[1]);n.use(a.outputs[0],out.inputs['Surface'])
    geo_only(uv_sphere('Blue scattering shell',1.020,m,parent,192,96))


def build(parent):
    clock,flash,limb=base(parent);cloud,scatter=clouds(parent);atmosphere(parent)
    def motion(t,extra=0.):
        limb.default_value=extra
        # Extent is chord distance from the seed, reaching the antipode after it crosses the visible limb.
        p=max(0.,t-90.38); clock.default_value=-.063 if t<90.38 else -0.034+.161*p+.17*sm(96.97,99.40,t)
        flash.default_value=sm(90.18,90.55,t)*math.exp(-1.19*p)
        scatter.default_value=sm(91,100.8,t)*.63
        cloud.rotation_euler=(.0018*t,-.014,.00037*t)
    return motion
