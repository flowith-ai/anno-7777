"""Quiet titles in the final negative space, using Blender vector contours."""
from craft import *

def build(camera, width, height):
    def letter_mat(name,c):
        m,n,e=emission(name,c,1.);t=n.nd('ShaderNodeBsdfTransparent');out=next(q for q in n.ns if q.type=='OUTPUT_MATERIAL');k=knob(m.node_tree,'Optical title gain',0.);p=n.nd('ShaderNodeMixShader');n.use(k,p.inputs[0]);n.use(t.outputs[0],p.inputs[1]);n.use(e.outputs[0],p.inputs[2]);n.use(p.outputs[0],out.inputs['Surface']);return m,k
    f=font(BASE/'fonts'/'DejaVuSans-subset.ttf');zh=font(BASE/'fonts'/'NotoSansSC-subset.otf')
    a,aa=letter_mat('Title • clear silver',(.73,.782,.82));c,cc=letter_mat('Title • brushed silver secondary',(.59,.66,.71));d,dd=letter_mat('Title • thin amber separator',(.58,.39,.22));
    body=root('Title package anchored to the optical axis');body.parent=camera
    m=text('English optical lettering','ANNO 7777',1.,a,body,(0.,0.,0.),spacing=1.,fontobj=f)
    ss=text('Bilingual separator','/',1.,d,body,(0.,0.,0.),fontobj=f)
    sub=text('银河帝国','银河帝国',1.,c,body,(0.,0.,0.),spacing=1.,fontobj=zh)
    bpy.context.view_layer.update(); logos=[]
    for o,target,y in [(m,.360,-.238),(ss,.0079,-.284),(sub,.110,-.328)]:
        # Fixed projected widths. Fonts are vector glyphs with manually controlled tracking.
        o.data.space_character=1.34 if o==m else (1.51 if o==sub else 1.)
        bpy.context.view_layer.update(); dim=o.dimensions.x
        o.scale=(target/dim,)*3;o.location=(0.,y*height/width,0.)
        geo_only(o);logos.append(o)
    # A fine rule on each side of the slash anchors the two centred baselines.
    lines=Batch([d]);y=-.284*height/width
    for s in [-1,1]:
        x0,x1=sorted([s*.017,s*.057]);lines.add([(x0,y-.00015,0),(x1,y-.00015,0),(x1,y+.00015,0),(x0,y+.00015,0)],[(0,1,2,3)],0)
    lo=geo_only(lines.build('Hairline on either side of the slash'));lo.parent=body;logos.append(lo)
    def tick(t,lens,depth):
        vis=t>=168.8
        for o in logos:
            if o.hide_render==vis:o.hide_render=not vis
        if vis:
            body.location.z=-depth;body.scale=(depth*36./lens,)*3
            aa.default_value=sm(169.64,171.36,t)
            cc.default_value=sm(170.46,172.43,t)
            dd.default_value=sm(170.46,171.93,t)*.84
    return tick
