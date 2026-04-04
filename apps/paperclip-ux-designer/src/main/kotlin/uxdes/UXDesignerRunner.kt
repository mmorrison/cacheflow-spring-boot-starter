// ABOUTME: CLI runner for UXDesigner scaffold
// Provides a simple runtime for planning a user story and translating to Paperclip tasks.
package uxdes

fun main(args: Array<String>) {
    val story = if (args.isNotEmpty()) args.joinToString(" ") else null
        ?: "As a user, I want a minimal UX flow to demonstrate Paperclip integration."

    val ux = UXDesigner()
    val plan = ux.planForUserStory(story)
    println("=== UX Plan for Story ===")
    plan.forEachIndexed { idx, step -> println("${idx + 1}. $step") }
    println()

    val tasks = ux.planToPaperclipTasks(story)
    println("=== Paperclip Tasks ===")
    tasks.forEach { t ->
        println("- id: ${t.id}, title: ${t.title}, description: ${t.description}")
    }
}
