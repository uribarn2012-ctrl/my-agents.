"""Minimal glTF 2.0 binary (.glb) writer used by gen_world.py.
Input geometry is in Unreal axes (X forward, Y right, Z up) and METERS.
glTF is Y-up right-handed; Unreal's importer maps glTF (x,y,z) -> UE (x,z,y)*100,
so we write glTF = (X, Z, Y)."""
import json, struct
import numpy as np

def _to_gltf(v):
    v = np.asarray(v, dtype=np.float64)
    return np.stack([v[:, 0], v[:, 2], v[:, 1]], axis=1)

def fix_winding(pos_g, nrm_g, idx):
    a, b, c = pos_g[idx[:, 0]], pos_g[idx[:, 1]], pos_g[idx[:, 2]]
    fn = np.cross(b - a, c - a)
    vn = nrm_g[idx[:, 0]] + nrm_g[idx[:, 1]] + nrm_g[idx[:, 2]]
    flip = np.einsum('ij,ij->i', fn, vn) < 0
    idx = idx.copy()
    idx[flip, 1], idx[flip, 2] = idx[flip, 2].copy(), idx[flip, 1].copy()
    return idx

def write_glb(path, prims, flip_winding_check=True):
    """prims: list of dict(material=str, pos=(N,3) m UE axes, nrm=(N,3), uv0=(N,2), uv1=(N,2)|None,
    col=(N,4)|None, idx=(M,3))"""
    bin_chunks, views, accessors, gl_prims, materials = [], [], [], [], []
    offset = 0
    def add(arr, comp, typ, target, minmax=False):
        nonlocal offset
        data = np.ascontiguousarray(arr).tobytes()
        pad = (4 - len(data) % 4) % 4
        bin_chunks.append(data + b'\x00' * pad)
        views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data), **({"target": target} if target else {})})
        offset += len(data) + pad
        acc = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            acc["min"] = [float(x) for x in arr.min(axis=0)]
            acc["max"] = [float(x) for x in arr.max(axis=0)]
        accessors.append(acc)
        return len(accessors) - 1
    for p in prims:
        if p["material"] not in materials:
            materials.append(p["material"])
        pos = _to_gltf(p["pos"]).astype(np.float32)
        nrm = _to_gltf(p["nrm"])
        nrm = (nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)).astype(np.float32)
        idx = np.asarray(p["idx"], dtype=np.uint32)
        if flip_winding_check:
            idx = fix_winding(pos.astype(np.float64), nrm.astype(np.float64), idx)
        attrs = {"POSITION": add(pos, 5126, "VEC3", 34962, True), "NORMAL": add(nrm, 5126, "VEC3", 34962)}
        attrs["TEXCOORD_0"] = add(np.asarray(p["uv0"], np.float32), 5126, "VEC2", 34962)
        if p.get("uv1") is not None:
            attrs["TEXCOORD_1"] = add(np.asarray(p["uv1"], np.float32), 5126, "VEC2", 34962)
        if p.get("uv2") is not None:
            attrs["TEXCOORD_2"] = add(np.asarray(p["uv2"], np.float32), 5126, "VEC2", 34962)
        if p.get("col") is not None:
            attrs["COLOR_0"] = add(np.asarray(p["col"], np.float32), 5126, "VEC4", 34962)
        ia = add(idx.reshape(-1), 5125, "SCALAR", 34963)
        gl_prims.append({"attributes": attrs, "indices": ia, "material": materials.index(p["material"])})
    gltf = {"asset": {"version": "2.0", "generator": "frost-gen"}, "scene": 0, "scenes": [{"nodes": [0]}],
            "nodes": [{"mesh": 0}], "meshes": [{"primitives": gl_prims}],
            "materials": [{"name": m, "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.8, 0.8, 1], "metallicFactor": 0, "roughnessFactor": 0.6}} for m in materials],
            "buffers": [{"byteLength": offset}], "bufferViews": views, "accessors": accessors}
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((4 - len(js) % 4) % 4)
    binb = b''.join(bin_chunks)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
        f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)
