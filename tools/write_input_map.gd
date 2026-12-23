extends SceneTree
## Writes the input actions from scripts/core/input.gd (GameInput.ACTIONS) into project.godot.
## Run after changing ACTIONS: godot --headless --script tools/write_input_map.gd
## tests/test_input.gd checks project.godot still matches ACTIONS.
## Godot rewrites the whole of project.godot when it saves: its own header comment, and settings left
## at Godot's default (such as 60 physics ticks) are not written. Notes about the settings belong in
## docs/how-it-works.md, not in comments in project.godot.


func _initialize() -> void:
	for action: String in GameInput.ACTIONS:
		ProjectSettings.set_setting("input/" + action, {
			"deadzone": GameInput.STICK_DEADZONE,
			"events": GameInput.events_for(action),
		})
	var err: Error = ProjectSettings.save()
	if err != OK:
		push_error("could not save project.godot: " + error_string(err))
		quit(1)
		return
	print("wrote %d input actions to project.godot" % GameInput.ACTIONS.size())
	quit(0)
