extends GameTest
## The controller's buttons (PadLayout, GameInput): both presets give every button a job in every place; a change swaps two
## buttons, reaches every action (the triggers too), stays with its player and its kind of controller, and never takes Pick,
## Back or Pause away; an odd save gives the preset; a controller is known by its name or maker.

var file: String


func run() -> void:
	file = "user://tests/%s/pad-layout.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	clear()
	GameSave.of(root).use_file(file)
	await wait_frames(2)
	PauseMenu.ensure_actions()
	StoryControls.ensure_actions()
	TownButtons.ensure_actions()
	FightButtons.ensure_actions()
	MapView.ensure_actions()
	every_button_has_a_job()
	controllers_are_known()
	the_presets_have_their_buttons()
	await a_change_reaches_the_game()
	await a_trigger_is_a_button()
	nothing_gets_lost()
	odd_saves_give_the_preset()
	await each_player_and_controller_has_their_own()
	PadLayout.read(null)
	PadLayout.seen = PadLayout.XBOX
	GameInput.of(root).use_buttons()
	clear()


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func every_button_has_a_job() -> void:
	for family: String in PadLayout.FAMILIES:
		for button: String in PadLayout.buttons(family):
			for place: Array in PadLayout.PLACES:
				check(not PadLayout.does(button, place[0], family).is_empty(), "%s: %s does something %s" % [family, button, place[1]])
			check(not PadLayout.button_name(button, family).is_empty(), "%s: %s has a name" % [family, button])
		var labelled: Array = PadBoard.SIDES[family][0] + PadBoard.SIDES[family][1]
		if family == PadLayout.PLAYSTATION:
			labelled.append(PadLayout.TOUCH)
		for button: String in PadLayout.buttons(family) + ["left_stick", "right_stick"]:
			check(labelled.count(button) == 1, "%s: %s has one label" % [family, button])
	# Every job is listened to: some action of the game has its button (the D-pad's are the ways to go).
	var heard: Array[String] = []
	for action: StringName in PadLayout._homes:
		for home: Array in PadLayout._homes[action]:
			heard.append(home[0])
	for job: String in PadLayout.JOBS:
		check(heard.has(job), "an action listens to %s" % job)
	for button: String in PadLayout.buttons(PadLayout.XBOX):
		check(actions_of(TownButtons.ACTIONS.keys() + StoryControls.BUTTONS.keys() + StoryControls.MAP.keys() + [&"ui_accept", PauseMenu.PAUSE_ACTION], button), "in town %s is heard" % button)
		check(actions_of(FightButtons.ACTIONS.keys() + GameInput.ACTIONS.keys(), button), "in a fight %s is heard" % button)
		check(actions_of(PauseMenu.QUICK.keys() + GameInput.ACTIONS.keys() + MapView.ACTIONS.keys()
				+ [PauseMenu.PAUSE_ACTION, PauseMenu.PAGE_BEFORE, PauseMenu.PAGE_AFTER], button), "in the menus %s is heard" % button)


func actions_of(actions: Array, button: String) -> bool:
	return actions.any(func(action: Variant) -> bool:
		return PadLayout._homes.get(StringName(action), []).any(func(home: Array) -> bool: return home[0] == button))


func controllers_are_known() -> void:
	for name: String in ["PS5 Controller", "DualSense Wireless Controller", "Sony Interactive Entertainment Wireless Controller", "PLAYSTATION(R)3 Controller", "Wireless Controller"]:
		check(PadLayout.family_of(name) == PadLayout.PLAYSTATION, "%s is a PlayStation controller" % name)
	for name: String in ["Xbox Series Controller", "Microsoft X-Box 360 pad 0", "Steam Virtual Gamepad", "ROG Ally X Controller", "", "Xbox Wireless Controller"]:
		check(PadLayout.family_of(name) == PadLayout.XBOX, "%s is drawn as an Xbox style controller" % name)
	check(PadLayout.family_of("Some Pad", PadLayout.SONY) == PadLayout.PLAYSTATION, "the maker's number says it too")
	check(PadLayout.is_ps4("PS4 Controller") and not PadLayout.is_ps4("PS5 Controller"), "a PlayStation 4 controller is told from a newer one")


## With no changes the actions have the preset's buttons.
func the_presets_have_their_buttons() -> void:
	for pair: Array in [["ui_accept", JOY_BUTTON_A], ["ui_cancel", JOY_BUTTON_B], [StoryControls.RIDE, JOY_BUTTON_Y], [StoryControls.WALK_SLOW, JOY_BUTTON_LEFT_SHOULDER],
			[PauseMenu.PAUSE_ACTION, JOY_BUTTON_START], [PauseMenu.PAGE_AFTER, JOY_BUTTON_RIGHT_SHOULDER], [StoryControls.UP, JOY_BUTTON_DPAD_UP]]:
		check(press(pair[1]).is_action(pair[0]), "%s is where it belongs" % pair[0])


func press(button: JoyButton, down: bool = true) -> InputEventJoypadButton:
	var event := InputEventJoypadButton.new()
	event.button_index = button
	event.pressed = down
	return event


func a_change_reaches_the_game() -> void:
	var controls: GameInput = GameInput.of(root)
	check(PadLayout.swap("a", "x").is_empty(), "A and X trade places")
	controls.use_buttons()
	check(press(JOY_BUTTON_X).is_action("ui_accept") and not press(JOY_BUTTON_A).is_action("ui_accept"), "X picks now, A does not")
	check(press(JOY_BUTTON_A).is_action(TownButtons.CALL), "and A calls the titan")
	check(PadLayout.name_of("a") == "X" and PadLayout.does("a", PadLayout.TOWN) == PadLayout.JOBS["x"][PadLayout.TOWN], "the words follow")
	var key := InputEventKey.new()
	key.physical_keycode = KEY_ENTER
	check(key.is_action("ui_accept"), "the keyboard is as it was")
	# One held down while it changes is let go.
	await send(press(JOY_BUTTON_X))
	check(Input.is_action_pressed("ui_accept"), "X is held")
	PadLayout.swap("a", "x")
	controls.use_buttons()
	check(not Input.is_action_pressed("ui_accept"), "and nothing stays pressed after another change")
	await send(press(JOY_BUTTON_X, false))
	check(not PadLayout.is_changed(), "swapping them back is the preset again (%s)" % PadLayout.changes)


func pull(axis: JoyAxis, value: float) -> void:
	var motion := InputEventJoypadMotion.new()
	motion.axis = axis
	motion.axis_value = value
	await send(motion)
	await wait_frames(2)


func a_trigger_is_a_button() -> void:
	var controls: GameInput = GameInput.of(root)
	check(PadLayout.swap("rt", "menu").is_empty(), "Pause goes on RT")
	controls.use_buttons()
	var heard: Array[bool] = []
	var ear := Ear.new()
	ear.heard = heard
	root.add_child(ear)
	await pull(JOY_AXIS_TRIGGER_RIGHT, 0.2)
	check(heard.is_empty(), "a trigger just touched does nothing")
	for value: float in [0.6, 0.8, 1.0, 0.9]:
		await pull(JOY_AXIS_TRIGGER_RIGHT, value)
	check(heard == [true], "pulled, it is one press however far it goes (%s)" % [heard])
	check(Input.is_action_pressed(PauseMenu.PAUSE_ACTION), "and it is held")
	await pull(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	check(not Input.is_action_pressed(PauseMenu.PAUSE_ACTION) and heard == [true], "let go, it is up")
	# The other way round: what a trigger did by how far it is pulled, a button does all the way.
	await send(press(JOY_BUTTON_START))
	check(is_equal_approx(Input.get_action_strength(TownButtons.CLOSER), 1.0), "Start looks closer now")
	await send(press(JOY_BUTTON_START, false))
	PadLayout.reset()
	controls.use_buttons()
	await pull(JOY_AXIS_TRIGGER_RIGHT, 0.6)
	check(Input.get_action_strength(TownButtons.CLOSER) > 0.3 and Input.get_action_strength(TownButtons.CLOSER) < 0.9, "back at home it goes by how far it is pulled (%s)" % Input.get_action_strength(TownButtons.CLOSER))
	await pull(JOY_AXIS_TRIGGER_RIGHT, 0.0)
	ear.queue_free()


class Ear:
	extends Node
	var heard: Array[bool]

	func _unhandled_input(event: InputEvent) -> void:
		if event.is_action_pressed(PauseMenu.PAUSE_ACTION):
			heard.append(true)


## Whatever is swapped, each button has one job and each job one button.
func nothing_gets_lost() -> void:
	seed(7)
	for family: String in PadLayout.FAMILIES:
		var all: Array[String] = PadLayout.buttons(family)
		for i: int in 300:
			PadLayout.swap(all.pick_random(), all.pick_random(), family)
		var jobs: Dictionary = {}
		for button: String in all:
			jobs[PadLayout.job_of(button, family)] = true
			check(PadLayout.button_of(PadLayout.job_of(button, family), family) == button, "%s: %s and its job agree" % [family, button])
		check(jobs.size() == all.size(), "%s: no job is lost and no button is idle after many changes" % family)
		for job: String in PadLayout.ESSENTIAL:
			check(PadLayout.button_of(job, family) != PadLayout.TOUCH, "%s: %s is on a button every controller has" % [family, job])
		check(PadLayout._checked(PadLayout.changes[family], family) == PadLayout.changes[family], "%s: and a save of it is read whole" % family)
		PadLayout.reset(family)
	check(PadLayout.swap("a", PadLayout.TOUCH, PadLayout.PLAYSTATION) == PadLayout.NOT_ON_TOUCH and not PadLayout.is_changed(PadLayout.PLAYSTATION), "Pick cannot go on the touchpad")
	check(PadLayout.swap("x", PadLayout.TOUCH, PadLayout.PLAYSTATION).is_empty(), "another job can")
	PadLayout.reset(PadLayout.PLAYSTATION)


func odd_saves_give_the_preset() -> void:
	for odd: Variant in [null, 5, "x", [], {"xbox": 3}, {"xbox": {"a": "x"}}, {"xbox": {"a": "x", "b": "x", "x": "a"}}, {"xbox": {"a": "nose", "nose": "a"}},
			{"xbox": {"a": "touch", "touch": "a"}}, {"playstation": {"a": "touch", "touch": "a"}}, {"look": "sega"}, {"xbox": {"a": 4}}]:
		PadLayout.read(odd)
		check(PadLayout.is_plain(), "%s is read as the preset" % [odd])
	PadLayout.read({"look": "playstation", "xbox": {"a": "x", "x": "a"}, "playstation": {"y": "touch", "touch": "y"}, "new": 1})
	check(PadLayout.look == "playstation" and PadLayout.button_of("a", "xbox") == "x" and PadLayout.button_of("y") == "touch", "a good one is read whole")
	PadLayout.read(JSON.parse_string(JSON.stringify(PadLayout.to_dict())))
	check(PadLayout.button_of("a", "xbox") == "x" and PadLayout.button_of("touch", "playstation") == "y", "and written so that it is read again")
	PadLayout.read(null)


func each_player_and_controller_has_their_own() -> void:
	var controls: GameInput = GameInput.of(root)
	var save: GameSave = GameSave.of(root)
	PadLayout.swap("a", "y", PadLayout.XBOX)
	save.set_field(PadLayout.FIELD, PadLayout.to_dict())
	check(save.save_game() == OK, "it is saved")
	save.use_file(file.get_base_dir().path_join("pad-layout-nobody.json"))
	await wait_frames(2)
	check(not PadLayout.is_changed() and press(JOY_BUTTON_A).is_action("ui_accept"), "another player has the preset")
	save.use_file(file)
	await wait_frames(2)
	check(press(JOY_BUTTON_Y).is_action("ui_accept"), "and the first one their own again")
	# Another controller comes: its own buttons and pictures, from its first press on, which itself does nothing.
	var changed: Array[int] = [0]
	controls.buttons_changed.connect(func() -> void: changed[0] += 1)
	controls.tell_pad = func(id: int) -> Dictionary: return {"name": "DualSense Wireless Controller" if id == 3 else "Xbox Series Controller", "maker": 0, "product": 0}
	var ear := Ear.new()
	ear.heard = [] as Array[bool]
	root.add_child(ear)
	var start: InputEventJoypadButton = press(JOY_BUTTON_START)
	start.device = 3
	await send(start)
	check(PadLayout.family() == PadLayout.PLAYSTATION and PadLayout.name_of("a") == "Cross" and changed[0] > 0, "a PlayStation controller is noticed at its first press")
	check(ear.heard.is_empty(), "that press only brings it")
	check(press(JOY_BUTTON_A).is_action("ui_accept"), "and it has its own buttons")
	start.pressed = false
	await send(start)
	PadLayout.look = PadLayout.XBOX
	controls.use_buttons()
	check(PadLayout.name_of("a") == "Y", "the player's own pick of a kind comes first")
	PadLayout.look = PadLayout.AUTO
	var back: InputEventJoypadButton = press(JOY_BUTTON_RIGHT_STICK)
	back.device = 0
	await send(back)
	check(PadLayout.family() == PadLayout.XBOX, "the other controller again, the other pictures")
	back.pressed = false
	await send(back)
	ear.queue_free()
