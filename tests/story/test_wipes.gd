extends PlacesKit
## A change of screen and a trip by signpost close the same circle before anything moves; a building's door never does
## (it keeps its soft change). An old save of this test's own (PlacesKit), never the player's.


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/wipes.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	write(SAVE)
	await changing_screens()
	await a_long_frame_is_not_skipped()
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
	await router.back()
	check(router.current == GameRouter.MENU, "Back returns to the menu")
	check(not veil.visible and is_zero_approx(veil.color.a) and veil.mouse_filter == Control.MOUSE_FILTER_IGNORE, "the player has the screen back")
	check(veil.material is ShaderMaterial, "the router draws the circle")
	await router.go("story")
	await settle()
	router.change_scene = change
	check(router.current == "story" and life().party.coins == 900, "Story Mode opens with the old save's coins")


## The frame after a screen is loaded is a long one. The circle still opens step by step after it.
func a_long_frame_is_not_skipped() -> void:
	var veil: ColorRect = router._veil
	veil.color.a = 1.0
	var state: Dictionary = {"steps": 0, "over": false}
	var open: Callable = func() -> void:
		await router._fade_to(0.0)
		state["over"] = true
	open.call()
	OS.delay_msec(400)
	while not state["over"] and state["steps"] < 1000:
		await process_frame
		state["steps"] += 1
	check(state["steps"] >= 4, "a frame of 0.4 s does not swallow the circle's 0.18 s (%d frames)" % state["steps"])
	router.fade_time = 0.0


func through_a_door() -> void:
	var door: Array[Vector3] = doors().houses.door_of(0)
	tamer().place_at(door[0] + door[1] * 3.0, atan2(door[1].x, door[1].z))
	screen().camera().snap()
	await steps(4)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	key.pressed = true
	await send(key)
	await until(func() -> bool: return doors().trip != BuildingDoors.Trip.OUTSIDE, "walking through the door")
	check(not router._veil.visible and not (travel().get_node("Fade/Veil") as ColorRect).visible, "no circle at a door")
	check((doors()._change as SoftChange).is_changing(), "the door keeps its soft change")
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "the room")
	key.pressed = false
	await send(key)
	tamer().back_to_start()
	await steps(4)


func by_signpost() -> void:
	tamer().place_at(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	await steps(4)
	await press_button(JOY_BUTTON_A)
	await steps(2)
	await tap(travel().choices.get_node("Shellport") as Button)
	var veil: ColorRect = travel().get_node("Fade/Veil") as ColorRect
	await until(func() -> bool: return travel().area == "shellport", "the trip")
	check(veil.visible and veil.color == GameTheme.INK and tamer().held, "the circle is closed for the move")
	check((veil.material as ShaderMaterial).shader == (router._veil.material as ShaderMaterial).shader, "the same circle as the router's")
	await until(func() -> bool: return not travel().travelling(), "the end of the trip")
	check(not veil.visible and not tamer().held, "the player can walk there")
