package org.jire.swiftfup.packing

import com.displee.cache.CacheLibrary

object TarnishItemDump {

    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 2) { "Usage: <cache-dir> <item-id>" }
        val cachePath = args[0]
        val itemId = args[1].toInt()

        val cache = CacheLibrary.create(cachePath)
        try {
            val itemData = cache.data(0, 2, "obj.dat") ?: error("missing obj.dat")
            val itemIndex = cache.data(0, 2, "obj.idx") ?: error("missing obj.idx")

            val highest = ((itemIndex[0].toInt() and 0xFF) shl 8) or (itemIndex[1].toInt() and 0xFF)
            println("existingHighest=$highest")

            require(itemId in 0..highest) { "itemId $itemId out of range 0..$highest" }

            var offset = 0
            var idxPos = 2
            var size = 0
            for (id in 0..itemId) {
                size = ((itemIndex[idxPos].toInt() and 0xFF) shl 8) or (itemIndex[idxPos + 1].toInt() and 0xFF)
                idxPos += 2
                if (id == itemId) break
                offset += size
            }

            println("item=$itemId size=$size offset=$offset")
            if (size == 0) return

            val record = itemData.copyOfRange(offset, offset + size)
            val r = Reader(record)
            val models = mutableListOf<Int>()
            while (r.pos < record.size) {
                val opcode = r.u8()
                if (opcode == 0) break
                when (opcode) {
                    1 -> { val v = r.u16(); models += v; println("opcode=1 inventoryModel=$v") }
                    2 -> println("opcode=2 name=${r.cstr()}")
                    3 -> println("opcode=3 examine=${r.cstr()}")
                    4 -> println("opcode=4 modelZoom=${r.u16()}")
                    5 -> println("opcode=5 modelRotationY=${r.u16()}")
                    6 -> println("opcode=6 modelRotationX=${r.u16()}")
                    7 -> println("opcode=7 modelOffset1=${r.i16()}")
                    8 -> println("opcode=8 modelOffset2=${r.i16()}")
                    9 -> r.cstr()
                    10 -> r.u16()
                    11 -> println("opcode=11 stackable=true")
                    12 -> println("opcode=12 value=${r.u32()}")
                    13, 14, 27, 42 -> r.i8()
                    16 -> println("opcode=16 members=true")
                    23 -> { val v = r.u16(); r.i8(); models += v; println("opcode=23 maleWield=$v") }
                    24 -> { val v = r.u16(); models += v; println("opcode=24 maleWield2=$v") }
                    25 -> { val v = r.u16(); r.i8(); models += v; println("opcode=25 femaleWield=$v") }
                    26 -> { val v = r.u16(); models += v; println("opcode=26 femaleWield2=$v") }
                    in 30..34 -> println("opcode=$opcode groundAction=${r.cstr()}")
                    in 35..39 -> println("opcode=$opcode itemAction=${r.cstr()}")
                    40, 41 -> { val n = r.u8(); repeat(n) { r.u16(); r.u16() } }
                    65 -> {}
                    75 -> r.u16()
                    78, 79, 90, 91, 92, 93, 94, 95, 97, 98, 110, 111, 112, 139, 140, 148, 149 -> r.u16()
                    in 100..109 -> { r.u16(); r.u16() }
                    113, 114 -> r.i8()
                    115 -> r.u8()
                    249 -> {
                        val n = r.u8()
                        repeat(n) {
                            val isString = r.u8() == 1
                            r.u24()
                            if (isString) r.cstr() else r.u32()
                        }
                    }
                    else -> { println("opcode=$opcode (not decoded, stopping)"); r.pos = record.size }
                }
            }

            for (modelId in models.distinct()) {
                val bytes = cache.data(1, modelId)
                println("model $modelId exists=${bytes != null} bytes=${bytes?.size ?: 0}")
            }
        } finally {
            cache.close()
        }
    }

    private class Reader(val b: ByteArray) {
        var pos = 0
        fun u8(): Int = b[pos++].toInt() and 0xFF
        fun i8(): Int = b[pos++].toInt()
        fun u16(): Int = (u8() shl 8) or u8()
        fun i16(): Int { val v = u16(); return if (v > 32767) v - 0x10000 else v }
        fun u24(): Int = (u8() shl 16) or (u8() shl 8) or u8()
        fun u32(): Long = (u16().toLong() shl 16) or u16().toLong()
        fun cstr(): String {
            val start = pos
            while (pos < b.size && b[pos].toInt() != 0) pos++
            val s = String(b, start, pos - start, Charsets.ISO_8859_1)
            if (pos < b.size) pos++
            return s
        }
    }
}
