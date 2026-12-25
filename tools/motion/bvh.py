import numpy as np
U=.0564444
def rot(ax,a):
    c,s=np.cos(a),np.sin(a);o,z=np.ones_like(a),np.zeros_like(a)
    m={'X':[o,z,z,z,c,-s,z,s,c],'Y':[c,z,s,z,o,z,-s,z,c],'Z':[c,-s,z,s,c,z,z,z,o]}[ax]
    return np.stack(m,-1).reshape(a.shape+(3,3))
def load(p):
    tk=open(p).read().split();i=0;J=[];st=[];ch=0
    while tk[i]!='MOTION':
        t=tk[i]
        if t in('ROOT','JOINT'):J.append(dict(n=tk[i+1],p=st[-1] if st else -1));cur=len(J)-1;i+=2
        elif t=='End':cur=None;i+=2
        elif t=='{':st.append(cur if cur is not None else -9);i+=1
        elif t=='}':st.pop();i+=1
        elif t=='OFFSET':
            if st[-1]!=-9:J[st[-1]]['o']=np.array(list(map(float,tk[i+1:i+4])))
            i+=4
        elif t=='CHANNELS':
            n=int(tk[i+1]);J[st[-1]]['c']=(ch,tk[i+2:i+2+n]);ch+=n;i+=2+n
        else:i+=1
    n=int(tk[i+2]);dt=float(tk[i+5]);d=np.array(tk[i+6:i+6+n*ch],float).reshape(n,ch)
    R,P,names=[],[],[j['n'] for j in J]
    for j in J:
        s,c=j['c'];r=np.broadcast_to(np.eye(3),(n,3,3)).copy();pos=np.broadcast_to(j['o'],(n,3)).copy()
        for k,x in enumerate(c):
            if x.endswith('position'):pos['XYZ'.index(x[0])if 0 else (slice(None),'XYZ'.index(x[0]))]=d[:,s+k]
            else:r=r@rot(x[0],np.radians(d[:,s+k]))
        if j['p']<0:R.append(r);P.append(pos)
        else:R.append(R[j['p']]@r);P.append(P[j['p']]+np.einsum('nij,nj->ni',R[j['p']],pos))
    return names,np.stack(R,1),np.stack(P,1)*U,dt
