class_name SectionScreen
extends Control
## Base for each section's screen script (scripts/<section>/<section>.gd extends it).
## Gives every section the same Back button: a node named BackButton anywhere under the screen
## (made with ScreenKit.back_button()) goes back to the screen before (the menu, from a section
## opened there), and gets the highlight first when a controller or keyboard is in use.
## A section script that adds its own _ready() must call super() first, or Back stops working.

@export var section: String = ""


func _ready() -> void:
	var back_button: Button = find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Button
	if back_button == null:
		push_error("SectionScreen %s: no %s node" % [section, ScreenKit.BACK_BUTTON_NAME])
		return
	back_button.pressed.connect(_on_back_pressed)
	ScreenKit.highlight_when_wanted(back_button)


func _on_back_pressed() -> void:
	GameRouter.of(self).back()
