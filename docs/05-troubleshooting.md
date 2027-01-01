# Troubleshooting, restart checklist and undo

## Restart checklist (after cache changes)

1. Stop the client. Stop the SwiftFUP file server.
2. Make the cache changes (injectors).
3. Start the file server again. **SwiftFUP loads the cache into RAM once at startup** — a running file server never sees cache edits. Wait until it is ready.
4. Restart the game server if you changed Java or the JSON definitions (rebuild first if Java changed).
5. Start the client. It downloads the new cache from the file server. Tarnish keeps its downloaded copy in `%USERPROFILE%\.tarnish\cache`; if the client still shows old data after a restart, close the client and delete that folder so it downloads fresh.
6. Check processes: exactly **one** game server and **one** file server. Kill old copies before starting new ones — two copies writing the same player saves can corrupt them.

## Errors from the model injector (`tarnishModelInjector`)

| What you see | Why | Fix |
| --- | --- | --- |
| `Cache directory does not exist: ...` | `<cache>` is not replaced, or points at the wrong folder. | Use the full path of the cache folder (the one with `main_file_cache.dat`). |
| `Item id N is not above the existing highest item id H` | New items can only be appended above the current highest id. | Pick an item id above `H`. |
| `Inventory model id already exists: N` / `Wield model id already exists: N` | That model id is taken. | Pick free model ids. To change a model you already injected, use `tarnishModelReplace` instead. |
| `Inventory and wield model ids must differ` | Both models got the same id. | Use two ids: inventory model for `_drop.dat`, wield model for `.dat`. |
| `Item name must be CP1252-compatible` | The name has characters the cache cannot store (emoji, symbols). | Use plain letters, numbers, spaces. |
| `Inventory model does not exist: ...` / `Wield model does not exist: ...` | Wrong file path, or Stage 1 did not produce the file. | Check the path. The injector takes the `_drop.dat` as inventory and `.dat` as wield. |
| `Inventory model is empty` / `Wield model is empty` | The export wrote a 0-byte file. | Re-export from Blender. |
| `Cache is missing obj.dat` | Wrong cache folder, or not a 317-format cache. | Point `<cache>` at your 317 cache. |
| `model ... verification failed` / `obj.dat verification failed` | Something else wrote the cache at the same time, or the file server is running and holding files. | Stop the file server and the client, run the injector again. Restore the cache backup if needed. |

## Errors from the model replace tool (`tarnishModelReplace`)

| What you see | Why | Fix |
| --- | --- | --- |
| `Model id does not exist in the cache: N` | Replace only overwrites a model that is already there. | Check the model id (use `tarnishItemDump` on the item), or use `tarnishModelInjector` for a new model. |
| `Model file does not exist: ...` | Wrong path to the `.dat`. | Fix the path. |

## Errors from the dump tool (`tarnishItemDump`)

| What you see | Why | Fix |
| --- | --- | --- |
| `itemId N out of range 0..H` | The item id is above the highest id in the cache — nothing was injected there yet, or you dumped the wrong cache copy. | Check the id, or dump the cache the file server serves. |
| Record prints but model lines say `exists=false bytes=0` | The item record is there but the model files are not. | Re-inject the models or fix the model ids. |

## Errors from the animation injector (`tarnishAnimInjector`)

| What you see | Fix |
| --- | --- |
| `Spec file does not exist: ...` | `<tool>` is not replaced or points at the wrong folder. Use the full path of the tool folder. |
| `Bad spec line: ...` | A line must be `<delay> <frameBaseId> <primaryFrameId>` (3 numbers). Fix the line. |
| `Spec has no frames` | Every line had delay `0` or was a comment. Add at least one frame with a positive delay. |
| `delays size X != frames Y` | Clone mode needs one delay per base frame. Add or remove delays until the count matches `Y`. |
| `base anim N not found` | That animation id is not in your `seq.dat`. Use an id from your cache. |
| `delete failed: not every id ... exists` | One of the ids to delete is not in `seq.dat`. Check the list. Every id must exist. |
| `NOTE seq N already exists; replacing it` | That id was used; the tool replaced it. To keep the old one, pick a free id. |

## Errors from the graphics injector (`tarnishGfxInjector`)

| What you see | Fix |
| --- | --- |
| `Drop model does not exist: ...` / `Splat model does not exist: ...` | Run `python tools/unpack_gfx.py` in the tool folder (Step 2 of Stage 4), or fix `<tool>`. |
| `NOTE ... already exists; replacing it` | The id is used and was replaced. Change the constants in `TarnishGfxInjector.kt` if you need to keep the old entry. |
| `missing seq.dat` / `missing spotanim.dat` / `missing framebases.dat` | Wrong cache folder, or not a 317-format cache. |

## Python unpack (`tools/unpack_gfx.py`)

| What you see | Fix |
| --- | --- |
| `can't open file ... tools/unpack_gfx.py` | You ran the command from the SwiftFUP folder. `cd` into the tool folder, or run `python <tool>/tools/unpack_gfx.py`. The script finds its files by itself. |

## Gradle and Java

| What you see | Fix |
| --- | --- |
| Gradle says Java 25 is required | Stock SwiftFUP asks for JDK 25 in three modules. Set `jvmToolchain(25)` to `jvmToolchain(21)` in `common/build.gradle.kts`, `packing/build.gradle.kts` and `server/build.gradle.kts` in your SwiftFUP folder, and make sure JDK 21 is your Java. The `client` module uses JDK 11; Gradle downloads it on the first run with internet. |
| Unknown task `tarnish...` | The `.kt` files or the tasks from `gradle/packing-tasks.kts` are not in SwiftFUP. Run `python install.py <SwiftFUP folder>` again from the tool folder. |

## In game: the item

| What you see | Why | Fix |
| --- | --- | --- |
| Item is blank, shows item 0's name, or the client crashes on the item | The client `ItemDefinition` offset loop skips the highest id (`i < highestFileId`). | Change it to `i <= highestFileId` in `game-client/src/main/java/com/osroyale/ItemDefinition.java`, rebuild the client. |
| Item has the right name but no icon | Inventory model missing or wrong id. | Run `tarnishItemDump` on the item; model lines must say `exists=true`. Re-inject or replace the model. |
| Item cannot be wielded | Server item row or equipment row missing, wrong `equipment-slot`, or `"weapon-interface"` names an interface that does not exist in `WeaponInterface.java`. | Add both JSON rows, use an existing interface (`SWORD` to start), rebuild + restart the server. |
| Item is invisible when wielded, or you hold nothing | Wield model missing, or the inventory/wield models were swapped. | Wield = `.dat`, inventory = `_drop.dat`. Check with `tarnishItemDump`. |
| Weapon floats beside the hand or sits at the wrong angle | Hand placement / weights came out wrong in the model. | Re-export with the `SWORD` preset and the hand anchor from Stage 1. |
| Inject prints OK but the game shows no change | File server or client was running, or the game uses a different cache copy. | Follow the restart checklist. Make sure the file server and the client use the cache you injected into. |

## In game: the animation

| What you see | Why | Fix |
| --- | --- | --- |
| The weapon still uses its old attack animation | The item is not using the interface that plays your animation, or the server was not rebuilt. | Do all of Stage 3: fight types + `WeaponInterface` entry, `"weapon-interface"` on the item row, rebuild, restart. |
| The swing plays but you see the old weapon, not the one you hold | A cloned sequence kept the base animation's weapon override. | Clone mode in `TarnishAnimInjector.kt` drops it for you; if you built the seq by other means, remove seq opcode 7. |
| Animation plays at the wrong speed | Delays are in client cycles (20 ms each). | Adjust the delays in the spec (or `-Pdelays`), inject again, restart file server + client. |

## In game: the blood drip

| What you see | Why | Fix |
| --- | --- | --- |
| Blood never drips | Wrong item id, server not rebuilt, or the player is moving / in combat. | Set `DEMONWING_GREATAXE` to your axe id, rebuild the game server, stand still out of combat. |
| Blood lands under the player or on the wrong tile | The facing changes in `Mob.java` and `Movement.java` are missing. | Apply the full patch, or make those two edits by hand. Rebuild the server. |
| Puddle blinks or vanishes too fast | Puddle hold is shorter than the drop interval. | Raise the hold in `SPLAT_DELAYS` or lower `DROP_INTERVAL`. See Stage 4, tuning. |
| Effect graphics do not show at all | Cache not restarted, or the spotanim/graphic ids in the server class do not match the cache. | Restart file server + client. Check `DROP_GRAPHIC` / `SPLAT_GRAPHIC` against the `GFX INJECT OK` line. |

## Undo everything

1. Restore the cache folder from your backup, then restart the file server + client. The item and model injectors are not reversible — a cache backup is the clean undo. (`tarnishAnimInjector -PdeleteAnims=<ids>` removes sequences you added.)
2. Remove your rows from `item_definitions.json` and `equipment_definitions.json`.
3. Revert the patched Java files (`git checkout` on `FightType.java`, `WeaponInterface.java`, `Mob.java`, `Movement.java`, `Player.java`) and delete `DemonwingDrip.java`.
4. Rebuild + restart the game server.
