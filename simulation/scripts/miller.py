import sys; from sim import *
V={'base':{}, 'vthmin':{'v':1.5}, 'TT2n':{'tt':2}, 'TT2n_noL':{'tt':2,'par':False}, 'R3_47':{'v':1.5,'r3':47},'C1n':{'v':1.5,'c':1.0},'C2n2':{'v':1.5,'c':2.2},'C2n2typ':{'c':2.2},'C2n2_mindrv':{'v':1.5,'c':2.2,'drv':''},'R3_47_C2n2':{'v':1.5,'c':2.2,'r3':47},'vth_mindrv':{'v':1.5,'drv':''},'fine':{'st':'0.3n'}}
V.update({f'{a}_{b}':{**x,**y} for a,x in {'snub':{'sn':(10,1)},'snub_C1':{'sn':(10,1),'c':1.0},'snub_C1_R22':{'sn':(10,1),'c':1.0,'r3':22},'snub_R22':{'sn':(10,1),'r3':22}}.items() for b,y in {'typ':{},'vmin':{'v':1.5},'L20':{'v':1.5,'L':20},'V28':{'v':1.5,'vi':28}}.items()})
V['none_V28']={'vi':28,'c':0.001}; V['none_L20']={'L':20}
n=sys.argv[1]; o=V[n]
# last 1.15 cycles only at fine step: capture both edges
s=netlist(Vin=o.get('vi',21.2),Vb=13.5,D=.6612 if 'vi' not in o else .505,cyc=8,keep=1.05,par=o.get('par',True),drv=o.get('drv','T'),step=o.get('st','1n'),cboot0=11.74,iL0=2.52,Vout0=13.565)
lib=open('models.lib').read()
if 'v' in o: lib=lib.replace('Vto=2.0',f"Vto={o['v']}")
if 'tt' in o: lib=lib.replace('TT=15n',f"TT={o['tt']}n")
open(f'm_{n}.lib','w').write(lib); s=s.replace('models.lib',f'm_{n}.lib')
if 'c' in o: s=s.replace('R6 g2 0 10k',f"R6 g2 0 10k\nC23 g2 0 {o['c']}n")
if 'r3' in o: s=s.replace('R3 ho g1 10',f"R3 ho g1 {o['r3']}")
if 'L' in o: s=s.replace('Lhot vin d1a 10n',f"Lhot vin d1a {o['L']}n")
if 'sn' in o: s=s.replace('Vl sw l1 0',f"R27 sw snx {o['sn'][0]}\nC24 snx 0 {o['sn'][1]}n IC=0\nVl sw l1 0")
r=run(s,'m_'+n); t=r['time']*1e9; sw=r['sw']; hs=r['g1']-sw; g2=r['g2']
k=np.where((sw[:-1]<10)&(sw[1:]>=10))[0][0]; a=ana(r)
w=(t>t[k]-60)&(t<t[k]+200)
th=2 if o.get('v',2)==2 else 1.5
off=t[(g2<th)&(t<t[k])&(t>t[k]-650)]; on=t[(hs>th)&(t>t[k]-500)][0]
print(f"{n:12s} g2pk {g2[w].max():.2f} swpk {sw[w].max():.1f} hs_max {hs.max():.1f} iQ1pk {r['i(vd1)'][w].max():.1f}A dead {on-off[0]:.0f}ns rise10-90 {t[w][np.argmax(sw[w]>19)]-t[w][np.argmax(sw[w]>2.1)]:.1f}ns PQ1 {a['PQ1']*1e3:.0f} PQ2 {a['PQ2']*1e3:.0f} mW")
