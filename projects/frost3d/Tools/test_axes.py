import sys, numpy as np
sys.path.insert(0, r"C:\Frost3D\Tools")
from glb import write_glb
# a box 10m along +X, 2m along +Y, 0.5m along +Z (UE axes, meters), normals outward
X, Y, Z = 10.0, 2.0, 0.5
v = np.array([[x, y, z] for x in (0, X) for y in (0, Y) for z in (0, Z)], float)
faces = [(0,1,3,2,(-1,0,0)), (4,6,7,5,(1,0,0)), (0,4,5,1,(0,-1,0)), (2,3,7,6,(0,1,0)), (0,2,6,4,(0,0,-1)), (1,5,7,3,(0,0,1))]
pos, nrm, idx = [], [], []
for a,b,c,d,n in faces:
    base = len(pos); pos += [v[a], v[b], v[c], v[d]]; nrm += [n]*4
    idx += [(base, base+1, base+2), (base, base+2, base+3)]
write_glb(r"C:\Frost3D\Generated\test_axes.glb", [dict(material="M_Test", pos=np.array(pos), nrm=np.array(nrm, float), uv0=np.zeros((len(pos),2)), idx=np.array(idx))])
print("ok")
