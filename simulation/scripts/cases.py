import sys; from sim import *; import panel as P, pickle
def pan(net,G=1.0):
    vic=float(re.search(r'C1 vin c1x 220u IC=(\S+)',net).group(1))+0.4
    net=re.sub(r'Vs src 0 DC.*\n.*\nRs src1 vin.*\n',f"Iph 0 pc {P.IPH*G}\nRsh pc 0 {P.RSH:.6g}\nBpd pc 0 I={P.I0:.6g}*(exp(V(pc)/{P.A:.6g})-1)\nCpv pc 0 10n IC=VIC\nRpv pc pv {P.RS:.5g}\nVsi pv pvd 0\nCpv2 pvd 0 1n IC=VIC\nD1 pvd vin DSK\n.model DSK D(Is=1u N=1.1 Rs=7m Cjo=600p BV=60)\nD2 0 vin DT28\n",net)
    return net.replace('VIC',f'{vic:.3f}')
FAULT="""* sheet E2: LM393 trips, 1.3 us comparator + 0.22 us IR2104 shutdown as one RC
R16 batn oc 1k
C19 oc 0 1n
R17 vout ovd 53.6k
R18 ovd 0 10k
C20 ovd 0 1n IC=2.13
Bf fr 0 V=(V(oc)>0.0503 || V(ovd)>2.5) ? 1 : 0
Rf fr fd 2.2k
Cf fd 0 1n
D3 0 vout DT16
Rlog vout 0 700
"""
EN='V(fd)<0.5 ? 1 : 0'
def sawgate(dexpr,sync='1',extra=''):
    # gate commands from a sawtooth, delays: HO 0.68/0.15 us, dead time 0.53 us
    a,b=0.68e-6/T,0.15e-6/T
    return f"""Vsaw saw 0 PULSE(0 1 0 {T-2e-9:.8g} 1n 1n {T:.8g})
Bd dcmd 0 V={dexpr}
Bho hoc 0 V=(V(saw)>{a:.6f} && V(saw)<V(dcmd)+{b:.6f}) ? 1 : 0
Blo loc 0 V=((V(saw)>V(dcmd)+{a:.6f} || V(saw)<{b:.6f}) && ({sync})>0.5) ? 1 : 0
"""
def case(n):
    if n=='edge':
        return netlist(Vin=21.2,Vb=13.5,D=.6612,cyc=14,keep=2.2,par=True,drv='T',step='1n',cboot0=11.74,iL0=2.52,Vout0=13.565)
    if n=='edgemin':
        return netlist(Vin=21.2,Vb=13.5,D=.6612,cyc=14,keep=2.2,par=False,step='1n',cboot0=11.74,iL0=2.52,Vout0=13.565)
    if n.startswith('de'):
        io={'de150':.15,'de50':.05,'de300':.30}[n]; Dd={'de150':.42,'de50':.25,'de300':.57}[n]
        return netlist(Vin=22.5,Vb=13.2,Io=io,D=Dd,cyc=250,keep=4,sync=False,iL0=0)
    if n=='synclow':
        return netlist(Vin=22.5,Vb=13.2,Io=.15,D=.6035,cyc=300,keep=4,sync=True,iL0=0.15)
    if n=='start':
        # 5 refresh pulses of 2 us, then diode-emulation soft start with duty ramp
        g=sawgate(f'time<8*{T} ? -1 : min(0.05+(time-8*{T})*110,0.60)','0').replace('Blo loc',f'Blo_ loc_')
        g+=f"Bref loc 0 V=(time>{2*T} && time<{7*T} && V(saw)>0.2 && V(saw)<{0.2+2e-6/T:.6f}) ? 1 : 0\n"
        return pan(netlist(Vin=24.6,Vb=12.6,Io=0,gates=g,iL0=0,cboot0=0,Vout0=12.6,tend=8e-3,tsave=0,step='60n'))
    g=sawgate
    if n=='short':
        b="Vj vout_b2 jp 0\nLw jp jx 0.2u\nRw jx emfs 3m\nSsh emfs jn sc 0 SSH\nVsc sc 0 PWL(0 0 0.3m 0 0.3001m 1)\n.model SSH SW(Vt=.5 Vh=.1 Ron=2m Roff=1G)\nSb jp emf sc 0 SBT\n.model SBT SW(Vt=.5 Vh=-.1 Ron=1G Roff=25m)\nVemf emf rb DC 13.365\nRb rb jn 20m"
        b=b.replace("Sb jp emf sc 0 SBT\n.model SBT SW(Vt=.5 Vh=-.1 Ron=1G Roff=25m)","Vsn scn 0 PWL(0 1 0.3m 1 0.3001m 0)\nSb jp emf scn 0 SBT\n.model SBT SW(Vt=.5 Vh=.1 Ron=25m Roff=1G)")
        return pan(netlist(Vin=21.2,Vb=13.5,D=.6612,vbat_net=b,extra=FAULT,sdexpr=EN,tend=0.8e-3,tsave=0.2e-3,step='20n'))
    if n=='unplug':
        b="Vj vout_b2 jp 0\nVsn scn 0 PWL(0 1 0.3m 1 0.3001m 0)\nSb jp emf scn 0 SBT\n.model SBT SW(Vt=.5 Vh=.1 Ron=25m Roff=1G)\nRjj jp jn 1Meg\nVemf emf rb DC 13.365\nRb rb jn 20m"
        return pan(netlist(Vin=21.2,Vb=13.5,D=.6612,Lk=1.0,cs=0.8,vbat_net=b,extra=FAULT,sdexpr=EN,tend=12e-3,tsave=0.2e-3,step='100n'))
    if n=='runaway':
        return pan(netlist(Vin=21.2,Vb=13.5,Lk=0.8,gates=g('time<0.3m ? 0.6612 : 0.9294'),extra=FAULT,sdexpr=EN,tend=1.0e-3,tsave=0.2e-3,step='20n'))
    if n=='revboost':
        return pan(netlist(Vin=21.2,Vb=13.5,gates=g('time<0.5m ? 0.66 : 0.40'),extra=FAULT,sdexpr=EN,tend=5e-3,tsave=0.2e-3,step='60n',Io=3))
    if n=='revboost_de':
        return pan(netlist(Vin=21.2,Vb=13.5,gates=g('time<0.5m ? 0.66 : 0.40','time<0.5m ? 1 : 0'),extra=FAULT,sdexpr=EN,tend=5e-3,tsave=0.2e-3,step='60n',Io=3))
    if n=='slew':
        return pan(netlist(Vin=21.2,Vb=13.5,gates=g('0.66-floor(max(time-0.5m,0)/1m+0.999)/255'),extra=FAULT,sdexpr=EN,tend=8e-3,tsave=0.2e-3,step='60n',Io=3))
if __name__=='__main__':
    n=sys.argv[1]; r=run(case(n),n); t=r['time']
    vb=r['vb']-r['sw']; L=[n,len(t)]
    for k in('i(vl)','vin','vout','i(vbo)','sw'): L.append(f"{k} {r[k].min():.3f}..{r[k].max():.3f}")
    L.append(f"vboot {vb.min():.2f}..{vb.max():.2f} vcc_min {r['vcc'].min():.2f}")
    if n[:2] in('ed','de','sy'):
        o=ana(r); L.append({k:round(float(o[k]),4) for k in('Io','Vin','dIL','Imin','Ipk','Vout','PQ1','PQ2','eff','Vboot_min')})
    print(*L,sep=' | ')
