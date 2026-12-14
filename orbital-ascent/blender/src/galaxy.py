"""The galactic finale. A real participating medium with spiral dust, plus stellar geometry."""
from craft import *


def galactic_coordinates(n,p):
    x,y,z=n.separate(p)
    rnd=n.nd('ShaderNodeTexNoise'); rnd.inputs['Scale'].default_value=7.15;rnd.inputs['Detail'].default_value=3.3;rnd.inputs['Roughness'].default_value=.651;n.use(p,rnd.inputs['Vector'])
    xy=n.vec('ADD',p,n.vec('SCALE',n.vec('SUBTRACT',rnd.outputs['Color'],(.5,.5,.5)),.091)); tx,ty,tz=n.separate(xy)
    r=length(n,combine(n,tx,ty,0.));zh=absn(n,z)
    th=n.op('ARCTAN2',ty,tx);logr=n.op('LOGARITHM',add(n,r,.075),math.e)
    q=add(n,th,mul(n,logr,-2.95),mul(n,rnd.outputs['Fac'],.83),.30)
    turbulence=rnd.outputs['Fac']
    return x,y,z,zh,r,q,xy,turbulence


def nebula(parent):
    m,n,e=emission('Galactic disk • emission and dust transport',(0,0,0));n.ns.clear()
    p=n.nd('ShaderNodeTexCoord').outputs['Object'];x,y,z,h,R,Q,xy,T=galactic_coordinates(n,p)
    w=maps(n,R,1.23,.84); radial=mul(n,w,expn(n,mul(n,-2.32,R)))
    F=n.noise(xy,21.3,4.9,.675,.4); small=n.noise(n.vec('ADD',xy,n.vec('SCALE',(0.35,-.7,.4),mul(n,F,.036))),87.,3.6,.63,.21)
    soft=n.noise(xy,32.0,3.,.69,.42)
    cen=mul(n,add(n,n.op('COSINE',mul(n,Q,2.0)),-1.),5.9); main=expn(n,cen)
    fine=n.op('COSINE',add(n,mul(n,Q,2.),.53,mul(n,soft,.44))); lane=expn(n,mul(n,sub(n,fine,1.),10.4))
    q3=add(n,mul(n,Q,2.),-1.11,mul(n,T,.64),mul(n,R,-2.42)); side=mul(n,expn(n,mul(n,sub(n,n.op('COSINE',q3),1.),5.8)),.34)
    ra=mul(n,radial,expn(n,mul(n,-36.,h)),add(n,.044,main,side)); strong=maps(n,F,.27,.75)
    veins=maps(n,add(n,mul(n,small,.54),mul(n,F,.46)),.29,.79)
    stars=mul(n,ra,add(n,.14,mul(n,strong,1.95),mul(n,pw(n,veins,2.76),6.6)),11.7)
    temp=add(n,mul(n,T,.64),mul(n,F,.36)); tint=n.ramp(temp,[(.18,(.21,.36,.68)),(.83,(.57,.378,.232)),(.52,(.385,.535,.77)),(.66,(.51,.511,.518))]);
    disk=n.vec('SCALE',tint,stars)
    ang=-.34
    ba=add(n,mul(n,x,math.cos(ang)),mul(n,y,math.sin(ang))); bb=add(n,mul(n,x,-math.sin(ang)),mul(n,y,math.cos(ang)))
    rc=length(n,combine(n,mul(n,ba,.719),mul(n,bb,1.263),mul(n,z,2.61)))
    center=mul(n,expn(n,mul(n,rc,-17.8)),add(n,.76,mul(n,F,.48)),23.0)
    core=n.vec('SCALE',(1.,.707,.435),center)
    rose=mul(n,pw(n,maps(n,F,.539,.831),1.43),pw(n,veins,2.7),ra,11.8);
    neb=n.vec('SCALE',(.87,.235,.385),rose)
    sky=n.vec('SCALE',(.14,.25,.47),mul(n,expn(n,mul(n,-13.8,h)),radial,add(n,.17,mul(n,F,.38)),2.40))
    emit=n.vec('ADD',n.vec('ADD',disk,core),n.vec('ADD',neb,sky))
    dust=mul(n,radial,expn(n,mul(n,-62.,h)),add(n,mul(n,lane,add(n,18.5,mul(n,pw(n,veins,1.48),229.5))),
                mul(n,expn(n,mul(n,sub(n,n.op('COSINE',add(n,mul(n,Q,2.),.78,mul(n,T,1.44))),1.),35.3)),strong,34.5),mul(n,pw(n,small,3.),13.5)))
    density=n.nd('ShaderNodeVolumeAbsorption');density.inputs['Color'].default_value=(.23,.14,.098,1.);d0=knob(m.node_tree,'Dust optical coefficient',1.);n.use(mul(n,d0,dust),density.inputs['Density'])
    rad=n.nd('ShaderNodeVolumePrincipled');rad.inputs['Density'].default_value=0.;rad.inputs['Blackbody Intensity'].default_value=0.;
    brightness=knob(m.node_tree,'Stellar integration',1.);n.use(emit,rad.inputs['Emission Color']);n.use(brightness,rad.inputs['Emission Strength'])
    blend=n.nd('ShaderNodeAddShader');n.use(rad.outputs['Volume'],blend.inputs[0]);n.use(density.outputs[0],blend.inputs[1]);n.use(blend.outputs[0],n.nd('ShaderNodeOutputMaterial').inputs['Volume']);
    if hasattr(m.cycles,'volume_sampling'):
        m.cycles.volume_sampling='DISTANCE';m.cycles.volume_interpolation='LINEAR';m.cycles.volume_step_rate=1.0
    b=Batch([m]);b.box((0.,0.,0.),(2.47,2.47,.318),0);g=b.build('Interarm volume / warm stellar bulge and cold spiral dust');g.parent=parent;g.visible_diffuse=False;g.visible_glossy=False;g.visible_shadow=False
    return g,brightness,d0


def stellar_geometry(parent):
    mats=[];gains=[]
    for i,(col,l) in enumerate([((.6,.702,.9),1.12),((.775,.852,.965),2.28),((.39,.55,.94),.61),
                                ((.99,.77,.50),1.15),((.79,.554,.32),1.1),((.94,.645,.695),.89),((.47,.66,1.),3.0),((1.,.837,.65),4.0)]):
        m,n,e=emission(f'Galactic stellar population {i}',col,l);k=knob(m.node_tree,'Optical weight',l);n.use(k,e.inputs[1]);mats.append(m);gains.append((k,l))
    rng=np.random.default_rng(19747777);b=Batch(mats)
    for j in range(35788):
        red=j%11 in [0,3]; diff=(j%21 in [2,3,4]);core=(j%10 in [4,5,6]);
        if core:
            p=rng.normal(size=3)*np.array((.158,.135,.022));r=np.linalg.norm(p[:2]);
        else:
            r=rng.beta(1.66,2.35)*1.185+.046
            q1=.5*np.pi*(2*(j%2))-.32+2.95*np.log(r+.075)+rng.normal(0,.161 if not diff else .42)+(1.12 if j%9 in [0,1] else 0.)
            p=np.array((r*np.cos(q1),r*np.sin(q1),rng.normal(0,.0165+.013*r)))
        if r>1.18:continue
        z=float(np.clip(rng.lognormal(-8.25,.66),.000034,.00145)); bright=j%373 in [2,17,23];
        z*=1.64 if bright else 1.;yy=z*rng.uniform(.79,1.20);k0=(4 if red else ((1 if j%7==0 else 3) if core else j%3)); k0=(7 if core else 6) if bright else k0
        b.add(p+np.array([(-z,0,0),(0,yy,0),(z,0,0),(0,-yy,0),(0,0,.66*z),(0,0,-.66*z)]),
          [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],k0)
    geo_only(b.build('Individual stellar populations in three dimensions')).parent=parent
    return gains


def build(parent):
    v,eg,dust=nebula(parent);stars=stellar_geometry(parent)
    def motion(t,unit):
        fade=sm(142.12,153.50,t); support=sm(152.5,164,t)
        eg.default_value=fade*(.92+.34*support)
        dust.default_value=fade*(1.17+.65*support)*unit/500.
        eg.default_value*=unit/500.
        for k,l in stars:k.default_value=l*(.22+.78*sm(145.5,156.8,t))*fade
    return motion
