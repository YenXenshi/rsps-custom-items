# Stage 2 — Put the item and its models into the cache

**You finish with:** a real item record in the cache (`obj.dat` / `obj.idx`), its two models in the cache, and matching server rows. The game shows the name, the inventory icon and the wielded model.

## What the injector writes

`TarnishModelInjector.kt` (Gradle task `tarnishModelInjector`) does five things in one run:

1. Stores your inventory model `.dat` in cache index 1 under `<inventoryModelId>`.
2. Stores your wield model `.dat` in cache index 1 under `<wieldModelId>`.
3. Appends a new item record to `obj.dat`: name, inventory model, male + female wield model, zoom and rotation, Take / Wield / Drop actions, weight.
4. Extends `obj.idx` so the new item id is the highest item id.
5. Re-reads the cache and fails loudly if a write did not land.

## Rules the injector enforces

- Item id must be **above** the current highest item id.
- Both model ids must be **free** (not already in the cache) and **different** from each other.
- Item name must be CP1252 (plain letters and numbers — no emoji).

Run the dump tool first to see the current highest id:

```
./gradlew :packing:tarnishItemDump -PcachePath=<cache> -PitemId=0
```

The first line it prints is `existingHighest=<number>`. (The injector's error message also tells you the highest id if you pick one that is too low.)

## Run it

Run from the **SwiftFUP folder**:

```
./gradlew :packing:tarnishModelInjector -PcachePath=<cache> -PitemId=29000 -PitemName="My Sword" -PinventoryModelId=60020 -PinventoryDat=<path>/my_item_drop.dat -PwieldModelId=60021 -PwieldDat=<path>/my_item.dat -Pweight=200
```

Look for a line that starts with:

```
INJECT OK item=29000 inventoryModel=60020 wieldModel=60021 itemBytes=...
```

Gradle prints `BUILD SUCCESSFUL` after it.

- `-PinventoryDat` is the **`_drop.dat`** file; `-PwieldDat` is the **`.dat`** file. Do not swap them: the wield model is the one that shows in the hand.
- `-Pweight` is in 1/100 units: the test sword used `200`, and its server row says `"weight":2.0`.
- **The axe test used:** item `28791`, inventory `60003` (`demonwing_axe_drop.dat`), wield `60002` (`demonwing_axe.dat`).
- **The sword test used:** item `28790`, inventory `60001`, wield `60000`.
- If a model id is already taken: pick another free id. If you only want to replace the geometry of a model you already injected, use `tarnishModelReplace` (below).

## Add the server definitions

The game server does **not** read the cache item record. Add two rows to the server's JSON data (on Tarnish, under `game-server/data/def/`):

`game-server/data/def/item/item_definitions.json`:

```json
{"id":29000,"name":"My Sword","weight":2.0,"equipment-slot":"WEAPON","weapon-interface":"SWORD","attack-slash":40,"bonus-strength":40}
```

`game-server/data/def/equipment/equipment_definitions.json`:

```json
{"id":29000,"type":"WEAPON","name":"My Sword","requirements":[],"bonuses":[0,40,0,0,0,0,0,0,0,0,40,0,0,0]}
```

Those are the exact rows the test sword script added (a minimal weapon). Add more fields when you need them — `two-handed`, `stand-animation`, `walk-animation`, `run-animation`, `low-alch`, `high-alch`, `base-value`, and the rest of the attack / defence bonuses:

```json
{"id":28791,"name":"Demonwing greataxe","two-handed":true,"low-alch":0,"high-alch":0,"base-value":225000,"weight":30.0,"stand-animation":9460,"walk-animation":9461,"run-animation":9459,"equipment-slot":"WEAPON","weapon-interface":"DEMONWING_AXE","attack-stab":-4,"attack-slash":98,"attack-crush":65,"attack-magic":-4,"defence-ranged":-1,"bonus-strength":100}
```

- `"weapon-interface"` must be an enum name that exists in the server's `WeaponInterface.java` (`SWORD`, `GREATAXE`, `DEMONWING_AXE`, ...). `SWORD` gives the standard sword attack styles. Stage 3 shows how to add your own interface.
- `bonuses` is a 14-number array; copy the layout from a weapon row near yours.
- Put the rows inside the JSON array (watch the commas). Rebuild and restart the game server.

## The client bug you must fix first (once)

Stock Tarnish's client reads the `obj.idx` offset table with:

```java
for (int i = 0; i < highestFileId; i++) {
```

That loop skips the **highest** item id — the one you just added — so the client reads the wrong offset and shows item 0's bytes (blank or garbage item). Fix `game-client/src/main/java/com/osroyale/ItemDefinition.java`:

```java
for (int i = 0; i <= highestFileId; i++) {
```

Rebuild the client (`gradlew :game-client:shadowJar`). If your copy already has `<=`, skip this fix. The axe (item 28791, the highest id) only displays right in game with this fix in place. Other definition loaders in the same codebase do it correctly (`ObjectDefinition`); check any loader you touch against a sibling.

## Restart order and test

1. Stop the client. Stop the SwiftFUP file server.
2. Run the injector.
3. Start the file server again. **SwiftFUP loads the cache into RAM once at startup** — a running file server never sees cache edits. Wait until it is ready.
4. Restart the game server (or rebuild it first if you changed Java or the JSON).
5. Start the client. It downloads the new cache from the file server. Tarnish keeps its downloaded copy in `%USERPROFILE%\.tarnish\cache`.
6. Give yourself the item with your admin spawn command. Check the inventory icon and name, wield it, attack a dummy.

## Verify without the game

Read the record back from the cache in a fresh process:

```
./gradlew :packing:tarnishItemDump -PcachePath=<cache> -PitemId=28791
```

Real output for the test axe:

```
existingHighest=28791
item=28791 size=64 offset=1199364
opcode=1 inventoryModel=60003
opcode=2 name=Demonwing greataxe
opcode=4 modelZoom=1200
opcode=5 modelRotationY=512
opcode=6 modelRotationX=0
opcode=23 maleWield=60002
opcode=25 femaleWield=60002
opcode=30 groundAction=Take
opcode=36 itemAction=Wield
opcode=39 itemAction=Drop
model 60003 exists=true bytes=16591
model 60002 exists=true bytes=19596
```

- `Wield` is opcode **36** (not 35). Without it the item cannot be equipped.
- The last lines prove both model files are really in the cache and give their sizes.
- To check the client's downloaded copy, run the same command with `-PcachePath=C:/Users/<you>/.tarnish/cache`.

## Update the model after you see it in game

When you re-export `.dat` from Blender, overwrite the model in place (the model id must already exist):

```
./gradlew :packing:tarnishModelReplace -PcachePath=<cache> -PmodelId=60002 -PmodelDat=<path>/my_item.dat
```

Look for `REPLACE OK model=60002 bytes=...`. Restart the file server and the client.

Why you need this: `tarnishModelInjector` always requires a **new, higher** item id, so it cannot edit an item that already exists. `tarnishModelReplace` is how you iterate on the model of an item you already injected. If you change the item's stats or actions, edit the record or make a new item id.

## Next

[Stage 3 — Animation](03-animation.md) · [Stage 4 — Effects and server code](04-effects-and-server-code.md) · [Troubleshooting](05-troubleshooting.md)
