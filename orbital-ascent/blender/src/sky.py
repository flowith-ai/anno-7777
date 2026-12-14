"""Directional stellar field and galactic dust. No catalogue or image is a shader input."""
from craft import *


def build(s):
    w=bpy.data.worlds.new('Celestial sphere / dynamic optical exposure'); w.use_nodes=True;s.world=w
    n=Nodes(w.node_tree);n.ns.clear();local=normal(n,n.nd('ShaderNodeTexCoord').outputs['Normal']);
    rf=n.nd('ShaderNodeVectorRotate');rf.rotation_type='EULER_XYZ';n.use(local,rf.inputs['Vector']);axis=rf.inputs['Rotation'];co=rf.outputs[0]
    # A thin, irregular band of unresolved stars with a bifurcated foreground dust lane.
    gl=unit(np.array((.25,.83,.501))); x=n.vec('DOT_PRODUCT',co,gl)
    a=n.noise(n.vec('MULTIPLY',co,(2.4,3.7,1.88)),5.4,4.3,.69,.58); b=n.noise(co,29.2,5.5,.67,.41)
    c=n.noise(co,74.4,4.2,.65,.32);d=n.noise(co,186.0,3.3,.71,.36)
    t0=add(n,x,mul(n,sub(n,a,.5),.092));band=expn(n,mul(n,-16.7,absn(n,t0)));thick=expn(n,mul(n,-7.4,absn(n,t0)))
    slot=add(n,t0,mul(n,sub(n,b,.5),.084)); lane=mul(n,expn(n,mul(n,-52.,absn(n,slot))),maps(n,add(n,mul(n,b,.32),mul(n,c,.48),mul(n,d,.2)),.30,.58))
    slot2=add(n,t0,mul(n,sub(n,a,.40),.126),.032)
    lane2=mul(n,expn(n,mul(n,-101.,absn(n,slot2))),maps(n,add(n,mul(n,c,.58),mul(n,b,.42)),.376,.696))
    extinction=inv(n,mul(n,.91,n.op('MAXIMUM',lane,mul(n,lane2,.82))))
    lum=mul(n,add(n,mul(n,band,add(n,.13,mul(n,c,1.33))),mul(n,thick,.092)),add(n,.16,mul(n,maps(n,a,.24,.73),.81)),extinction,.059)
    milk=n.vec('SCALE',n.ramp(b,[(.10,(.34,.40,.55)),(.91,(.99,.78,.57)),(.52,(.511,.55,.62))]),lum)
    lift=n.vec('SCALE',(.58,.64,.74),add(n,.00037,mul(n,.0015,thick)))
    def stars(offset,f,amplitude,r0,r1,exponent,extra=0.):
        p=n.vec('ADD',co,offset);D=cell(n,p,f);h=cell(n,p,f,output='Color');h0,h1,h2=n.separate(h)
        pen=maps(n,D,r1,r0); core=mul(n,pen,pen); halo=mul(n,pw(n,maps(n,D,r1*1.77,r0),5.1),extra)
        tone=n.ramp(h1,[(0.,(.63,.78,1.)),(1.,(1.,.69,.43)),(.35,(.87,.92,1.)),(.66,(1.,.94,.78))]);
        light=add(n,mul(n,amplitude,pw(n,h0,exponent)),.025)
        return n.vec('SCALE',tone,mul(n,add(n,core,halo),light,add(n,.74,mul(n,band,.40))))
    layer1=stars((3.56,-.41,2.08),99.,5.8,.013,.058,14.9,.13)
    layer2=stars((-.21,1.43,-2.72),53.,8.75,.014,.046,18.6,.25)
    layer3=stars((1.10,-.60,.47),20.3,18.0,.007,.027,23.,.23)
    layer4=stars((-.14,-.49,5.59),164.,.57,.038,.104,5.4,.0)
    space=n.vec('ADD',n.vec('ADD',milk,lift),n.vec('ADD',n.vec('ADD',layer1,layer2),n.vec('ADD',layer3,layer4)))
    star_gain=knob(w.node_tree,'Metered stellar exposure',.83);space=n.vec('SCALE',space,star_gain)
    airn=knob(w.node_tree,'Daylight chart mix',0.)
    z=n.separate(co)[2];h=n.map(absn(n,z),.02,.96,0.,1.);dawn=n.ramp(h,[(0.,(.61,.47,.35)),(1.,(.085,.201,.395)),(.34,(.31,.39,.48)),(.67,(.19,.29,.44))]);
    cloud=n.noise(n.vec('MULTIPLY',co,(1.45,1.15,4.25)),7.6,5.3,.69,.54)
    whiten=n.ramp(cloud,[(.12,(.21,.29,.43)),(.85,(.82,.77,.67)),(.54,(.43,.48,.56))]); ca=n.nd('ShaderNodeMixRGB');n.use(mul(n,maps(n,cloud,.45,.70),.83),ca.inputs[0]);n.use(dawn,ca.inputs[1]);n.use(whiten,ca.inputs[2]);
    ray_color=n.nd('ShaderNodeMixRGB');n.use(airn,ray_color.inputs[0]);n.use(space,ray_color.inputs[1]);n.use(ca.outputs[0],ray_color.inputs[2]);
    cb=n.nd('ShaderNodeBackground');n.use(ray_color.outputs[0],cb.inputs['Color']);
    kin=knob(w.node_tree,'Reflected fill',.59); bk=n.nd('ShaderNodeBackground');n.use(kin,bk.inputs[1]);
    gradient=n.ramp(maps(n,n.vec('DOT_PRODUCT',co,(.35,-.4,.845)),-.74,.87),[(0.,(.028,.044,.073)),(1.,(.180,.224,.273)),(.51,(.079,.105,.14))]);n.use(gradient,bk.inputs[0]);
    path=n.nd('ShaderNodeLightPath');m=n.nd('ShaderNodeMixShader');n.use(path.outputs['Is Camera Ray'],m.inputs[0]);n.use(bk.outputs[0],m.inputs[1]);n.use(cb.outputs[0],m.inputs[2]);n.use(m.outputs[0],n.nd('ShaderNodeOutputWorld').inputs['Surface']);
    return kin,star_gain,airn,axis
