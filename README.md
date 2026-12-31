# Custom RuneScape Items for Your Own 317 Private Server

**How I make custom items for a 317 RSPS and load them into my own server: 3D model → `.dat` → cache item + models → animation → effects → server code. This repo is the process, the tools and the rules that make it repeatable.**

The **Demonwing greataxe** is the test that proves the process works. It is **not** the point of this repo. Your own items are. Every step below is the step that was used to make the axe (and the test sword before it), with the same tools included here.

**Start here:** [Setup once](#setup-once) → pick a stage → [Troubleshooting](docs/05-troubleshooting.md).

## What you get

- A **repeatable way to turn any 3D model into a real item in a 317 cache**: inventory model, wield model, item record, server definitions.
- A way to give it its **own attack animation** (new sequence in `seq.dat` from a frame list, or a retimed clone of an existing animation).
- A way to add **custom effects** (models + animated spotanims, driven by the game server).
- The **working server code** for the chop and the blood drip, as reference.
- The **hard-won rules** ([below](#rules-that-will-save-you-hours)) so you do not lose the days I lost.

## What you need

- **To follow every stage:** a 317 private server you can edit and rebuild (Tarnish is the reference: [source](https://github.com/Jire/tarnish), [cache](https://files.jire.org/cache-tarnish-218.zip)), JDK 21, Git, Python 3 (only for the packed blood models), and [SwiftFUP](https://github.com/Jire/SwiftFUP).
- **For Stage 1 (the model):** Blender 4.5 or newer and the [RSPS TOOLKIT](https://github.com/Rooseelvis/blender-addon-rs317-667mqo-makeup) add-on. Hunyuan3D 2.1 is optional (AI image-to-3D).
- **Back up your cache folder first.** Stop the file server and the client before any cache write.

## The process in 5 stages

| Stage | What happens | Tools | Guide |
| --- | --- | --- | --- |
| **1. The model** | Idea or image → AI image-to-3D (Hunyuan3D) or a Blender script → clean, low poly, colored, weighted to the hand → export 317 `.dat` + `_drop.dat` | Blender 4.5+, RSPS TOOLKIT add-on | [docs/01-build-the-model.md](docs/01-build-the-model.md) |
| **2. Item + models in the cache** | Two model files go into the cache, a new item record is appended to `obj.dat` / `obj.idx`, and the game server gets its item and equipment rows | `TarnishModelInjector.kt`, `TarnishModelReplace.kt`, `TarnishItemDump.kt` | [docs/02-item-and-models.md](docs/02-item-and-models.md) |
| **3. The animation** | A new sequence goes into `seq.dat` from a spec file, or clone an existing swing and change its speed; then wire it to the weapon | `TarnishAnimInjector.kt`, `examples/demonwing_chop.spec` | [docs/03-animation.md](docs/03-animation.md) |
| **4. The effects** | Effect models + frame bases + frames + sequences + spotanims go into the cache; the server sends them in the world | `TarnishGfxInjector.kt`, `server/DemonwingDrip.java` | [docs/04-effects-and-server-code.md](docs/04-effects-and-server-code.md) |
| **5. Test in game** | Restart file server + client, rebuild server if needed, spawn the item, check it | `TarnishItemDump.kt` | [docs/02](docs/02-item-and-models.md), [docs/05-troubleshooting.md](docs/05-troubleshooting.md) |

## TL;DR: the whole flow on one screen

Shown after [Setup once](#setup-once). Every `<...>` is a placeholder — replace it. IDs in the examples are just examples: pick free ones (Stage 2 explains how).

```
# STAGE 1  (Blender, once)
# Export the weapon with the SWORD preset. You get:
#   my_item.dat       (wield model)
#   my_item_drop.dat  (inventory + ground model)

# STAGE 2  Item + models into the cache
#   in the SwiftFUP folder:
./gradlew :packing:tarnishModelInjector -PcachePath=<cache> -PitemId=29000 -PitemName="My Sword" -PinventoryModelId=60020 -PinventoryDat=<path>/my_item_drop.dat -PwieldModelId=60021 -PwieldDat=<path>/my_item.dat -Pweight=200
#   then add the item + equipment rows to the server JSON  (docs/02)

# STAGE 3  Optional: animation
#   in the SwiftFUP folder:
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=10686 -PspecFile=<path>/my_chop.spec -Pstep=0 -Ploop=0 -Ppriority=6

# STAGE 4  Optional: blood effect
#   4a, in the TOOL folder:
python tools/unpack_gfx.py
#   4b, in the SwiftFUP folder:
./gradlew :packing:tarnishGfxInjector -PcachePath=<cache> -PdropDat=<tool>/gfx/blood_drop.dat -PsplatDat=<tool>/gfx/blood_splat.dat

# STAGE 5  Verify the item record in the cache
#   in the SwiftFUP folder:
./gradlew :packing:tarnishItemDump -PcachePath=<cache> -PitemId=29000
```

## Setup once

1. Get [SwiftFUP](https://github.com/Jire/SwiftFUP) (the cache tool and file server Tarnish uses) if you do not have it: `git clone https://github.com/Jire/SwiftFUP.git`
2. Get this repo: `git clone https://github.com/YenXenshi/rsps-custom-items.git` (or **Code → Download ZIP**).
3. Copy these five files into `SwiftFUP/packing/src/main/kotlin/org/jire/swiftfup/packing/`:
   `TarnishModelInjector.kt`, `TarnishModelReplace.kt`, `TarnishItemDump.kt`, `TarnishAnimInjector.kt`, `TarnishGfxInjector.kt`.
4. Paste the whole of `gradle/packing-tasks.kts` at the end of `SwiftFUP/packing/build.gradle.kts`.
5. If Gradle asks for Java 25, change `jvmToolchain(25)` to `jvmToolchain(21)` in all three files: `SwiftFUP/common/build.gradle.kts`, `SwiftFUP/packing/build.gradle.kts` and `SwiftFUP/server/build.gradle.kts`. The `packing` module needs the other two, so all three must match. The `client` module uses JDK 11; Gradle downloads it on the first run if you have internet.
6. Only for the blood example in Stage 4: run `python tools/unpack_gfx.py` in the **tool folder**. It writes `gfx/blood_drop.dat` (1034 bytes) and `gfx/blood_splat.dat` (2623 bytes).

### The three folders

| Name | What it is |
| --- | --- |
| **Tool folder** | This repo on your disk: the folder with this `README.md`, `tools/`, `gfx/`, `examples/`, `server/`. |
| **SwiftFUP folder** | Your SwiftFUP checkout: the folder with `gradlew` and `gradlew.bat`. |
| **Cache folder** | The cache your file server serves to the client. It holds `main_file_cache.dat` and `main_file_cache.idx0`, `idx1`, ... On Tarnish this is `game-server/data/cache`. If your file server serves a different copy (for example `SwiftFUP/server/cache`), use that copy. |

- Replace `<cache>` with the full path of your **cache folder**, `<tool>` with the full path of your **tool folder**.
- On Windows, write paths with forward slashes `/` (for example `C:/tarnish/game-server/data/cache`).
- In Windows PowerShell or CMD, write `.\gradlew.bat` in place of `./gradlew`.
- Commands that start with `./gradlew` run in the **SwiftFUP folder**.
- `python tools/unpack_gfx.py` runs in the **tool folder**. From another folder, run `python <tool>/tools/unpack_gfx.py` instead — the script finds its own files.

## Worked example: the Demonwing greataxe

Everything here was built and tested live on Tarnish (an OsRoyale-based 317 server, the cache served by SwiftFUP). These are the exact IDs the test created. Use them as a map when you read the tools.

| Piece | ID | Where it lives |
| --- | --- | --- |
| Item | `28791` — "Demonwing greataxe" | `obj.dat` / `obj.idx` (via `tarnishModelInjector`) + server `item_definitions.json` + `equipment_definitions.json` |
| Wield model | `60002` — `demonwing_axe.dat` (19,596 bytes) | cache index 1 |
| Inventory / ground model | `60003` — `demonwing_axe_drop.dat` (16,591 bytes) | cache index 1 |
| Chop animation | `10685` — 10 frames, 51 cycles (1.02 s), hit at tick 32 (~0.64 s) | `seq.dat`, wired by `FightType` rows + `WeaponInterface.DEMONWING_AXE` |
| Blood drop / puddle models | `60010` / `60011` | cache index 1 |
| Effect frame bases / frame groups | `3990` / `3991` | `framebases.dat` / cache index 2 |
| Effect sequences | `10680` (drop) / `10681` (puddle) | `seq.dat` |
| Effect spotanims | `5000` (drop) / `5001` (puddle) | `spotanim.dat` |
| Server drip | drop `5000` lands in front, puddle `5001` one tick later, every 4 ticks (2.4 s) while idle and wielding the axe | `server/DemonwingDrip.java` + `Player.sequence()` call |

Proof that the process repeats: the item before the axe was a sword — item `28790`, models `60000` (wield) / `60001` (inventory) — made with the same Stage 1 + Stage 2 steps from an AI image-to-3D model.

The IDs the shipped example files write by default (change them in the `.kt` files if they collide with your cache): anim `10685`; gfx models `60010`/`60011`, bases `3990`/`3991`, groups `3990`/`3991`, seqs `10680`/`10681`, spotanims `5000`/`5001`.

## Rules that will save you hours

1. **Back up the cache folder first.** Every tool writes straight into it.
2. **The file server loads the cache into RAM at startup.** SwiftFUP reads every archive once and serves from memory. After any cache edit, restart the file server and the client. A running client never sees the change.
3. **The client and the server keep separate item definitions.** The cache injector writes the client's copy (`obj.dat` / `obj.idx`). The game server reads `item_definitions.json` and `equipment_definitions.json`. Both must exist, or you get a blank icon or an item you cannot wield.
4. **Fix the client's item offset loop before your new item becomes the highest id.** Stock Tarnish's `game-client/src/main/java/com/osroyale/ItemDefinition.java` has `for (int i = 0; i < highestFileId; i++)`; it must be `<=`. With `<`, the highest item id reads item 0's bytes. Rebuild the client.
5. **`Wield` is opcode 36** (`itemAction[1]`), not opcode 35. `TarnishModelInjector` writes it correctly — only a problem if you write item records by hand.
6. **New ids only.** The item id must be above the current highest item id in `obj.idx`. The two model ids must be free and different from each other (one for inventory, one for wield).
7. **Verify with a fresh process.** The same `CacheLibrary` can hand back the array you just wrote, so "verify" in the same instance can lie. Run `tarnishItemDump` in a new Gradle run to read the real bytes.
8. **Hand placement comes from the vertex weights and the export preset.** Export weapons with the `SWORD` preset and the hand anchor from Stage 1, or the weapon floats or sits wrong in the hand.
9. **Effect models need VSKIN group 1** so custom animation frames can move them, and the effect must last close to the server's repeat interval or it blinks.
10. **One process per server.** Kill the old game server and file server before starting new ones. Two copies writing the same player saves can corrupt them.

## The guides

- **[01 — Build the model](docs/01-build-the-model.md):** AI image-to-3D or Blender, hand anchor, weighting, `.dat` + `_drop.dat` export, effect models. Includes the three [Blender prep scripts](examples/blender/).
- **[02 — Item and models in the cache](docs/02-item-and-models.md):** run the injector, add the server rows, the client loop fix, restart order, verify with the dump tool, update a model later.
- **[03 — Animation](docs/03-animation.md):** spec format, build, clone + retime, delete, wire it to the weapon.
- **[04 — Effects and server code](docs/04-effects-and-server-code.md):** inject spotanims + frames, tune the drop and puddle, drive them from the server.
- **[05 — Troubleshooting](docs/05-troubleshooting.md):** every error message these tools print and the fix, plus the restart checklist and how to undo.

## Files in this repo

| Path | What it is |
| --- | --- |
| `TarnishModelInjector.kt` | Adds a new item to `obj.dat` / `obj.idx` and its inventory + wield models to cache index 1. |
| `TarnishModelReplace.kt` | Overwrites an existing model id in the cache (for iterating on a model you already injected). |
| `TarnishItemDump.kt` | Reads an item record back out of the cache and decodes its opcodes, so you can see what is really there. |
| `TarnishAnimInjector.kt` | Builds, clones or deletes animation sequences in `seq.dat`. |
| `TarnishGfxInjector.kt` | Adds the blood drop and puddle graphics (models, frame bases, frame groups, sequences, spotanims). |
| `gradle/packing-tasks.kts` | Gradle tasks to paste into SwiftFUP. |
| `examples/demonwing_chop.spec` | Frame list for the 10-frame wood-chop swing (10685). |
| `examples/blender/` | The three Blender prep scripts that made the tested models: `prep_sword.py`, `prep_axe.py`, `prep_blood_gfx.py`. Its `README.md` lists the hardcoded paths to change. |
| `gfx/blood_drop.dat.b64`, `gfx/blood_splat.dat.b64` | The blood effect models, stored as base64 text. `tools/unpack_gfx.py` turns them into `blood_drop.dat` and `blood_splat.dat`. |
| `tools/unpack_gfx.py` | Decodes the two model files. Needs Python 3. |
| `server/DemonwingDrip.java` | Server code that plays the drip graphics on a player. |
| `server/tarnish-hooks.patch` | Small changes in `FightType.java`, `WeaponInterface.java`, `Mob.java`, `Movement.java` and `Player.java` that the chop and the drip need. |
| `docs/01`–`docs/05` | The stage-by-stage guides. |
| `LICENSE` | MIT. |

## On another server base

- **Cache side (Stages 2–4):** the injectors read and write a 317-format cache directly (`obj.dat`/`obj.idx`, `seq.dat`, `spotanim.dat` and `framebases.dat` in index 0 archive 2; models in index 1; frames in index 2). They work on any cache with that layout. Newer or custom cache formats will not work as they are.
- **Server side:** `server/DemonwingDrip.java` and the patch are written for Tarnish (OsRoyale packages under `com.osroyale`). On another source, use them as the template: item and equipment rows for the item; a weapon interface + fight types for the animation; a per-tick hook that sends the graphics and tracks the 8-way facing direction.

## Credits

- [SwiftFUP](https://github.com/Jire/SwiftFUP) by Jire — cache library and file server.
- [RSPS TOOLKIT](https://github.com/Rooseelvis/blender-addon-rs317-667mqo-makeup) by Rooseelvis — Blender add-on that imports/exports 317 `.dat` models and does weights, textures and colors.
- The Blender prep scripts, the axe, the sword and the blood effect were made with Blender and Hunyuan3D 2.1.

## License

MIT. Use it, change it, share it.
