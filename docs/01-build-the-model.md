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
   - **place the grip** at the hand anchor and put the grip vertices in the right vertex group for the `SWORD` preset (see below);
   - **export**, and print `EXPORT OK`.

Values the test sword script used:

```python
TARGET_TRIS = 400                          # triangle budget
LENGTH = 110.0                             # tip to pommel, RS units
HAND = Vector((-32.2849, 0.0, 84.0625))    # weapon-hand anchor of the SWORD preset
```

### B. Build the model with a Blender script (the Demonwing greataxe)

The axe was not AI-generated. It was built as geometry in a Blender Python script: obsidian shaft, molten gold bands, two translucent wing blades with a fire color gradient, blood-coated edges and drips. The script lifts the model so the lowest wing claw rests on the floor, puts the grip on the same hand anchor, and exports with the `SWORD` preset. Result: `demonwing_axe.dat` + `demonwing_axe_drop.dat`.

This route gives you exact control and is fully repeatable: change a number, run the script, re-export.

### C. Model it by hand in Blender

Import a real 317 model to copy the scale (the RSPS TOOLKIT `.dat` importer does this), build or edit your mesh, then use the panel buttons: Weighter → priority / TSKIN → Aether materials → set export folder → Export DAT. The add-on's README explains every button.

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

- **every vertex in VSKIN group 1** (weight `0.01` → skin value 1);
- export with the **`"DEFAULT"`** preset (no hand placement, no `_drop.dat`);
- RS model space: `x` right, `z` depth, `-y` is up, `y = 0` is the floor. The drop starts high (`y` negative) and falls to `y = 0`; the puddle is flat at `y = 0` and scales up from its center.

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
