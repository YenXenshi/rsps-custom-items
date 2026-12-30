// Paste at the end of SwiftFUP/packing/build.gradle.kts.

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
