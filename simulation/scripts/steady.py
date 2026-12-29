from sim import *
import json
C={'MPP':(21.2,13.5),'Cold':(24,14.5),'Hot':(16.7,14.0),'Voc':(28,14.0)}
out={}
for n,(vi,vb) in C.items():
    for lk in (1.0,0.8):
        r,o=solve(f's_{n}_{int(lk*100)}',Vin=vi,Vb=vb,Lk=lk); o={k:float(v) for k,v in o.items()}; out[f'{n}_{lk}']=o
        print(n,lk,{k:round(o[k],4) for k in('Io','Vin','Vj','Dcmd','Dgate','dIL','Ipk','dVout_mV','dVin_mV','Icin_rms','Ico_rms','PQ1','PQ2','eff','Vboot_min')})
# convergence
r,o=solve('conv',Vin=21.2,Vb=13.5,step='10n',cyc=400); print('fine/long',{k:round(float(o[k]),4) for k in('Io','Vin','Dcmd','dIL','Ipk','dVout_mV','dVin_mV','Icin_rms','PQ1','PQ2','eff','Vboot_min')})
r,o=solve('typ',Vin=21.2,Vb=13.5,model='QTYP',drv='T'); print('typ parts',{k:round(float(o[k]),4) for k in('Io','PQ1','PQ2','eff')})
# duty cap
for vb in (14.98,14.02):
    r=run(netlist(Vin=16.7,Vb=vb,D=237/255,Io=1.0 if vb>14.5 else 3,cyc=400,Rsrc=0.5),'cap'); o=ana(r); out[f'cap_{vb}']={k:float(v) for k,v in o.items()}
    print('cap',vb,{k:round(float(o[k]),4) for k in('Io','Vin','Vj','Dgate','dIL','Vboot_min','Vboot_rip_mV')})
# one LSB, stiff
r=run(netlist(Vin=21.2,Vb=13.5,D=.6615+1/255,cyc=400,Rsrc=0.05,Iin=1.96),'lsb');a1=ana(r)
r=run(netlist(Vin=21.2,Vb=13.5,D=.6615,cyc=400,Rsrc=0.05,Iin=1.96),'lsb');a0=ana(r)
print('LSB stiff dI',a1['Io']-a0['Io'])
json.dump(out,open('steady.json','w'),indent=1)
