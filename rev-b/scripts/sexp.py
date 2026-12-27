import re
class Sym(str):
    pass
_tok = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))', re.S)
def parse(text):
    stack=[[]]; pos=0
    while True:
        m=_tok.match(text,pos)
        if not m or m.end()==pos:
            break
        pos=m.end()
        o,c,s,a=m.groups()
        if o: stack.append([])
        elif c:
            x=stack.pop(); stack[-1].append(x)
        elif s is not None: stack[-1].append(s[1:-1].encode().decode('unicode_escape') if '\\' in s else s[1:-1])
        elif a is not None: stack[-1].append(Sym(a))
    return stack[0][0] if len(stack[0])==1 else stack[0]
def q(s):
    return '"'+str(s).replace('\\','\\\\').replace('"','\\"').replace('\n','\\n')+'"'
def dump(x, ind=0):
    if isinstance(x,list):
        if not x: return '()'
        simple = all(not isinstance(e,list) for e in x)
        if simple and len(x)<12:
            return '('+' '.join(dump(e) for e in x)+')'
        out='('+dump(x[0])
        for e in x[1:]:
            if isinstance(e,list): out+='\n'+'\t'*(ind+1)+dump(e,ind+1)
            else: out+=' '+dump(e)
        return out+'\n'+'\t'*ind+')'
    if isinstance(x,Sym): return str(x)
    if isinstance(x,bool): return 'yes' if x else 'no'
    if isinstance(x,(int,)): return str(x)
    if isinstance(x,float):
        s=('%.4f'%x).rstrip('0').rstrip('.'); return s if s not in('-0','') else '0'
    return q(x)
def find(x,key):
    return [e for e in x if isinstance(e,list) and e and e[0]==key]
def find1(x,key):
    r=find(x,key); return r[0] if r else None
