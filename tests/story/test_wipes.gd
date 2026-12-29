extends PlacesKit
## A screen, a door and a trip by signpost close the same circle before moving the player.
## An old save of this test's own (PlacesKit), never the player's.


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/wipes.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	write(SAVE)
	await changing_screens()
	await through_a_door()
	await by_signpost()
	check(FileAccess.get_file_as_string(file) == SAVE, "the trips leave the old save alone")
	clear()


func changing_screens() -> void:
	var veil: ColorRect = router._veil
	check(not veil.visible, "the circle stays out of sight at rest")
	await router.go(GameRouter.MENU)
	await settle()
	router.go("story")
	check(current_scene == null and is_zero_approx(veil.modulate.a), "zero time changes the scene at once without drawing")
	await settle()
	check(router.current == "story" and not veil.visible, "the new screen is clear")
	var change: Callable = router.change_scene
	router.change_scene = func(path: String) -> Error:
		check(veil.visible and veil.color == GameTheme.INK and veil.modulate.a == 1.0, "the ink covers the change")
		check(router.is_busy() and veil.mouse_filter == Control.MOUSE_FILTER_STOP, "a tap has to wait")
		return change.call(path)
	var defaults := GameRouter.new()
	router.fade_time = defaults.fade_time
	defaults.free()
	check(router.fade_time == 0.18, "each half still takes 0.18 seconds")
	router.back()
	await settle()
	check(router.current == GameRouter.MENU, "Back returns to the menu")
	var menu := current_scene as MainMenu
	menu.skip_intro()
	await click(menu.front_card())
	await settle()
	router.change_scene = change
	check(router.current == "story" and life().party.coins == 900, "Story Mode opens with the old save's coins")
	check(not veil.visible and veil.mouse_filter == Control.MOUSE_FILTER_IGNORE, "the player has the screen back")
	check(veil.material is ShaderMaterial, "the router draws the circle")


func through_a_door() -> void:
	var door: Array[Vector3] = TownLayout.door_of(0)
	tamer().place_at(door[0] + door[1] * 3.0)
	screen().camera().snap()
	await steps(4)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	key.pressed = true
	await send(key)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.GOING_IN, "walking through the door")
	await steps(3)
	check(doors().darkness() > 0.0 and doors().darkness() < 1.0, "the circle closes as the tamer walks")
	key.pressed = false
	await send(key)
	var veil: ColorRect = doors().get_node("Fade/Veil") as ColorRect
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.COMING_IN, "the room")
	covered(veil, "a door")
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "the circle to open")
	check(not veil.visible and not tamer().held, "the player can walk inside")
	tamer().back_to_start()


func by_signpost() -> void:
	tamer().place_at(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	await steps(4)
	await press_button(JOY_BUTTON_A)
	await steps(2)
	await tap(travel().choices.get_node("Shellport") as Button)
	var veil: ColorRect = travel().get_node("Fade/Veil") as ColorRect
	await until(func() -> bool: return travel().area == "shellport", "Shellport")
	covered(veil, "the signpost")
	await until(func() -> bool: return not travel().travelling(), "the end of the trip")
	check(not veil.visible and not tamer().held, "the player can walk in Shellport")


func covered(veil: ColorRect, where: String) -> void:
	check(veil.visible and veil.color == GameTheme.INK and tamer().held, "%s: the circle is closed for the move" % where)
	check(veil.material is ShaderMaterial and (veil.material as ShaderMaterial).shader == (router._veil.material as ShaderMaterial).shader,
		"%s: the same circle as the router's" % where)
