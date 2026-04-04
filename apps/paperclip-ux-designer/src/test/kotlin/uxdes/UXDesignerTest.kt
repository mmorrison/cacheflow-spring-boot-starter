// ABOUTME: Unit tests for UXDesigner scaffold
package uxdes

import org.junit.jupiter.api.Test
import org.junit.jupiter.api.Assertions.assertFalse
import org.junit.jupiter.api.Assertions.assertTrue

class UXDesignerTest {
    @Test
    fun planNotEmpty() {
        val ux = UXDesigner()
        val story = "As a user, I want to see a clean dashboard with metrics so I can monitor my performance."
        val plan = ux.planForUserStory(story)
        assertFalse(plan.isEmpty())
    }

    @Test
    fun planContainsPaperclipStep() {
        val ux = UXDesigner()
        val plan = ux.planForUserStory("Sample story")
        // We expect at least one of the steps to reference Paperclip task creation to reflect integration intent
        val joined = plan.joinToString(" ")
        assertTrue(joined.contains("Paperclip"))
    }

    @Test
    fun planConvertsToPaperclipTasks() {
        val ux = UXDesigner()
        val story = "Create a simple UX flow for task creation in Paperclip"
        val tasks = ux.planToPaperclipTasks(story)
        assertTrue(tasks.isNotEmpty())
        // Ensure mapping preserves task count as the plan size
        val planSize = ux.planForUserStory(story).size
        assertTrue(tasks.size == planSize)
        // Basic sanity check on IDs
        assertTrue(tasks.all { it.id.startsWith("UX-TASK-") })
    }
}
