extends GameTest
## Router: Back retraces the trip, the menu clears it, and a switch that another scene change
## overtakes never leaves the game frozen behind the fade.

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	await back_retraces_the_trip()
	await menu_clears_the_trip()
	await overtaken_switch_recovers()
	await overtaken_menu_keeps_the_trip()
	await backspace_while_typing()
	await follows_a_change_made_around_it()
	await never_stuck_when_the_scene_never_comes()


func back_retraces_the_trip() -> void:
	await router.go("dex")
	await router.go("story")
	await router.back()
	check(router.current == "dex", "Back from story returns to dex (got %s)" % router.current)
	await router.back()
	check(router.current == GameRouter.MENU, "Back from dex returns to the menu (got %s)" % router.current)
	await router.back()
	check(router.current == GameRouter.MENU, "Back on the menu stays on the menu")


func menu_clears_the_trip() -> void:
	await router.go("dex")
	await router.go(GameRouter.MENU)
	await router.go("story")
	await router.back()
	check(router.current == GameRouter.MENU, "after going to the menu, Back from story goes to the menu, not dex (got %s)" % router.current)


func overtaken_switch_recovers() -> void:
	router.go("dex")
	# Something else changes the scene while the router waits for dex.
	change_scene_to_file(GameRouter.SCREENS["pack"])
	await until_router_idle()
	check(not router.is_busy(), "the router is not stuck busy")
	check(router.current == "pack", "the router follows the screen that is really showing (got %s)" % router.current)
	await router.back()
	check(router.current == GameRouter.MENU, "Back still works afterwards (got %s)" % router.current)


## If going to the menu is overtaken (the old screen stays), the trip is not forgotten.
func overtaken_menu_keeps_the_trip() -> void:
	await router.go("dex")
	await router.go("story")
	router.go(GameRouter.MENU)
	change_scene_to_file(GameRouter.SCREENS["story"])
	await until_router_idle()
	check(router.current == "story", "still on story after the overtaken switch (got %s)" % router.current)
	await router.back()
	check(router.current == "dex", "Back still goes to dex (got %s)" % router.current)
	await router.back()


## With a text field on screen (focused or not), Backspace deletes, never leaves; Escape still does.
func backspace_while_typing() -> void:
	await router.go("upload")
	await settle()
	var field := LineEdit.new()
	field.text = "Sparky Test"
	current_scene.add_child(field)
	await wait_frames(2)
	field.release_focus()
	await press_key(KEY_BACKSPACE)
	await settle()
	check(router.current == "upload", "Backspace with a text field on screen stays (got %s)" % router.current)
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == GameRouter.MENU, "Escape still goes back (got %s)" % router.current)


func until_router_idle() -> void:
	for i: int in 300:
		await process_frame
		if not router.is_busy():
			break
	await wait_frames(2)


## A scene changed by a script, not through the router, is followed: Back works from it.
func follows_a_change_made_around_it() -> void:
	await router.go("dex")
	change_scene_to_file(GameRouter.SCREENS["pack"])
	await wait_frames(3)
	check(router.current == "pack", "the router follows a scene change made around it (got %s)" % router.current)
	await router.back()
	check(router.current == GameRouter.MENU, "Back from it returns along the trip, to the menu (got %s)" % router.current)
	await router.go(GameRouter.MENU)


## If Godot never delivers the new scene, the router gives up after scene_timeout: not busy, the
## veil lifted, still on the screen that is showing.
func never_stuck_when_the_scene_never_comes() -> void:
	var real_change: Callable = router.change_scene
	var real_timeout: float = router.scene_timeout
	router.change_scene = func(_scene_path: String) -> Error:
		return OK  # says yes, but no scene ever comes
	router.scene_timeout = 0.3
	router.go("dex")
	for i: int in 120:
		await process_frame
		if not router.is_busy():
			break
	check(not router.is_busy(), "the router gives up waiting for a scene that never comes")
	check(router.current == GameRouter.MENU, "it stays on the screen that is showing (got %s)" % router.current)
	router.change_scene = real_change
	router.scene_timeout = real_timeout
	await router.go("dex")
	check(router.current == "dex", "switching works again afterwards (got %s)" % router.current)
	await router.back()
