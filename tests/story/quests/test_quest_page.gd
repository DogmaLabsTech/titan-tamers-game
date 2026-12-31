extends QuestKit
## The pause menu's Secret quests page on made-up saves: no sign of it before a quest is found; then a button beside the goal, by
## the controller's and the keyboard's highlight, a finger and the mouse, at both screen sizes; what it says of a quest under way
## and of one that is done; and putting a quest on the goal line or taking it off, which stays after a restart.


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/quest-page.json" % checkout
	for size: Vector2i in [Vector2i(1366, 1024), Vector2i(1920, 1080)]:
		root.size = size
		await nothing_to_see()
		await under_way()
		await all_done()
	clear()
	finish()


func menu() -> PauseMenu:
	return screen().get_node("PauseMenu") as PauseMenu


func home() -> PauseHome:
	return menu().stack[0] as PauseHome


func page() -> PauseQuests:
	return menu().stack[-1] as PauseQuests if menu().is_open() else null


func on_screen(what: String) -> void:
	var all := Rect2(Vector2.ZERO, screen().size)
	for l: Node in menu().stack[-1].find_children("*", "Label", true, false):
		var label: Label = l as Label
		if label.is_visible_in_tree():
			check(all.encloses(label.get_global_rect()), "%s: '%s' is on the screen (%s)" % [what, label.text, label.get_global_rect()])


func nothing_to_see() -> void:
	await open_again(one_badge(park(0.0, -24.0)))
	await calm()
	await press_button(JOY_BUTTON_START)
	await steps(20)
	check(menu().is_open() and not home().quests_button.visible, "before a quest is found there is no button")
	await press_button(JOY_BUTTON_START)


func under_way() -> void:
	await open_again(with_quest(one_badge(park(0.0, -24.0)), EGG, ["started", "nest"]))
	await calm()
	var goal_now: String = "Follow the boot prints with the closed eye"
	check(title() == goal_now, "the goal line is the quest's (%s)" % title())
	await press_button(JOY_BUTTON_START)
	await steps(30)
	check(home().quests_button.visible and home().goal_label.text == goal_now, "the button is there, by the goal")
	on_screen("the first page")
	for b: JoyButton in [JOY_BUTTON_DPAD_RIGHT, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_RIGHT] as Array[JoyButton]:
		await press_button(b)
		await steps(2)
	check(root.gui_get_focus_owner() == home().quests_button, "the highlight reaches it from the album (%s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == home().tiles["Album"], "and goes back")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_A)
	await steps(30)
	check(page() != null and page().rows.size() == 1, "it opens the page")
	on_screen("the quests page")
	var row: Button = page().rows[EGG]
	check(root.gui_get_focus_owner() == row, "with the quest under the highlight")
	check((page().parts.get_node("Part2").find_child("Goal", true, false) as Label).text == goal_now, "it says what to do now")
	check(page().parts.get_node_or_null("Part3") == null, "and nothing of the parts to come")
	# Off the goal line and on again: a controller, keys, a finger, the mouse.
	for way: int in 4:
		for on: bool in [false, true]:
			match way:
				0:
					await press_button(JOY_BUTTON_A)
				1:
					await press_key(KEY_ENTER)
				2:
					await tap(page().follow_button)
				3:
					await click(page().follow_button)
			await steps(2)
			check(log_now().follow == (EGG if on else ""), "way %d puts it %s the goal line" % [way, "on" if on else "off"])
			check(saved()["quests"]["follow"] == log_now().follow, "and that is saved")
	await tap(page().rows[EGG])
	check(log_now().follow == EGG, "a finger on the quest itself only looks")
	await tap(page().follow_button)
	await press_button(JOY_BUTTON_B)
	await steps(20)
	check(menu().stack.size() == 1 and home().goal_label.text != goal_now, "back on the first page the goal is the story's (%s)" % home().goal_label.text)
	check(root.gui_get_focus_owner() == home().quests_button, "with the highlight where it was")
	await press_button(JOY_BUTTON_B)
	await steps(20)
	check(not menu().is_open() and not title().contains("boot prints"), "and in the world (%s)" % title())
	await open_again()
	await calm()
	check(log_now().follow.is_empty() and not title().contains("boot prints"), "opened again it still is")


func all_done() -> void:
	await open_again(with_quest(one_badge(park(0.0, -24.0)), EGG, ["started", "nest", "den", "open", "egg", "back", "hatched", "done"]))
	await calm()
	await press_key(KEY_ESCAPE)
	await steps(20)
	await click(home().quests_button)
	await steps(30)
	on_screen("a quest that is done")
	check((page().rows[EGG].find_child("State", true, false) as Label).text == "Done!", "it says so")
	check(page().parts.find_children("Part*", "HBoxContainer", true, false).size() == 4 and page().parts.has_node("Prize") and page().parts.has_node("Clue"), "with its parts, the prize and the clue")
	await press_button(JOY_BUTTON_A)
	check(log_now().follow == EGG, "a quest that is done changes nothing on the goal line")
	check(page().acts() == [["back", "Back"]], "and offers nothing")
	await press_button(JOY_BUTTON_START)
	await steps(10)
	check(not menu().is_open(), "Start closes the menu from here")
