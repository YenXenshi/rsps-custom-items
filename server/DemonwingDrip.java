package com.osroyale.game.service;

import com.osroyale.game.Graphic;
import com.osroyale.game.world.World;
import com.osroyale.game.world.entity.mob.Direction;
import com.osroyale.game.world.entity.mob.player.Player;
import com.osroyale.game.world.items.Item;
import com.osroyale.game.world.items.containers.equipment.Equipment;
import com.osroyale.game.world.position.Position;

/**
 * Animated blood dripping from the Demonwing greataxe (item 28791).
 *
 * <p>While the axe is wielded and the player stands idle (not moving, not in
 * combat) a drop falls from the wing to the floor on the tile in front of the
 * player (world graphic {@link #DROP_GRAPHIC}) and splashes into a spreading
 * puddle (world graphic {@link #SPLAT_GRAPHIC}) one tick later. Both graphics
 * are custom cache spotanims (models 60010/60011, seqs 10680/10681,
 * framebases/frame groups 3990/3991).</p>
 */
public final class DemonwingDrip {

    /** The Demonwing greataxe item id. */
    public static final int DEMONWING_GREATAXE = 28791;

    /** World graphic: blood drop falling from the wing to the ground. */
    public static final int DROP_GRAPHIC = 5000;

    /** World graphic: blood puddle spreading on the ground where the drop lands. */
    public static final int SPLAT_GRAPHIC = 5001;

    /** A drop falls every this many game ticks (~2.4 s). */
    private static final int DROP_INTERVAL = 4;

    /** Ticks between the falling drop and the puddle splash it leaves. */
    private static final int SPLAT_DELAY = 1;

    private DemonwingDrip() {
    }

    /**
     * Called from {@link Player#sequence()} every game tick.
     */
    public static void tick(Player player) {
        final Item weapon = player.equipment.get(Equipment.WEAPON_SLOT);
        if (weapon == null || weapon.getId() != DEMONWING_GREATAXE || player.isDead()) {
            player.demonwingDripTicks = 0;
            return;
        }

        // Only drip while standing still and out of combat (no blood while swinging or walking).
        if (player.movement.isMoving() || player.getCombat().inCombat()) {
            player.demonwingDripTicks = DROP_INTERVAL - 1;
            return;
        }

        if (++player.demonwingDripTicks < DROP_INTERVAL) {
            return;
        }
        player.demonwingDripTicks = 0;

        // The wing hangs in front of the player, so the blood lands on the tile in front, not under the heels.
        final Direction facing = player.facingDirection;
        final Position dropPosition = player.getPosition().transform(facing.getDirectionX(), facing.getDirectionY());
        final int instance = player.instance;

        World.sendGraphic(new Graphic(DROP_GRAPHIC, 0, 0), dropPosition, instance);
        World.schedule(SPLAT_DELAY, () -> World.sendGraphic(new Graphic(SPLAT_GRAPHIC, 0, 0), dropPosition, instance));
    }
}
