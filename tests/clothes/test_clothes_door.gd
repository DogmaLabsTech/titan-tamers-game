extends GameTest
## The clothing shop's wagon in Hearthfield (ClothesDoor): the tamer walks along the path to its steps, its walls hold, the button
## opens the shop by controller and by finger and Back comes back to the same spot, with what was bought on; in another place it is
## not there.

const FILE: String = "user://tests/clothes-door.json"

var router: GameRouter


func run() -> void:
	DirAccess.make_dir_recursive_absolute("user://tests")
	StoryPlace.force_on = true
	router = GameRouter.of(root)
	clear()
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	f.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 300, "badges": ["first", "tide"], "flags": [],
		"fighters": [{"uid": "f0", "id": "driplet", "nickname": "", "level": 8, "xp": 0, "hurt": 0}, {"uid": "f1", "id": "magmite", "nickname": "", "level": 8, "xp": 0, "hurt": 0}]}))
	f.close()
	GameSave.of(root).use_file(FILE)
	await router.go("story")
	await settle()
	await wait_frames(10)
	await walk_to_it()
	await in_and_out()
	await not_elsewhere()
	await router.go(GameRouter.MENU)
	await settle()
	StoryPlace.force_on = false
	clear()


func clear() -> void:
	for tail: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(FILE + tail):
			DirAccess.remove_absolute(ProjectSettings.globalize_path(FILE + tail))


func story() -> StoryScreen:
	return current_scene as StoryScreen


func door() -> ClothesDoor:
	return story().get_node("ClothesDoor") as ClothesDoor


func at() -> Vector3:
	return story().tamer().global_position


## Holds the stick towards `to` until the tamer is there, or stuck for a second.
func walk(to: Vector3, near: float = 0.35) -> bool:
	var last: Vector3 = at()
	var still: int = 0
	for i: int in 600:
		var way := Vector2(to.x - at().x, to.z - at().z)
		if way.length() < near:
			break
		# The stick goes by the camera's way.
		way = way.normalized().rotated(story().tamer().view_yaw) * 0.9
		for axis: Array in [[JOY_AXIS_LEFT_X, way.x], [JOY_AXIS_LEFT_Y, way.y]]:
			var tilt := InputEventJoypadMotion.new()
			tilt.axis = axis[0]
			tilt.axis_value = axis[1]
			Input.parse_input_event(tilt)
		Input.flush_buffered_events()
		await physics_frame
		still = still + 1 if at().distance_to(last) < 0.004 else 0
		last = at()
		if still > 40:
			break
	for axis: JoyAxis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y]:
		var rest := InputEventJoypadMotion.new()
		rest.axis = axis
		await send(rest)
	await wait_frames(4)
	return Vector2(to.x - at().x, to.z - at().z).length() < near + 0.2


func walk_to_it() -> void:
	story().tamer().place_at(Vector3(8.0, 0.0, -0.6), 0.0)
	await wait_frames(6)
	check(not door().prompt.visible, "no button far off")
	check(await walk(ClothesDoor.STEP), "along the path to the steps (%s)" % at())
	check(door().prompt.visible, "the button is there")
	await walk(ClothesDoor.SPOT)
	check(at().x < ClothesDoor.SPOT.x - 1.0, "its walls hold (%s)" % at())
	check(await walk(ClothesDoor.STEP + Vector3(-1.0, 0.0, 0.6)), "and it can walk off again (%s)" % at())


func in_and_out() -> void:
	await walk(ClothesDoor.STEP)
	var was: Vector3 = at()
	await press_button(JOY_BUTTON_A)
	await settle()
	check(router.current == "clothes", "A opens the shop (%s)" % router.current)
	await press_button(JOY_BUTTON_B)
	await settle()
	await wait_frames(10)
	check(router.current == "story" and at().distance_to(was) < 0.6, "B comes back to the same spot (%s, was %s)" % [at(), was])
	check(not story().tamer().held and door().prompt.visible, "free to walk, and the button is there again")
	check(HatFit.worn_by(story().tamer()).is_empty(), "nothing on his head yet")
	await tap(door().prompt)
	await settle()
	check(router.current == "clothes", "a finger opens it too")
	var shop: ClothesShop = current_scene as ClothesShop
	await tap(shop.tile_of("trail-cap"))
	await tap(shop.deal)
	await tap(shop.tabs["shirt"])
	await tap(shop.tile_of("shirt-sea"))
	await tap(shop.get_node("BackButton") as Control)
	await settle()
	await wait_frames(6)
	var party: Party = (story().get_node("BattleLife") as BattleLife).party
	check(router.current == "story" and party.coins == 150 and party.clothes.has("trail-cap"), "the cap is paid (%d coins left)" % party.coins)
	check(HatFit.worn_by(story().tamer()) == "trail-cap", "and he walks out with it on")
	check(HeroClothes.outfit.get("shirt", "") == "", "the shirt he only tried on stays in the shop")


func not_elsewhere() -> void:
	var travel: PlaceTravel = story().get_node("PlaceTravel") as PlaceTravel
	travel.go_now("shellport")
	await wait_frames(6)
	check(not door().wagon.visible and door()._walls.collision_layer == 0, "in Shellport it is not there")
	story().tamer().place_at(ClothesDoor.STEP, 0.0)
	await wait_frames(4)
	check(not door().prompt.visible, "nor its button")
	check(HatFit.worn_by(story().tamer()) == "trail-cap", "his cap came along")
	travel.go_now(GamePlaces.HEARTHFIELD)
	await wait_frames(6)
	check(door().wagon.visible and door()._walls.collision_layer == 1, "back home it is")
