package org.jire.swiftfup.packing

import com.displee.cache.CacheLibrary
import java.io.ByteArrayOutputStream
import java.io.DataOutputStream
import java.io.File

object TarnishModelInjector {

    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 8) {
            "Usage: <cache-dir> <item-id> <item-name> <inventory-model-id> <inventory-dat> <wield-model-id> <wield-dat> <weight>"
        }

        val cachePath = File(args[0])
        val itemId = args[1].toInt()
        val itemName = args[2]
        val inventoryModelId = args[3].toInt()
        val inventoryFile = File(args[4])
        val wieldModelId = args[5].toInt()
        val wieldFile = File(args[6])
        val weight = args[7].toInt()

        require(cachePath.isDirectory) { "Cache directory does not exist: ${cachePath.path}" }
        require(itemId in 0..65535) { "Item id must fit the 317 cache: $itemId" }
        require(inventoryModelId in 0..65535) { "Inventory model id must fit the 317 cache: $inventoryModelId" }
        require(wieldModelId in 0..65535) { "Wield model id must fit the 317 cache: $wieldModelId" }
        require(inventoryModelId != wieldModelId) { "Inventory and wield model ids must differ" }
        require(itemName.isNotEmpty() && itemName.all { it.code in 1..255 }) { "Item name must be CP1252-compatible" }
        require(inventoryFile.isFile) { "Inventory model does not exist: ${inventoryFile.path}" }
        require(wieldFile.isFile) { "Wield model does not exist: ${wieldFile.path}" }

        val inventoryModel = inventoryFile.readBytes()
        val wieldModel = wieldFile.readBytes()
        require(inventoryModel.isNotEmpty()) { "Inventory model is empty: ${inventoryFile.path}" }
        require(wieldModel.isNotEmpty()) { "Wield model is empty: ${wieldFile.path}" }

        val cache = CacheLibrary.create(cachePath.path)
        try {
            require(cache.data(1, inventoryModelId) == null) { "Inventory model id already exists: $inventoryModelId" }
            require(cache.data(1, wieldModelId) == null) { "Wield model id already exists: $wieldModelId" }

            val itemData = cache.data(0, 2, "obj.dat") ?: error("Cache is missing obj.dat")
            val itemIndex = cache.data(0, 2, "obj.idx") ?: error("Cache is missing obj.idx")
            val existingHighest = readUnsignedShort(itemIndex, 0)
            require(itemId > existingHighest) {
                "Item id $itemId is not above the existing highest item id $existingHighest"
            }

            val itemRecord = encodeItem(itemName, inventoryModelId, wieldModelId, weight)
            val newItemData = itemData + itemRecord
            val newItemIndex = encodeItemIndex(itemIndex, itemId, itemRecord.size)

            cache.put(1, inventoryModelId, inventoryModel)
            cache.put(1, wieldModelId, wieldModel)
            cache.put(0, 2, "obj.dat", newItemData)
            cache.put(0, 2, "obj.idx", newItemIndex)
            cache.index(1)!!.update()
            cache.index(0)!!.update()
            cache.update()

            require(cache.data(1, inventoryModelId)?.contentEquals(inventoryModel) == true) {
                "Inventory model verification failed"
            }
            require(cache.data(1, wieldModelId)?.contentEquals(wieldModel) == true) {
                "Wield model verification failed"
            }
            require(cache.data(0, 2, "obj.dat")?.size == newItemData.size) {
                "obj.dat verification failed"
            }
            println("INJECT OK item=$itemId inventoryModel=$inventoryModelId wieldModel=$wieldModelId itemBytes=${itemRecord.size}")
        } finally {
            cache.close()
        }
    }

    private fun encodeItem(name: String, inventoryModelId: Int, wieldModelId: Int, weight: Int): ByteArray {
        val output = ByteArrayOutputStream()
        val data = DataOutputStream(output)
        data.writeByte(1)
        data.writeShort(inventoryModelId)
        data.writeByte(2)
        data.write(name.toByteArray(Charsets.ISO_8859_1))
        data.writeByte(0)
        data.writeByte(4)
        data.writeShort(1200)
        data.writeByte(5)
        data.writeShort(512)
        data.writeByte(6)
        data.writeShort(0)
        data.writeByte(23)
        data.writeShort(wieldModelId)
        data.writeByte(0)
        data.writeByte(25)
        data.writeShort(wieldModelId)
        data.writeByte(0)
        data.writeByte(30)
        data.writeBytes("Take")
        data.writeByte(0)
        data.writeByte(36)
        data.writeBytes("Wield")
        data.writeByte(0)
        data.writeByte(39)
        data.writeBytes("Drop")
        data.writeByte(0)
        data.writeByte(65)
        data.writeByte(75)
        data.writeShort(weight)
        data.writeByte(0)
        data.flush()
        return output.toByteArray()
    }

    private fun encodeItemIndex(existing: ByteArray, itemId: Int, itemLength: Int): ByteArray {
        val existingHighest = readUnsignedShort(existing, 0)
        val output = ByteArrayOutputStream()
        val data = DataOutputStream(output)
        data.writeShort(itemId)
        var offset = 2
        for (id in 0..existingHighest) {
            data.writeShort(readUnsignedShort(existing, offset))
            offset += 2
        }
        repeat(itemId - existingHighest - 1) {
            data.writeShort(0)
        }
        data.writeShort(itemLength)
        data.writeShort(65535)
        data.flush()
        return output.toByteArray()
    }

    private fun readUnsignedShort(data: ByteArray, offset: Int): Int {
        require(offset + 1 < data.size) { "Invalid obj.idx at offset $offset" }
        return ((data[offset].toInt() and 0xFF) shl 8) or (data[offset + 1].toInt() and 0xFF)
    }
}