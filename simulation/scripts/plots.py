import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as p, numpy as np, csv
from sim import *; import cases
B,O,G_,INK,MUT='#2a78d6','#eb6834','#1baf7a','#0b0b0b','#52514e'
p.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#c3c2b7','axes.labelcolor':MUT,'xtick.color':MUT,'ytick.color':MUT,'text.color':INK,'axes.grid':True,'grid.color':'#e1e0d9','grid.linewidth':.7,'lines.linewidth':1.8,'axes.titlesize':12,'axes.titleweight':'bold','axes.titlelocation':'left','figure.facecolor':'white','legend.frameon':False})
def fin(f,n): f.tight_layout(); f.savefig(n,dpi=140); p.close(f)
# 1 steady
r=run(netlist(Vin=21.2,Vb=13.5,D=.6615,keep=3),'pl'); t=(r['time']-r['time'][0])*1e6
f,a=p.subplots(3,1,figsize=(9,7.6),sharex=True)
a[0].plot(t,r['sw'],color=B); a[0].set_title('Switch node voltage (V)')
a[1].plot(t,r['i(vl)'],color=B,label='inductor L1'); a[1].plot(t,r['i(vbo)'],color=O,label='to battery'); a[1].set_title('Current (A)'); a[1].legend(ncol=2,loc='upper right',bbox_to_anchor=(1,1.2))
a[2].plot(t,(r['vout']-r['vout'].mean())*1e3,color=B); a[2].set_title('VOUT ripple around its average (mV)'); a[2].set_xlabel('time (µs)')
fin(f,'fig1_steady.png')
# 2 edges before/after
import miller_net as M
f,a=p.subplots(2,1,figsize=(9,6.2),sharex=True)
for lab,c,kw in (('as drawn',O,{}),('with 1 nF + snubber',B,dict(c=1.0,sn=(10,1)))):
    r=run(M.net(**kw),'pe'); t=r['time']*1e9; sw=r['sw']; k=np.where((sw[:-1]<10)&(sw[1:]>=10))[0][0]; t=t-t[k]; w=(t>-60)&(t<240)
    a[0].plot(t[w],sw[w],color=c,label=lab,lw=1.4); a[1].plot(t[w],r['g2'][w],color=c,label=lab,lw=1.4)
a[0].axhline(60,color=MUT,lw=1,ls='--'); a[0].text(238,58.5,'60 V FET rating',ha='right',va='top',color=MUT); a[0].set_ylim(-3,64)
a[0].set_title('Switch node when Q1 turns on (V)'); a[0].legend(loc='center right')
a[1].axhline(1.5,color=MUT,lw=1,ls='--'); a[1].text(238,1.53,'1.5 V minimum threshold',ha='right',va='bottom',color=MUT); a[1].set_title('Q2 gate, which should stay off (V)'); a[1].set_xlabel('time from the edge (ns)'); fin(f,'fig2_edges.png')
# 3 startup
r=run(cases.case('start'),'start'); t=r['time']*1e3
f,a=p.subplots(1,2,figsize=(10,3.7)); w=t<.32
a[0].plot(t[w]*1e3,(r['vb']-r['sw'])[w],color=B); a[0].set_title('Bootstrap voltage, first 0.3 ms (V)'); a[0].set_xlabel('time (µs)')
a[1].plot(t,r['i(vl)'],color=B,lw=.5); a[1].set_title('Inductor current, duty ramped (A)'); a[1].set_xlabel('time (ms)'); fin(f,'fig3_start.png')
# 4 faults
f,a=p.subplots(2,2,figsize=(10,6.6)); a=a.ravel()
r=run(cases.case('short'),'short'); t=(r['time']-3e-4)*1e6; a[0].plot(t,r['i(vl)'],color=B,lw=1.4); a[0].axhline(5,color=MUT,lw=1,ls='--'); a[0].text(495,4.9,'5 A trip',ha='right',va='top',color=MUT); a[0].set_title('Battery short: inductor (A)'); a[0].set_ylim(0,7); a[0].set_xlabel('time from the short (µs)')
r=run(cases.case('unplug'),'unplug'); t=r['time']*1e3-.3; a[1].plot(t,r['vout'],color=B,lw=1.2); a[1].axhline(17.8,color=MUT,lw=1,ls='--'); a[1].text(11.6,17.7,'17.8 V: D3 can start to conduct',ha='right',va='top',color=MUT); a[1].set_ylim(13,18.5); a[1].set_title('Battery unplugged at 3 A: VOUT (V)'); a[1].set_xlabel('time from the unplug (ms)')
R={k:run(cases.case(k),k) for k in('revboost','revboost_de')}
for k,c,l in(('revboost',O,'Q2 still switching'),('revboost_de',B,'Q2 held off')):
    r=R[k]; t=r['time']*1e3-.5; a[2].plot(t,r['i(vbo)'],color=c,lw=1.2,label=l); a[3].plot(t,r['vin'],color=c,lw=1.2,label=l)
a[2].set_title('Duty cut 0.66 to 0.40: battery current (A)'); a[3].set_title('Same event: VIN_BUS (V)'); a[2].legend(loc='lower right'); a[3].axhline(30,color=MUT,lw=1,ls='--'); a[3].text(4.4,29.8,'30 V alert limit',ha='right',va='top',color=MUT); a[3].text(4.4,32.7,'Q2 still switching',ha='right',va='top',color=INK); a[3].text(4.4,25.3,'Q2 held off',ha='right',va='bottom',color=INK)
for x in a[2:]: x.set_xlabel('time from the duty step (ms)')
fin(f,'fig4_faults.png')
# 5 mppt
d=np.genfromtxt('mppt.csv',delimiter=',',names=True)
f,a=p.subplots(2,1,figsize=(9,5.8),sharex=True)
a[0].plot(d['t'],d['Pmax'],color=O,lw=1.6,label='available'); a[0].plot(d['t'],d['P'],color=B,label='taken'); a[0].set_title('Panel power after D1 (W)'); a[0].legend(ncol=2,loc='upper left'); a[0].set_ylim(0,55); a[0].text(7,31,'held by the 3 A limit',ha='center',color=MUT)
a[1].plot(d['t'],d['V'],color=B); a[1].set_title('VIN_BUS (V)'); a[1].set_xlabel('time (s)')
for x0,g in((0,'30 % sun'),(2,'80 %'),(4,'50 %'),(6,'100 %')): a[1].text(x0+.1,24.6,g,color=MUT)
a[1].set_ylim(17.5,25.4); fin(f,'fig5_mppt.png')
