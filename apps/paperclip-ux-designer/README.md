ABOUTME: UXDesigner scaffold for Paperclip
This directory contains a minimal UX Designer scaffold intended to kickstart
Paperclip UX task planning. It provides a tiny Kotlin-based agent that can
generate a lightweight plan for turning a user story into Paperclip tasks.

Usage (conceptual):
- Instantiate UXDesigner and call planForUserStory with a user story string.
- The returned list describes the high-level steps to convert the story into UX tasks.

Note: This is intentionally lightweight and designed for quick review and extension.

CLI Usage:
- Build the module and run the UXDesignerRunner with a story string as arguments.
- Example: java -jar <jar-for-module> <story-text>
- The CLI prints a human-readable plan and the derived Paperclip tasks.
