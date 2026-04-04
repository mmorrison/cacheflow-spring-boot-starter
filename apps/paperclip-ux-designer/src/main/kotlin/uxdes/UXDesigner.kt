// ABOUTME: UX Designer agent scaffold for Paperclip
// Lightweight, self-contained planner for converting a user story into UX tasks
package uxdes

data class Task(val id: String, val title: String, val description: String)
data class PaperclipTask(val id: String, val title: String, val description: String)

class UXDesigner {
    // Generate a lightweight, deterministic plan for a given user story.
    // This is a scaffolding helper intended for extension in real Paperclip workflows.
    fun planForUserStory(story: String): List<String> {
        val steps = mutableListOf<String>()
        steps.add("Define success criteria for story: \"$story\"")
        steps.add("Break down into UX tasks: research, wireframing, prototyping, usability testing")
        steps.add("Create Paperclip tasks for each UX task and assign owners")
        return steps
    }

    // Translate a user story plan into a list of PaperclipTask items
    fun planToPaperclipTasks(story: String): List<PaperclipTask> {
        val plan = planForUserStory(story)
        return plan.mapIndexed { idx, step ->
            PaperclipTask(
                id = "UX-TASK-${idx + 1}",
                title = step,
                description = "Derived from user story: $story"
            )
        }
    }
}
