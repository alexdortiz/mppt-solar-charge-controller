import subprocess,numpy as np,os,sys,re
T=31.875e-6
def netlist(Vin=21.2,Vb=13.5,Io=3.0,D=0.66,Lk=1.0,cyc=200,keep=6,Rsrc=4.0,model='QHOT',sync=True,par=False,drv='',
            step='40n',iL0=None,Vin0=None,extra='',save='',sdexpr='1',vbat_net=None,cboot0=11.0,gates=None,tend=None,tsave=None,opts='',Vout0=None,Iin=None,cs=1,ls=1,emf=None):
    Iin=Iin if Iin is not None else Io*(Vb+3*0.09)/Vin*1.01
    emf=Vb-Io*0.045 if emf is None else emf
    vo=Vb+Io*(0.010+0.0143) if Vout0 is None else Vout0
    i0=Io if iL0 is None else iL0
    phi=220*i0-10.15*i0*abs(i0)
    tend=tend or cyc*T; ts=tsave if tsave is not None else tend-keep*T
    if gates is None:
        w1=D*T+0.15e-6-0.68e-6; w2=T+0.15e-6-(D*T+0.68e-6)
        gates=f"Vhoc hoc 0 PULSE(0 1 0.68u 20n 20n {w1-20e-9:.6g} {T:.6g})\n"+(f"Vloc loc 0 PULSE(0 1 {D*T+0.68e-6:.6g} 20n 20n {w2-20e-9:.6g} {T:.6g})" if sync else "Vloc loc 0 0")
    bat=vbat_net or f"Vj vout_b2 jp 0\nRfw jp emf 25m\nVemf emf rb DC {emf}\nRb rb jn 20m"
    return f"""MPPT buck power stage, Phase 4 simulation (sheets B, C, D)
.include models.lib
* --- panel side stand-in: source with {Rsrc} ohm slope ---
Vs src 0 DC {(Vin if Vin0 is None else Vin0)+Rsrc*Iin:.5g}
Vsi src src1 0
Rs src1 vin {Rsrc}
* C1, C2, C3
C1 vin c1x 220u IC={Vin if Vin0 is None else Vin0}
R1e c1x c1y 33m
C2 vin c2x 220u IC={Vin if Vin0 is None else Vin0}
R2e c2x c1y 33m
Vic c1y 0 0
C3 vin c3x 1u IC={Vin if Vin0 is None else Vin0}
R3e c3x 0 5m
* hot loop
{'Lhot vin d1a 10n' + chr(10)+'Rhd vin d1a 20' if par else 'Vhot vin d1a 0'}
Vd1 d1a d1 0
M1 d1 g1 sw {model}
Vd2 sw d2 0
M2 d2 g2 0 {model}
R3 ho g1 10
R4 g1 sw 10k
R5 lo g2 10
R6 g2 0 10k
* --- IR2104 behavioural: ton 680n, toff 150n, dead time 520n ---
{gates}
Ben en 0 V={sdexpr}
Bhc hc 0 V=V(hoc)*V(en)
Blc lc 0 V=V(loc)*V(en)
Bhn hn 0 V=1-V(hc)
Bln ln 0 V=1-V(lc)
S1 vb ho hc 0 SHI{drv}
S2 ho sw hn 0 SLO{drv}
S3 vcc lo lc 0 SHI{drv}
S4 lo 0 ln 0 SLO{drv}
Iqbs vb sw 55u
* supply and bootstrap
V12 v12 0 12
R12 v12 vcc 1
C7 vcc 0 10u IC=12
R7 vcc bx 2.2
D8 bx vb DUF
C6 vb sw 1u IC={cboot0}
* --- L1: flux model, L falls linearly 220 uH -> 116.6 uH at 5.1 A, floor 99 uH ---
Vl sw l1 0
Bphi 0 phi I=(V(l1)-V(l2))/{Lk}
Cphi phi 0 1u IC={phi:.6g}
Rphi phi 0 1e12
Bl l1 l2 I=abs(V(phi))<951.4 ? sgn(V(phi))*(220-sqrt(max(48400-40.6*abs(V(phi)),0)))/20.3 : sgn(V(phi))*(5.96+(abs(V(phi))-951.4)/99)
Rl l2 vout 63m
* C4, C5
C4 vout c4x {220*cs}u IC={vo}
R4e c4x c4y 33m
Vco c4y 0 0
C5 vout c5x 1u IC={vo}
R5e c5x 0 5m
* --- sheet D: battery path ---
Vbo vout vout_b 0
Vbo2 vout_b vout_b2 0
R8 vout g3 100k
C8g g3 batn 1.4n IC={vo}
D9 batn g3 DZ15
M3 jn g3 batn {model}
R2 batn 0 10m
{bat}
{extra}
.options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear maxord=2 itl4=60 {opts}
.save {save or 'v(sw) v(vin) v(vout) v(phi) i(vl) i(vd1) i(vd2) i(vbo) i(vsi) i(vic) i(vco) v(g1) v(g2) v(vb) v(vcc) v(d1) v(jp) v(jn) v(ho) v(lo) v(en) v(batn)'}
.tran {step} {tend:.6g} {ts:.6g} {step} uic
.end
"""
def run(net,name='x'):
    cir=f'{name}.cir'; raw=f'{name}.raw'
    if os.path.exists(raw): os.remove(raw)
    open(cir,'w').write(net)
    r=subprocess.run(['ngspice','-b','-r',raw,cir],capture_output=True,text=True)
    if not os.path.exists(raw): print(r.stdout[-1500:],r.stderr[-1500:]); raise SystemExit
    if 'too small' in r.stdout+r.stderr: print('WARN',name,(r.stdout+r.stderr)[-400:])
    b=open(raw,'rb').read(); i=b.index(b'Binary:\n'); h=b[:i].decode()
    names=re.findall(r'^\t\d+\t(\S+)\t',h,re.M); n=int(re.search(r'No. Points:\s*(\d+)',h).group(1))
    d=np.frombuffer(b[i+8:],dtype=np.float64)[:n*len(names)].reshape(n,-1)
    return {k.replace('v(','').replace(')','') if k.startswith('v(') else k:d[:,j] for j,k in enumerate(names)}
def avg(t,x): return np.trapezoid(x,t)/(t[-1]-t[0])
def rms(t,x): return np.sqrt(avg(t,x*x))
def ana(r):
    t=r['time']; il=r['i(vl)']; g=lambda k:r[k]
    o={}
    o['Io']=avg(t,g('i(vbo)')); o['Iin']=avg(t,g('i(vsi)')); o['Vin']=avg(t,g('vin')); o['Vj']=avg(t,g('jp')-g('jn')); o['Vout']=avg(t,g('vout'))
    o['dIL']=np.ptp(il); o['Ipk']=il.max(); o['Imin']=il.min()
    o['dVout_mV']=np.ptp(g('vout'))*1e3; o['dVin_mV']=np.ptp(g('vin'))*1e3
    o['Icin_rms']=rms(t,g('i(vic)')-avg(t,g('i(vic)'))); o['Ico_rms']=rms(t,g('i(vco)')-avg(t,g('i(vco)')))
    on=(g('g1')-g('sw'))>3; dt=np.gradient(t); o['Dgate']=(on*dt).sum()/dt.sum()
    o['Dsw']=avg(t,(g('sw')>g('vin')/2)*1.0)
    o['PQ1']=avg(t,(g('d1')-g('sw'))*g('i(vd1)')); o['PQ2']=avg(t,g('sw')*g('i(vd2)'))
    o['PL']=0.063*rms(t,il)**2; o['Pin']=avg(t,g('vin')*g('i(vsi)')); o['Pout']=avg(t,(g('jp')-g('jn'))*g('i(vbo)')); o['eff']=o['Pout']/o['Pin']*100
    vb=g('vb')-g('sw'); o['Vboot_min']=vb.min(); o['Vboot_rip_mV']=np.ptp(vb)*1e3
    o['drift']=0
    return o
def solve(name,Io=3.0,tol=0.02,**k):
    D=k.pop('D0',None) or (k['Vb']+Io*0.12)/k['Vin']+0.53e-6/T+0.01
    pts=[]
    for it in range(7):
        r=run(netlist(D=D,Io=Io,**k),name); o=ana(r); o['Dcmd']=D; pts.append((D,o['Io']))
        if abs(o['Io']-Io)<tol: break
        if len(pts)>1 and abs(pts[-1][1]-pts[-2][1])>1e-4: s=(pts[-1][1]-pts[-2][1])/(pts[-1][0]-pts[-2][0])
        else: s=k['Vin']/ (0.16+4*D*D)
        D+= (Io-o['Io'])/s
    return r,o
if __name__=='__main__':
    import time; a=time.time(); r,o=solve('t1',Vin=21.2,Vb=13.5); print(time.time()-a,len(r['time']))
    for k,v in o.items(): print(k,round(float(v),4))
