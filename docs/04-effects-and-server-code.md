# Stage 4 — Add effects (custom spotanims) and server code

**You finish with:** a custom world effect that the game server plays. The test case: a blood drop falls from the wielded axe, lands on the tile in front of the player, and spreads into a puddle that holds for about 2.2 s.

## What an effect is made of

A world effect (spotanim) is a model + a sequence that animates it + a frame base and frame group that say which part of the mesh moves. The injector writes all of it in one run. The test effect uses:

| Piece | Drop | Puddle |
| --- | --- | --- |
| Model | `60010` (`blood_drop.dat`) | `60011` (`blood_splat.dat`) |
| Frame base | `3990` (translate) | `3991` (scale) |
| Frame group | `3990` (4 frames) | `3991` (8 frames) |
| Sequence | `10680` (delays 7,7,7,7) | `10681` (delays 4,4,5,25,25,25,25,11) |
| Spotanim | `5000` | `5001` |

## 1. Build the effect models

See [Stage 1](01-build-the-model.md): effect models are tiny, every vertex in **VSKIN group 1** (so the frames can move them), exported with the `DEFAULT` preset. RS axes: `x` right, `z` depth, `-y` up, `y = 0` the floor. The drop is a teardrop that falls to `y = 0`; the puddle is flat at `y = 0` and scales up from its center.

## 2. Decode the packed models

The two blood models are stored in this repo as base64 text (`gfx/blood_drop.dat.b64`, `gfx/blood_splat.dat.b64`), because the upload path could not store binary files. Run this in the **tool folder**:

```
python tools/unpack_gfx.py
```

It writes `gfx/blood_drop.dat` (1034 bytes) and `gfx/blood_splat.dat` (2623 bytes) next to the `.b64` files. Both `.dat` files must exist before the next step. From any other folder, run `python <tool>/tools/unpack_gfx.py`.

## 3. Inject into the cache

Run in the **SwiftFUP folder**:

```
./gradlew :packing:tarnishGfxInjector -PcachePath=<cache> -PdropDat=<tool>/gfx/blood_drop.dat -PsplatDat=<tool>/gfx/blood_splat.dat
```

Look for a line that starts with:

```
GFX INJECT OK models=60010/60011 bases=3990/3991 groups=3990/3991 seqs=10680/10681 gfx=5000/5001 ...
```

Gradle prints `BUILD SUCCESSFUL` after it.

- The tool **replaces** any of those ids that already exist and prints `NOTE ... already exists; replacing it`. Check the ids are free in your cache, or change the constants at the top of `TarnishGfxInjector.kt` (`DROP_MODEL`, `SPLAT_MODEL`, `DROP_BASE`, `SPLAT_BASE`, `DROP_GROUP`, `SPLAT_GROUP`, `DROP_SEQ`, `SPLAT_SEQ`, `DROP_GFX`, `SPLAT_GFX`) and inject again. If you change `DROP_GFX` / `SPLAT_GFX`, use the new ids in the server code below.
- The injector checks its own writes before it prints OK.

## 4. Tune the effect (top of `TarnishGfxInjector.kt`)

- `DROP_OFFSETS` — height of the drop per frame. `0` is the floor; negative values are above it (client y is negative-up). Default: `-58, -36, -15, -1`.
- `DROP_DELAYS` — client cycles per drop frame. Default `7,7,7,7` = 28 cycles = 0.56 s, so the drop is still falling when the puddle arrives one server tick (0.6 s) after the drop starts.
- `SPLAT_SCALES` — puddle size per frame in 128ths (`128` = 100%). Default `52, 118, 150, 168, 168, 168, 168, 168`: it spreads, then holds at 168.
- `SPLAT_DELAYS` — client cycles per puddle frame. Default spreads in 13 cycles (0.26 s), holds the full puddle for about 2.2 s, then disappears as the next puddle starts. One puddle lasts 124 cycles = 2.48 s.

**Blink rule:** the server sends a new puddle every 2.4 s (4 game ticks). If the puddle's hold is much shorter than that, it blinks. Keep the hold close to the repeat interval, or change `DROP_INTERVAL` in the server class to match.

After editing, run the inject again and restart the file server and the client. No game server rebuild.

## 5. Make the server play it — `server/DemonwingDrip.java`

Copy `server/DemonwingDrip.java` to `game-server/src/main/java/com/osroyale/game/service/`. It is the working pattern for any effect like this:

- Called every game tick from `Player.sequence()`: `DemonwingDrip.tick(this);` (the `Player.java` part of the patch adds the import, the tick counter field, and that call).
- Checks the player holds the item in the weapon slot (`player.equipment.get(Equipment.WEAPON_SLOT)`) and is alive.
- Runs only while standing still and out of combat (`player.movement.isMoving()`, `player.getCombat().inCombat()`).
- Counts ticks; every `DROP_INTERVAL` (4 ticks = 2.4 s) it sends the drop graphic on the tile in front of the player and schedules the puddle for `SPLAT_DELAY` (1 tick) later on the same tile:

```java
World.sendGraphic(new Graphic(DROP_GRAPHIC, 0, 0), dropPosition, instance);
World.schedule(SPLAT_DELAY, () -> World.sendGraphic(new Graphic(SPLAT_GRAPHIC, 0, 0), dropPosition, instance));
```

- **Facing:** the tile in front is `player.getPosition().transform(facing.getDirectionX(), facing.getDirectionY())`, where `facing = player.facingDirection`. The `Mob.java` and `Movement.java` parts of the patch add that field and keep it updated on walk steps and face commands. Without them the blood lands under the player or on the wrong tile.

Constants at the top of `DemonwingDrip.java`:

| Constant | Default | Meaning |
| --- | --- | --- |
| `DEMONWING_GREATAXE` | `28791` | Item id that drips. Set it to your item id. |
| `DROP_GRAPHIC` | `5000` | Spotanim sent when the drop starts. |
| `SPLAT_GRAPHIC` | `5001` | Spotanim sent one tick later. |
| `DROP_INTERVAL` | `4` | Ticks between drops (4 × 0.6 s = 2.4 s). |
| `SPLAT_DELAY` | `1` | Ticks between the drop and the puddle. |

Apply the server changes: copy the class, apply `server/tarnish-hooks.patch` from your server repo root (`git apply <tool>/server/tarnish-hooks.patch`), or make the same edits by hand. The patch has five parts: `FightType.java` and `WeaponInterface.java` (the chop, Stage 3), `Mob.java` and `Movement.java` (facing), `Player.java` (the tick call). Rebuild and restart the game server.

## 6. Test it

1. Restart the file server and the client (cache changed).
2. Rebuild + restart the game server (Java changed).
3. Wield the axe and stand still, out of combat. Every ~2.4 s a drop falls from the blade and lands on the tile in front of you. A puddle spreads, holds, then disappears as the next one starts.
4. Walk or turn, then stand still. The next drops land in the new direction.
5. Attack a target. The wood-chop swing plays.

Nothing shows up? See [Troubleshooting](05-troubleshooting.md).

## Next

[Stage 2 — Item and models](02-item-and-models.md) · [Stage 3 — Animation](03-animation.md) · [Troubleshooting](05-troubleshooting.md)
