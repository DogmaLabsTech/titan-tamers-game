extends GameTest
## The input actions in project.godot match GameInput.ACTIONS (so tools/write_input_map.gd was run),
## the device can be told on the command line, and the game notices what the player used last.


func run() -> void:
	for action: String in GameInput.ACTIONS:
		check(InputMap.has_action(action), "project.godot has %s" % action)
		if not InputMap.has_action(action):
			continue
		var have: Array[InputEvent] = InputMap.action_get_events(action)
		var want: Array[InputEvent] = GameInput.events_for(action)
		check(have.size() == want.size(), "%s has %d inputs (got %d)" % [action, want.size(), have.size()])
		for event: InputEvent in want:
			var found: bool = false
			for e: InputEvent in have:
				found = found or e.is_match(event)
			check(found, "%s includes %s" % [action, event.as_text()])

	for device: String in [GameInput.IPAD, GameInput.ROG, GameInput.PC]:
		check(GameInput.detect_device(["--device=" + device]) == device, "--device=%s picks %s" % [device, device])
	check(GameInput.detect_device(["--device=toaster"]) in [GameInput.IPAD, GameInput.ROG, GameInput.PC], "an unknown --device is ignored")

	var controls: GameInput = GameInput.of(root)
	await press_button(JOY_BUTTON_A)
	check(controls.last_kind == "controller", "a controller press is noticed (got %s)" % controls.last_kind)
	await press_key(KEY_SPACE)
	check(controls.last_kind == "keyboard", "a key press is noticed (got %s)" % controls.last_kind)
	var move := InputEventMouseMotion.new()
	move.position = Vector2(100.0, 100.0)
	await send(move)
	check(controls.last_kind == "mouse", "moving the mouse is noticed (got %s)" % controls.last_kind)
	var drag := InputEventScreenDrag.new()
	drag.position = Vector2(120.0, 100.0)
	await send(drag)
	check(controls.last_kind == "touch", "a finger drag is noticed (got %s)" % controls.last_kind)
