"""Build the animated blood-drip world graphics (spotanim models) for the Demonwing greataxe.

Two tiny models (RS model space: x right, z depth, -y is UP, y = 0 is the ground):
  * blood_drop.dat  - a teardrop that falls straight down toward y = 0 (frames translate it)
  * blood_splat.dat - a flat puddle on the ground that spreads out (frames scale it)

Every vertex carries VSKIN group 1 (weight 0.01 -> skin value 1) so the custom
animation frames (framebase 3991/3990) find the vertex group and can move it.

Run:  blender --background --python prep_blood_gfx.py
"""
import bpy, math, sys, os, importlib
from mathutils import Vector

OUT_DIR = r"C:\AI\RS-Models\exports"
DROP_OUT = os.path.join(OUT_DIR, "blood_drop.dat")
SPLAT_OUT = os.path.join(OUT_DIR, "blood_splat.dat")

MAT_DEFS = {
    "Drip_Blood":  (0.42, 0.004, 0.020, 1.0),
    "Splat_Blood": (0.34, 0.004, 0.016, 1.0),
    "Splat_Fresh": (0.58, 0.010, 0.030, 1.0),
}


def make_material(name):
    r, g, b, a = MAT_DEFS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    bsdf.inputs["Alpha"].default_value = a
    m.diffuse_color = (r, g, b, a)
    m.blend_method = 'OPAQUE'
    return m


def new_mesh_object(name, verts, faces, face_mats, mat_names):
    me = bpy.data.meshes.new(name + "_Mesh")
    me.from_pydata(verts, [], faces)
    me.update()
    mats = [make_material(n) for n in mat_names]
    for m in mats:
        me.materials.append(m)
    idx = {n: i for i, n in enumerate(mat_names)}
    for p, mn in zip(me.polygons, face_mats):
        p.material_index = idx[mn]
        p.use_smooth = False
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    # Skin group 1 -> exporter writes vertex skin value 1 for every vertex.
    vg = obj.vertex_groups.new(name="VSKIN1:")
    vg.add([v.index for v in me.vertices], 0.01, 'REPLACE')
    return obj


# ---------------------------------------------------------------- teardrop
def build_drop():
    """Teardrop pointing up (-Y): round bulb at the bottom (y=0), thin tail at y=-20."""
    sides = 8
    length = 20.0
    profile = [  # (t along height from bottom, radius)
        (0.00, 0.15),
        (0.06, 2.6),
        (0.18, 4.7),
        (0.34, 5.5),
        (0.52, 4.6),
        (0.70, 3.0),
        (0.86, 1.5),
        (1.00, 0.15),
    ]
    verts = []
    rings = []
    for t, r in profile:
        ring = []
        y = -length * t
        for i in range(sides):
            a = 2 * math.pi * i / sides
            ring.append(len(verts))
            verts.append((math.cos(a) * r, y, math.sin(a) * r))
        rings.append(ring)
    faces, fm = [], []
    for k in range(len(rings) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((rings[k][i], rings[k][j], rings[k + 1][j]))
            fm.append("Drip_Blood")
            faces.append((rings[k][i], rings[k + 1][j], rings[k + 1][i]))
            fm.append("Drip_Blood")
    # caps
    cb = len(verts); verts.append((0.0, 0.0, 0.0))
    ct = len(verts); verts.append((0.0, -length, 0.0))
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((cb, rings[0][j], rings[0][i])); fm.append("Drip_Blood")
        faces.append((ct, rings[-1][i], rings[-1][j])); fm.append("Drip_Blood")
    return new_mesh_object("BloodDrop", verts, faces, fm, ["Drip_Blood"])


# ---------------------------------------------------------------- ground splat
def build_splat():
    """Flat irregular blood puddle on the ground (y = 0 top surface, tiny thickness)."""
    verts, faces, fm = [], [], []

    def add_blob(cx, cz, radius, lobes, phase, mat, y_top=-0.2, y_bot=-1.4, sides=12):
        top_c = len(verts); verts.append((cx, y_top, cz))
        bot_c = len(verts); verts.append((cx, y_bot, cz))
        ring_t, ring_b = [], []
        for i in range(sides):
            a = 2 * math.pi * i / sides
            rr = radius * (1.0 + lobes * math.sin(a * 3 + phase) + 0.5 * lobes * math.sin(a * 5 + phase * 2.3))
            x = cx + math.cos(a) * rr
            z = cz + math.sin(a) * rr
            ring_t.append(len(verts)); verts.append((x, y_top, z))
            ring_b.append(len(verts)); verts.append((x, y_bot, z))
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((top_c, ring_t[i], ring_t[j])); fm.append(mat)
            faces.append((bot_c, ring_b[j], ring_b[i])); fm.append(mat)
            faces.append((ring_t[i], ring_b[i], ring_b[j])); fm.append(mat)
            faces.append((ring_t[i], ring_b[j], ring_t[j])); fm.append(mat)

    add_blob(0.0, 0.0, 15.0, 0.16, 0.7, "Splat_Blood")          # main puddle
    add_blob(3.5, 2.0, 8.5, 0.14, 2.1, "Splat_Fresh")           # fresh centre pool
    add_blob(19.0, 6.0, 3.6, 0.10, 0.3, "Splat_Blood")          # satellite drops
    add_blob(-15.0, 11.0, 3.0, 0.10, 1.9, "Splat_Fresh")
    add_blob(-6.0, -18.0, 2.6, 0.10, 4.0, "Splat_Blood")
    add_blob(10.0, -16.0, 2.0, 0.10, 5.1, "Splat_Fresh")
    return new_mesh_object("BloodSplat", verts, faces, fm, ["Splat_Blood", "Splat_Fresh"])


def export(obj, path):
    addon_dir = r"C:\AI\rsps-toolkit"
    if addon_dir not in sys.path:
        sys.path.insert(0, addon_dir)
    de = importlib.import_module("rsps_toolkit.dat_exporter")
    de.export_dat(path, obj, 'DEFAULT')
    print("GFX EXPORT OK", path, os.path.getsize(path))


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    os.makedirs(OUT_DIR, exist_ok=True)
    drop = build_drop()
    print("DROP verts=%d polys=%d" % (len(drop.data.vertices), len(drop.data.polygons)))
    export(drop, DROP_OUT)
    drop.select_set(False)
    splat = build_splat()
    print("SPLAT verts=%d polys=%d" % (len(splat.data.vertices), len(splat.data.polygons)))
    export(splat, SPLAT_OUT)


main()
