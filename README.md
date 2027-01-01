# 317 Custom Item Kit

**This kit puts a custom item in your 317 cache:** its models, its inventory icon, its own attack animation and custom effects.

Blender scripts → cache injectors → server files. The test sword and the Demonwing greataxe were made with these files. Make your own item with them.

## What you need

- [SwiftFUP](https://github.com/Jire/SwiftFUP): the cache tool and file server.
- A **317 cache** you can edit, and a **317 game server** (the server steps here use Tarnish / OsRoyale).
- **JDK 21**, Git, Python 3.
- **Blender 4.5+** and the [RSPS TOOLKIT](https://github.com/Rooseelvis/blender-addon-rs317-667mqo-makeup) add-on. Hunyuan3D 2.1 is optional (AI image to 3D).
- **Back up your cache folder first.** Stop the file server and the client before any cache write.

## What is in the kit

| Path | What it is |
| --- | --- |
| `install.py` | One command: copies the 5 injectors into your SwiftFUP folder and adds the Gradle tasks. |
| `examples/blender/` | 3 Blender 4.5 scripts: `prep_sword.py` (AI `.glb` → weapon), `prep_axe.py` (build a weapon from code), `prep_blood_gfx.py` (drop + puddle effect models). |
| `TarnishModelInjector.kt` | Adds a new item to `obj.dat` / `obj.idx` and its inventory + wield models to cache index 1. |
| `TarnishModelReplace.kt` | Overwrites an existing model id (update a model you already injected). |
| `TarnishItemDump.kt` | Reads an item record and its models back from the cache, so you can see what is really there. |
| `TarnishAnimInjector.kt` | Builds, clones or deletes animation sequences in `seq.dat`. |
| `TarnishGfxInjector.kt` | Adds the blood drop and puddle graphics (models, frames, sequences, spotanims). |
| `gradle/packing-tasks.kts` | The Gradle tasks for the injectors. `install.py` adds them for you. |
| `gfx/` | The blood drop and puddle models (base64 text). |
| `tools/unpack_gfx.py` | Decodes them to `gfx/blood_drop.dat` and `gfx/blood_splat.dat`. |
| `examples/demonwing_chop.spec` | The 10-frame wood-chop animation spec. |
| `server/` | `DemonwingDrip.java` + `tarnish-hooks.patch`: the Tarnish server code for the chop and the blood drip. |
| `docs/` | Reference guides: every step, every error, undo. |

Folders used below:

- **tool folder** — this repo on your disk (shown as `<tool>` in commands).
- **SwiftFUP folder** — your SwiftFUP checkout: the folder with `gradlew` / `gradlew.bat`.
- **cache folder** — the cache your file server serves (`game-server/data/cache` on Tarnish). It holds `main_file_cache.dat` and `main_file_cache.idx0`, `idx1`, ...
- **Tarnish folder** — your Tarnish server checkout: the folder with `game-server/` and `game-client/`.

Use full paths with forward slashes, for example `C:/tarnish/game-server/data/cache`. On Windows, use `.\gradlew.bat` in place of `./gradlew`, and put quotes around paths with spaces.

## Quick start

### 1. Install the cache tools (once)

In the **tool folder**:

```
python install.py <SwiftFUP folder>
```

It copies the 5 `Tarnish*.kt` injectors into `SwiftFUP/packing/src/main/kotlin/org/jire/swiftfup/packing/` and adds the 5 Gradle tasks to `SwiftFUP/packing/build.gradle.kts`. It prints what it added and is safe to run again.

If Gradle then asks for Java 25: change `jvmToolchain(25)` to `jvmToolchain(21)` in `common/build.gradle.kts`, `packing/build.gradle.kts` and `server/build.gradle.kts` in your SwiftFUP folder.

### 2. Make the model (Blender)

Change the paths in the scripts first: [examples/blender/README.md](examples/blender/README.md). Then:

```
blender --background --python examples/blender/prep_sword.py -- <source.glb> <name>
```

Or build a weapon from code (no input file):

```
blender --background --python examples/blender/prep_axe.py -- <name>
```

You get `<name>.dat` (wield model) and `<name>_drop.dat` (inventory and ground model) in the output folder the script sets.

### 3. Put the item in the cache

In the **SwiftFUP folder** (use free ids — `29000`, `60020`, `60021` are examples):

```
./gradlew :packing:tarnishModelInjector -PcachePath=<cache> -PitemId=29000 -PitemName="My Sword" -PinventoryModelId=60020 -PinventoryDat=<path>/my_sword_drop.dat -PwieldModelId=60021 -PwieldDat=<path>/my_sword.dat -Pweight=200
```

Look for `INJECT OK item=29000 ...`. `-PinventoryDat` is the `_drop.dat`; `-PwieldDat` is the `.dat`. `-Pweight` is in 1/100 units (`200` = `2.0`).

Then add two rows in the **Tarnish folder**, in `game-server/data/def/item/item_definitions.json`:

```json
{"id":29000,"name":"My Sword","weight":2.0,"equipment-slot":"WEAPON","weapon-interface":"SWORD","attack-slash":40,"bonus-strength":40}
```

and in `game-server/data/def/equipment/equipment_definitions.json`:

```json
{"id":29000,"type":"WEAPON","name":"My Sword","requirements":[],"bonuses":[0,40,0,0,0,0,0,0,0,0,40,0,0,0]}
```

**One-time client fix:** in the **Tarnish folder**, edit `game-client/src/main/java/com/osroyale/ItemDefinition.java`: change `i < highestFileId` to `i <= highestFileId`. Then rebuild the client (`./gradlew :game-client:shadowJar`). Without it the newest item id shows item 0. Details: [docs/02](docs/02-item-and-models.md).

### 4. Optional: own attack animation

In the **SwiftFUP folder**:

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=<free anim id> -PspecFile=<tool>/examples/demonwing_chop.spec -Pstep=0 -Ploop=0 -Ppriority=6
```

Or clone an existing animation and change its speed: use `-PbaseAnim=2062 -Pdelays=2,2,3,3,5,3,2,2,5,2,2` instead of `-PspecFile=...`. Then wire the animation to the weapon (`FightType.java`, `WeaponInterface.java`, item row). Details: [docs/03](docs/03-animation.md).

### 5. Optional: blood effect

In the **tool folder**:

```
python tools/unpack_gfx.py
```

In the **SwiftFUP folder**:

```
./gradlew :packing:tarnishGfxInjector -PcachePath=<cache> -PdropDat=<tool>/gfx/blood_drop.dat -PsplatDat=<tool>/gfx/blood_splat.dat
```

In the **Tarnish folder**: copy `server/DemonwingDrip.java` to `game-server/src/main/java/com/osroyale/game/service/`, then apply the server patch:

```
git apply <tool>/server/tarnish-hooks.patch
```

Set `DEMONWING_GREATAXE` in `DemonwingDrip.java` to your item id. Details and tuning: [docs/04](docs/04-effects-and-server-code.md).

### 6. See it in game

1. Restart the file server, then the client. **SwiftFUP loads the cache into RAM once at startup** — it never sees cache edits while it runs.
2. Rebuild and restart the game server if you changed Java or JSON.
3. Spawn item `29000`, check the icon, wield it, attack.

Check the cache without the game (in the **SwiftFUP folder**):

```
./gradlew :packing:tarnishItemDump -PcachePath=<cache> -PitemId=29000
```

`existingHighest=...`, the item fields, and `model ... exists=true bytes=...` prove the item and its models are in the cache.

## Ids used in the examples

The blood injector and the server class use these ids by default. Change the constants at the top of the file if they collide with your cache.

- Animation id in the examples: `10685`. Pick a free id with `-PnewAnim=<id>`.
- Blood effect (`TarnishGfxInjector.kt`): models `60010` / `60011`, frame bases and groups `3990` / `3991`, sequences `10680` / `10681`, spotanims `5000` / `5001`.
- Server drip (`DemonwingDrip.java`): item `28791`, graphics `5000` / `5001`.

## Other server bases

- **Cache side:** the injectors read and write a 317-format cache directly (`obj.dat` / `obj.idx`, `seq.dat`, `spotanim.dat`, `framebases.dat`, models in index 1, frames in index 2). That layout works on any 317 cache.
- **Server side:** `server/` is written for Tarnish (OsRoyale, package `com.osroyale`). On another base, use it as the template: item and equipment rows, a weapon interface with fight types, and a per-tick hook that sends the graphics.

## Full guides

- [docs/01 — Build the model](docs/01-build-the-model.md)
- [docs/02 — Item and models in the cache](docs/02-item-and-models.md)
- [docs/03 — Animation](docs/03-animation.md)
- [docs/04 — Effects and server code](docs/04-effects-and-server-code.md)
- [docs/05 — Troubleshooting, restart checklist, undo](docs/05-troubleshooting.md)

## Credits

- [SwiftFUP](https://github.com/Jire/SwiftFUP) by Jire — cache library and file server.
- [RSPS TOOLKIT](https://github.com/Rooseelvis/blender-addon-rs317-667mqo-makeup) by Rooseelvis — Blender add-on for 317 `.dat` models.
- The prep scripts, sword, axe and blood effect were made with Blender. The test sword started from a Hunyuan3D 2.1 mesh.

## License

MIT. Use it, change it, share it.
