"""A full, curved industrial ring and its 1,580+ physically berthed ships."""
from craft import *
from flight import E0,E1,EN,CP,U,polar


def vessel_mats():
    return [
      mat('Convoy • pale alloy',(.49,.535,.55),.52,.315)[0],
      mat('Convoy • tar-grey frames',(.095,.124,.135),.52,.32)[0],
      mat('Convoy • body shell Variance',(.26,.295,.294),.56,.36)[0],
      mat('Convoy • glass and vents',(.011,.021,.026),.47,.21)[0],
      mat('Convoy • copper stencil',(.38,.142,.042),.26,.45)[0],
      emission('Convoy • engine blue',(.15,.63,1.),3.8)[0],
      emission('Convoy • windows',(.87,.59,.28),1.9)[0],
      mat('Convoy • radiator metal',(.14,.165,.188),.89,.225)[0],
      emission('Convoy • navigation cyan',(.16,.86,1.),2.3)[0],
      mat('Convoy • light panels',(.56,.575,.55),.30,.42)[0],
    ]


def vessel_meshes():
    # Three families, distinct silhouettes on the ring and in the mirror. Each aligned +Y.
    mats=vessel_mats(); stock=[]
    for kind in range(3):
        b=Batch(mats);v=np.eye(3);rand=np.random.default_rng(77770+kind);ang=np.linspace(0,TAU,9)[:-1]
        a=[(-1.12,.76),(1.22,.90)] if kind==0 else ([(-1.14,.51),(1.14,.51),(0,1.19)] if kind==1 else [(-.82,1.44),(.91,.41)])
        for i,(x,s) in enumerate(a):
            yk=(i-1)*.34 if kind==2 else .05*i
            rings=[]
            pro=[(-4.5,.62),(-4.25,.86),(-3.68,.98),(-1.70,1.0),(1.82,.96),(3.00,.79),(3.98,.40),(4.28,.14)]
            if kind==2:pro=[(-4.35,.64),(-4.09,.94),(-3.5,1.07),(-1.40,1.05),(1.92,1.0),(3.06,.88),(3.96,.60),(4.19,.18)]
            for y,r in pro:
                rings.append([(x+math.cos(j)*.82*s*r, y+yk,.15+math.sin(j)*.68*s*r) for j in ang])
            from geo2 import loft
            loft(b,rings,0 if i!=1 else 2)
            for j in range(8):
                y=-3.25+.88*j;dy=.61 if j%3 else .72
                for x0,z0,sk in [(x-.06,.705,.73),(x+.48,.39,.28),(x-.43,.37,.30)]:
                    facet_box(b,(x0,y+yk,z0*s),v,(sk*s,dy,.144*s),0 if (j+i)%6<4 else (9 if j%3 else 2),1,.057)
                if j in [2,5]:
                    b.box((x,y+yk,.791*s),(.56*s,.079,.027),4,.007)
                    b.box((x-.104,y+.25+yk,.80*s),(.034,.16,.015),7)
            # Nozzles and inset iris nav lights
            for k in [(-.42 if kind==2 else -.14),(.44 if kind==2 else .14)]:
                cen=np.array((x+k*s,-4.41+yk,.11*s));ex=cen+(0.,-.41,-.025)
                b.beam(cen,ex,.62*s,7,10,width=.65*s)
                b.beam(ex,ex+(0.,-.020,0.),.38*s,3,10)
                b.beam(ex,ex+(0.,-.025,0.),.25*s,5,10)
        # Widely spaced structural ribs and an off-centre pilothouse.
        for y in [-2.12,-.05,2.03]:
            facet_box(b,(0.,y,-.06),v,(2.78,.32,.51),2,1,.12)
            b.beam((-1.13,y,.10),(1.38,y+.22,.21),.16,7,5)
            b.box((.08,y+.05,.24),(.27,.56,.14),3,.008)
            b.box((.09,y+.228,.30),(.125,.037,.016),8,.004)
        for y in [-1.50,-.52,.47]:
            facet_box(b,(.04,y,.17),v,(.78,.83,.46),0,1,.12)
            for x in [-.265,.253]:
                b.box((x,y,.421),(.135,.71,.046),7,.009)
        facet_box(b,(a[0][0],2.21,.80),v,(.86,1.56,.40),2,1,.18)
        facet_box(b,(a[0][0],2.68,.975),v,(.71,.70,.181),3,7,.09)
        for j in range(8):
            x=a[0][0]+(j-3.5)*.079;b.box((x,2.982,.977),(.042,.04,.056),6,.003)
        b.beam((-.32,1.80,.26),(-.50,2.32,1.41),.048,7,6)
        b.box((-.50,2.32,1.41),(.092,.062,.081),6,.009)
        o=b.build(['Bale Class // two spindle','Cairn Class // three spindle','Sill Short // offset spine'][kind]); stock.append(o.data)
        bpy.data.objects.remove(o,do_unlink=True)
    return stock


def build(parent,stock):
    # Both floors remain three-dimensional at the close approach, including their empty spaces.
    ms=[
     metal('Keel • zinc ceramic',(.093,.116,.128),(.33,.359,.370),.63,.36,51,676,.0006),
     metal('Orbital ring • white oxide armour',(.22,.252,.261),(.49,.513,.520),.48,.335,42,552,.00042),
     metal('Orbital ring • conduit char',(.029,.041,.050),(.094,.119,.132),.64,.40,33,447,.00024),
     mat('Ring • brass pulse line',(.30,.155,.067),.79,.319)[0],
     mat('Ring • shade breaks and solar masks',(.016,.028,.033),.73,.275)[0],
     emission('Ring • sodium interior', (1.,.52,.17),2.8)[0],
     emission('Ring • electric port cyan',(.135,.61,1.),2.42)[0],
     mat('Ring • frosted silver facets',(.52,.542,.526),.67,.25)[0],
     mat('Ring • heat-stained outer flaps',(.208,.152,.102),.47,.414)[0],
     emission('Ring • tungsten horizon dots',(1.,.74,.44),1.15)[0],
     mat('Ring • cold outer lightwell',(.10,.147,.161),.69,.438)[0],
     metal('Ring • external hatch lead-in',(.22,.23,.226),(.43,.46,.45),.61,.32,88.,1840.,.00028),
     emission('Ring • forwarding rails',(.16,.63,1.),1.)[0],
    ]
    route_mat=ms[-1];n=Nodes(route_mat.node_tree); q=n.vec('SUBTRACT',n.nd('ShaderNodeTexCoord').outputs['Object'],CP)
    phase=n.op('ARCTAN2',n.vec('DOT_PRODUCT',q,E1),n.vec('DOT_PRODUCT',q,E0)); clock=knob(route_mat.node_tree,'Switch wave position',-2.5)
    wave=expn(n,mul(n,sub(n,n.op('COSINE',sub(n,phase,clock)),1.),64.)); g=knob(route_mat.node_tree,'Switch wave envelope',0.)
    n.use(add(n,.52,mul(n,wave,g,8.65)),next(k for k in n.ns if k.type=='EMISSION').inputs['Strength'])
    rng=np.random.default_rng(4567777); old=countobj(); b=Batch(ms);rail=Batch(ms); d=Batch(ms); ports=132;retract=None
    def ax(t):
        r=np.cos(t)*E0+np.sin(t)*E1;k=-np.sin(t)*E0+np.cos(t)*E1; return r,k,EN
    def seg(A,t0,t1,r0,r1,h0,h1,mi,ends=None):
        vs=[polar(t,r,h) for h in [h0,h1] for t,r in [(t0,r0),(t0,r1),(t1,r1),(t1,r0)]]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        A.add(vs,faces,mi if ends is None else [mi,mi,ends,ends,ends,ends])
    for i in range(ports*4):
        t=i/(ports*4)*TAU; s=t+TAU/(ports*4);tm=(s+t)/2
        for r,width,h,depth,mi in [(1.012,.125,0.,.096,0),(.934,.023,-.007,.093,2),
                                  (1.116,.048,.018,.064,1),(.908,.023,.026,.051,1),
                                  (.887,.009,-.021,.064,3),(1.160,.013,-.002,.029,2)]:
            seg(rail,t-1e-5,s+1e-5,r-width/2,r+width/2,h-depth/2,h+depth/2,mi)
        for sign in [-1,1]:
            seg(d,t+1.e-4,s-1.e-4,1.141,1.14235,sign*.0367,sign*.0375,12)
            for j,x in enumerate([.943,.982,1.028,1.076,1.122]):
                ds=TAU/(ports*4); tq=t+ds*.052*(1+j%3);te=s-ds*.056*(1+(i+j)%3)
                y=sign*(.051+.006*(j%2)+rng.uniform(-.002,.004));w=.015+rng.uniform(.0,.009)
                seg(b,tq,te,x-w,x+w,y-.007,y+.007,1 if (i+j)%11 else 0,7 if j==2 else 2)
                if i<43 or i>ports*4-39:
                    r0=x+w*.04;ap=tq*.59+te*.41
                    for k in range(3):
                        center1=polar(ap+(k-1)*ds*.145,r0,y+sign*.0080)
                        facet_box(d,center1,ax(ap),(.017 if j%2 else .025,.0012,.0022),10 if (k+i+j)%3 else 11,2,.00036)
                        if k==1:
                            zz=center1+ax(ap)[0]*(.014 if j%2 else .020)
                            facet_box(d,zz,ax(ap),(.0068,.00275,.0024),11,2,.00054)
                            d.beam(zz+ax(ap)[0]*.0009+EN*sign*.0012,zz+ax(ap)[0]*.0027+EN*sign*.0012,.00036,7,4)
                    for kt in [.13,.84]:
                        t0=tq+(te-tq)*kt;t1=t0+(te-tq)*.020
                        seg(d,t0,t1,x-w*.87,x+w*.88,y+sign*.007,y+sign*.00754,10)
                if (i+j)%3==0:
                    seg(d,tq+.001,te-.001,x-w*.87,x-w*.72,y+sign*.007,y+sign*.0079,3)
                if (i+2*j)%9==0:
                    seg(d,tq,te,x+w*.51,x+w*.53+.0011,y+sign*.007,y+sign*.0088,5 if j%2 else 6)
            if i%2==0:
                for r1,r2 in [(1.07,1.16),(.89,.956)]:
                    rail.beam(polar(t,r1,sign*.057),polar(s,r2,sign*.024),.0054,7,4)
                    rail.beam(polar(s,r1,sign*.057),polar(t,r2,sign*.024),.0041,0,4)
    for i in range(ports):
        t=i/ports*TAU; w=TAU/ports;a=ax(t)
        # Strong rhythm of bays: support arms, utility cores and external hazard lights.
        for side in [-1,1]:
            Y=side*(.068+(.003 if i%3 else 0.));j=0 if side<0 else 1
            for k in range(6):
                rad=.890+.0485*k;h=side*(.060+.012*(k%2));tt=t+(k%2)*w*.19+side*(.18 if i%6==2 else .02)*w
                ar=ax(tt); f=polar(tt,rad,h); rail.beam(polar(tt,rad,.012*side),f,.0089,0,6,width=.018)
                facet_box(b,f,ar,(.031,.0255,.0137),2,0,.004)
                for x in [-.011,.011]:
                    fp=f+ar[1]*x+EN*side*.0085
                    facet_box(d,fp,ar,(.030,.0031,.0032),3,4,.001)
                    d.beam(fp+ar[0]*.009,fp+ar[0]*.016,.0013,5 if (i+k)%4==0 else 6,4)
                phys=polar(tt,rad,h+side*.0124)
                if (i in (0,1,ports-1)) and k==5 and side<0:continue
                L=rng.uniform(.00260,.00430)*(1.105 if k in (4,5) else 1.0);q=link_obj(f'Berthed vessel {i+1:03}.{k+1:02}.{j+1}',stock[int(rng.integers(0,3))],parent)
                q.location=phys; q.scale=(L,L,L)
                aq=np.array(ar); M=Matrix((ar[1]*(-side),ar[0],side*EN)).transposed();q.rotation_mode='QUATERNION';q.rotation_quaternion=M.to_quaternion()
                q.visible_volume_scatter=False
            # Sweepers sit on the thick ribbon. Their lit service cores show shadow gaps.
            for k in range(3 if i%6 else 6):
                rad=1.013+rng.uniform(-.055,.062);tp=t+(k-1)*.0049;h=Y+side*rng.uniform(.003,.022);ar=ax(tp)
                u=polar(tp,rad,h);dims=(rng.uniform(.017,.038),rng.uniform(.0041,.0085),rng.uniform(.014,.024))
                facet_box(d,u,ar,dims,7 if k%3==0 else 0,2,.0028)
                for j in range(4):
                    p=u+EN*(dims[2]*.5+.001)*side+(j-1.5)*ar[0]*.0036
                    facet_box(d,p,ar,(.0021,.0023,.001),9 if (j+i)%3 else 5,bevel=.0004)
            if i==0 and side<0:
                sleeve=Batch(ms);p0=polar(t,.880,side*.009);p1=polar(t,1.161,side*.044)
                sleeve.beam(p0,p1,.011,2,6,width=.0223)
                ax0=unit(p1-p0);ax1=unit(np.cross(ax0,EN));ax2=np.cross(ax0,ax1);base=np.array((ax0,ax1,ax2)).T
                sleeve.v=(np.asarray(sleeve.v)-p0)@base
                retract=sleeve.build('A-17 telescoping service umbilical');retract.parent=parent
                retract.location=p0;retract.rotation_mode='QUATERNION';retract.rotation_quaternion=Matrix(base).to_quaternion()
            else:rail.beam(polar(t,.880,side*.009),polar(t,1.161,side*.044),.011,2,6,width=.0223)
        if i%11==0 and i not in (0,ports-1):
            ar=np.array(a);f=polar(t,1.153,.022)
            facet_box(b,f,ar,(.098,.040,.134),0,7,.017)
            for j in range(7):
                k=polar(t,1.174,.022+(j-3)*.013)
                facet_box(d,k,ar,(.054,.027,.008),4,0,.002)
                d.box(k,(.007,.006,.003),3)
            for ar0 in [-.030,.030]:
                ds=polar(t,1.20,.021)+a[1]*ar0;h0=ds+EN*.071;hf=h0+EN*.034
                d.beam(ds,h0,.0054,7,6);d.beam(h0,hf,.0026,2,6);d.beam(hf,hf+EN*.007,.0033,6 if ar0<0 else 5,8)
    # Separate hero gantry, entirely below the ship. Roots land in the station;
    # the two capture sockets end outside the hull's swept envelope.
    from flight import BERTH_OFFSET,U
    A=BERTH_OFFSET; I=np.eye(3)
    def pt(x,y,z):return A+U*np.array((x,y,z))
    for x in (-3.35,3.35):
        for y in (-3.4,2.15):
            q=pt(x,y,-3.1);p=pt(x*.84,y,-2.48);top=pt(x*.65,y,-1.63)
            rail.beam(polar(.008 if y>0 else -.012,1.135,-.045),q,.0049,2,6,width=.0081)
            rail.beam(q,p,.0050,0,6,width=.0095); rail.beam(p,top,.0039,1,6,width=.0048)
            facet_box(b,top+U*np.array((0,0,-.148)),I,(.0082,.0068,.00155),4,2,.00046)
            for j in range(3):
                d.beam(top+U*np.array((j*.28-.28,-.41,.135)),top+U*np.array((j*.28-.28,.39,.135)),.00028,5 if j%2 else 6,4)
    for y in (-3.6,2.18):
        facet_box(b,pt(0,y,-3.36),I,(.039,.0089,.0032),0,2,.00061)
        for i in range(6):
            a0=pt((i-2.5)*1.41,y-.53,-2.997);a1=a0+U*np.array((.73,.10,0))
            d.beam(a0,a1,.00023,5 if i%3==0 else 6,4)
    for q,name in zip([rail,b,d],['Continuous segmented truss cores','Articulated station decks and clamp','Pipes • bay strobes • radiator cassettes']):q.build(name)
    wrap(old,parent)
    def tick(t):
        if retract is not None:
            retract.scale.x=.609+.391*sm(19.2,22.55,t)
        clock.default_value=-2.62+.292*max(0.,t-79.)
        g.default_value=sm(80.2,83.5,t)*(1.-sm(89.7,92.1,t))
    return tick
