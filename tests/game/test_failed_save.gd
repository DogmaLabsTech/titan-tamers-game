extends GameTest
## A save that failed (a disk full for a moment) is not forgotten: the pause menu says the game is not
## saved while it is not, and tries again when it opens, when Story Mode is left and when the game is
## closed, also when the tamer never moved. Leaving Story Mode and coming back does not hide it either.
## A made-up save of its own, never the player's.

const SAVE: String = '{"version": 1, "titans": [], "coins": 100, "balls": 5, "badges": ["first"], "flags": ["met_rowan", "first_catch", "beat_juno", "got_sprout", "ch1_done", "road_shellport"], "fighters": [{"uid": "a", "id": "cinderpup", "level": 9}]}'

var router: GameRouter
var save: GameSave
var file: String


func run() -> void:
	router = GameRouter.of(root)
	save = GameSave.of(root)
	file = "user://tests/%s/failed-save.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	WildLife.meet_in_scripts = false
	StoryPlace.force_on = true
	var real: Callable = save.copy_file
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(SAVE)
	out.close()
	save.use_file(file)
	await enter()

	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	win_a_fight()
	check(coins_on_disk() == 100, "the win could not be written")
	await open_menu()
	check(not menu().saved, "still no room: the menu does not say the game is saved")
	menu().close()
	save.copy_file = real
	await open_menu()
	check(menu().saved and coins_on_disk() == party().coins, "the menu says saved=%s while the file has %d coins of %d" % [menu().saved, coins_on_disk(), party().coins])
	menu().close()

	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	win_a_fight()
	save.copy_file = real
	(screen().get_node("StoryPlace") as StoryPlace).notification(Node.NOTIFICATION_WM_CLOSE_REQUEST)
	check(coins_on_disk() == party().coins, "closing the game writes the win now that it can (file %d, party %d)" % [coins_on_disk(), party().coins])

	# Still no room while Story Mode is left: coming back, the menu must not say it is saved.
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	win_a_fight()
	var coins: int = party().coins
	await router.go(GameRouter.MENU)
	await settle()
	await enter()
	check(party().coins == coins, "the win is still there after a trip to the menu")
	await open_menu()
	check(not menu().saved, "and the menu does not say it is saved")
	menu().close()
	save.copy_file = real
	await router.go(GameRouter.MENU)
	await settle()
	check(coins_on_disk() == coins, "leaving Story Mode writes the win now that it can (file %d of %d)" % [coins_on_disk(), coins])
	StoryPlace.force_on = false
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func coins_on_disk() -> int:
	return int((JSON.parse_string(FileAccess.get_file_as_string(file)) as Dictionary)["coins"])


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func life() -> BattleLife:
	return screen().get_node("BattleLife") as BattleLife


func menu() -> PauseMenu:
	return screen().get_node("PauseMenu") as PauseMenu


func party() -> Party:
	return life().party


func enter() -> void:
	await router.go("story")
	await settle()
	for i: int in 4:
		await physics_frame


## The tamer has not moved since the last write, so only the failed save makes the game write again.
func win_a_fight() -> void:
	var battle: Battle = Battle.start(party(), [Fighter.make(GameTitans.of(root), "bubbo", 2)] as Array[Fighter], false)
	life()._begin(battle, "A wild one!", "")
	battle.foe().take(9999)
	battle._win()
	life().fight.changed.emit()
	life()._on_finished("won")
	check(life().panel_text.text == "The fight could not be saved.", "the game says the fight could not be saved (%s)" % life().panel_text.text)
	life().close_panel()


func open_menu() -> void:
	for i: int in 60:
		if menu().can_open():
			break
		await physics_frame
	menu().open()
	check(menu().is_open(), "the pause menu opens")
