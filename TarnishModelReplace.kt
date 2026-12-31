package org.jire.swiftfup.packing

import com.displee.cache.CacheLibrary
import java.io.File

object TarnishModelReplace {

    @JvmStatic
    fun main(args: Array<String>) {
        require(args.size == 3) { "Usage: <cache-dir> <model-id> <model-dat>" }
        val cachePath = File(args[0])
        val modelId = args[1].toInt()
        val modelFile = File(args[2])

        require(cachePath.isDirectory) { "Cache directory does not exist: ${cachePath.path}" }
        require(modelId in 0..65535) { "Model id must fit the 317 cache: $modelId" }
        require(modelFile.isFile) { "Model file does not exist: ${modelFile.path}" }

        val modelBytes = modelFile.readBytes()
        require(modelBytes.isNotEmpty()) { "Model file is empty: ${modelFile.path}" }

        val cache = CacheLibrary.create(cachePath.path)
        try {
            require(cache.data(1, modelId) != null) { "Model id does not exist in the cache: $modelId" }

            cache.put(1, modelId, modelBytes)
            cache.index(1)!!.update()
            cache.update()

            require(cache.data(1, modelId)?.contentEquals(modelBytes) == true) {
                "Model verification failed for $modelId"
            }
            println("REPLACE OK model=$modelId bytes=${modelBytes.size}")
        } finally {
            cache.close()
        }
    }
}
