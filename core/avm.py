"""Tiny AS2 action interpreter used only to test modc output."""
import struct
class Obj(dict):
    pass
def run(code, env, trace=None):
    st=[]; p=0
    def cs(d,q):
        e=d.index(b'\0',q); return d[q:e].decode(),e+1
    while p<len(code):
        o=code[p]; p+=1
        if o==0: break
        if o>=0x80:
            ln=struct.unpack_from('<H',code,p)[0]; p+=2; b=code[p:p+ln]; p+=ln
        if o==0x96:
            r=0
            while r<len(b):
                t=b[r]; r+=1
                if t==0: s,r=cs(b,r); st.append(s)
                elif t==2: st.append(None)
                elif t==3: st.append('<undef>')
                elif t==5: st.append(bool(b[r])); r+=1
                elif t==6: d=b[r+4:r+8]+b[r:r+4]; st.append(struct.unpack('<d',d)[0]); r+=8
                elif t==7: st.append(struct.unpack_from('<i',b,r)[0]); r+=4
        elif o==0x9B:
            n,r=cs(b,0); cnt=struct.unpack_from('<H',b,r)[0]; r+=2; ps=[]
            for _ in range(cnt): s,r=cs(b,r); ps.append(s)
            size=struct.unpack_from('<H',b,r)[0]; body=code[p:p+size]; p+=size
            def mk(ps=ps,body=body):
                def f(this,args):
                    e=Obj(env_locals=True); loc={}
                    for i,nm in enumerate(ps): loc[nm]=args[i] if i<len(args) else '<undef>'
                    return run(body,(loc,env),None) if False else run_fn(body,loc,env,this)
                return f
            st.append(mk())
        elif o==0x17: st.pop()
        elif o==0x4C: st.append(st[-1])
        elif o==0x12: st.append(not st.pop())
        elif o in (0x47,0x0B,0x0C,0x0D,0x3F,0x49,0x66,0x48,0x67):
            b2=st.pop(); a=st.pop()
            if o==0x47: st.append(a+b2)
            elif o==0x0B: st.append(a-b2)
            elif o==0x0C: st.append(a*b2)
            elif o==0x0D: st.append(a/b2)
            elif o==0x3F: st.append(a%b2)
            elif o in (0x49,0x66): st.append(a==b2)
            elif o==0x48: st.append(a<b2)
            else: st.append(a>b2)
        elif o==0x9D:
            off=struct.unpack_from('<h',b)[0]
            if st.pop(): p+=off
        elif o==0x99: p+=struct.unpack_from('<h',b)[0]
        elif o==0x1C:
            n=st.pop(); st.append(lookup(env,n))
        elif o==0x1D:
            v=st.pop(); n=st.pop(); assign(env,n,v)
        elif o in (0x3C,0x41):
            v=st.pop() if o==0x3C else '<undef>'; n=st.pop(); env_local(env)[n]=v
        elif o==0x4E:
            n=st.pop(); ob=st.pop(); st.append(ob[n])
        elif o==0x4F:
            v=st.pop(); n=st.pop(); ob=st.pop(); ob[n]=v
        elif o==0x43:
            c=st.pop(); ob=Obj()
            for _ in range(c): v=st.pop(); n=st.pop(); ob[n]=v
            st.append(ob)
        elif o==0x42:
            c=st.pop(); st.append([st.pop() for _ in range(c)])
        elif o==0x3D:
            n=st.pop(); c=st.pop(); args=[st.pop() for _ in range(c)]; st.append(lookup(env,n)(None,args))
        elif o==0x52:
            n=st.pop(); ob=st.pop(); c=st.pop(); args=[st.pop() for _ in range(c)]; st.append(ob[n](ob,args))
        elif o==0x3E: return st.pop()
        else: raise Exception('op %x'%o)
    return None
def env_local(env): return env[0]
def lookup(env,n):
    while env:
        if n in env[0]: return env[0][n]
        env=env[1]
    raise KeyError(n)
def assign(env,n,v):
    e=env
    while e:
        if n in e[0]: e[0][n]=v; return
        e=e[1]
    env[0][n]=v
def run_fn(body,loc,env,this):
    return run(body,(loc,env))
