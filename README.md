# Demonwing Greataxe Tool

Free, MIT-licensed kit for 317 private servers (RSPS). It adds three things:

1. **Wood-chop attack animation** – a custom 10-frame swing (anim 10685) for the Demonwing greataxe.
2. **Blood drip graphics** – a falling blood drop (gfx 5000) and a ground puddle (gfx 5001) built from two custom models.
3. **Server code** – drops the blood in front of the player while the axe is held, the player stands still, and the player is out of combat.

It is made for Tarnish (an OsRoyale-based 317 server whose cache is served by [SwiftFUP](https://github.com/Jire/SwiftFUP)). The cache injectors also work on other 317 caches with the same file layout.

**First time here?** Do [Setup](#setup) in order, then [Test in game](#test-in-game). If something fails, see [Troubleshooting](#troubleshooting).

## Contents

- [What you need](#what-you-need)
- [The three folders](#the-three-folders)
- [Setup](#setup)
- [Test in game](#test-in-game)
- [Customize it](#customize-it)
- [Troubleshooting](#troubleshooting)
- [IDs this tool uses](#ids-this-tool-uses)
- [Files in this repo](#files-in-this-repo)
- [Use it on another server](#use-it-on-another-server)

## What you need

- JDK 21 and internet access (Gradle downloads other needed JDKs on the first run).
- Python 3 (only to decode the two model files).
- Git.
- [SwiftFUP](https://github.com/Jire/SwiftFUP).
- A 317 cache. The Tarnish cache is here: [cache-tarnish-218.zip](https://files.jire.org/cache-tarnish-218.zip).
- The server source (Tarnish, or another OsRoyale-based server) if you want the drip and the chop in game.
- **Back up your cache folder first.**
- Stop the file server and the client before you write to the cache. Start them again after.

## The three folders

The commands below run from different folders. Learn these three names first:

| Name | What it is |
| --- | --- |
| **Tool folder** | This repo on your disk: the folder that holds this `README.md`, `tools/`, `gfx/` and `examples/`. |
| **SwiftFUP folder** | Your SwiftFUP checkout: the folder that holds `gradlew` and `gradlew.bat`. |
| **Cache folder** | The cache that your file server serves to the client. It holds `main_file_cache.dat` and `main_file_cache.idx0`, `idx1`, ... On Tarnish this is `game-server/data/cache`. If your file server serves a different copy (for example `SwiftFUP/server/cache`), use that copy. The client loads models and animations from the file server, so inject the cache that the file server serves. Keep the game server copy in sync if you keep two copies. |

In every command below:

- Replace `<cache>` with the full path of your **cache folder**.
- Replace `<tool>` with the full path of your **tool folder**.
- On Windows, write paths with forward slashes `/` (for example `C:/tarnish/game-server/data/cache`).
- In Windows PowerShell or CMD, write `.\gradlew.bat` in place of `./gradlew`.
- Commands that start with `./gradlew` run in the **SwiftFUP folder**.
- `python tools/unpack_gfx.py` runs in the **tool folder**.

## Setup

### Step 1 – Install the injectors into SwiftFUP (once)

1. Get SwiftFUP if you do not have it: `git clone https://github.com/Jire/SwiftFUP.git`
2. Get this tool: `git clone https://github.com/YenXenshi/demonwing-axe-tool.git` (or use **Code → Download ZIP** on the repo page).
3. Copy `TarnishAnimInjector.kt` and `TarnishGfxInjector.kt` into `SwiftFUP/packing/src/main/kotlin/org/jire/swiftfup/packing/`.
4. Paste the whole of `gradle/packing-tasks.kts` at the end of `SwiftFUP/packing/build.gradle.kts`.
5. If Gradle asks for Java 25, change `jvmToolchain(25)` to `jvmToolchain(21)` in all three files: `SwiftFUP/common/build.gradle.kts`, `SwiftFUP/packing/build.gradle.kts` and `SwiftFUP/server/build.gradle.kts`. The `packing` module needs the other two, so all three must match. The `client` module uses JDK 11; Gradle downloads it on the first run if you have internet.

### Step 2 – Decode the two blood models (once)

Open a terminal in the **tool folder** and run:

```
python tools/unpack_gfx.py
```

It writes `gfx/blood_drop.dat` (1034 bytes) and `gfx/blood_splat.dat` (2623 bytes) next to the `.b64` files. Both `.dat` files must exist before Step 3.

From any other folder, run `python <tool>/tools/unpack_gfx.py`. The script finds its own files.

### Step 3 – Add the blood drip graphics to the cache

Open a terminal in the **SwiftFUP folder** and run:

```
./gradlew :packing:tarnishGfxInjector -PcachePath=<cache> -PdropDat=<tool>/gfx/blood_drop.dat -PsplatDat=<tool>/gfx/blood_splat.dat
```

Look for a line that starts with:

```
GFX INJECT OK models=60010/60011 bases=3990/3991 groups=3990/3991 seqs=10680/10681 gfx=5000/5001 ...
```

Gradle prints its own `BUILD SUCCESSFUL` lines after it.

This writes into the cache:

- models `60010` (drop) and `60011` (puddle)
- frame bases `3990` and `3991`
- frame groups `3990` (4 drop frames) and `3991` (8 puddle frames)
- sequences `10680` (drop fall) and `10681` (puddle spread and hold)
- spotanims `5000` (drop) and `5001` (puddle)

If a line starts with `NOTE ... already exists; replacing it`, the id was already used and the tool replaced it. If that is not OK for your cache, first change the ids (see [Change the cache ids](#change-the-cache-ids)).

### Step 4 – Build the wood-chop animation

In the **SwiftFUP folder**, run:

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=10685 -PspecFile=<tool>/examples/demonwing_chop.spec -Pstep=0 -Ploop=0 -Ppriority=6
```

Look for a line that starts with:

```
ANIM INJECT OK new=10685 built frames=10 totalTicks=51 ...
```

Gradle prints its own `BUILD SUCCESSFUL` lines after it.

This writes anim `10685`: 10 frames, 51 client cycles (1.02 s). The hit lands at tick 32 (~0.64 s). If `10685` is already used in your cache and you do not want to replace it, pick a free id (for example `10686`) and put that id in the four `FightType` rows of `server/tarnish-hooks.patch` (or in your own attack rows) in Step 5.

### Step 5 – Add the server code (Tarnish / OsRoyale)

1. Copy `server/DemonwingDrip.java` to `game-server/src/main/java/com/osroyale/game/service/`.
2. From your server repo root, apply the patch: `git apply <tool>/server/tarnish-hooks.patch`. If `git apply` fails because your source is different, make the same edits by hand. The patch is small and has five parts:
   - `FightType.java` – four new fight types that play anim 10685.
   - `WeaponInterface.java` – a new `DEMONWING_AXE` weapon interface that uses those four fight types.
   - `Mob.java` and `Movement.java` – remember the 8-way direction the player faces, so the blood lands in front of the player.
   - `Player.java` – one field and one call: `DemonwingDrip.tick(this);` inside `sequence()`.
3. In `game-server/data/def/item/item_definitions.json`, set the Demonwing greataxe row to `"weapon-interface":"DEMONWING_AXE"` so the axe plays the new chop. If your server does not have the axe item yet, add the item first, or point any other weapon item at `DEMONWING_AXE` to try the chop on it.
4. In `DemonwingDrip.java`, set `DEMONWING_GREATAXE` to your axe item id (default `28791`).
5. Rebuild and restart the game server.

## Test in game

1. Start the file server, the game server and the client. Use the cache folder you injected into.
2. Log in with an admin account and give yourself the axe (default item id `28791`).
3. Wield the axe and stand still, out of combat. Every 4 game ticks (~2.4 s) one drop falls from the blade and lands on the tile in front of you. A puddle spreads, holds the full puddle for about 2.2 s, then disappears as the next puddle starts.
4. Walk or turn to face a new way, then stand still again. The drop lands in the new direction.
5. Attack a target. The wood-chop swing plays.

Nothing shows up? Go to [Troubleshooting](#troubleshooting).

## Customize it

### Change the drop timing or the item id

Top of `server/DemonwingDrip.java`:

- `DEMONWING_GREATAXE` – item id that drips blood.
- `DROP_GRAPHIC` / `SPLAT_GRAPHIC` – spotanim ids that the server sends (default `5000` / `5001`).
- `DROP_INTERVAL` – game ticks between drops. 1 tick = 0.6 s, so 4 = 2.4 s.
- `SPLAT_DELAY` – ticks between the falling drop and the puddle.

Rebuild and restart the game server after you change this file.

### Change the cache ids

Top of `TarnishGfxInjector.kt`: `DROP_MODEL`, `SPLAT_MODEL`, `DROP_BASE`, `SPLAT_BASE`, `DROP_GROUP`, `SPLAT_GROUP`, `DROP_SEQ`, `SPLAT_SEQ`, `DROP_GFX`, `SPLAT_GFX`.

Pick ids that are free in your cache, edit the constants, run Step 3 again, then set the same graphic ids in `DemonwingDrip.java`.

### Change how the drop and puddle look

Top of `TarnishGfxInjector.kt`:

- `DROP_OFFSETS` – height of the drop on each frame. `0` is the floor, negative values are above it.
- `DROP_DELAYS` – client cycles (20 ms each) per drop frame. The default fall is about 0.56 s.
- `SPLAT_SCALES` – puddle size on each frame, in 128ths (`128` = 100%).
- `SPLAT_DELAYS` – client cycles per puddle frame. The default spreads in about 0.26 s, holds the full puddle for about 2.2 s, then disappears as the next puddle starts. One puddle lasts 2.48 s in total.

If the hold is much shorter than the drop interval, the puddle blinks. Keep the hold close to `DROP_INTERVAL` (4 ticks = 2.4 s by default), or change `DROP_INTERVAL` to match.

After you edit `TarnishGfxInjector.kt`, run Step 3 again and restart the file server and the client. You do not need to rebuild the game server.

### Build your own animation

A spec file has one frame per line:

```
<delay> <frameBaseId> <primaryFrameId>
```

- `delay` is in client cycles (20 ms each). The sum of all delays is the animation length. A delay of `0` skips the line.
- Everything after `#` is a comment.
- `-Pstep=0` repeats the last frame if the animation is still playing.
- `-Ploop=0` plays the animation once.
- `-Ppriority=6` is a normal combat animation.
- `-PnewAnim=<id>` is the animation id to write. Pick a free id.

See `examples/demonwing_chop.spec` for the full chop. Change the delays, bases or frames, then run this in the **SwiftFUP folder**:

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=<id> -PspecFile=<path/to/your.spec> -Pstep=0 -Ploop=0 -Ppriority=6
```

### Clone an existing animation and change only its speed

This is the easy way to retime a swing. It keeps the base animation frames, changes the delays, and removes the weapon override, so the weapon you hold is shown:

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=12000 -PbaseAnim=2062 -Pdelays=2,2,3,3,5,3,2,2,5,2,2 -Pstep=0 -Ploop=0 -Ppriority=6
```

Give one delay for each frame of the base animation. If the count is wrong, the tool stops and says `delays size X != frames Y`, where `Y` is the number of frames the base animation has.

### Delete animations you added

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=0 -PdeleteAnims=12000,12001
```

Every id in the list must exist in `seq.dat`, or the tool stops without changing anything.

## Troubleshooting

| What you see | Why | Fix |
| --- | --- | --- |
| `can't open file ... tools/unpack_gfx.py` | You ran the Python command from the SwiftFUP folder. | `cd` into the tool folder, or run `python <tool>/tools/unpack_gfx.py`. |
| `Cache directory does not exist: ...` | `<cache>` is not replaced, or it points at the wrong folder. | Use the full path of the cache folder (the one with `main_file_cache.dat`). |
| `Spec file does not exist: ...` | `<tool>` is not replaced, or it points at the wrong folder. | Use the full path of the tool folder. |
| `Drop model does not exist: ...` | Step 2 did not run, or `<tool>` is wrong. | Run `python tools/unpack_gfx.py` in the tool folder. Check that `gfx/blood_drop.dat` exists. |
| `missing seq.dat` / `missing spotanim.dat` / `missing framebases.dat` | Wrong cache folder, or the cache is not a 317-format cache. | Point `<cache>` at the 317 cache your file server uses. |
| Gradle says Java 25 is required | Stock SwiftFUP asks for JDK 25 in three modules. | Set `jvmToolchain(25)` to `jvmToolchain(21)` in `common/build.gradle.kts`, `packing/build.gradle.kts` and `server/build.gradle.kts` in your SwiftFUP folder, and make sure JDK 21 is your Java. |
| `NOTE seq 10685 already exists; replacing it` (or another `NOTE`) | That id is already used in your cache. | The tool replaced it. To keep the old one, pick free ids and use those. |
| `delays size X != frames Y` | Clone mode needs one delay per base frame. | Add or remove delays until the count matches `Y`. |
| `base anim N not found` | That animation id is not in your `seq.dat`. | Use an id from your cache. |
| `delete failed: not every id ... exists` | One of the ids to delete is not in `seq.dat`. | Check the id list. |
| `git apply` fails | Your server source is different from Tarnish. | Make the same small edits by hand. The patch shows each change. |
| Inject prints OK, but the game shows no change | The client or file server was running, or serves a different cache copy. | Restart the file server and the client. Make sure the file server and the client use the cache you injected into. |
| Blood never drips | Wrong item id, server not rebuilt, or the player is moving or in combat. | Set `DEMONWING_GREATAXE` to your axe id, rebuild the game server, then stand still out of combat. |
| Blood lands under the player or on the wrong tile | The facing changes in `Mob.java` and `Movement.java` are missing. | Apply the full patch, or make those two edits by hand. |
| Puddle blinks or vanishes too fast | The puddle hold is shorter than the drop interval. | Raise the hold in `SPLAT_DELAYS` or lower `DROP_INTERVAL`. See [Change how the drop and puddle look](#change-how-the-drop-and-puddle-look). |
| The axe still uses the old attack animation | The axe item is not using `DEMONWING_AXE`, or the server was not rebuilt. | Do all of Step 5: patch, set `"weapon-interface":"DEMONWING_AXE"` on the axe item, rebuild, restart. |

## IDs this tool uses

| Thing | ID | Stored in |
| --- | --- | --- |
| Chop animation | `10685` | `seq.dat` |
| Blood drop model | `60010` | cache index 1 |
| Puddle model | `60011` | cache index 1 |
| Drop / puddle frame base | `3990` / `3991` | `framebases.dat` |
| Drop / puddle frame group | `3990` / `3991` | cache index 2 |
| Drop / puddle sequence | `10680` / `10681` | `seq.dat` |
| Drop / puddle spotanim | `5000` / `5001` | `spotanim.dat` |

## Files in this repo

| Path | What it is |
| --- | --- |
| `TarnishAnimInjector.kt` | Builds, clones or deletes animation sequences in `seq.dat`. |
| `TarnishGfxInjector.kt` | Adds the blood drop and puddle graphics (models, frame bases, frame groups, sequences, spotanims). |
| `examples/demonwing_chop.spec` | Frame list for the 10-frame wood-chop swing (10685). |
| `gfx/blood_drop.dat.b64`, `gfx/blood_splat.dat.b64` | Models for the falling drop and the ground puddle, stored as base64 text. `tools/unpack_gfx.py` turns them into `blood_drop.dat` and `blood_splat.dat`. |
| `tools/unpack_gfx.py` | Small Python script that decodes the two model files. Needs Python 3. |
| `server/DemonwingDrip.java` | Server code that sends the drip graphics. |
| `server/tarnish-hooks.patch` | Small changes in `FightType.java`, `WeaponInterface.java`, `Mob.java`, `Movement.java` and `Player.java` that the drip and the chop need. |
| `gradle/packing-tasks.kts` | Gradle tasks to paste into SwiftFUP. |

## Use it on another server

- **Cache side:** the two injectors read and write a 317-format cache directly (`seq.dat`, `spotanim.dat` and `framebases.dat` in index 0 archive 2; models in index 1; frames in index 2). They work on any cache with that layout. Newer or custom cache formats will not work as they are.
- **Server side:** `server/DemonwingDrip.java` and the patch are written for Tarnish (OsRoyale packages under `com.osroyale`). On another server base, use the class as a guide: every game tick, while the player wields the item, stands still and is out of combat, send spotanim `5000` on the tile in front of the player, then spotanim `5001` on the same tile one tick later. Track the 8-way facing direction as shown in `Mob.java` and `Movement.java`.

## License

MIT. Use it, change it, share it.
