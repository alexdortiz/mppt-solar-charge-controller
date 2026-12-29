import numpy as np
from scipy.optimize import least_squares,brentq
# Renogy RNG-50D-SS-US (G4) STC values quoted in project memory
VOC,VMP,ISC,IMP=25.5,21.17,2.58,2.37
RS=0.30   # ASSUMED series resistance
def _i0(a,Rsh): 
    Iph=ISC*(1+RS/Rsh); return Iph,(Iph-VOC/Rsh)/(np.exp(VOC/a)-1)
def _f(x):
    a,l=x; Rsh=np.exp(l); Iph,I0=_i0(a,Rsh); u=VMP+IMP*RS; e=I0*np.exp(u/a); g=e/a+1/Rsh
    return [Iph-e+I0-u/Rsh-IMP, IMP-VMP*g/(1+g*RS)]
_s=least_squares(_f,[1.3,np.log(200)],xtol=1e-14,ftol=1e-14); assert max(abs(_s.fun))<1e-6,_s
A,RSH=_s.x[0],float(np.exp(_s.x[1])); IPH,I0=_i0(A,RSH)
def current(V,G=1.0):
    V=np.asarray(V,float); lo=np.full_like(V,-20.); hi=np.full_like(V,5.)
    for _ in range(50):
        m=(lo+hi)/2; u=V+m*RS; f=IPH*G-I0*(np.exp(np.minimum(u/A,60))-1)-u/RSH-m
        lo=np.where(f>0,m,lo); hi=np.where(f>0,hi,m)
    return (lo+hi)/2
def mpp(G=1.0):
    v=np.linspace(5,26,42001); p=v*current(v,G); k=p.argmax(); return v[k],p[k]
if __name__=='__main__': print(A,RS,RSH,I0,IPH,mpp(1),mpp(.5),current(np.array([0,21.17,25.5])))
