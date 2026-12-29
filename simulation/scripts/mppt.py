import numpy as np,panel as P,sys,json
VT=np.linspace(0,30,3001)
IT0=P.current(VT,0.0)  # shape via superposition is inexact with Rs, so tabulate over G too
GG=np.linspace(0.1,1.1,51); TAB=np.array([P.current(VT,g) for g in GG])
def vd(i): return 0.0284*np.log(max(i,1e-6)/1e-6+1)+0.007*i   # D1
def ipan(vbus,g,i0):
    v=vbus+vd(i0); x=min(max(v/0.01,0),2999.); j=int(x); a=x-j; y=min(max((g-0.1)/0.02,0),49.999); k=int(y); b=y-k
    f=lambda k:TAB[k][j]*(1-a)+TAB[k][j+1]*a
    return max(f(k)*(1-b)+f(k+1)*b,0.)
def pmax(g):  # best power available at VIN_BUS, after D1
    v=np.linspace(12,26,2801); i=P.current(v,g); return max((v-0.0284*np.log(np.maximum(i,1e-6)/1e-6+1)-0.007*i)*i)
def sim(gf,tend,period=0.05,step=1,emf=13.4,ilim=3.0,seed=1,o0=165,noise=1.0):
    rng=np.random.default_rng(seed); dt=20e-6; n=int(tend/dt); per=int(period/dt); half=per//2
    v=21.;i=2.;ip=2.;ocr=o0;dirn=1;pl=0.;sv=si=sb=0.;c=0;log=[]
    for k in range(n):
        t=k*dt; g=gf(t); ip=ipan(v,g,ip); d=ocr/255-0.0166
        L=max(220-20.3*abs(i),99)*1e-6
        i+=dt/L*(d*v-0.026-i*0.147-emf)
        if i<0: i=0.
        v+=dt/440e-6*(ip-d*i)
        m=k%per
        if m>=half: sv+=v;si+=ip;sb+=i;c+=1
        if m==per-1:
            V=round((sv/c)/1.25e-3+noise*rng.normal())*1.25e-3; I=round((si/c)/0.25e-3+noise*rng.normal())*0.25e-3; ib=sb/c
            p=V*I; log.append((t,g,sv/c,si/c,ib,ocr,sv/c*si/c)); sv=si=sb=0.;c=0
            if ib>ilim: ocr-=step; dirn=-1; pl=p
            else:
                if p<pl: dirn=-dirn
                pl=p; ocr+=dirn*step
            ocr=min(max(ocr,120),237)
    return np.array(log)
if __name__=='__main__':
    a=sys.argv[1]
    if a=='steady':
        for g in (.25,.5,.75):
            pm=pmax(g)
            for per in (.02,.05,.1):
                print(g,per,[round(100*sim(lambda t:g,6 if per==.1 else 3,per,s)[-20:,6].mean()/pm,2) for s in(1,2,4)],'pmax',round(pm,2))
    if a=='ramp':
        gf=lambda t: .8 if t<1 else .8-.6*(t-1)/1 if t<2 else .2+0 if t<2.5 else .2+.6*(t-2.5)/1 if t<3.5 else .8
        for per in(.02,.05,.1):
            r=[]
            for s in(1,2,4):
                l=sim(gf,4.5,per,s); l=l[l[:,0]>.9]; r.append(round(100*l[:,6].sum()/sum(pmax(g) for g in l[:,1]),2))
            print('ramp 60%/s',per,r)
    if a=='full':
        l=sim(lambda t:1.0,3,.05,1); x=l[-20:]; print('G=1: Vin',x[:,2].mean(),'P',x[:,6].mean(),'of',pmax(1.0),'Ibat',x[:,4].mean(),x[:,4].max(),'OCR',x[:,5])
        for g in np.arange(.7,1.01,.02):
            l=sim(lambda t:g,3,.05,1); 
            if l[-20:,4].max()>2.95: print('limit starts at G',g); break
    if a=='demo':
        gf=lambda t: .3 if t<2 else .8 if t<4 else .5 if t<6 else 1.0
        l=sim(gf,8.,.05,1); np.savetxt('mppt.csv',np.c_[l,[pmax(g) for g in l[:,1]]],delimiter=',',header='t,G,V,I,Ibat,OCR,P,Pmax',comments='')
        for a0,b in((0,2),(2,4),(4,6),(6,8)):
            m=(l[:,0]>a0+1.2)&(l[:,0]<b); w=l[m]; print(gf(a0+.1),'eff',100*w[:,6].mean()/pmax(gf(a0+.1)),'V',w[:,2].min(),w[:,2].max(),'Ib',w[:,4].mean())
            e=l[(l[:,0]>a0)&(l[:,0]<b)]; k=np.argmax(e[:,6]>.98*w[:,6].mean()); print('  time to 98%:',e[k,0]-a0)
