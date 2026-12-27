class_name LandTest
extends DexTest
## Shared steps for the Glimmerland tests: a made-up save on disk (never the player's) with a team of six and more at home,
## as the game wrote them before there was a Glimmerland, and opening the Titan-dex on it.

const TEAM: Array[Array] = [["blazehound", 14, "Zorb", 0], ["bubbo", 9, "", 12], ["thornbeast", 12, "", 0], ["zaplet", 8, "Quix", 0], ["diamondhead", 11, "", 0], ["frostfang", 10, "", 0]]
const HOME: Array[Array] = [["cinderpup", 5, "Pip", 7], ["cinderpup", 3, "", 0], ["mossling", 4, "", 999], ["drageen", 9, "", 0]]

var file: String


func save_named(name: String) -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/%s.json" % [checkout, name]


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


## Writes a save with these fighters ([id, level, nickname, hurt]; uids f0, f1, ...) and the cards, and opens the dex from the menu.
func open_with(list: Array, cards: Array = []) -> TitanDex:
	router = GameRouter.of(root)
	titans = GameTitans.of(root)
	if router.current != GameRouter.MENU:
		await router.go(GameRouter.MENU)
		await settle()
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var raw: Array = []
	for i: int in list.size():
		raw.append({"uid": "f%d" % i, "id": list[i][0], "nickname": list[i][2], "level": list[i][1], "xp": 10 + i,
				"hurt": mini(list[i][3], Fighter.make(titans, list[i][0], list[i][1]).max_hp())})
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify({"version": 1, "titans": cards.map(func(id: String) -> Dictionary: return {"id": id, "finish": "zorblax"}),
			"coins": 5, "bag": {"potion": 2}, "badges": ["ember"], "fighters": raw}))
	out.close()
	return await open_again()


## The dex on the save as it is on the disk now.
func open_again() -> TitanDex:
	if router.current != GameRouter.MENU:
		await router.go(GameRouter.MENU)
		await settle()
	GameSave.of(root).use_file(file)
	await router.go("dex")
	await settle()
	return dex()


func dex() -> TitanDex:
	return current_scene as TitanDex


## The fighters on the disk, uid to what is written of them, and who they are in order.
func written() -> Dictionary:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	var out: Dictionary = {}
	for one: Dictionary in data["fighters"]:
		out[one["uid"]] = one
	return out


func written_team() -> Array:
	return written().keys().slice(0, BattleRules.TEAM_SIZE)


func tag_of(uid: String) -> LandTag:
	for tag: LandTag in dex().land.tags:
		if tag.titan.fighter.uid == uid:
			return tag
	return null


func focused() -> Control:
	return root.gui_get_focus_owner()


## Presses `button` until `there` is true (at most `most` times). Whether it was.
func press_until(button: JoyButton, there: Callable, most: int = 14) -> bool:
	for i: int in most:
		if there.call():
			return true
		await press_button(button)
		await wait_frames(1)
	return there.call()
