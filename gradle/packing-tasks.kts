// Paste at the end of SwiftFUP/packing/build.gradle.kts.

tasks.register<JavaExec>("tarnishModelInjector") {
    group = ApplicationPlugin.APPLICATION_GROUP
    classpath = sourceSets.main.get().runtimeClasspath
    mainClass.set("org.jire.swiftfup.packing.TarnishModelInjector")
    jvmArgs(*defaultJvmArgs)
    enableAssertions = true
    args(
        project.property("cachePath").toString(),
        project.property("itemId").toString(),
        project.property("itemName").toString(),
        project.property("inventoryModelId").toString(),
        project.property("inventoryDat").toString(),
        project.property("wieldModelId").toString(),
        project.property("wieldDat").toString(),
        project.property("weight").toString()
    )
}

tasks.register<JavaExec>("tarnishModelReplace") {
    group = ApplicationPlugin.APPLICATION_GROUP
    classpath = sourceSets.main.get().runtimeClasspath
    mainClass.set("org.jire.swiftfup.packing.TarnishModelReplace")
    jvmArgs(*defaultJvmArgs)
    enableAssertions = true
    args(
        project.property("cachePath").toString(),
        project.property("modelId").toString(),
        project.property("modelDat").toString()
    )
}

tasks.register<JavaExec>("tarnishItemDump") {
    group = ApplicationPlugin.APPLICATION_GROUP
    classpath = sourceSets.main.get().runtimeClasspath
    mainClass.set("org.jire.swiftfup.packing.TarnishItemDump")
    jvmArgs(*defaultJvmArgs)
    enableAssertions = true
    args(
        project.property("cachePath").toString(),
        project.property("itemId").toString()
    )
}

tasks.register<JavaExec>("tarnishGfxInjector") {
    group = ApplicationPlugin.APPLICATION_GROUP
    classpath = sourceSets.main.get().runtimeClasspath
    mainClass.set("org.jire.swiftfup.packing.TarnishGfxInjector")
    jvmArgs(*defaultJvmArgs)
    enableAssertions = true
    args(
        project.property("cachePath").toString(),
        project.property("dropDat").toString(),
        project.property("splatDat").toString()
    )
}

tasks.register<JavaExec>("tarnishAnimInjector") {
    group = ApplicationPlugin.APPLICATION_GROUP
    classpath = sourceSets.main.get().runtimeClasspath
    mainClass.set("org.jire.swiftfup.packing.TarnishAnimInjector")
    jvmArgs(*defaultJvmArgs)
    enableAssertions = true
    args(
        project.property("cachePath").toString(),
        project.property("newAnim").toString(),
        project.findProperty("specFile")?.toString() ?: "-",
        project.findProperty("baseAnim")?.toString() ?: "-",
        project.findProperty("delays")?.toString() ?: "-",
        project.findProperty("step")?.toString() ?: "0",
        project.findProperty("loop")?.toString() ?: "0",
        project.findProperty("priority")?.toString() ?: "6",
        project.findProperty("deleteAnims")?.toString() ?: "-"
    )
}
