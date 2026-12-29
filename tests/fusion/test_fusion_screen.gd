extends GameTest
## The Fusion Lab's screen (FusionScreen): by controller, keyboard, finger and mouse, at the sizes of the iPads and the ROG:
## choosing a mix, what is missing, fusing with the show watched to its end and hurried along, a full team, too few coins, Back.

const FILE: String = "user://tests/fusion-screen.json"

var router: GameRouter
var save: GameSave


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	router = GameRouter.of(root)
	save = GameSave.of(root)
	await by_controller()
	await by_keyboard()
	await by_finger()
	await by_mouse_with_a_full_team()
	await not_enough()
	await it_fits()
	await more_than_fit()
	await seen_in_the_book()
	await router.go(GameRouter.MENU)
	await settle()
	clear()


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


func open(ids: Array, coins: int = 400, badges: Array = ["first"]) -> FusionScreen:
	if router.current != GameRouter.MENU:
		await router.go(GameRouter.MENU)
		await settle()
	clear()
	var raw: Array = []
	for i: int in ids.size():
		raw.append({"uid": "f%d" % i, "id": ids[i], "nickname": "", "level": 8 + i, "xp": 0, "hurt": 0})
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify({"version": 1, "titans": [], "coins": coins, "badges": badges, "fighters": raw}))
	f.close()
	save.use_file(FILE)
	await router.go("fusion")
	await settle()
	return current_scene as FusionScreen


func on_disk() -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(FILE))


func focused() -> Control:
	return root.gui_get_focus_owner()


func said(s: FusionScreen) -> String:
	return (s.status.get_node("Words") as Label).text


## Lets the show run, faster than on the clock.
func watch(s: FusionScreen) -> void:
	var show: FusionShow = s.show
	var seen: Array[bool] = [false, false]
	while s.show != null:
		if s.show.time < FusionShow.LENGTH - 0.1:
			s.show.pose(s.show.time + 0.09)
		seen[0] = seen[0] or show._ball.visible
		seen[1] = seen[1] or show.born != null
		await process_frame
	check(seen[0] and seen[1], "two lights became one, and it broke open")
	await wait_frames(3)


func by_controller() -> void:
	await press_button(JOY_BUTTON_DPAD_DOWN)
	var s: FusionScreen = await open(["driplet", "magmite", "frostfang"])
	check(s != null and s.tiles.size() == GameTitans.of(root).fusions().size(), "a card for every mix")
	check(s.chosen.id == "sizzlet" and focused() == s.tiles[0], "it opens on the one that can be made (%s)" % focused())
	check(s.lab.figures[0].name == "LeftTitan" and not s.lab.unknown[0] and not s.lab.unknown[1] and s.lab.unknown[2], "the two are in the pods, the mix is a shape of light")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(s.chosen == s.tiles[1].mix and focused() == s.tiles[1], "the d-pad looks at the next one")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(s.chosen.id == "hailjaw" and focused() == s._tile("hailjaw") and s.lab.unknown[1] and not s.lab.unknown[0], "and the one after: Voltjaw is a shape")
	check(said(s) == "You need Voltjaw for this one.", "and says who is missing (%s)" % said(s))
	await press_button(JOY_BUTTON_A)
	check(focused() == s.fuse, "A goes on to the button")
	await press_button(JOY_BUTTON_A)
	check(s.show == null and s.party.coins == 400, "which does nothing here")
	for i: int in s.tiles.size():
		await press_button(JOY_BUTTON_DPAD_LEFT)
	check(s.chosen.id == "sizzlet" and focused() == s.tiles[0], "back to the first")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_A)
	check(s.show != null and on_disk()["fighters"].size() == 4, "A fuses them, and it is on the disk before the show")
	await press_button(JOY_BUTTON_B)
	check(router.current == "fusion" and s.show != null and s.show.time < FusionShow.LENGTH, "B in its first moment neither leaves nor cuts it short")
	await watch(s)
	check(s.result != null and s.made.id == "sizzlet" and focused() != null and focused().name == "Good", "its card, with Hooray! ready (%s)" % focused())
	check(s.lab.figures[2].name == "MixTitan" and not s.lab.unknown[2] and s.lab.figures[0].visible and s.lab.figures[1].visible, "all three stand there")
	await press_button(JOY_BUTTON_B)
	check(s.result == null and router.current == "fusion" and focused() == s.tiles[0], "B closes the card, not the lab")
	check(said(s) == "You already have Sizzlet!" and s.tiles[0].name_label.text == "Sizzlet", "now it has a name (%s)" % said(s))
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU, "B leaves the lab")


func by_keyboard() -> void:
	await press_key(KEY_DOWN)
	var s: FusionScreen = await open(["frostfang", "voltjaw"])
	check(s.chosen.id == "hailjaw", "it opens on the one that can be made")
	await press_key(KEY_ENTER)
	await press_key(KEY_ENTER)
	check(s.show != null, "Enter, Enter: they fuse")
	s.show.pose(2.0)
	await press_key(KEY_SPACE)
	check(s.show == null or s.show.over(), "a key hurries the show along")
	await wait_frames(4)
	check(s.result != null and s.lab.figures[2] != null and not s.lab.unknown[2], "straight to the new titan")
	await press_key(KEY_ENTER)
	await wait_frames(2)
	check(s.result == null, "Enter closes the card")
	await press_key(KEY_UP)
	check(focused() != null and focused().name == "BackButton", "up to Back (%s)" % focused())
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == GameRouter.MENU, "Escape leaves")


func by_finger() -> void:
	var s: FusionScreen = await open(["driplet", "magmite"])
	await tap(s.tiles[1])
	check(s.chosen.id == "snolder" and said(s).contains("Coalcub and Frostnip"), "a tap chooses (%s)" % said(s))
	await tap(s.fuse)
	check(s.show == null, "nothing to fuse")
	await tap(s.tiles[0])
	await tap(s.fuse)
	check(s.show != null, "two taps and they fuse")
	s.show.pose(1.6)
	await tap(s.lab.get_viewport().get_parent() as Control)
	await wait_frames(4)
	check(s.result != null, "a tap hurries the show along")
	await tap(s.result.find_child("Good", true, false) as Control)
	await wait_frames(2)
	check(s.result == null and s.party.on_team(on_disk()["fighters"][2]["uid"]), "it is on the team")
	await tap(s.get_node("BackButton") as Control)
	await settle()
	check(router.current == GameRouter.MENU, "Back by finger")


func by_mouse_with_a_full_team() -> void:
	var s: FusionScreen = await open(["mossling", "zaplet", "bubbo", "cinderpup", "driplet", "vinelet", "magmite"])
	await click(s.fuse)
	check(s.show != null, "one at home and one on the team can fuse")
	s.show.pose(2.0)
	await click(s.lab.get_viewport().get_parent() as Control)
	await wait_frames(4)
	var join: Button = s.result.find_child("Join", true, false) as Button
	check(join != null and not s.party.on_team(s.made.uid), "a full team: it waits in Glimmerland and can join")
	var uid: String = s.made.uid
	await click(join)
	await wait_frames(3)
	check(s.swap != null and s.swap.cards.size() == 6, "the six to trade places with")
	await click(s.swap.not_now)
	await wait_frames(3)
	check(s.swap == null and s.result != null, "Not now: back to the card")
	await click(s.result.find_child("Join", true, false) as Control)
	await wait_frames(3)
	await click(s.swap.cards[2])
	await wait_frames(4)
	check(s.swap == null and s.result == null and s.party.index_of(uid) == 2 and on_disk()["fighters"].size() == 8, "Sizzlet took Bubbo's place, and all eight are there")


func not_enough() -> void:
	var s: FusionScreen = await open(["driplet", "magmite"], 20)
	check(said(s).contains("150 coins"), "too few coins (%s)" % said(s))
	await click(s.fuse)
	check(s.show == null and int(on_disk()["coins"]) == 20, "nothing happens")
	s = await open(["driplet", "magmite"], 500, [])
	check(said(s).contains("Sprout Badge"), "closed before the first badge (%s)" % said(s))
	await click(s.fuse)
	check(s.show == null, "and stays closed")


func it_fits() -> void:
	for size: Vector2i in IPAD_SIZES + [Vector2i(1920, 1080)]:
		root.size = size
		var s: FusionScreen = await open(["driplet", "magmite"])
		await wait_frames(4)
		var all: Rect2 = s.get_rect()
		var shown: Array[Control] = [s.fuse, s.status, s.purse, s.get_node("BackButton")]
		shown.append_array(s.tiles.filter(func(t: FusionTile) -> bool: return s._scroll.get_global_rect().encloses(t.get_global_rect())))
		check(shown.has(s.tiles[0]) and shown.has(s.tiles[1]), "%s: two mixes fit at least" % size)
		for i: int in shown.size():
			check(all.encloses(shown[i].get_global_rect()), "%s: %s is on the screen (%s)" % [size, shown[i].name, shown[i].get_global_rect()])
			for k: int in i:
				check(not shown[i].get_global_rect().grow(-4.0).intersects(shown[k].get_global_rect().grow(-4.0)), "%s: %s and %s apart" % [size, shown[i].name, shown[k].name])
		for spot: int in 3:
			var at: Vector2 = s.lab.camera.unproject_position(FusionLab.SPOTS[spot]) * s.size / Vector2(s._viewport.size)
			check(at.x > 60.0 and at.x < s.size.x - 60.0 and at.y < s.status.get_global_rect().position.y, "%s: place %d is over the cards (%s)" % [size, spot, at])
	root.size = BASE_SIZE


func in_the_row(s: FusionScreen, tile: FusionTile) -> bool:
	return s._scroll.get_global_rect().grow(1.0).encloses(tile.get_global_rect())


## More mixes than the row has room for: it opens with the chosen one in sight, and every way of playing reaches the last.
func more_than_fit() -> void:
	var last: GameTitans.Titan = GameTitans.of(root).fusions()[-1]
	var s: FusionScreen = await open(Array(last.fused_from))
	await wait_frames(4)
	check(s.chosen == last and in_the_row(s, s.tiles[-1]) and not in_the_row(s, s.tiles[0]), "it opens on the last one, in sight (%s)" % s.chosen.id)
	for i: int in 60:
		var wheel := InputEventMouseButton.new()
		wheel.button_index = MOUSE_BUTTON_WHEEL_UP
		wheel.pressed = i % 2 == 0
		wheel.position = centre_of(s._scroll)
		await send(wheel)
	await wait_frames(3)
	check(in_the_row(s, s.tiles[0]), "the wheel rolls the row back to the first")
	await click(s.tiles[0])
	check(s.chosen == s.tiles[0].mix, "and a click chooses it")
	await press_key(KEY_LEFT)
	for i: int in s.tiles.size():
		await press_key(KEY_RIGHT)
	await wait_frames(3)
	check(s.chosen == last and in_the_row(s, s.tiles[-1]), "the arrows go to the last (%s)" % s.chosen.id)
	await press_key(KEY_RIGHT)
	check(focused() == s.fuse, "and on to the button (%s)" % focused())


## The book shows a fusion only to who has it, and never counts it.
func seen_in_the_book() -> void:
	var s: FusionScreen = await open(["driplet", "magmite"])
	await router.go("dex")
	await settle()
	var dex: TitanDex = current_scene as TitanDex
	var before: int = dex.cells.size()
	check(before == GameTitans.of(root).count(), "nobody misses a titan they never made (%d)" % before)
	var caught: int = dex.titans_caught()
	await router.go(GameRouter.MENU)
	await settle()
	await router.go("fusion")
	await settle()
	s = current_scene as FusionScreen
	await click(s.fuse)
	s.show.pose(2.0)
	s.show.skip()
	await wait_frames(4)
	s.close_result()
	await router.go("dex")
	await settle()
	dex = current_scene as TitanDex
	check(dex.cells.size() == before + 1 and dex.cells[-1].species.id == "sizzlet", "Sizzlet has a page at the end")
	check(dex.titans_caught() == caught and (dex.find_child("Count", true, false) as Label).text == "Caught %d / %d" % [caught, before], "the count is of the book's own (%s)" % (dex.find_child("Count", true, false) as Label).text)
	dex.show_book()
	await wait_frames(3)
	dex.open_titan("sizzlet")
	await wait_frames(6)
	check(dex.detail.visible, "and its page opens")
