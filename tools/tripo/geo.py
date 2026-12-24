"""Mesh helpers for the generated characters: clean-up, decimation, orthographic renders (embree), all in Blender axes
(x = character's left when it faces the viewer at -y, z up, metres-free units)."""
import numpy as np, trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector
def load(npz):
    d = np.load(npz); return d["v"].astype(np.float64), d["f"].astype(np.int64)
def biggest(v, f, keep=0.02):
    m = trimesh.Trimesh(v, f, process=False); cc = trimesh.graph.connected_components(m.face_adjacency, nodes=np.arange(len(f)), min_len=1)
    top = max(len(c) for c in cc); ok = np.concatenate([c for c in cc if len(c) >= keep * top]); m.update_faces(np.isin(np.arange(len(f)), ok)); m.remove_unreferenced_vertices()
    return np.asarray(m.vertices), np.asarray(m.faces), [len(c) for c in cc if len(c) >= 50]
def decimate(v, f, n, qual=0.3):
    import pymeshlab
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(vertex_matrix=v, face_matrix=f)); ms.meshing_merge_close_vertices()
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(n), qualitythr=qual, preservenormal=True, preservetopology=False, optimalplacement=True, planarquadric=True)
    ms.meshing_repair_non_manifold_edges(); m = ms.current_mesh(); return m.vertex_matrix(), m.face_matrix().astype(np.int64)
VIEWS = {"front": ((0, 1, 0), (1, 0, 0)), "back": ((0, -1, 0), (-1, 0, 0)), "left": ((-1, 0, 0), (0, 1, 0)), "right": ((1, 0, 0), (0, -1, 0)), "top": ((0, 0, -1), (1, 0, 0))}   # view direction, image right
def vnormals(v, f):
    m = trimesh.Trimesh(v, f, process=False); return np.asarray(m.vertex_normals)
class Shot:
    """Orthographic camera: pixel <-> world. ppm = pixels per unit, c = world point in the middle of the picture."""
    def __init__(s, view, w, h, ppm, c):
        d, r = VIEWS[view]; s.d = np.array(d, float); s.r = np.array(r, float); s.u = np.cross(s.r, s.d); s.w, s.h, s.ppm, s.c = w, h, ppm, np.array(c, float)
    def project(s, p):
        q = p - s.c; return q @ s.r * s.ppm + s.w / 2, s.h / 2 - q @ s.u * s.ppm, q @ s.d
    def rays(s):
        x = (np.arange(s.w) + 0.5 - s.w / 2) / s.ppm; y = (s.h / 2 - np.arange(s.h) - 0.5) / s.ppm; X, Y = np.meshgrid(x, y)
        return (s.c + X.reshape(-1, 1) * s.r + Y.reshape(-1, 1) * s.u - s.d * 5.0), np.broadcast_to(s.d, (s.w * s.h, 3))
def hit(v, f, shot):
    m = trimesh.Trimesh(v, f, process=False); o, d = shot.rays(); I = RayMeshIntersector(m); loc, ray, tri = I.intersects_location(o, d, multiple_hits=False)
    return ray, tri, loc
def clay(v, f, shot, vn=None, col=None, base=(0.74, 0.74, 0.75)):
    vn = vnormals(v, f) if vn is None else vn; ray, tri, loc = hit(v, f, shot); b = trimesh.triangles.points_to_barycentric(v[f[tri]], loc)
    n = (vn[f[tri]] * b[..., None]).sum(1); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    key = -shot.d * 0.75 + shot.u * 0.55 - shot.r * 0.35; key /= np.linalg.norm(key); fill = -shot.d * 0.6 + shot.r * 0.7 + shot.u * 0.1; fill /= np.linalg.norm(fill)
    l = 0.36 + 0.52 * np.clip(n @ key, 0, 1) + 0.18 * np.clip(n @ fill, 0, 1) + 0.08 * n[:, 2]
    c = np.array(base) if col is None else (col[f[tri]] * b[..., None]).sum(1)
    im = np.ones((shot.h * shot.w, 3)); im[ray] = np.clip(c * l[:, None], 0, 1) if col is None else np.clip(c, 0, 1)
    dep = np.full(shot.h * shot.w, np.inf); dep[ray] = (loc - shot.c) @ shot.d
    return (im.reshape(shot.h, shot.w, 3) * 255).astype(np.uint8), dep.reshape(shot.h, shot.w)
