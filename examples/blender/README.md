# Blender prep scripts (the worked example)

These are the scripts that made the tested models in this repo. Read them, change the paths for your machine, then change the numbers for your own item. Stage 1 explains the steps: [docs/01-build-the-model.md](../../docs/01-build-the-model.md).

| Script | What it makes | Run in a terminal |
| --- | --- | --- |
| `prep_sword.py` | The test sword (item 28790) from an image-to-3D `.glb`: join, orient, scale to ~400 triangles and 110 units, colors, grip on the hand anchor, `VSKIN50:` weight 0.5, export with the `SWORD` preset, save `.blend`, render 2 previews. | `blender --background --python examples/blender/prep_sword.py -- <source.glb> <name>` |
| `prep_axe.py` | The Demonwing greataxe (item 28791): builds the whole mesh in code (no input file), same grip + `VSKIN50:` setup, export with the `SWORD` preset, save `.blend`, render 3 previews. | `blender --background --python examples/blender/prep_axe.py -- <name>` (default `demonwing_axe`) |
| `prep_blood_gfx.py` | The Stage 4 blood effect models: `blood_drop.dat` and `blood_splat.dat`, every vertex in `VSKIN1:` weight 0.01, export with the `DEFAULT` preset. | `blender --background --python examples/blender/prep_blood_gfx.py` (no arguments) |

Each script prints `EXPORT OK` (and `PREVIEW OK` for the two weapon scripts). `prep_sword.py` also prints `PREP OK`. An export with the `SWORD` preset writes two files: `<name>.dat` (wield) and `<name>_drop.dat` (inventory and ground).

## Hardcoded paths (change these first)

The scripts were written on my Windows machine. These paths are written into them:

| Path in the scripts | What it is used for | Change it to |
| --- | --- | --- |
| `C:\AI\RS-Models` | `prep_sword.py`: default input `sword_source.glb`, the saved `<name>.blend`, the preview PNGs. `prep_axe.py`: the saved `.blend` and the preview PNGs. | your folder for model files |
| `C:\AI\RS-Models\exports` | The output folder for every `.dat` file. `prep_sword.py` also sets it as `scene.exporter_output_dir`; `prep_blood_gfx.py` calls it `OUT_DIR`. | your `.dat` output folder |
| `C:\AI\rsps-toolkit` | Added to Python's path before `import rsps_toolkit.dat_exporter` (`prep_axe.py`, `prep_blood_gfx.py`). | the folder that holds the add-on package `rsps_toolkit` |

- **The add-on does the export.** All three scripts import `rsps_toolkit.dat_exporter` and call `export_dat(path, obj, preset)`. On my machine that module came from the add-on installed in Blender (`...\Blender\4.5\scripts\addons\rsps_toolkit\dat_exporter.py`), so RSPS TOOLKIT must be installed and enabled. `prep_sword.py` has no path line at all; it only works with the installed add-on.
- **Make the output folder.** `prep_sword.py` does not create `exports`; create it yourself. The other two scripts create it.
- **Keep the `r"..."` strings.** The paths are Python raw strings, so backslashes work as written. Use forward slashes (`C:/Models`) if you prefer.
- **The Blender command.** If `blender` is not on your PATH, use the full path to `blender.exe`, for example `"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" --background --python ...`. Tested with Blender 4.5.14 LTS.
- **The arguments after `--`.** `prep_sword.py` takes the `.glb` path first and the output name second (`sword` if omitted). `prep_axe.py` takes only the output name (`demonwing_axe` if omitted).
