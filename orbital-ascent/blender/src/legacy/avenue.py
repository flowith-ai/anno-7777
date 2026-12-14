import math,numpy as np
from bcommon import Batch
import canyon2 as old
def avenue(M):
    r=np.random.default_rng(59722);g=Batch(M);c=Batch(M)
    for y0 in np.arange(-25,361.,4.):
        x=old.center(y0)*.33
        y=y0
        g.box((x,y,-36.95),(22,4.09,.8),3,.12)
        for k in (-1,1):
            g.box((x+k*10.1,y,-36.48),(.10,3.38,.07),8,.014)
            g.box((x+k*11.4,y,-36.33),(2.4,3.95,.72),1,.17)
            g.box((x+k*9.9,y-.7,-36.50),(.10,.7,.05),9)
        if int(y0)%16==7:
            g.box((x,y,-36.52),(.28,.5,.03),7)
    for y in np.arange(34.,356.,12.7):
        for k in (-1,1):
            x=old.center(y)*.33+k*(16.3+.7*math.sin(y*.048))
            r1=.91+r.uniform(0.,.44)
            h=r.uniform(16.,23.4)
            base=-36.5
            g.box((x,y,base+.61),(4.35,4.74,1.21),1,.25)
            g.box((x,y,base+1.28),(3.78,3.82,.52),3,.17)
            for j in [-1,0,1]:
                mid=x+j*.46
                a=(mid+.26*k,y,base+1.53);b=(mid-.35*k,y,base+h-1.2)
                g.beam(a,b,r1*(1.14 if j==0 else .73),1 if j else 2,6,width=r1*1.46)
                if j==0:
                    o=mid+k*1.14
                    g.beam((o,y,base+2.3),(o-k*.57,y,base+h),.106,4,8)
                for z in [-2.,-4.6,-7.2]:
                    g.box((x,y+.85,base+h+z),(2.35,.18,.22),3,.02)
            g.box((x-.25*k,y,base+h-.32),(3.26,4.1,.94),2,.19)
            g.box((x-.19*k,y,base+h+.34),(3.36,3.73,.36),3,.12)
            g.box((x-.19*k,y-1.75,base+h+.57),(.16,.18,.09),9,.023)
            out=x+k*5.7
            g.beam((x,y,base+h-.1),(out,y+.18,base+h+2.7),.89,3,5,width=.96)
            if int(y)%3==0:
                g.box((out,y,base+h+2.60),(1.54,2.7,1.32),4,.13)
    # Grazing-level lifting piers and service fragments on the upper edges.
    for k in (-1,1):
        for i,y in enumerate(np.arange(-151,365,5.6)):
            x=old.inner(k,y,4.9)+k*r.uniform(1.5,6.6);ht=r.uniform(2.7,6.7)
            c.box((x,y,5.+ht*.48),(r.uniform(1.5,3.7),r.uniform(2.1,4.8),ht),1,.24)
            c.box((x,y,5.+ht),(2.8,2.8,.34),2,.13)
            if i%3==0:c.beam((x,y,5.+ht),(x+.12,y,6.1+ht),.068,4,5)
            if i%2==1:c.box((x-k*1.51,y,5.+ht*.56),(.10,1.4,.18),8,.01)
    g.build('Ceremonial avenue: repeated load-bearing pylons and light wells')
    c.build('Canyon lip, terraces and infill')
