import bpy, bmesh, math, sys
import numpy as np
from mathutils import Vector, Matrix

import os
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
SRC = argv[0] if argv else r"C:\AI\RS-Models\sword_source.glb"
NAME = argv[1] if len(argv) > 1 else "sword"
OUT = os.path.join(r"C:\AI\RS-Models", NAME + ".blend")
TARGET_TRIS = 400          # typical RS item budget
LENGTH = 110.0             # tip-to-pommel in RS units (1 Blender unit = 1 RS unit)
HAND = Vector((-32.2849, 0.0, 84.0625))   # weapon-hand anchor used by the add-on's SWORD preset

for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
obj.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# --- orient: long axis -> +Z, blade (flat end) up, flat side facing Y
me = obj.data
V = np.array([v.co[:] for v in me.vertices])
c = V.mean(0); U, S, Vt = np.linalg.svd(V - c, full_matrices=False)
R = np.array([Vt[1], Vt[2], Vt[0]])  # rows: new X,Y,Z
P = (V - c) @ R.T
L = P[:, 2]; edges = np.linspace(L.min(), L.max(), 21)
def seg(i):
    m = (L >= edges[i]) & (L <= edges[i+1]); return P[m]
thick = np.array([np.ptp(seg(i)[:, 1]) if len(seg(i)) else 0 for i in range(20)])
wid = np.array([np.ptp(seg(i)[:, 0]) if len(seg(i)) else 0 for i in range(20)])
# PCA already puts blade width on X and thickness on Y. Blade = the wider half -> must be on +Z.
if wid[:10].mean() > wid[10:].mean():
    P[:, 2] *= -1; P[:, 1] *= -1
print("ORIENT wid low/high halves: %.3f / %.3f" % (wid[:10].mean(), wid[10:].mean()))
for v, p in zip(me.vertices, P): v.co = Vector(p.tolist())
me.update()

# --- scale to LENGTH
L = P[:, 2]; s = LENGTH / np.ptp(L)
for v in me.vertices: v.co *= s
P *= s; L = P[:, 2]; edges = np.linspace(L.min(), L.max(), 21)

# find guard (biggest cross-section) and grip range
area = np.array([np.ptp(P[(L >= edges[i]) & (L <= edges[i+1])][:, 0]) * np.ptp(P[(L >= edges[i]) & (L <= edges[i+1])][:, 1])
                 if ((L >= edges[i]) & (L <= edges[i+1])).sum() > 2 else 0 for i in range(20)])
g = int(np.argmax(area[:12]))                       # guard lives in the lower part
guard_lo, guard_hi = edges[g] - 0.5 * (edges[1]-edges[0]), edges[g+1] + 0.5 * (edges[1]-edges[0])
pommel_hi = L.min() + 0.06 * LENGTH
grip_center = (pommel_hi + guard_lo) / 2

# --- reduce polys
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.05); bpy.ops.mesh.quads_convert_to_tris()
bpy.ops.object.mode_set(mode='OBJECT')
hp = obj.copy(); hp.data = obj.data.copy(); hp.name = "Sword_HighPoly_Reference"
bpy.context.collection.objects.link(hp); hp.hide_set(True); hp.hide_render = True
obj.name = "Sword_RS"
dec = obj.modifiers.new("Decimate", 'DECIMATE'); dec.ratio = min(1.0, TARGET_TRIS / len(obj.data.polygons))
bpy.ops.object.modifier_apply(modifier=dec.name)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
for p in obj.data.polygons: p.use_smooth = False

# --- RS-style palette (face colors come from each material's Base Color)
def mat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*rgb, 1)
    m.diffuse_color = (*rgb, 1); m.blend_method = 'OPAQUE'; return m
pal = [mat("Blade_Steel", (0.42, 0.44, 0.47)), mat("Blade_Edge", (0.75, 0.77, 0.80)),
       mat("Guard_Bronze", (0.45, 0.30, 0.12)), mat("Grip_Leather", (0.12, 0.07, 0.04)),
       mat("Pommel_Bronze", (0.45, 0.30, 0.12))]
for m in pal: obj.data.materials.append(m)
halfw = {}
for p in obj.data.polygons:
    z = p.center.z; x = abs(p.center.x)
    if z < pommel_hi: p.material_index = 4
    elif z < guard_lo: p.material_index = 3
    elif z <= guard_hi: p.material_index = 2
    else:
        sl = [v.co for v in obj.data.vertices if abs(v.co.z - z) < 3 and v.co.z > guard_hi]
        w = max((abs(v.x) for v in sl), default=1)
        p.material_index = 1 if x > 0.72 * w else 0

# --- place grip in the weapon hand + skin group 50 (weight 0.5 -> skin 50) for the SWORD preset
shift = HAND - Vector((0, 0, grip_center))
for v in obj.data.vertices: v.co += shift
hp.location = shift
vg = obj.vertex_groups.new(name="VSKIN50:")
vg.add([v.index for v in obj.data.vertices], 0.5, 'REPLACE')

bpy.context.scene.exporter_output_dir = r"C:\AI\RS-Models\exports"
for area_ in []: pass
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("PREP OK tris=%d guard=%.1f..%.1f grip_center=%.1f" % (len(obj.data.polygons), guard_lo, guard_hi, grip_center))

# --- test export with the add-on's exporter
import importlib
de = importlib.import_module("rsps_toolkit.dat_exporter")
de.export_dat(os.path.join(r"C:\AI\RS-Models\exports", NAME + ".dat"), obj, 'SWORD')
print("EXPORT OK")
# --- preview render
from collections import Counter
print("MATS", Counter(obj.data.materials[p.material_index].name for p in obj.data.polygons))
scn = bpy.context.scene
scn.render.engine = 'BLENDER_WORKBENCH'
scn.display.shading.light = 'STUDIO'; scn.display.shading.color_type = 'MATERIAL'
scn.display.shading.show_object_outline = True
scn.render.resolution_x, scn.render.resolution_y = 900, 900
scn.render.film_transparent = False
cam_d = bpy.data.cameras.new("Cam"); cam_d.type = 'ORTHO'; cam_d.ortho_scale = LENGTH * 1.15
cam = bpy.data.objects.new("PreviewCam", cam_d); scn.collection.objects.link(cam)
ctr = sum((obj.matrix_world @ v.co for v in obj.data.vertices), Vector()) / len(obj.data.vertices)
cam.location = ctr + Vector((0, -300, 0)); cam.rotation_euler = (math.radians(90), 0, 0)
scn.camera = cam
scn.render.filepath = os.path.join(r"C:\AI\RS-Models", NAME + "_preview_front.png"); bpy.ops.render.render(write_still=True)
cam.location = ctr + Vector((300, 0, 0)); cam.rotation_euler = (math.radians(90), 0, math.radians(90))
scn.render.filepath = os.path.join(r"C:\AI\RS-Models", NAME + "_preview_side.png"); bpy.ops.render.render(write_still=True)
bpy.data.objects.remove(cam, do_unlink=True)
for scr in bpy.data.screens:
    for ar in scr.areas:
        if ar.type == 'VIEW_3D':
            sh = ar.spaces[0].shading; sh.type = 'SOLID'; sh.color_type = 'MATERIAL'; sh.light = 'STUDIO'
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("PREVIEW OK")