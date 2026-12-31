# Stage 1 — Build the model and export a 317 `.dat`

**You finish with two files for a weapon:** `my_item.dat` (the wield / equipped model) and `my_item_drop.dat` (the inventory and ground model). Stage 2 turns them into an item.

## What you need

- **Blender 4.5 or newer.**
- **RSPS TOOLKIT add-on** by Rooseelvis: [github.com/Rooseelvis/blender-addon-rs317-667mqo-makeup](https://github.com/Rooseelvis/blender-addon-rs317-667mqo-makeup). It adds the **RSPS ADDON** panel to the 3D viewport (N-panel): vertex weights (VSKIN), priorities, textures, materials, and the `.dat` importer/exporter. Install it the way its README says.
- Optional for the AI route: **Hunyuan3D 2.1**, Tencent's open image-to-3D model. Give it one image, get a `.glb` mesh.

## Three ways the test items were made

### A. AI image-to-3D, then a Blender prep script (the test sword)

1. Generate one clean image of the weapon: full item in frame, plain background, clear silhouette.
2. Run the image through Hunyuan3D 2.1 image-to-3D. It writes a `.glb` (the test sword's source was `sword_source.glb`).
3. A Blender Python script turns the `.glb` into a game-ready mesh and exports it:
   - join all mesh parts into one object, strip parents and transforms;
   - **orient** the weapon: long axis on `+Z`, blade end up, flat side facing `Y`. The test script finds the long axis with PCA and flips it so the wider half (the blade) is on `+Z`;
   - **scale** to a real weapon length in RS units (test sword: 110 units, about 400 triangles);
   - **color** it (materials / face colors);
   - **place the grip** on the hand anchor and weight the mesh for the `SWORD` preset (exact recipe below);
   - **export**, and print `EXPORT OK`.

**The script:** [`examples/blender/prep_sword.py`](../examples/blender/prep_sword.py) is the exact script from the test sword. It prints `PREP OK`, `EXPORT OK` and `PREVIEW OK`, saves `<name>.blend`, renders 2 previews, and exports `<name>.dat` + `<name>_drop.dat`. It has my machine's paths in it — change them first (see [examples/blender/README.md](../examples/blender/README.md)).

Run it: `blender --background --python examples/blender/prep_sword.py -- <source.glb> <name>`

Values the test sword script used:

```python
TARGET_TRIS = 400                          # triangle budget
LENGTH = 110.0                             # tip to pommel, RS units
HAND = Vector((-32.2849, 0.0, 84.0625))    # weapon-hand anchor of the SWORD preset
```

### B. Build the model with a Blender script (the Demonwing greataxe)

The axe was not AI-generated. It was built as geometry in a Blender Python script: obsidian shaft, molten gold bands, two translucent wing blades with a fire color gradient, blood-coated edges and drips. The script lifts the model so the lowest wing claw rests on the floor, puts the grip on the same hand anchor, and exports with the `SWORD` preset. Result: `demonwing_axe.dat` + `demonwing_axe_drop.dat`.

This route gives you exact control and is fully repeatable: change a number, run the script, re-export.

**The script:** [`examples/blender/prep_axe.py`](../examples/blender/prep_axe.py). It takes no input file; change the numbers in `build()` for your own design, and change the paths first (see [examples/blender/README.md](../examples/blender/README.md)). Run it: `blender --background --python examples/blender/prep_axe.py -- <name>` (`name` defaults to `demonwing_axe`).

### C. Model it by hand in Blender

Import a real 317 model to copy the scale (the RSPS TOOLKIT `.dat` importer does this), build or edit your mesh, then use the panel buttons: Weighter → priority / TSKIN → Aether materials → set export folder → Export DAT. The add-on's README explains every button.

## Hand placement and skin weight (what the `SWORD` preset expects)

Two things make the weapon sit in the hand instead of floating:

1. **Move the mesh so the grip centre lands on the hand anchor** `HAND = (-32.2849, 0.0, 84.0625)`. The test sword shifted every vertex by `HAND - (0, 0, grip_center)`. The axe put its grip centre (design `z = 0`) on `HAND` the same way after scaling.
2. **Put every vertex in vertex group `VSKIN50:` with weight `0.5`.** That vertex group is how the `SWORD` preset finds the hand bone; all vertices follow it.

```python
from mathutils import Vector

HAND = Vector((-32.2849, 0.0, 84.0625))   # weapon-hand anchor of the SWORD preset
shift = HAND - Vector((0, 0, grip_center))   # grip_center = z of the grip in your mesh
for v in obj.data.vertices:
    v.co += shift

vg = obj.vertex_groups.new(name="VSKIN50:")
vg.add([v.index for v in obj.data.vertices], 0.5, 'REPLACE')
```

Also recalculate the face normals so they point outward (Blender: Edit Mode → select all → **Shift+N**).

## The export call both scripts run

```python
import sys, importlib

sys.path.insert(0, r"C:\AI\rsps-toolkit")   # the folder that holds the RSPS TOOLKIT .py files
dat_exporter = importlib.import_module("rsps_toolkit.dat_exporter")

dat_exporter.export_dat(r"C:\AI\RS-Models\exports\my_item.dat", obj, "SWORD")
# writes my_item.dat AND my_item_drop.dat next to it, then prints EXPORT OK
```

- `obj` is the active Blender mesh object.
- `"SWORD"` is the weapon-hand preset. It puts the grip in the hand for wield animations and adds the `_drop.dat` variant (the flatter model used in the inventory and on the ground).
- Run Blender headless: `blender --background --python my_prep_script.py`. Drag-and-drop `.bat` wrappers work too (the test machine used `Prep-Sword.bat`).
- If your RSPS TOOLKIT version names these functions differently, check its `dat_exporter.py`; the add-on panel buttons call the same code.

## Effect models (for Stage 4)

A world effect (spotanim) model is tiny and skinned to one group so custom animation frames can move or scale it. The test blood effect models were built in a Blender script the same way:

- **every vertex in vertex group `VSKIN1:` with weight `0.01`** (the exporter writes vertex skin value 1 for every vertex);
- export with the **`"DEFAULT"`** preset (no hand placement, no `_drop.dat`);
- RS model space: `x` right, `z` depth, `-y` is up, `y = 0` is the floor. The drop starts high (`y` negative) and falls to `y = 0`; the puddle is flat at `y = 0` and scales up from its center.

**The script:** [`examples/blender/prep_blood_gfx.py`](../examples/blender/prep_blood_gfx.py) builds both models and exports them into the `exports` folder written at the top (change that path first). Run it: `blender --background --python examples/blender/prep_blood_gfx.py`.

The two models came out as `blood_drop.dat` (1034 bytes) and `blood_splat.dat` (2623 bytes). They are packed in this repo (`gfx/*.dat.b64`) and decoded by `tools/unpack_gfx.py`.

## Checklist before Stage 2

- [ ] `exports/<name>.dat` and `exports/<name>_drop.dat` exist and are not empty.
- [ ] A preview render (or the Blender viewport) shows the weapon the right way up and the grip where a hand would hold it.
- [ ] Triangle count is RS-low (test sword: ~400).
- [ ] You know the full paths of both `.dat` files for the injector.

## Known open issue

In Tarnish the test sword's dropped / ground model clipped in half from some camera angles (reported facing north). The cause was not confirmed. It is in the exported geometry or bounds, not in the cache injection.

## Next

[Stage 2 — Item and models in the cache](02-item-and-models.md)
