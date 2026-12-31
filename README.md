# Demonwing Greataxe Tool

Free tool for private-server (RSPS) makers. It has three parts:

1. **Animation injector** – writes a custom animation sequence into your cache `seq.dat`. The included example is the Demonwing greataxe wood-chop swing (anim 10685).
2. **Blood drip graphics** – adds a falling blood drop and a ground puddle to your cache (models, frame bases, frames, sequences, spotanims).
3. **Server drip code** – drops blood from the wielded axe and leaves a puddle on the tile in front of the player.

Tested on the Tarnish cache (317 layout: `seq.dat`, `spotanim.dat`, `framebases.dat` in index 0 archive 2, models in index 1, frame groups in index 2).

## Files

| Path | What it is |
| --- | --- |
| `TarnishAnimInjector.kt` | Builds, clones or deletes animation sequences in `seq.dat`. |
| `TarnishGfxInjector.kt` | Adds the blood drop + puddle graphics (models 60010/60011, frame bases 3990/3991, frame groups 3990/3991, sequences 10680/10681, spotanims 5000/5001). |
| `examples/demonwing_chop.spec` | Frame list for the 10-frame wood-chop swing (10685). |
| `gfx/blood_drop.dat.b64`, `gfx/blood_splat.dat.b64` | Models for the falling drop and the ground puddle, stored as base64 text. `tools/unpack_gfx.py` turns them into `blood_drop.dat` and `blood_splat.dat`. |
| `tools/unpack_gfx.py` | Small Python script that decodes the two model files. Needs Python 3. |
| `server/DemonwingDrip.java` | Server code that sends the drip graphics. |
| `server/tarnish-hooks.patch` | Small changes in `Player.java`, `Mob.java`, `Movement.java` and `FightType.java` that the drip and the chop need. |
| `gradle/packing-tasks.kts` | Gradle tasks to paste into SwiftFUP. |

## Requirements

- JDK 21 and internet (Gradle downloads on the first build)
- Python 3 (only to decode the two model files)
- [SwiftFUP](https://github.com/Jire/SwiftFUP) (the cache tool that Tarnish uses)
- A 317 cache. **Back up the cache folder first.**
- Stop the file server and the client before you change the cache. Start them again after.

## Setup (once)

1. `git clone https://github.com/Jire/SwiftFUP.git`
2. Copy `TarnishAnimInjector.kt` and `TarnishGfxInjector.kt` into `SwiftFUP/packing/src/main/kotlin/org/jire/swiftfup/packing/`.
3. Paste the tasks from `gradle/packing-tasks.kts` at the end of `SwiftFUP/packing/build.gradle.kts`.
4. If Gradle asks for Java 25, change `jvmToolchain(25)` to `jvmToolchain(21)` in that file.

The commands below run from two different folders. Replace `<cache>` with your cache folder and `<tool>` with the full path of this tool folder (the folder that holds this README).

- Commands that start with `./gradlew` run from the `SwiftFUP` folder.
- The Python command in section 2 (Add the blood drip graphics) runs from **this tool folder**, not from `SwiftFUP`. If you are in another folder, run `python <tool>/tools/unpack_gfx.py` instead. The script finds its files by itself.

## 1. Build the chop animation

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=10685 -PspecFile=<tool>/examples/demonwing_chop.spec -Pstep=0 -Ploop=0 -Ppriority=6
```

Spec file: one frame per line, `<delay> <frameBaseId> <primaryFrameId>`.

- `delay` is in client cycles (20 ms each). The sum is the animation length. A delay of 0 skips the line.
- `step 0` repeats the last frame if the animation is still playing. `loop 0` plays it once.
- `priority 6` is a normal combat animation.

Other modes:

- **Clone** an existing animation and change only the delays (removes the weapon override, so the weapon you hold is shown):
  `./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=12000 -PbaseAnim=2062 -Pdelays=2,2,3,3,5,3,2,2,5,2,2 -Pstep=0 -Ploop=0 -Ppriority=6`
  Give one delay for each frame of the base animation (2062 has 11 frames).
- **Delete** sequences:
  `./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=0 -PdeleteAnims=12000,12001`

To use the chop: apply the `FightType.java` part of `server/tarnish-hooks.patch`, or point your own attack rows at 10685.

## 2. Add the blood drip graphics

First decode the two model files. Open a terminal in **this tool folder** (the folder that holds this README) and run:

```
python tools/unpack_gfx.py
```

This writes `gfx/blood_drop.dat` and `gfx/blood_splat.dat` next to the `.b64` files. Both `.dat` files must exist before the next command.

Then inject them into the cache. Run this from the `SwiftFUP` folder:

```
./gradlew :packing:tarnishGfxInjector -PcachePath=<cache> -PdropDat=<tool>/gfx/blood_drop.dat -PsplatDat=<tool>/gfx/blood_splat.dat
```

The tool prints `GFX INJECT OK ...` when the cache is written and checked. It replaces an id that already exists and prints a `NOTE` line when it does. Make sure ids 3990, 3991, 5000, 5001, 60010, 60011, 10680 and 10681 are free in your cache, or accept the replace.

Tuning (top of `TarnishGfxInjector.kt`):

- `DROP_OFFSETS` = height of the drop on each frame. `DROP_DELAYS` = speed of the fall.
- `SPLAT_SCALES` = puddle size on each frame (128 = 100%). `SPLAT_DELAYS` = time per frame. The default holds the full puddle for about 2.1 s, then fades.
- The server drops blood every 4 ticks (2.4 s). Keep the puddle hold near 2.3 s (or change `DROP_INTERVAL` in `DemonwingDrip.java` to match). If the hold is much shorter than the interval, the puddle blinks.

Restart the file server and the client after a cache change. You do not need to rebuild the game server.

## 3. Add the server drip code

1. Copy `server/DemonwingDrip.java` to `game-server/src/main/java/com/osroyale/game/service/`.
2. Apply `server/tarnish-hooks.patch` (or make the same small edits by hand). The `Player.java`, `Mob.java` and `Movement.java` parts are needed for the drip. The `FightType.java` part is for the chop.
3. Set `DEMONWING_GREATAXE` in `DemonwingDrip.java` to your item id.
4. Rebuild and restart the game server.

The drip runs only while the axe is wielded and the player stands still out of combat. Blood falls from the blade and lands on the tile in front of the player.

## License

MIT. Use it, change it, share it.
