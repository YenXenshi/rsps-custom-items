"""Build the Demonwing greataxe procedurally in Blender, export RS .dat + _drop.dat, render previews.
Usage: blender --background --python prep_axe.py [-- NAME]
Design: long obsidian shaft, molten gold bands, two translucent fiery demon-wing blades
(main + smaller back wing), fire-white -> gold -> orange -> red gradient, blood-coated edges
and blood drips that hang toward the floor (design +Z = world down while dragged).
Grip centre goes to the standard weapon-hand anchor (VSKIN50 / SWORD preset).
"""
import bpy, math, sys, os, importlib
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
NAME = argv[0] if argv else "demonwing_axe"
OUT_BLEND = os.path.join(r"C:\AI\RS-Models", NAME + ".blend")
OUT_DAT = os.path.join(r"C:\AI\RS-Models\exports", NAME + ".dat")
HAND = Vector((-32.2849, 0.0, 84.0625))
S = 0.87          # overall design scale (design units -> RS units)
THICK = 4.2       # wing slab thickness (design units) before scale
# In the Colossal-blade drag stance the item model's +Z axis points STRAIGHT DOWN
# (the pommel is up, the wing head rests on the ground).  LIFT moves every design
# z up in the world by LIFT design units so the wing tips rest ON the ground
# instead of sinking into it.  GROUND_Z is the design z of the lowest wing claw;
# after the lift that point sits on the floor, so it is also the clamp for drips
# (drip coordinates are pre-lift design coordinates, just like the wing).
GROUND_Z = 158.1
LIFT = 18.0

# ---------------------------------------------------------------- materials
MAT_DEFS = {
    # name: (r, g, b, alpha, emission)
    "Obsidian_Shaft": (0.050, 0.026, 0.036, 1.0, 0.0),
    "Cinder_Wrap":    (0.28, 0.030, 0.015, 1.0, 0.0),
    "Molten_Gold":    (1.00, 0.55, 0.05, 0.88, 0.6),
    "Fire_White":     (1.00, 0.90, 0.35, 0.86, 1.6),
    "Fire_Gold":      (1.00, 0.62, 0.06, 0.76, 1.2),
    "Fire_Orange":    (1.00, 0.32, 0.02, 0.66, 0.9),
    "Fire_Red":       (0.95, 0.10, 0.02, 0.56, 0.6),
    "Bone_Fire":      (1.00, 0.80, 0.22, 0.92, 1.3),
    "Blood_Edge":     (0.55, 0.015, 0.025, 0.90, 0.0),
    "Blood_Drip":     (0.40, 0.004, 0.020, 0.86, 0.0),
}
MAT_ORDER = list(MAT_DEFS.keys())
MAT_INDEX = {n: i for i, n in enumerate(MAT_ORDER)}


def build_materials():
    out = []
    for name in MAT_ORDER:
        r, g, b, a, em = MAT_DEFS[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
        bsdf.inputs["Alpha"].default_value = a
        try:
            bsdf.inputs["Emission Color"].default_value = (r, g, b, 1.0)
            bsdf.inputs["Emission Strength"].default_value = em
        except Exception:
            pass
        m.diffuse_color = (r, g, b, a)
        try:
            m.blend_method = 'OPAQUE' if a >= 1.0 else 'BLEND'
        except Exception:
            pass
        out.append(m)
    return out


# ---------------------------------------------------------------- geometry accumulator
V = []   # list of Vector (final blender coords)
F = []   # list of (i,j,k) or (i,j,k,l)
FM = []  # material index per face


def add_v(p):
    V.append(Vector(p))
    return len(V) - 1


def tri(a, b, c, mat):
    F.append((a, b, c)); FM.append(MAT_INDEX[mat])


def quad(a, b, c, d, mat):
    # split into two tris for predictable counts
    F.append((a, b, c)); FM.append(MAT_INDEX[mat])
    F.append((a, c, d)); FM.append(MAT_INDEX[mat])


def basis(axis):
    axis = axis.normalized()
    ref = Vector((0, 1, 0)) if abs(axis.y) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(ref).normalized()
    v = axis.cross(u).normalized()
    return u, v


def add_cyl(p0, p1, r0, r1, sides, mat, cap0=True, cap1=True, spin=0.0, extra_mat=None, extra_side=None):
    """Tapered n-gon prism from p0 (radius r0) to p1 (radius r1). extra_mat applies to sides with index >= extra_side."""
    p0 = Vector(p0); p1 = Vector(p1)
    u, v = basis(p1 - p0)
    ring0, ring1 = [], []
    for i in range(sides):
        a = spin + 2 * math.pi * i / sides
        d = u * math.cos(a) + v * math.sin(a)
        ring0.append(add_v(p0 + d * r0))
        ring1.append(add_v(p1 + d * r1))
    for i in range(sides):
        j = (i + 1) % sides
        m = extra_mat if (extra_mat and extra_side is not None and i >= extra_side) else mat
        quad(ring0[i], ring0[j], ring1[j], ring1[i], m)
    if cap0 and r0 > 0.01:
        c = add_v(p0)
        for i in range(sides):
            tri(c, ring0[(i + 1) % sides], ring0[i], mat)
    if cap1 and r1 > 0.01:
        c = add_v(p1)
        for i in range(sides):
            tri(c, ring1[i], ring1[(i + 1) % sides], mat)
    return ring0, ring1


def add_spike(p0, p1, r0, sides=5, mat="Bone_Fire", r1=0.35):
    add_cyl(p0, p1, r0, r1, sides, mat, cap0=True, cap1=False)


def add_drip(x, z_top, length, r, sides=6, mat="Blood_Drip", y=0.0, z_floor=GROUND_Z):
    """Blood teardrop that hangs toward WORLD DOWN in the drag stance.

    The stance points design +Z at the ground, so the drop starts at (x, y, z_top)
    and runs to +Z (world down).  Its tip is clamped to z_floor (the ground) so no
    blood pokes through the floor; drops that would reach the floor end right on it.
    """
    length = min(length, z_floor - z_top)
    if length <= 1.0:
        return
    ts = [0.0, 0.08, 0.26, 0.52, 0.78, 0.93]
    rs = [0.28, 0.60, r * 0.80, r, r * 0.62, r * 0.26]
    rings = []
    for t, rr in zip(ts, rs):
        ring = []
        for i in range(sides):
            a = 2 * math.pi * i / sides
            ring.append(add_v((x + math.cos(a) * rr, y + math.sin(a) * rr, z_top + length * t)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            quad(rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i], mat)
    ctop = add_v((x, y, z_top))
    for i in range(sides):
        tri(ctop, rings[0][(i + 1) % sides], rings[0][i], mat)
    ctip = add_v((x, y, z_top + length))
    for i in range(sides):
        tri(ctip, rings[-1][i], rings[-1][(i + 1) % sides], mat)


def wing_zone(cx, cz, root_x, root_z):
    """Membrane fire gradient by distance from the wing root (design coords)."""
    if cz < root_z - 16:
        return "Blood_Edge"
    r = math.hypot(cx - root_x, cz - root_z)
    if r < 18:
        return "Fire_White"
    if r < 34:
        return "Fire_Gold"
    if r < 56:
        return "Fire_Orange"
    return "Fire_Red"


def add_wing(outline, rib_root, tips, rib_r, thickness, root_x, root_z, mirror=False):
    """Translucent slab wing from a 2D outline [(x,z)...] in the XZ plane, plus fire ribs."""
    n = len(outline)
    h = thickness / 2.0
    front = [add_v((x, -h, z)) for (x, z) in outline]   # faces -Y (front)
    back = [add_v((x, h, z)) for (x, z) in outline]     # faces +Y (back)
    # centroid for the fan (keeps the ngon interior triangulation simple)
    cx = sum(p[0] for p in outline) / n
    cz = sum(p[1] for p in outline) / n
    cf = add_v((cx, -h, cz)); cb = add_v((cx, h, cz))
    for i in range(n):
        j = (i + 1) % n
        # front membrane fan (-Y side, ordered so normals face -Y)
        tri(cf, front[j], front[i], wing_zone((outline[i][0] + outline[j][0] + cx) / 3.0,
                                             (outline[i][1] + outline[j][1] + cz) / 3.0, root_x, root_z))
        tri(cb, back[i], back[j], wing_zone((outline[i][0] + outline[j][0] + cx) / 3.0,
                                           (outline[i][1] + outline[j][1] + cz) / 3.0, root_x, root_z))
        # rim: lower / trailing boundary gets the blood-coating
        mz = (outline[i][1] + outline[j][1]) / 2.0
        rim_mat = "Blood_Edge" if mz < 104 else ("Fire_White" if mz > 126 else "Fire_Gold")
        quad(front[i], front[j], back[j], back[i], rim_mat)
    for (tx, tz), rr in zip(tips, rib_r):
        # sharp talon claw poking out past each finger tip
        dx, dz = tx - rib_root[0], tz - rib_root[1]
        ln = math.hypot(dx, dz) or 1.0
        ext = 9.0 if tz > 60 else 12.0
        add_spike((rib_root[0], 0, rib_root[1]), (tx + dx / ln * ext, 0, tz + dz / ln * ext), rr, sides=5, mat="Bone_Fire", r1=0.3)


# ---------------------------------------------------------------- build the axe (design space; scaled later)
def build():
    # ---- shaft: 8-sided, slightly tapered, charred obsidian with ember wrap segments
    shaft_r = 4.4
    add_cyl((0, 0, -50), (0, 0, -18), shaft_r * 1.06, shaft_r, 8, "Obsidian_Shaft")
    add_cyl((0, 0, -18), (0, 0, 6), shaft_r, shaft_r * 0.96, 8, "Cinder_Wrap")
    add_cyl((0, 0, 6), (0, 0, 38), shaft_r * 0.96, shaft_r * 0.92, 8, "Obsidian_Shaft")
    add_cyl((0, 0, 38), (0, 0, 58), shaft_r * 0.92, shaft_r * 0.96, 8, "Cinder_Wrap")
    add_cyl((0, 0, 58), (0, 0, 70), shaft_r * 0.96, shaft_r * 1.2, 8, "Obsidian_Shaft")

    # molten gold bands
    for z0, h, r in ((-46, 7, 6.2), (-16, 6, 6.0), (8, 6, 5.9), (36, 6, 5.7), (56, 6, 5.9)):
        add_cyl((0, 0, z0), (0, 0, z0 + h), r, r * 0.94, 8, "Molten_Gold")

    # pommel: downward flame claw + glowing orb
    add_cyl((0, 0, -50), (0, 0, -58), 6.0, 6.8, 8, "Molten_Gold")
    add_cyl((0, 0, -58), (0, 0, -60), 6.8, 7.6, 8, "Fire_Orange")
    add_spike((0, 0, -58), (0, 0, -78), 6.4, sides=6, mat="Fire_Gold", r1=0.5)
    # second smaller barb on the pommel
    add_spike((0, 0, -56), (7, 0, -70), 3.2, sides=4, mat="Fire_Red", r1=0.3)
    add_spike((0, 0, -56), (-7, 0, -70), 3.2, sides=4, mat="Fire_Red", r1=0.3)

    # ---- head collar (molten socket) + crown spike
    add_cyl((0, 0, 68), (0, 0, 74), 7.0, 9.0, 8, "Molten_Gold")
    add_cyl((0, 0, 74), (0, 0, 90), 9.0, 8.2, 8, "Cinder_Wrap")
    add_cyl((0, 0, 90), (0, 0, 96), 8.2, 6.0, 8, "Molten_Gold")
    add_spike((0, 0, 94), (3, 0, 132), 6.4, sides=6, mat="Fire_Gold", r1=0.45)
    add_spike((4, 0, 92), (15, 0, 118), 3.6, sides=4, mat="Fire_Gold", r1=0.3)
    add_spike((-4, 0, 92), (-13, 0, 114), 3.6, sides=4, mat="Fire_Orange", r1=0.3)

    # ---- MAIN demon wing blade (+X side): bat-wing silhouette with 4 clawed fingers
    #      and deeply scalloped trailing membrane between them
    main_outline = [
        (6, 100),                      # root top
        (14, 114), (22, 127), (30, 137),  # leading edge up to the wrist
        (58, 151),                     # T1 top finger claw
        (60, 134), (72, 126),          # deep scallop
        (99, 127),                     # T2
        (90, 110), (92, 100),          # deep scallop
        (117, 89),                     # T3
        (96, 80), (86, 66), (78, 50),  # deep scallop
        (72, 34),                      # T4 bottom talon
        (52, 54), (30, 64),            # scallop back to the root
        (8, 72),                       # root bottom
    ]
    main_tips = [(58, 151), (99, 127), (117, 89), (72, 34)]
    add_wing(main_outline, (12, 92), main_tips, [5.4, 5.2, 5.0, 6.0], THICK, 12, 92)
    add_spike((22, 0, 128), (18, 0, 150), 3.6, sides=4, mat="Bone_Fire", r1=0.3)   # wrist thumb claw

    # ---- BACK demon wing blade (-X side, smaller, mirrored)
    f = 0.62
    bx, bz = 6.0, 100.0
    back_outline = [(-(bx + (x - bx) * f), bz + (z - bz) * f) for (x, z) in main_outline]
    back_tips = [(-(bx + (x - bx) * f), bz + (z - bz) * f) for (x, z) in main_tips]
    add_wing(back_outline, (-(bx + (12 - bx) * f), bz + (92 - bz) * f), back_tips,
             [3.8, 3.5, 3.3, 4.0], THICK * 0.9, -(bx + (12 - bx) * f), bz + (92 - bz) * f)

    # ---- blood drips
    # While dragged, design +Z is world DOWN (the head rests on the floor at GROUND_Z).
    # Every drip runs from the wing edge toward the floor; the long ones hang from
    # the low scallops between the claws and end on the ground, the short ones are
    # drops caught mid-fall from the higher fingers / talons.
    ZL = GROUND_Z
    # main wing: lowest scallops + finger edges (reach the ground)
    add_drip(72, 127, 34, 3.6, z_floor=ZL)      # long pour from the T1-T2 valley
    add_drip(84, 128, 28, 3.2, z_floor=ZL)      # under the T2 finger
    add_drip(64, 136, 21, 2.8, z_floor=ZL)      # trailing edge under T1
    add_drip(95, 126, 25, 3.0, z_floor=ZL)      # off the T2 claw
    add_drip(50, 143, 16, 2.6, z_floor=ZL)      # leading edge under T1
    add_drip(104, 120, 16, 2.5, z_floor=ZL)     # scallop toward T3
    # main wing: drops caught mid-fall from the higher fingers
    add_drip(114, 90, 34, 2.8)                  # falling from the T3 claw
    add_drip(98, 104, 30, 2.7)                  # falling from the T2-T3 scallop
    add_drip(73, 36, 38, 2.9)                   # falling from the T4 talon
    add_drip(60, 60, 26, 2.4)                   # falling off the T4 membrane
    # back wing (scaled x0.62 around (6,100)): same treatment
    add_drip(-46.9, 116.1, 26, 3.0, z_floor=ZL)  # valley
    add_drip(-54.4, 118.0, 22, 2.8, z_floor=ZL)  # under T2'
    add_drip(-42.5, 109.7, 14, 2.3)              # falling from the scallop
    add_drip(-50.6, 70.0, 30, 2.5)               # falling from the back T4 talon
    add_drip(7, 104, 12, 2.2)                    # small drop off the collar area

    # ---- scale, lift off the floor, and move grip centre (z=0) to the weapon hand anchor
    for v in V:
        v.x = v.x * S + HAND.x
        v.y = v.y * S + HAND.y
        v.z = (v.z - LIFT) * S + HAND.z


def make_object():
    build()
    me = bpy.data.meshes.new("DemonwingAxe_Mesh")
    me.from_pydata([v[:] for v in V], [], F)
    me.update()
    mats = build_materials()
    for m in mats:
        me.materials.append(m)
    for p, mi in zip(me.polygons, FM):
        p.material_index = mi
        p.use_smooth = False
    obj = bpy.data.objects.new("DemonwingAxe_RS", me)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    # consistent outward normals + triangulated final mesh
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    vg = obj.vertex_groups.new(name="VSKIN50:")
    vg.add([v.index for v in me.vertices], 0.5, 'REPLACE')
    return obj


def render_preview(obj, path, cam_loc, target, ortho_scale=None, engine='BLENDER_WORKBENCH'):
    scn = bpy.context.scene
    scn.render.engine = engine
    if engine == 'BLENDER_WORKBENCH':
        sh = scn.display.shading
        sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_object_outline = True
        sh.show_shadows = False
    else:
        try:
            scn.eevee.taa_render_samples = 24
        except Exception:
            pass
    scn.render.resolution_x, scn.render.resolution_y = 900, 900
    scn.render.film_transparent = False
    world = scn.world or bpy.data.worlds.new("W")
    scn.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.06, 0.05, 0.07, 1.0)
        bg.inputs[1].default_value = 1.0
    cam_d = bpy.data.cameras.new("PrevCam")
    if ortho_scale:
        cam_d.type = 'ORTHO'; cam_d.ortho_scale = ortho_scale
    else:
        cam_d.lens = 50
    cam = bpy.data.objects.new("PrevCam", cam_d)
    scn.collection.objects.link(cam)
    cam.location = Vector(cam_loc)
    cam.rotation_euler = (Vector(target) - Vector(cam_loc)).to_track_quat('-Z', 'Y').to_euler()
    scn.camera = cam
    scn.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    obj = make_object()
    me = obj.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    bb = [Vector(v.co) for v in me.vertices]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    print("AXE verts=%d polys=%d tris=%d bbox=(%.1f..%.1f, %.1f..%.1f, %.1f..%.1f)" %
          (len(me.vertices), len(me.polygons), tris, mn.x, mx.x, mn.y, mx.y, mn.z, mx.z))
    from collections import Counter
    print("MATS", dict(Counter(me.materials[p.material_index].name for p in me.polygons)))

    # ---- export .dat (SWORD weapon preset -> normal + _drop.dat)
    addon_dir = r"C:\AI\rsps-toolkit"
    if addon_dir not in sys.path:
        sys.path.insert(0, addon_dir)
    de = importlib.import_module("rsps_toolkit.dat_exporter")
    os.makedirs(os.path.dirname(OUT_DAT), exist_ok=True)
    de.export_dat(OUT_DAT, obj, 'SWORD')
    print("EXPORT OK", OUT_DAT, os.path.getsize(OUT_DAT), "drop:", os.path.getsize(OUT_DAT.replace('.dat', '_drop.dat')))

    # ---- save blend
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    ctr = (mn + mx) / 2
    span = max(mx.x - mn.x, mx.z - mn.z)
    render_preview(obj, os.path.join(r"C:\AI\RS-Models", NAME + "_preview_front.png"),
                   (ctr.x, ctr.y - 400, ctr.z), ctr, ortho_scale=span * 1.15)
    render_preview(obj, os.path.join(r"C:\AI\RS-Models", NAME + "_preview_persp.png"),
                   (ctr.x + 190, ctr.y - 260, ctr.z + 120), ctr, ortho_scale=None)
    render_preview(obj, os.path.join(r"C:\AI\RS-Models", NAME + "_preview_side.png"),
                   (ctr.x + 400, ctr.y, ctr.z), ctr, ortho_scale=span * 1.15)
    print("PREVIEW OK")


main()
