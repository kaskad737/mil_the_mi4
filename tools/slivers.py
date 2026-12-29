"""Uneven places of the mesh: long thin triangles and vertices where many edges meet, per part. Tubes and struts are long by nature; look at the skin, panels and doors.
python3 mil_the_mi4/tools/slivers.py [parts to print, 20]. Takes over a minute, it rebuilds the meshes."""
import sys, numpy as np, bake as K, cas
from collections import defaultdict
from meshlib import Charts
def rep(name,m,off={}):
    D=defaultdict(list)
    for g in m.g:
        P=g[0]; F=g[2]
        if not len(F): continue
        T=P[F]; e=np.linalg.norm(T-np.roll(T,-1,1),axis=2); a=np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)/2; L=e.max(1); h=2*a/np.maximum(L,1e-9); asp=L/np.maximum(h,1e-6)
        _,ix=np.unique(np.round(P,4),axis=0,return_inverse=True); val=np.bincount(ix.reshape(-1)[F].reshape(-1)).max()
        D[(g[3],g[4])].append((len(F),int(((asp>12)&(L>.12)).sum()),int((a<1e-8).sum()),val,round(float(asp.max())),T.mean((0,1)).round(2).tolist()))
    R=sorted(((sum(x[1] for x in v),sum(x[0] for x in v),max(x[3] for x in v),sum(x[2] for x in v),k[0],v[0][5]) for k,v in D.items()),reverse=True)
    print("==",name,"треуг",sum(r[1] for r in R),"тонких",sum(r[0] for r in R)); [print("  тонких %d из %d, лучей в вершине %d, пустых %d  %s %s"%r) for r in R[:int((sys.argv[1:] or [20])[0])] if r[0] or r[2]>12]
if __name__=="__main__":
    c,d,_=K.meshes()
    print({k:len(v) if hasattr(v,'__len__') else v for k,v in d.items()})
    rep("снаружи LOD0",d["out"][0]); rep("снаружи LOD1",d["out"][1]); rep("снаружи LOD2",d["out"][2]); rep("пилоты",d["pits"]); rep("салон",d["ins"][1])
    cc=Charts(); [rep("подвеска+дверь LOD%d"%l,cas.racks(cc,cas.MX,l)) for l in (0,1)]
