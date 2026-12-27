import sys
from sexp import *
FP='/usr/share/kicad/footprints/'
for spec in sys.argv[1:]:
    lib,name=spec.split(':')
    t=parse(open(f'{FP}{lib}.pretty/{name}.kicad_mod').read())
    pads=[(p[1],p[3] if len(p)>3 else '',find1(p,'at')[1:],find1(p,'size')[1:]) for p in find(t,'pad')]
    xs=[];ys=[]
    for k in ('fp_line','fp_rect','fp_circle','fp_poly','fp_arc'):
        for g in find(t,k):
            if find1(g,'layer')[1]=='F.CrtYd':
                for kk in ('start','end','center','mid'):
                    e=find1(g,kk)
                    if e: xs.append(float(e[1])); ys.append(float(e[2]))
    print('==',name,'crtyd x[%.2f,%.2f] y[%.2f,%.2f]'%(min(xs),max(xs),min(ys),max(ys)) if xs else '')
    print('   ',[(p[0],p[2],p[3]) for p in pads][:12])
