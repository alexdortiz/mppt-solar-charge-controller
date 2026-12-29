from sim import *
def net(c=0,sn=None,**k):
    s=netlist(Vin=21.2,Vb=13.5,D=.6612,cyc=8,keep=1.05,par=True,drv='T',step='1n',cboot0=11.74,iL0=2.52,Vout0=13.565)
    if c: s=s.replace('R6 g2 0 10k',f'R6 g2 0 10k\nC23 g2 0 {c}n')
    if sn: s=s.replace('Vl sw l1 0',f'R27 sw snx {sn[0]}\nC24 snx 0 {sn[1]}n IC=0\nVl sw l1 0')
    return s
