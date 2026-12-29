import sys; from mppt import *
per,s=float(sys.argv[1]),int(sys.argv[2]); o=[]
for dur in (1,3):
    gf=lambda t:.8 if t<1 else .8-.6*(t-1)/dur if t<1+dur else .2 if t<1.5+dur else .2+.6*(t-1.5-dur)/dur if t<1.5+2*dur else .8
    for sd in((1,2) if dur==1 else(1,)):
        l=sim(gf,2.5+2*dur,per,s,seed=sd); l=l[l[:,0]>.9]; o.append(round(float(100*l[:,6].sum()/sum(pmax(g) for g in l[::1,1])),2))
print('ramp',per,s,o)
