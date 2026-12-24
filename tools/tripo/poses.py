"""Pose check: skinned vertices of some clips -> npz (runs in Blender's python). poses.py <rid> <out.npz> clip:frame ..."""
import sys, os; sys.argv, a = sys.argv[:1], sys.argv[1:]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))
import bpy, numpy as np, build_riders as B
rid, out, want = a[0], a[1], [x.split(":") for x in a[2:]]
B.load_mocap(); B.load_abs([rid]); B.reset(); s = B.RIDERS[rid]; body, j = B.build_mesh(rid, s); rig = B.build_armature(rid, j); body.parent = rig; body.modifiers.new("Armature", "ARMATURE").object = rig
B.make_actions(rig, s["victory"], rid); res = {}
def grab(name):
    dg = bpy.context.evaluated_depsgraph_get(); o = body.evaluated_get(dg); me = o.to_mesh(); v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", v); res[name] = v.reshape(-1, 3).copy(); o.to_mesh_clear()
for c, fr in want:
    if c == "rest":
        rig.animation_data.action = None
        for t in rig.animation_data.nla_tracks: t.mute = True
        for pb in rig.pose.bones: pb.matrix_basis.identity()
    else:
        rig.animation_data.action = bpy.data.actions[c]
    bpy.context.scene.frame_set(int(fr)); bpy.context.view_layer.update(); grab(c + "_" + fr)
np.savez_compressed(out, **res); print("poses", list(res))
