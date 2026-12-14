"""Authored spacecraft classes and independent wings. Light-only distant geometry is an optical LOD."""
from craft import *
from flight import pose,CD,RD
from geo2 import loft

CLASS=['Sill resupply','Orison line carrier','Peregrine cutter','Bastion heavy escort','Tern survey craft','Vesper tender','Kestrel picket','Pylon ore hauler']

def factory():
    rng=np.random.default_rng(507711)
    mats=[metal('Fleet titanium • anodized satin',(.16,.194,.207),(.58,.594,.581),.49,.34,9.,229.,.002),
      metal('Fleet ceramic • chalk alloy',(.259,.285,.282),(.62,.65,.64),.36,.37,13.,323.,.00165),
      metal('Fleet dark alloy • machined',(.037,.049,.054),(.21,.235,.245),.78,.295,18.,361.,.00145),
      mat('Fleet raw gastight panels',(.20,.178,.144),.68,.41)[0],mat('Fleet reinforced dark glass',(.005,.016,.023),.27,.149)[0],
      mat('Fleet rust-orange deck codes',(.49,.19,.052),.32,.52)[0],
      emission('Fleet hot ignition',(.33,.77,1.),3.4)[0],emission('Fleet warm sensor cells',(1.,.485,.138),2.05)[0],emission('Fleet blue position pins',(.19,.72,1.),2.65)[0],
      mat('Fleet obsidian exhaust',(.014,.019,.022),.56,.52)[0],mat('Fleet matte shield',(.32,.36,.38),.45,.46)[0]]
    outlines=[((-1.17,0,.05,.75,1.00),(1.24,.28,.04,.84,.83)), ((0.,.1,-.10,2.50,1.44),(-2.58,-2.25,.43,.52,.46),(2.58,-2.25,.43,.52,.46)),
              ((0.,.16,-.02,1.22,1.06),), ((0.,.4,-.05,1.35,1.23),(-1.75,-1.42,-.05,.69,.59),(1.75,-1.42,-.05,.69,.59)),
              ((-.55,.02,-.21,1.79,.62),(1.74,-1.28,.24,.46,.59)),((0.,.42,-.04,1.06,1.05),(-1.8,-.4,.10,.64,.98),(1.8,-.4,.10,.64,.98)),
              ((0.,.26,-.13,.61,.70),),((-1.48,-.14,.04,1.0,.87),(1.48,-.14,.04,1.0,.87),(0.,.3,-.15,.53,.97))]
    ships=[]
    for k,outs in enumerate(outlines):
        b=Batch(mats);I=np.eye(3);rng=np.random.default_rng(44500+k)
        prof=[(-5.,.60),(-4.73,.81),(-4.25,1.0),(-2.9,1.04),(1.74,.94),(3.12,.76),(4.52,.29),(5.22,.08)]
        if k==1:prof=[(-5.38,.69),(-5.1,.94),(-4.68,1.02),(-2.5,1.),(1.6,.94),(3.31,.78),(4.76,.58),(5.64,.28)]
        if k in (2,6):prof=[(-4.4,.74),(-4.11,.95),(-3.30,1.07),(-1.76,.93),(1.48,.58),(3.31,.42),(4.45,.19),(5.76,.025)]
        if k in (4,7):prof=[(-4.55,.74),(-4.32,.96),(-3.69,1.03),(.62,1.00),(2.55,.91),(3.4,.82),(4.38,.37),(4.85,.30)]
        for h,(x,y,z,w,l) in enumerate(outs):
            sz=.59 if k==1 else (.38 if k==2 else (.68 if k==7 else .52));ang=np.linspace(math.tau,0,13)[:-1];cross=np.stack((np.sign(np.cos(ang))*abs(np.cos(ang))**.68,np.sign(np.sin(ang))*abs(np.sin(ang))**.76),axis=1)
            rings=[np.c_[x+cross[:,0]*w*s,np.full(len(ang),y+l*t),z+cross[:,1]*sz*(.45+.55*s)] for t,s in prof];loft(b,rings,0 if h%2 else 1)
            # Raised segmented armour follows pressure structure. Hardware has real bevels.
            for j in range(12):
                y0=-3.81+j*.631; taper=1.-.39*max((y0-1.0)/3.6,0.)
                if k in (2,6):taper=1.-.61*max((y0+1.0)/5,0.)
                tint=1 if (j+h)%6 not in (0,1) else (0 if j%3 else 10)
                for side in [-1,1]:
                    ww=w*taper
                    facet_box(b,(x+side*ww*.58,y+y0*l,z+sz*.96),I,(ww*.70,.56*l,.152),tint,2,.054)
                    facet_box(b,(x+side*ww*.998,y+y0*l,z+.018),I,(.125,.56*l,sz*.70),tint,2,.041)
                    b.box((x+side*ww*.696,y+y0*l,z+sz*1.138),(.089,.285*l,.036),2,.013)
                    if j%4==1:
                        b.box((x+side*ww*.91,y+y0*l,z+.220),(.104,.048,.045),7 if side==1 else 8,.009)
                if j%5==1:
                    q=x+w*(.47 if j%2==0 else -.38);b.box((q,y+y0*l,z+sz*1.15),(.185,.063,.022),5,.007)
            for ti in [-.61,.60] if w>1.3 else [-.24,.24]:
                p=np.array((x+w*ti,y+l*(prof[0][0]+.06),z)); rr=min(.69,w*.69)*(.88 if w>1.5 else 1.1)
                for ds,m,r in [(.49,2,1.),(.33,0,.93),(.16,2,.86),(.025,9,.75)]:
                    v=p-np.array((0,ds,0));b.beam(v,v+(0,-.072,0),rr*r,m,12,width=rr*r*1.08)
                v=p-(0,.575,0); b.beam(v,v+(0,-.006,0),rr*.53,6,14)
                for j in range(9):
                    u=j/9*TAU; L0=rr*.43;b.beam(v+np.array((L0*math.cos(u),.041,L0*math.sin(u))),v+np.array((L0*math.cos(u)*.88,-.041,L0*math.sin(u)*.88)),.024,2,5)
            if k not in (2,6) and (len(outs)==1 or h in (0,1)):
                for ci in range(2 if k==1 else 1):
                    y0=y+(2.12-2.35*ci)*l; x0=x+(.52-.98*ci)*w
                    facet_box(b,(x0,y0,z+sz+.13),I,(w*.67,1.12*l,.34),2,9,.089)
                    facet_box(b,(x0,y0+.064,z+sz+.29),I,(w*.66,.82*l,.15),4,2,.065)
                    for j in range(8):b.box((x0+(j-3.5)*w*.075,y0+.49*l,z+sz+.29),(.031,.03,.047),7 if j in (1,2,6) else 4,.007)
        # Planforms read unmistakably at 60–80 pixels, with wings, cross-struts or fins per class.
        if k in (2,6,3,4):
            for sign in [-1,1]:
                for i in range(4 if k!=6 else 3):
                    q=np.array(((.42+i*.57)*sign,(-.88-i*.49) if k!=4 else (.8-i*.60),-.03+i*.034))
                    facet_box(b,q,I,(1.13,2.10-.24*i,.153-.017*i),0 if i%2==0 else 2,2,.108)
                    b.beam(q+(sign*.43,-.1,.09),q+(sign*.62,-.66,.13),.09,8 if i==2 else 3,5)
                p0=np.array((sign*(2.48 if k==4 else 2.09),-2.54,.03));b.beam(p0,p0+(0,-1.02,.16),.229,2,8,width=.329);b.box(p0+(0,-1.04,.16),(.10,.016,.099),6,.006)
            for i in range(3):facet_box(b,((i-1)*.43,-3.02,.53+i*.14),I,(.26,1.17,.47),10,2,.072)
        else:
            for i in range(4):
                y=-2.9+i*1.62
                facet_box(b,(0,y,.07),I,((5.4 if k==1 else 3.48),.30,.47),2,9,.065)
                for sign in [-1,1]:
                    a=np.array((0.,y+.13,-.19));p=np.array((sign*(1.53 if k!=1 else 2.62),y+.54,-.27));b.beam(a,p,.127,3,4,width=.234)
                    if k==7:facet_box(b,(sign*1.48,y,.52),I,(1.48,1.19,1.01),10,2,.099)
                if k==1:
                    for sign in [-1,1]:
                        facet_box(b,(1.91*sign,y+.04,.59),I,(.77,1.45,.18),2,9,.063)
                        for j in range(8):b.box((1.40*sign,y-.47+j*.138,.606),(.064,.066,.035),7 if j%3 else 8,.006)
        a=np.array((.251,1.525,.382));p=a+(.07,-.24,.88 if k%2 else 1.13);b.beam(a,p,.042,2,6);b.box(p,(.078,.030,.056),8 if k%2 else 7,.009)
        o=b.build(CLASS[k]);ships.append(o.data);bpy.data.objects.remove(o,do_unlink=True)
    return ships


def form(parent,meshes):
    r=np.random.default_rng(630677); P0,F0,A,B,l,_=pose(86.8);P=(P0-CD)/RD
    out=unit(-F0); targets=[]; objects=[]; batches=[]; counts={}
    # Independent close passes at rated distances. Projected positions only seed the formations; world trajectories are fixed thereafter.
    anchors=[(-.70,.23,2.17,1,.044),(+.62,-.26,2.95,3,.035),(-.45,-.54,2.84,0,.028),
             (.85,.30,2.37,2,.031),(-1.02,-.06,1.87,7,.039),(.66,.63,2.86,4,.025),
             (.36,-.72,3.67,5,.029),(-.91,.47,3.31,6,.022),(.94,-.63,3.21,1,.036),
             (-.24,.73,3.45,2,.023),(.36,.53,3.67,6,.021),(-.59,.78,3.45,3,.024),
             (.86,.08,3.59,4,.023),(-.75,-.34,3.43,5,.026),(-.88,-.50,3.36,6,.022)]
    rad=np.array([np.linalg.norm(np.max(np.abs(np.array([v.co for v in m.vertices])),axis=0)) for m in meshes]);
    # Swept spheres use a full enclosing bound, with a common analytic pair minimum over the shot.
    tmin,tmax=-11.10,23.60
    store=[]
    def fit(c,v,s,k,near=False):
        # Small deterministic adjustments first, then use another depth rank if a wing is full.
        trials=[c]
        for d in range(1,12):
            e=d*(.080 if near else .055)
            for j in range(13):
                q=j*2.39996423+d*.62;field=A*math.cos(q)+B*math.sin(q)*(.61 if near else 1.)
                trials.append(c+e*(field+out*((j%5-2)*.48+(.76 if near else .25))))
        D=np.array(trials);rr=rad[k]*s
        a=np.clip(-(D@v)/max(v@v,1.e-12),tmin,tmax)
        lim=np.linalg.norm(D+a[:,None]*v,axis=1)>(1.325+rr)
        if store:
            xx=np.array([x[0] for x in store]); yy=np.array([x[1] for x in store]); l0=np.array([x[2] for x in store]);
            Q=D[:,None,:]-xx; speed=v-yy; tp=np.clip(-np.sum(Q*speed,axis=-1)/np.maximum(np.sum(speed*speed,axis=-1),1.e-13),tmin,tmax)
            D2=Q+tp[...,None]*speed; req=(rr+l0+(.021 if near else .011))**2
            lim&=np.all(np.sum(D2*D2,axis=-1)>req,axis=1)
        if not np.any(lim):return None
        c=D[int(np.argmax(lim))];store.append((c,v,rr));return c
    def vessel(c,k,s,fw,roll,spd,label):
        o=link_obj(label,meshes[k],parent);o.location=c;o.scale=(s,)*3;o.rotation_mode='QUATERNION'
        ex=unit(np.cross(fw,out));ey=fw;ez=np.cross(ex,ey);co,si=np.cos(roll),np.sin(roll)
        o.rotation_quaternion=Matrix((ex*co+ez*si,ey,ez*co-ex*si)).transposed().to_quaternion()
        o.visible_diffuse=False;o.visible_shadow=False;objects.append((o,c,spd,s,k));return o
    va=unit(.79*A+.18*B-.37*out); vb=unit(-.27*A+.79*B+.18*out);vc=unit(-.89*A-.35*B+.24*out)
    for i,(x,y,d,k,s) in enumerate(anchors):
        c=P+F0*d+A*(x*d*18/l)+B*(y*d*18/l*1072/2560)
        fw=unit([va,vb,vc][(i//2+i%2)%3]+r.normal(0,.064,3));v=fw*r.uniform(.016,.043)
        c=fit(c,v,s,k,True)
        if c is None:continue
        o=vessel(c,k,s,fw,r.uniform(-.24,.25),v,f'Foreground {i+1:02} • {CLASS[k]}')
        targets.append((c,v,s,o))
    counts['detailed_foreground']=len(objects)
    # 8 squadrons: echelon, two-prong wedge, spread line, deep screen. Their widths are never one-dimensional.
    groups=[(-1.26,.62,1.95,0),(-1.16,-.38,2.17,1),(-.79,-.89,1.27,2),(.85,.83,1.37,3),
            (1.20,-.35,1.65,1),(1.68,.48,1.19,2),(.05,-1.12,.62,3),(-1.42,.19,.43,0)]
    for g,(xx,yy,zz,ft) in enumerate(groups):
        origin=out*zz+A*xx+B*yy;fw=unit([va,vb,vc][g%3]+r.normal(0,.081,3));vx=fw*r.uniform(.009,.020)
        for row in range(4+(g%3)):
            for j in range(5+g%3):
                k=(g%6+row//2+j//3)%len(meshes);sx=(j-(4+g%3)/2)*.185;sy=(row-1.7)*.147
                q=origin+(A*sx+B*sy+out*(.147*(row%3)+.041*j))
                if ft==0:q+=out*abs(sx)*.64+B*sx*.29
                if ft==1:q+=B*abs(sx)*.49+out*sy*.57
                if ft==2:q+=A*sy*.59+B*sx*.58+out*(.10 if j%2 else -.16)
                if ft==3:q+=out*sy*-1.34+B*.13*np.sin(2*j)
                sc=r.uniform(.0075,.0165)*(1.22 if (j==1 and row==0) else 1.); q+=r.uniform(-.027,.027,3)
                q=fit(q,vx,sc,k)
                if q is None:continue
                vessel(q,k,sc,fw,r.uniform(-.09,.11),vx,f'{["Vigil","Traverse","Survey","Relay"][g%4]} {g+1}.{row+1}.{j+1} • {CLASS[k]}')
    counts['midground_vessels']=len(objects)-counts['detailed_foreground'];counts['midground_wings']=8
    eng=[emission('Remote engine: blue white',(.44,.77,1.),3.76)[0],emission('Remote engine: ice',(.64,.90,1.),2.48)[0],
         emission('Remote engine: amber', (1.,.61,.26),2.63)[0],emission('Remote engine: low blue',(.31,.52,.88),1.28)[0],
         emission('Remote engine: high thrust',(.42,.70,1.),5.34)[0]]
    count=0
    # Layered distant wings live behind the bright shell, with independent screen directions and motion.
    for w in range(14):
        b=Batch(eng); ang=(w+.27)*TAU/14+.34*math.sin(w*1.71);th=.70+.23*np.cos(w*1.27);d=r.uniform(1.2,3.7)
        z0=(-.78-d*.63) if w not in (2,9) else .05
        refdist=r.uniform(7.1,12.2)
        xx=math.cos(ang)*(.34+.78*r.random());yy=math.sin(ang)*(.45+.52*r.random())
        c=P+F0*refdist+A*(xx*refdist*18/l)+B*(yy*refdist*18/l*1072/2560)+out*z0*.38
        ux=A*np.cos(ang+.71)+B*np.sin(ang+.71);uy=-A*np.sin(ang+.71)+B*np.cos(ang+.71)
        for z in range(6+(w%3)):
            for y in range(8+(w%3)):
                for x in range(9+(w%2)):
                    if r.random()<.116 or (x==0 and y%3==0):continue
                    xx=x-4.9;yy=y-4.0;zz=z-3.5
                    q=c+ux*(xx*.128+zz*.075+r.uniform(-.051,.051))+uy*(yy*.104+.045*math.sin(x*1.1+y*.6)+r.uniform(-.029,.029))+out*(zz*.187+abs(xx)*.095+r.uniform(-.064,.064))
                    if np.linalg.norm(q)<1.18:continue
                    t=float(np.clip(r.lognormal(-5.85,.62),.00048,.00795)); k=int(r.choice(5,p=(.24,.17,.13,.45,.01)))
                    # Three-dimensional tiny prisms rather than camera sprites or a texture plate.
                    b.add(q+np.array([A*t,-A*t,B*t*.73,-B*t*.73,out*t*.58,-out*t*.58]),[(0,2,4),(2,1,4),(1,3,4),(3,0,4),(2,0,5),(1,2,5),(3,1,5),(0,3,5)],k)
                    count+=1
        o=geo_only(b.build(f'Remote patrol wing {w+1:02} | optical distance engines'));o.parent=parent;o.visible_glossy=True
        batches.append((o,unit(.78*ux+.16*uy+.47*out)*r.uniform(.007,.022)))
    counts['distance_engines']=count;counts['distance_wings']=len(batches)
    def tune(t):
        for o,c,v,sc,k in objects:o.location=c+v*(t-86.8)
        for o,v in batches:o.location=v*(t-86.8)
    print('FLEET',counts,flush=True)
    return tune,targets,objects,counts
