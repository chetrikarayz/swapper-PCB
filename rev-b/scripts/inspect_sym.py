import sys
from sexp import *
SYMDIR='/usr/share/kicad/symbols/'
def load(lib,name):
    t=parse(open(SYMDIR+lib+'.kicad_sym').read())
    for s in find(t,'symbol'):
        if s[1]==name: return t,s
for spec in sys.argv[1:]:
    lib,name=spec.split(':')
    t,s=load(lib,name)
    ext=find1(s,'extends')
    print('==',spec,'extends',ext[1] if ext else None)
    src=s
    if ext:
        src=[x for x in find(t,'symbol') if x[1]==ext[1]][0]
    for u in find(src,'symbol'):
        for p in find(u,'pin'):
            at=find1(p,'at'); nm=find1(p,'name'); nu=find1(p,'number')
            print('   pin',nu[1],nm[1],p[1],at[1:], 'unit',u[1])
