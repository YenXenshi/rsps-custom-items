package org.jire.swiftfup.packing

import com.displee.cache.CacheLibrary
import java.io.ByteArrayOutputStream
import java.io.DataOutputStream
import java.io.File

/**
 * Injects the Demonwing blood-drip world graphics (spotanims) into a Tarnish cache.
 *
 *  - models 60010 (blood drop) + 60011 (ground splat)            -> index 1
 *  - framebases 3990 (move skin 1) + 3991 (scale skin 1)         -> index 0,2 "framebases.dat"
 *  - frame groups 3990 (4 drop frames) + 3991 (8 splat frames)   -> index 2 (frames)
 *  - seqs 10680 (drop fall) + 10681 (splat spread, then hold)    -> index 0,2 "seq.dat"
 *  - spotanims 5000 (drop) + 5001 (splat)                        -> index 0,2 "spotanim.dat"
 *
 * Frame layout (see the game client's NormalFrame / FrameBase):
 *   frame  = [baseId:u16][length:u8][attr:u8 * length][shortSmart values...]
 *   base   = [length:u8][types:u8 * length][mapCount:u8 * length][labels:u8 * ...]
 *   attr bits: 1 = x stored, 2 = y stored, 4 = z stored; type 3 (scale) defaults to 128.
 *   A zero attr on the type-0 "pivot" entry makes the client insert the pivot automatically
 *   before the following non-zero entry, so frame attrs are just [0, bits] for the moving entry.
 *
 * Usage: <cache-dir> <drop-dat> <splat-dat>
 */
object TarnishGfxInjector {

    const val DROP_MODEL = 60010
    const val SPLAT_MODEL = 60011
    const val DROP_BASE = 3990
    const val SPLAT_BASE = 3991
    const val DROP_GROUP = 3990
    const val SPLAT_GROUP = 3991
    const val DROP_SEQ = 10680
    const val SPLAT_SEQ = 10681
    const val DROP_GFX = 5000
    const val SPLAT_GFX = 5001

    // Drop starts high above the ground and falls to y = 0 (client y is negative-up).
    private val DROP_OFFSETS = intArrayOf(-58, -36, -15, -1)
    // Client cycles (20 ms each) -> ~0.56 s total, so the drop is still visible when the
    // puddle arrives one server tick (0.6 s) after the drop graphic was sent.
    private val DROP_DELAYS = intArrayOf(7, 7, 7, 7)
    // Splat starts small, spreads out on the floor (scale in 1/128 units), then holds the full
    // puddle so it stays on the ground until the next drop lands (one drop every 4 server ticks
    // = 2.4 s). Extra frames repeat the full-size scale: the client stops a graphic when it
    // reaches its last frame, so the hold is spread over several frames before that one.
    private val SPLAT_SCALES = intArrayOf(52, 118, 150, 168, 168, 168, 168, 168)
    private val SPLAT_DELAYS = intArrayOf(4, 4, 5, 25, 25, 25, 25, 11)     // spread ~0.26 s, hold ~2.2 s

    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 3) { "Usage: <cache-dir> <drop-dat> <splat-dat>" }
        val cachePath = File(args[0])
        val dropFile = File(args[1])
        val splatFile = File(args[2])
        require(cachePath.isDirectory) { "Cache directory does not exist: ${cachePath.path}" }
        require(dropFile.isFile) { "Drop model does not exist: ${dropFile.path}" }
        require(splatFile.isFile) { "Splat model does not exist: ${splatFile.path}" }
        val dropModel = dropFile.readBytes()
        val splatModel = splatFile.readBytes()

        val cache = CacheLibrary.create(cachePath.path)
        try {
            val existingFramebases = cache.data(0, 2, "framebases.dat") ?: error("missing framebases.dat")
            val existingSeq = cache.data(0, 2, "seq.dat") ?: error("missing seq.dat")
            val existingGfx = cache.data(0, 2, "spotanim.dat") ?: error("missing spotanim.dat")
            val existingSeqHighest = readU16(existingSeq, 0)
            val existingGfxHighest = readU16(existingGfx, 0)

            // ---- 1. models
            cache.put(1, DROP_MODEL, dropModel)
            cache.put(1, SPLAT_MODEL, splatModel)

            // ---- 2. frame bases (pivot/translate for skin label 1, pivot/scale for skin label 1)
            val bases = parseEntries(existingFramebases, false)
            for (taken in listOf(DROP_BASE, SPLAT_BASE)) {
                if (bases.any { it.id == taken }) println("NOTE framebase $taken already exists; replacing it")
            }
            upsert(bases, DROP_BASE, frameBase(intArrayOf(0, 1), intArrayOf(1, 1), intArrayOf(1, 1)))
            upsert(bases, SPLAT_BASE, frameBase(intArrayOf(0, 3), intArrayOf(1, 1), intArrayOf(1, 1)))
            cache.put(0, 2, "framebases.dat", writeEntries(bases.size, bases, false))

            // ---- 3. frame groups (4 drop frames, 8 splat frames)
            for (taken in listOf(DROP_GROUP, SPLAT_GROUP)) {
                if (cache.data(2, taken) != null) println("NOTE frame group $taken already exists; replacing it")
            }
            val dropFrames = ArrayList<ByteArray>()
            for (dy in DROP_OFFSETS) dropFrames.add(frameBytes(DROP_BASE, intArrayOf(0, 2), intArrayOf(dy)))
            cache.put(2, DROP_GROUP, frameGroup(dropFrames))
            val splatFrames = ArrayList<ByteArray>()
            for (s in SPLAT_SCALES) splatFrames.add(frameBytes(SPLAT_BASE, intArrayOf(0, 7), intArrayOf(s, 128, s)))
            cache.put(2, SPLAT_GROUP, frameGroup(splatFrames))

            // ---- 4. sequences
            val seqs = parseEntries(existingSeq, false)
            upsert(seqs, DROP_SEQ, seq(intArrayOf(0, 1, 2, 3), DROP_DELAYS, DROP_GROUP))
            upsert(seqs, SPLAT_SEQ, seq(SPLAT_SCALES.indices.toList().toIntArray(), SPLAT_DELAYS, SPLAT_GROUP))
            val seqHighest = maxOf(existingSeqHighest, DROP_SEQ, SPLAT_SEQ)
            cache.put(0, 2, "seq.dat", writeEntries(seqHighest, seqs, false))

            // ---- 5. spotanims
            val gfx = parseEntries(existingGfx, true)
            for (taken in listOf(DROP_GFX, SPLAT_GFX)) {
                if (gfx.any { it.id == taken }) println("NOTE spotanim $taken already exists; replacing it")
            }
            for (taken in listOf(DROP_SEQ, SPLAT_SEQ)) {
                if (seqs.any { it.id == taken }) println("NOTE seq $taken already exists; replacing it")
            }
            upsert(gfx, DROP_GFX, spotAnim(DROP_MODEL, DROP_SEQ))
            upsert(gfx, SPLAT_GFX, spotAnim(SPLAT_MODEL, SPLAT_SEQ))
            val gfxHighest = maxOf(existingGfxHighest, DROP_GFX, SPLAT_GFX)
            cache.put(0, 2, "spotanim.dat", writeEntries(gfxHighest, gfx, true))

            cache.index(0)!!.update()
            cache.index(1)!!.update()
            cache.index(2)!!.update()
            cache.update()

            // ---- verify
            require(cache.data(1, DROP_MODEL)?.contentEquals(dropModel) == true) { "drop model verify failed" }
            require(cache.data(1, SPLAT_MODEL)?.contentEquals(splatModel) == true) { "splat model verify failed" }
            require(cache.data(2, DROP_GROUP) != null) { "drop frame group verify failed" }
            require(cache.data(2, SPLAT_GROUP) != null) { "splat frame group verify failed" }
            val seqAfter = parseEntries(cache.data(0, 2, "seq.dat")!!, false)
            val gfxAfter = parseEntries(cache.data(0, 2, "spotanim.dat")!!, true)
            require(seqAfter.any { it.id == DROP_SEQ } && seqAfter.any { it.id == SPLAT_SEQ }) { "seq verify failed" }
            require(gfxAfter.any { it.id == DROP_GFX } && gfxAfter.any { it.id == SPLAT_GFX }) { "spotanim verify failed" }
            println("GFX INJECT OK models=$DROP_MODEL/$SPLAT_MODEL bases=$DROP_BASE/$SPLAT_BASE " +
                "groups=$DROP_GROUP/$SPLAT_GROUP seqs=$DROP_SEQ/$SPLAT_SEQ gfx=$DROP_GFX/$SPLAT_GFX " +
                "seqHighest=$seqHighest gfxHighest=$gfxHighest")
        } finally {
            cache.close()
        }
    }

    // ------------------------------------------------------------------ byte helpers

    private class Entry(val id: Int, val data: ByteArray)

    private fun readU16(data: ByteArray, offset: Int): Int =
        ((data[offset].toInt() and 0xFF) shl 8) or (data[offset + 1].toInt() and 0xFF)

    /** Parses [header:u16] then [id:u16][size:u16][data] entries (optionally ending in 0xFFFF). */
    private fun parseEntries(data: ByteArray, terminatedByFFFF: Boolean): ArrayList<Entry> {
        val out = ArrayList<Entry>()
        var pos = 2
        while (pos + 4 <= data.size) {
            val id = readU16(data, pos)
            if (id == 0xFFFF) break
            val size = readU16(data, pos + 2)
            if (pos + 4 + size > data.size) break
            out.add(Entry(id, data.copyOfRange(pos + 4, pos + 4 + size)))
            pos += 4 + size
        }
        return out
    }

    private fun writeEntries(header: Int, entries: List<Entry>, terminatedByFFFF: Boolean): ByteArray {
        val out = ByteArrayOutputStream()
        val d = DataOutputStream(out)
        d.writeShort(header)
        for (e in entries) {
            d.writeShort(e.id)
            d.writeShort(e.data.size)
            d.write(e.data)
        }
        if (terminatedByFFFF) d.writeShort(0xFFFF)
        d.flush()
        return out.toByteArray()
    }

    private fun upsert(list: ArrayList<Entry>, id: Int, data: ByteArray) {
        val existing = list.indexOfFirst { it.id == id }
        if (existing >= 0) list[existing] = Entry(id, data) else list.add(Entry(id, data))
    }

    private fun frameBase(types: IntArray, mapCounts: IntArray, labels: IntArray): ByteArray {
        val out = ByteArrayOutputStream()
        out.write(types.size)
        types.forEach { out.write(it) }
        mapCounts.forEach { out.write(it) }
        labels.forEach { out.write(it) }
        return out.toByteArray()
    }

    private fun writeShortSmart(out: ByteArrayOutputStream, value: Int) {
        require(value in -16384..16383) { "shortSmart out of range: $value" }
        if (value in -64..63) {
            out.write(value + 64)
        } else {
            val v = value + 0xC000
            out.write((v shr 8) and 0xFF)
            out.write(v and 0xFF)
        }
    }

    /** [baseId:u16][length:u8][attr * length][shortSmart * set bits] */
    private fun frameBytes(baseId: Int, attrs: IntArray, values: IntArray): ByteArray {
        val out = ByteArrayOutputStream()
        out.write((baseId shr 8) and 0xFF); out.write(baseId and 0xFF)
        out.write(attrs.size)
        attrs.forEach { out.write(it) }
        values.forEach { writeShortSmart(out, it) }
        return out.toByteArray()
    }

    /** Frame group stream read by Frame.loadFrames: [highestFileId:u16] then [fileId:u16][size:u24][data]. */
    private fun frameGroup(frames: List<ByteArray>): ByteArray {
        val out = ByteArrayOutputStream()
        val d = DataOutputStream(out)
        d.writeShort(frames.size - 1)
        for ((fileId, frame) in frames.withIndex()) {
            d.writeShort(fileId)
            d.write((frame.size shr 16) and 0xFF)
            d.write((frame.size shr 8) and 0xFF)
            d.write(frame.size and 0xFF)
            d.write(frame)
        }
        d.flush()
        return out.toByteArray()
    }

    /** Sequence: opcode 1 = frame count, delays, primary frame file ids, frame group ids; 0 terminates. */
    private fun seq(primaryFileIds: IntArray, delays: IntArray, frameGroup: Int): ByteArray {
        require(primaryFileIds.size == delays.size)
        val out = ByteArrayOutputStream()
        val d = DataOutputStream(out)
        d.writeByte(1)
        d.writeShort(primaryFileIds.size)
        for (delay in delays) d.writeShort(delay)
        for (fileId in primaryFileIds) d.writeShort(fileId)
        for (unused in primaryFileIds) d.writeShort(frameGroup)
        d.writeByte(0)
        d.flush()
        return out.toByteArray()
    }

    /** Spotanim: opcode 1 = model id, 2 = sequence id; 0 terminates. */
    private fun spotAnim(modelId: Int, seqId: Int): ByteArray {
        val out = ByteArrayOutputStream()
        val d = DataOutputStream(out)
        d.writeByte(1); d.writeShort(modelId)
        d.writeByte(2); d.writeShort(seqId)
        d.writeByte(0)
        d.flush()
        return out.toByteArray()
    }
}
