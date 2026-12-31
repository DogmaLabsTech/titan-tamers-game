extends GameTest
## The clothing shop's screen (ClothesShop): by controller, keyboard, finger and mouse, at the sizes of the iPads and the ROG: trying on,
## buying, wearing what is his, too few coins, colors, the shelves, turning him, Back.

const FILE: String = "user://tests/clothes-shop.json"

var router: GameRouter
var save: GameSave


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	router = GameRouter.of(root)
	save = GameSave.of(root)
	await by_controller()
	await by_keyboard()
	await by_finger()
	await by_mouse()
	await too_few()
	await it_fits()
	await in_the_mirror()
	await router.go(GameRouter.MENU)
	await settle()
	clear()
	HeroClothes.outfit = {}


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


func open(coins: int = 500, clothes: Dictionary = {}) -> ClothesShop:
	if router.current != GameRouter.MENU:
		await router.go(GameRouter.MENU)
		await settle()
	clear()
	var raw: Dictionary = {"version": 1, "titans": [], "coins": coins, "badges": [], "fighters": [{"uid": "f0", "id": "driplet", "nickname": "", "level": 8, "xp": 0, "hurt": 0}]}
	if not clothes.is_empty():
		raw["clothes"] = clothes
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify(raw))
	f.close()
	save.use_file(FILE)
	await router.go("clothes")
	await settle()
	await wait_frames(4)
	return current_scene as ClothesShop


func on_disk() -> Dictionary:
	return (JSON.parse_string(FileAccess.get_file_as_string(FILE)) as Dictionary).get("clothes", {})


func focused() -> Control:
	return root.gui_get_focus_owner()


func hat_on(s: ClothesShop) -> String:
	return HatFit.worn_by(s.stage.hero)


func by_controller() -> void:
	await press_button(JOY_BUTTON_DPAD_DOWN)
	var s: ClothesShop = await open()
	check(focused() == s.tiles[0] and s.shelf == "hat" and hat_on(s).is_empty(), "it opens on the hats, his own look picked")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == s.tile_of("trail-cap") and hat_on(s) == "trail-cap", "the highlight on a card puts the hat on him")
	check(s.party.coins == 500 and on_disk().is_empty(), "nothing is paid or written for that")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(hat_on(s) == "sun-straw", "down goes to the hat below (%s)" % hat_on(s))
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_A)
	check(focused() == s.deal and s.party.coins == 500, "A goes on to the button")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(focused() == s.swatches[3] and hat_on(s) == "trail-cap--forest", "left of it are the colors")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_B)
	check(router.current == "clothes" and focused() == s.tile_of("trail-cap"), "B goes back to the cards first")
	await press_button(JOY_BUTTON_A)
	await press_button(JOY_BUTTON_A)
	check(s.party.coins == 350 and on_disk().get("worn") == {"hat": "trail-cap--dusk"}, "A again buys it in that color (%s)" % on_disk())
	check(s.status.text == ClothesShop.BOUGHT_HAT and s.stage.player.current_animation == "cheer", "it says so, and he is glad")
	for i: int in 50:
		s.stage.advance(0.05)
	check(s.stage.player.current_animation == ClothesStage.IDLE, "for a moment, then he stands again")
	await press_button(JOY_BUTTON_A)
	check(s.party.coins == 350, "pressed once more it costs nothing")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(s.shelf == "top" and focused() == s.tiles[0] and hat_on(s) == "trail-cap--dusk", "RB turns to the hoodies and jackets, his hat stays on")
	check(s.status.text != ClothesShop.BOUGHT_HAT, "with words of their own")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(s.stage.wearing.get("top", "") == "hoodie-mustard" and TopFit.worn_by(s.stage.hero) == "trail-hoodie" and hat_on(s) == "trail-cap--dusk", "the highlight puts a hoodie on him, under his hat")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(s.shelf == "shirt" and TopFit.worn_by(s.stage.hero).is_empty(), "at the shirts nothing hides his shirt")
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	await wait_frames(2)
	check(s.shelf == "top" and TopFit.worn_by(s.stage.hero) == "trail-hoodie" and focused() == s.tile_of("hoodie-mustard"), "back at the hoodies it is on him again")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	await wait_frames(2)
	check(s.shelf == "pack", "LB goes round to the backpacks")
	var was: float = s.stage.hero.rotation.y
	await push_stick(JOY_AXIS_RIGHT_X, 1.0)
	await wait_frames(20)
	await push_stick(JOY_AXIS_RIGHT_X, 0.0)
	check(absf(angle_difference(was, s.stage.hero.rotation.y)) > 0.1, "the right stick turns him")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(s.stage.wearing.get("pack", "") == "pack-sky", "a backpack tried on")
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU and HeroClothes.outfit == ({"hat": "trail-cap--dusk"} as Dictionary[String, String]), "B leaves, and what he only tried on stays there")


func by_keyboard() -> void:
	await press_key(KEY_DOWN)
	var s: ClothesShop = await open(500, {"owned": ["shoes-red"], "worn": {}})
	for i: int in 4:
		await press_key(KEY_E)
	await wait_frames(2)
	check(s.shelf == "shoes", "E turns the shelves (%s)" % s.shelf)
	await press_key(KEY_RIGHT)
	check(s.stage.wearing.get("shoes", "") == "shoes-red" and on_disk()["worn"] == {}, "his red shoes tried on")
	await press_key(KEY_ENTER)
	check(on_disk()["worn"] == {"shoes": "shoes-red"} and s.party.coins == 500, "Enter puts on what is his already")
	await press_key(KEY_LEFT)
	await press_key(KEY_ENTER)
	check(on_disk()["worn"] == {}, "and his own again")
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == GameRouter.MENU, "Escape leaves")


func by_finger() -> void:
	var s: ClothesShop = await open()
	await tap(s.tabs["shirt"])
	await tap(s.tile_of("shirt-honey"))
	check(s.shelf == "shirt" and s.stage.wearing.get("shirt", "") == "shirt-honey" and s.party.coins == 500, "a tap tries it on")
	await tap(s.deal)
	check(s.party.coins == 400 and on_disk()["worn"] == {"shirt": "shirt-honey"}, "a tap on the button buys it")
	await tap(s.tiles[0])
	check(on_disk()["worn"] == {}, "a tap on his own puts that back on")
	await tap(s.tabs["top"])
	await tap(s.tile_of("jacket-forest"))
	await tap(s.deal)
	check(s.party.coins == 100 and on_disk()["worn"] == {"top": "jacket-forest"}, "a jacket too")
	s.party.coins = 400
	await tap(s.tabs["hat"])
	await tap(s.tile_of("pond-bucket"))
	await tap(s.swatches[1])
	check(hat_on(s) == "pond-bucket--lake" and s.party.coins == 400, "a tap on a color shows the hat in it")
	await tap(s.get_node("BackButton") as Control)
	await settle()
	check(router.current == GameRouter.MENU, "Back leaves")


func by_mouse() -> void:
	var s: ClothesShop = await open()
	await click(s.tabs["trousers"])
	await click(s.tile_of("trousers-moss"))
	await click(s.deal)
	check(s.party.coins == 420 and on_disk()["worn"] == {"trousers": "trousers-moss"}, "bought with the mouse")
	await wait_frames(40)
	var was: float = s.stage.hero.rotation.y
	var at := Vector2(root.get_visible_rect().size.x * 0.2, root.get_visible_rect().size.y * 0.5)
	for part: int in 8:
		var event: InputEvent
		if part == 0 or part == 7:
			var press := InputEventMouseButton.new()
			press.button_index = MOUSE_BUTTON_LEFT
			press.pressed = part == 0
			press.position = at + Vector2(20.0 * part, 0.0)
			event = press
		else:
			var move := InputEventMouseMotion.new()
			move.position = at + Vector2(20.0 * part, 0.0)
			move.relative = Vector2(20.0, 0.0)
			move.button_mask = MOUSE_BUTTON_MASK_LEFT
			event = move
		await send(event)
	check(absf(angle_difference(was, s.stage.hero.rotation.y)) > 0.2, "a drag turns him")


func too_few() -> void:
	var s: ClothesShop = await open(90)
	await tap(s.tile_of("trail-cap"))
	check(s.status.text == Wardrobe.TOO_FEW % 60 and hat_on(s) == "trail-cap", "too dear: he may try it on, and it says what is missing (%s)" % s.status.text)
	await tap(s.deal)
	check(s.party.coins == 90 and on_disk().is_empty(), "the button takes nothing")
	await tap(s.tabs["shoes"])
	await tap(s.tile_of("shoes-sky"))
	await tap(s.deal)
	check(s.party.coins == 30 and on_disk()["owned"] == ["shoes-sky"], "what he can pay he gets")


## Nothing over another thing or off the screen, every card's words whole, on every size.
func it_fits() -> void:
	for size: Vector2i in [Vector2i(1366, 1024), Vector2i(1194, 834), Vector2i(1920, 1080), Vector2i(1280, 720)]:
		root.size = size
		var s: ClothesShop = await open(5000)
		var screen: Rect2 = root.get_visible_rect()
		for slot: String in ClothesList.SLOTS:
			s.open_shelf(slot)
			await wait_frames(4)
			s.try_on(ClothesList.on_shelf(slot)[-1])
			await wait_frames(3)
			for part: Control in [s._panel, s.deal, s._name, s.status, s.purse, s.tabs[slot]] as Array[Control]:
				check(screen.grow(1.0).encloses(part.get_global_rect()), "%s: %s is on the screen (%s)" % [size, part.name, part.get_global_rect()])
			for tile: ClothesTile in s.tiles:
				var l: Label = tile.name_label
				check(l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x <= l.size.x + 0.5, "%s: \"%s\" fits its card" % [size, l.text])
				check(tile.pill.get_global_rect().end.x <= tile.get_global_rect().end.x, "%s: so does what it costs" % size)
			var foot := s._panel.find_child("Foot", true, false) as Control
			check(foot.get_global_rect().end.y <= s._panel.get_global_rect().end.y + 1.0 and foot.size.y < 240.0, "%s, %s: the lower card keeps its size (%.0f)" % [size, slot, foot.size.y])
			if not s.swatches.is_empty():
				check(not s.swatches[-1].get_global_rect().intersects(s.deal.get_global_rect()), "%s: the colors end before the button" % size)
	root.size = Vector2i(1366, 1024)


## What is seen: every ware changes him, his own is as he was, and every hat gets its stand and its place.
func in_the_mirror() -> void:
	var s: ClothesShop = await open(9000)
	for i: int in ClothesStage.ON_STANDS.size():
		check(s.stage.room.find_child("Hat%d" % (i + 1), true, false) != null and s.stage.has_node("Shown_" + ClothesStage.ON_STANDS[i]), "%s stands in the shop" % ClothesStage.ON_STANDS[i])
	var body := s.stage.hero.find_child("Tamer", true, false) as MeshInstance3D
	for node: Node in s.stage.hero.find_children("*", "MeshInstance3D", true, false):
		var paint := (node as MeshInstance3D).get_surface_override_material(0) as ShaderMaterial
		if paint != null and paint.shader.resource_path == LookToon.HERO_SHADER:
			body = node as MeshInstance3D
			break
	var look := body.get_surface_override_material(0) as ShaderMaterial
	check(look.get_shader_parameter(&"dyed_a") == Vector4.ZERO and look.get_shader_parameter(&"dyed_b") == Vector4.ZERO, "his own clothes keep their own colors")
	for slot: String in ClothesList.SLOTS:
		s.open_shelf(slot)
		await wait_frames(1)
		for id: String in ClothesList.on_shelf(slot):
			s.try_on(id)
			check(s.stage.wearing[slot] == id, "%s is on him" % id)
			if slot == "hat":
				check(hat_on(s) == id, "%s sits on his head" % id)
			elif slot == "top":
				check(TopFit.worn_by(s.stage.hero) == ClothesList.top(id), "%s is over his shirt" % id)
				check(body.get_surface_override_material(TopFit.SURFACE).get_shader_parameter(&"shade_light") == Vector3.ONE, "%s in the shop's own light" % id)
		s.try_on("")
	check(look.get_shader_parameter(&"dyed_a") == Vector4.ZERO and look.get_shader_parameter(&"dyed_b") == Vector4.ZERO and hat_on(s).is_empty() and TopFit.worn_by(s.stage.hero).is_empty(), "and all of it comes off again")
