package org.jire.swiftfup.packing

import com.displee.cache.CacheLibrary
import java.io.ByteArrayOutputStream
import java.io.DataOutputStream
import java.io.File

/**
 * Writes a new animation sequence into seq.dat (index 0, archive 2).
 *
 * Two modes:
 *  1. Clone: clones <baseAnimId> and changes delays / frameStep / loop / priority,
 *     removing the weapon override (opcode 7) so the equipped weapon is shown.
 *  2. Build: creates a sequence from an explicit frame list file. Each line:
 *         <delayTicks> <frameBaseId> <primaryFrameId>
 *     (use delay 0 for a line that only documents the frame; it is skipped).
 *
 * Usage clone: <cache-dir> <newAnimId> - <baseAnimId> <delays|-> <step> <loop> <priority>
 * Usage build: <cache-dir> <newAnimId> <specFile> - - <step> <loop> <priority>
 * Usage delete: <cache-dir> 0 - - - 0 0 0 <id,id,...>   (removes seq entries, header = max remaining id)
 */
object TarnishAnimInjector {

    private class Entry(val id: Int, val data: ByteArray)

    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 8 || args.size == 9) {
            "Usage: <cache-dir> <newAnimId> <specFile|-> <baseAnimId|-> <delays|-> <step> <loop> <priority> [deleteIds]"
        }
        val cachePath = File(args[0])
        val newAnim = args[1].toInt()
        val specPath = args[2]
        val baseAnim = args[3].toIntOrNull()
        val delays = if (args[4] == "-") null else args[4].split(',').map { it.trim().toInt() }.toIntArray()
        val step = args[5].toInt()
        val loop = args[6].toInt()
        val priority = args[7].toInt()
        require(cachePath.isDirectory) { "Cache directory does not exist: ${cachePath.path}" }

        val cache = CacheLibrary.create(cachePath.path)
        try {
            val existingSeq = cache.data(0, 2, "seq.dat") ?: error("missing seq.dat")
            val header = readU16(existingSeq, 0)
            val seqs = parseEntries(existingSeq)

            val deleteIds = if (args.size == 9 && args[8] != "-") args[8].split(',').map { it.trim().toInt() } else emptyList()
            if (deleteIds.isNotEmpty()) {
                val before = seqs.size
                seqs.removeAll { it.id in deleteIds }
                require(seqs.size == before - deleteIds.size) { "delete failed: not every id in $deleteIds exists" }
                val newHeader = seqs.maxOf { it.id }
                cache.put(0, 2, "seq.dat", writeEntries(newHeader, seqs))
                cache.index(0)!!.update()
                cache.update()
                val after = parseEntries(cache.data(0, 2, "seq.dat")!!)
                require(after.none { it.id in deleteIds }) { "verify failed: deleted ids still present" }
                println("ANIM DELETE OK removed=$deleteIds remaining=${after.size} header=$newHeader")
                return
            }

            if (seqs.any { it.id == newAnim }) println("NOTE seq $newAnim already exists; replacing it")

            val rebuilt: ByteArray
            val note: String
            if (specPath != "-") {
                val spec = File(specPath)
                require(spec.isFile) { "Spec file does not exist: ${spec.path}" }
                val rows = ArrayList<Triple<Int, Int, Int>>() // delay, base, frame
                for (raw in spec.readLines()) {
                    val line = raw.substringBefore('#').trim()
                    if (line.isEmpty()) continue
                    val p = line.split(Regex("\\s+"))
                    require(p.size == 3) { "Bad spec line: $raw" }
                    val delay = p[0].toInt()
                    if (delay <= 0) continue
                    rows.add(Triple(delay, p[1].toInt(), p[2].toInt()))
                }
                require(rows.isNotEmpty()) { "Spec has no frames" }
                rebuilt = buildSeq(rows.map { it.first }.toIntArray(), rows.map { it.second }.toIntArray(),
                    rows.map { it.third }.toIntArray(), step, loop, priority)
                note = "built frames=${rows.size} totalTicks=${rows.sumOf { it.first }}"
            } else {
                require(baseAnim != null) { "baseAnimId required in clone mode" }
                val base = seqs.firstOrNull { it.id == baseAnim } ?: error("base anim $baseAnim not found")
                rebuilt = rebuildClone(base.data, delays, step, loop, priority)
                note = "cloned base=$baseAnim delays=${delays?.joinToString(",") ?: "base"}"
            }
            upsert(seqs, newAnim, rebuilt)
            val newHeader = maxOf(header, newAnim)
            cache.put(0, 2, "seq.dat", writeEntries(newHeader, seqs))

            cache.index(0)!!.update()
            cache.update()

            // verify
            val after = parseEntries(cache.data(0, 2, "seq.dat")!!)
            val written = after.firstOrNull { it.id == newAnim } ?: error("verify failed: seq $newAnim missing")
            require(written.data.contentEquals(rebuilt)) { "verify failed: stored bytes differ" }
            println("ANIM INJECT OK new=$newAnim $note step=$step loop=$loop priority=$priority " +
                "len=${rebuilt.size} header=$newHeader")
        } finally {
            cache.close()
        }
    }

    /** New sequence: opcode 1 frames/delays/base ids, 2 step, 5 priority, 8 loop count, 0 end. */
    private fun buildSeq(delays: IntArray, bases: IntArray, frames: IntArray, step: Int, loop: Int, priority: Int): ByteArray {
        val out = ByteArrayOutputStream()
        val o = DataOutputStream(out)
        o.writeByte(1)
        o.writeShort(frames.size)
        for (d in delays) o.writeShort(d)
        for (f in frames) o.writeShort(f)
        for (b in bases) o.writeShort(b)
        o.writeByte(2); o.writeShort(step)
        o.writeByte(5); o.writeByte(priority)
        o.writeByte(8); o.writeByte(loop)
        o.writeByte(0)
        o.flush()
        return out.toByteArray()
    }

    /** Copies the base sequence opcodes, changing opcodes 1 (delays), 2 (step), 5 (priority), 7 (drop), 8 (loop). */
    private fun rebuildClone(src: ByteArray, newDelays: IntArray?, newStep: Int, newLoop: Int, newPriority: Int): ByteArray {
        val out = ByteArrayOutputStream()
        val o = DataOutputStream(out)
        var pos = 0
        var sawStep = false
        var sawPrio = false
        var sawLoop = false
        var frameCount = -1
        while (pos < src.size) {
            val op = src[pos++].toInt() and 0xFF
            if (op == 0) break
            val start = pos
            when (op) {
                1 -> {
                    frameCount = readU16(src, pos)
                    pos += 2 + frameCount * 6
                }
                2 -> { pos += 2; sawStep = true }
                3 -> { pos += 1 + (src[pos].toInt() and 0xFF) }
                4 -> {}
                5 -> { pos += 1; sawPrio = true }
                6 -> pos += 2
                7 -> pos += 2
                8 -> { pos += 1; sawLoop = true }
                9, 10, 11 -> pos += 1
                12 -> { val n = src[pos].toInt() and 0xFF; pos += 1 + n * 4 }
                13 -> { val n = src[pos].toInt() and 0xFF; pos += 1 + n * 3 }
                14 -> pos += 4
                15 -> { val n = readU16(src, pos); pos += 2 + n * 5 }
                16 -> pos += 4
                17 -> { val n = src[pos].toInt() and 0xFF; pos += 1 + n }
                else -> error("unknown seq opcode $op")
            }
            when (op) {
                1 -> {
                    require(newDelays == null || newDelays.size == frameCount) { "delays size ${newDelays?.size} != frames $frameCount" }
                    val count = readU16(src, start)
                    o.writeByte(1)
                    o.writeShort(count)
                    for (i in 0 until count) {
                        val d = newDelays?.get(i) ?: readU16(src, start + 2 + i * 2)
                        o.writeShort(d)
                    }
                    // primary frame ids + frame base ids, unchanged
                    o.write(src, start + 2 + count * 2, count * 4)
                }
                2 -> { o.writeByte(2); o.writeShort(newStep) }
                5 -> { o.writeByte(5); o.writeByte(newPriority) }
                7 -> { /* drop weapon override: use the equipped weapon model */ }
                8 -> { o.writeByte(8); o.writeByte(newLoop) }
                else -> { o.write(src, start - 1, pos - start + 1) }
            }
        }
        if (!sawStep) { o.writeByte(2); o.writeShort(newStep) }
        if (!sawPrio) { o.writeByte(5); o.writeByte(newPriority) }
        if (!sawLoop) { o.writeByte(8); o.writeByte(newLoop) }
        o.writeByte(0)
        o.flush()
        return out.toByteArray()
    }

    private fun readU16(data: ByteArray, offset: Int): Int =
        ((data[offset].toInt() and 0xFF) shl 8) or (data[offset + 1].toInt() and 0xFF)

    private fun parseEntries(data: ByteArray): ArrayList<Entry> {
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

    private fun writeEntries(header: Int, entries: List<Entry>): ByteArray {
        val out = ByteArrayOutputStream()
        val d = DataOutputStream(out)
        d.writeShort(header)
        for (e in entries) {
            d.writeShort(e.id)
            d.writeShort(e.data.size)
            d.write(e.data)
        }
        d.flush()
        return out.toByteArray()
    }

    private fun upsert(list: ArrayList<Entry>, id: Int, data: ByteArray) {
        val existing = list.indexOfFirst { it.id == id }
        if (existing >= 0) list[existing] = Entry(id, data) else list.add(Entry(id, data))
    }
}
