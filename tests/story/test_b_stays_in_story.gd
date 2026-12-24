extends GameTest
## B (and Backspace) never throws the player out of Story Mode to the main menu, however
## often it is pressed while walking. It still closes what is open: the Start menu, a fight's question,
## the shop's counter, the signpost's panel. The way out is Start, then "Quit to menu", and it keeps the game.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": [], "bag": {"potion": 1}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 0}]}'
const SPOT: Vector3 = Vector3(6.0, 0.0, 9.0)
## How often B is pressed in a row, as a child mashing it would.
const MASH: int = 12

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/b-stays.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	StoryPlace.force_on = true
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	GameSave.of(root).use_file(file)
	await open_story()
	await while_walking()
	await in_the_start_menu()
	await at_the_signpost()
	await in_a_room_and_at_the_counter()
	WildLife.meet_in_scripts = true
	await as_a_fight_starts()
	WildLife.meet_in_scripts = false
	for how: String in ["controller", "keyboard"]:
		await quit_to_menu_keeps_the_game(how)
	clear()
	StoryPlace.force_on = false


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func open_story() -> void:
	await router.go("story")
	await settle()
	await steps(3)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func menu() -> PauseMenu:
	return screen().get_node("PauseMenu") as PauseMenu


func life() -> BattleLife:
	return screen().get_node("BattleLife") as BattleLife


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func press_b() -> void:
	await press_button(JOY_BUTTON_B)


func press_backspace() -> void:
	await press_key(KEY_BACKSPACE)


## Presses B, then Backspace, again and again; checks that Story Mode is still there.
func mash(where: String) -> void:
	for press: Callable in [press_b, press_backspace]:
		for i: int in MASH:
			await press.call()
		await settle()
		check(router.current == "story" and screen() != null, "%s, %s stays in Story Mode (%s)" % [where, press.get_method(), router.current])


func while_walking() -> void:
	await mash("standing in the town")
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = JOY_AXIS_LEFT_X
	tilt.axis_value = 1.0
	var from: Vector3 = screen().tamer().global_position
	await send(tilt)
	await mash("walking")
	await steps(10)
	check(screen().tamer().global_position.distance_to(from) > 0.3, "and the tamer walks on")
	tilt.axis_value = 0.0
	await send(tilt)
	check(not menu().is_open() and not paused, "B opened nothing")


func in_the_start_menu() -> void:
	await press_button(JOY_BUTTON_START)
	check(menu().is_open(), "Start opens the menu")
	check((menu().main_button("MainMenu") as MenuTile).name_label.text == "Quit to menu", "it holds Quit to menu")
	await press_b()
	await settle()
	check(router.current == "story" and not menu().is_open() and not paused, "B closes it, into the game")
	await press_button(JOY_BUTTON_START)
	await press_button(JOY_BUTTON_A)
	check(menu().stack.size() == 2, "A opens a page")
	await press_b()
	check(menu().is_open() and menu().stack.size() == 1, "B goes back one page")
	await mash("from the Start menu")
	check(not menu().is_open(), "and it is closed")


func at_the_signpost() -> void:
	var travel: PlaceTravel = screen().get_node("PlaceTravel") as PlaceTravel
	screen().tamer().place_at(travel.sign_spot() + Vector3(0.0, 0.0, 0.8))
	await steps(3)
	travel.open_panel()
	await press_b()
	check(not travel.panel.visible, "B closes the signpost's panel")
	await mash("at the signpost")


func in_a_room_and_at_the_counter() -> void:
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	doors.start_inside("shop", (screen().get_node("RoomLife") as RoomLife).counter_spot("shop"), 0.0)
	await steps(3)
	life().open_shop()
	check(life().shop.visible, "the shop's counter opens")
	await press_b()
	check(not life().shop.visible, "B closes the counter")
	await mash("in the shop")
	check(doors.is_inside(), "and the tamer is still in the shop")
	screen().tamer().back_to_start()
	await steps(3)


## From the first moment of a wild fight, before its buttons are there, to the question about running.
func as_a_fight_starts() -> void:
	life().wild._calm = 0.0
	var node: Node3D = life().wild.wanderers[0]["node"]
	screen().tamer().place_at(node.position + Vector3(0.0, 0.2, 0.0))
	for i: int in 900:
		await press_b()
		if screen() == null or (life().fight != null and life().fight.popup.visible):
			break
	check(router.current == "story" and screen() != null, "B as a fight starts stays in Story Mode (%s)" % router.current)
	if screen() == null or life().fight == null:
		check(false, "a fight started")
		return
	check(life().fight.popup.visible, "B in a fight asks about running")
	await press_b()
	check(life().fight != null and not life().fight.popup.visible, "and B closes the question")


## Start, down to the last card, and pick it: the main menu, with the game kept, and the tamer back on its spot.
func quit_to_menu_keeps_the_game(how: String) -> void:
	# A fresh visit: the fight above is not part of this.
	router.back()
	await settle()
	await open_story()
	var spot: Vector3 = SPOT + Vector3(2.0 if how == "keyboard" else 0.0, 0.0, 0.0)
	screen().tamer().place_at(spot, 1.0)
	await steps(5)
	var pad: bool = how == "controller"
	if pad:
		await press_button(JOY_BUTTON_START)
	else:
		await press_key(KEY_ESCAPE)
	await wait_frames(4)
	for i: int in 3:
		if pad:
			await press_button(JOY_BUTTON_DPAD_DOWN)
		else:
			await press_key(KEY_DOWN)
	check(root.gui_get_focus_owner() == menu().main_button("MainMenu"), "%s: three times down reaches Quit to menu (%s)" % [how, root.gui_get_focus_owner()])
	if pad:
		await press_button(JOY_BUTTON_A)
	else:
		await press_key(KEY_ENTER)
	await settle()
	check(router.current == GameRouter.MENU and not paused, "%s: Quit to menu goes to the main menu (%s)" % [how, router.current])
	var place: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string(file)) as Dictionary).get("place", {})
	check(Vector2(place.get("x", 0.0), place.get("z", 0.0)).distance_to(Vector2(spot.x, spot.z)) < 0.3, "%s: the spot is saved (%s)" % [how, place])
	await open_story()
	var at: Vector3 = screen().tamer().global_position
	check(Vector2(at.x, at.z).distance_to(Vector2(spot.x, spot.z)) < 0.3, "%s: Story Mode opens there again (%s)" % [how, at])
