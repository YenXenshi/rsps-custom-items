# Stage 3 — Give the item its own animation

**You finish with:** a new sequence id in `seq.dat` that plays your frame list, wired to the weapon's attack styles.

## How an animation sequence works in a 317 cache

A sequence in `seq.dat` lists, for each frame: a **delay** in client cycles (1 cycle = 20 ms, 50 per second), a **primary frame id**, and a **frame base id** (which part of the model the frame moves). `TarnishAnimInjector.kt` builds sequences of that form and validates the write.

## Option A — build from a spec file (the chop)

A spec file has one line per frame:

```
<delay> <frameBaseId> <primaryFrameId>
```

- `delay` is in client cycles. The sum of all delays is the animation length. A delay of `0` skips the line.
- Everything after `#` is a comment.
- Where do the frame ids come from? They are ids inside your cache's animation data. The shipped spec (`examples/demonwing_chop.spec`) uses Tarnish frame ids: bases `1744` (7 windup frames), `219` (2 downstroke frames), `300` (stand up), primary frames `242, 118, 353, 327, 201, 253, 80, 50, 51, 131`. On your cache, either use frames from your own `seq.dat` or start with Option B, which needs no frame ids. (This repo has no tool that lists frame ids out of `seq.dat` yet.)

The chop spec: 10 frames, delays `2,3,3,4,7,4,6,3,11,8` = **51 cycles = 1.02 s**. The impact frame (base `219`, primary `51`) starts after `2+3+3+4+7+4+6+3 = 32` cycles (~0.64 s). The downstroke frame before it (`219` / `50`) starts at 29 cycles.

Run from the **SwiftFUP folder**:

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=10685 -PspecFile=<tool>/examples/demonwing_chop.spec -Pstep=0 -Ploop=0 -Ppriority=6
```

Look for a line that starts with:

```
ANIM INJECT OK new=10685 built frames=10 totalTicks=51 ...
```

Options:

- `-Pstep=0` repeats the last frame if the animation is still playing.
- `-Ploop=0` plays it once.
- `-Ppriority=6` is a normal combat animation.
- `-PnewAnim=<id>` is the animation id to write. Pick a free id. If the id already exists, the tool prints `NOTE seq <id> already exists; replacing it`.

## Option B — clone an existing animation and retime it (easiest)

This keeps the frames of an animation your cache already has, changes only the delays, and removes the weapon override (seq opcode 7) so the weapon you are holding is the one shown:

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=12000 -PbaseAnim=2062 -Pdelays=2,2,3,3,5,3,2,2,5,2,2 -Pstep=0 -Ploop=0 -Ppriority=6
```

- Give one delay for each frame of the base animation. If the count is wrong the tool stops and says `delays size X != frames Y`, where `Y` is the frame count of the base.
- `2062` is a greataxe animation in Tarnish with 11 frames. Use any animation id that exists in your `seq.dat`.

## Delete sequences you added

```
./gradlew :packing:tarnishAnimInjector -PcachePath=<cache> -PnewAnim=0 -PdeleteAnims=12000,12001
```

Every id in the list must exist in `seq.dat`, or the tool stops without changing anything. Success prints `ANIM DELETE OK removed=[...] remaining=... header=...`.

## Wire the animation to the weapon (Tarnish / OsRoyale)

A sequence in the cache plays nothing in combat by itself. Three places decide which animation an attack uses:

1. **`FightType.java`** — attack rows that name the animation. `server/tarnish-hooks.patch` adds four rows that all play `10685`:
   `DEMONWING_CHOP`, `DEMONWING_HACK`, `DEMONWING_SMASH`, `DEMONWING_BLOCK`.
2. **`WeaponInterface.java`** — a weapon interface that lists those attack rows: `DEMONWING_AXE`. (The stock `GREATAXE` interface uses the old 2062 / 2066 animations.)
3. **The item definition** — set `"weapon-interface":"DEMONWING_AXE"` on the axe row in `game-server/data/def/item/item_definitions.json`. The client item record (Stage 2) does not carry this; the server row does.

For your own swing: change `10685` in the four `FightType` rows of `server/tarnish-hooks.patch` to your new animation id (or add your own rows / interface), then apply the patch with `git apply <tool>/server/tarnish-hooks.patch` from your server repo root, or make the same edits by hand. Rebuild and restart the game server.

## Notes

- Animations are client-side data. The game server only picks the animation id through the fight types. A cache-only animation change needs a file server + client restart, not a game server rebuild (the game server needs a rebuild only when you change Java or JSON).
- Keep a cache backup before replacing or deleting sequences.

## Next

[Stage 4 — Effects and server code](04-effects-and-server-code.md) · [Troubleshooting](05-troubleshooting.md)
