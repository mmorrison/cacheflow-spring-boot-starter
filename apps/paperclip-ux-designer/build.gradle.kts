plugins {
  kotlin("jvm") version "1.8.0"
}

group = "com.example.paperclip"
version = "0.1.0-SNAPSHOT"

repositories {
  mavenCentral()
}

dependencies {
  implementation(kotlin("stdlib"))
  testImplementation("org.junit.jupiter:junit-jupiter-api:5.9.3")
  testRuntimeOnly("org.junit.jupiter:junit-jupiter-engine:5.9.3")
}

tasks.test {
  useJUnitPlatform()
}

// Lightweight CLI runner for UXDesigner
import org.gradle.api.tasks.JavaExec
val runUXDesigner by tasks.registering(JavaExec::class) {
  group = "UX"
  description = "Run the UXDesigner CLI with a sample story"
  main = "uxdes.UXDesignerRunnerKt"
  classpath = sourceSets["main"].runtimeClasspath
  args = listOf("Demo story: verify end-to-end planning via CLI")
}
