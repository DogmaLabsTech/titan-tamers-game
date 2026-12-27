extends DexTest
## The page of one owned titan opened over another screen (DexDetail.open_over): it shows that very one's name and level, also
## with two of a kind; Before and After go through the player's own; there is a spot for a team button that a controller
## reaches; B closes only the page and the screen under it is as it was.

const TEAM: Array[Array] = [["cinderpup", 4, ""], ["cinderpup", 7, "Sparky"], ["zaplet", 9, ""]]


func run() -> void:
	await two_of_a_kind()
	await the_slot_and_the_way_back()
	await alone_it_has_no_arrows()
	await glim_says_hello_once()
	await a_stage_tapped_under_grows()


## The menu screen stands for any other screen.
func _open(among: bool = true) -> DexDetail:
	router = GameRouter.of(root)
	titans = GameTitans.of(root)
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/dex-over-never-written.json")
	var own: Array[Fighter] = []
	var raw: Array = []
	for one: Array in TEAM:
		var f: Fighter = Fighter.make(titans, one[0], one[1])
		f.nickname = one[2]
		own.append(f)
		raw.append(f.to_dict())
	save.set_field("fighters", raw)
	if router.current != "multiplayer":
		await router.go("multiplayer")
		await settle()
	var page: DexDetail = DexDetail.open_over(current_scene as CanvasItem, own[0], own if among else ([] as Array[Fighter]))
	await wait_frames(2)
	return page


func two_of_a_kind() -> void:
	var page: DexDetail = await _open()
	check(page.visible and page.fighter.level == 4 and name_of(page) == "Cinderpup" and plate(page) == "Lv 4", "the first cinderpup: %s, %s" % [name_of(page), plate(page)])
	check(page.guide().is_talking() and page.model_view().shown_id() == "cinderpup", "with its hologram and Glim")
	# A dark one's page has it under its dust, and the plain one's after it does not.
	var view: DexModelView = page.model_view()
	page.show_fighter(Fighter.make(titans, "cinderpup" + GameTitans.DARK_MARK, 5))
	check(view.shown_id() == "cinderpup*" and under_dust(view) and name_of(page) == "Nightdust Cinderpup", "a dark cinderpup's hologram is dark (%s)" % name_of(page))
	page.show_fighter(page._among[0])
	check(view.shown_id() == "cinderpup" and not under_dust(view), "and the plain one's is plain again")
	var turned: Array[String] = []
	page.page_turned.connect(func(id: String) -> void: turned.append(id))
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(page.fighter.level == 7 and name_of(page) == "Sparky" and plate(page) == "Cinderpup, Lv 7", "the second has a name of its own: %s, %s" % [name_of(page), plate(page)])
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(page.titan_id == "zaplet" and turned.size() == 2 and (page.find_child("Where", true, false) as Label).text == "3 / 3", "then the zaplet, the last of three (%s)" % [turned])
	# A titan in the evolution line is a kind, not one of theirs: nothing to put on the team.
	page.show_fighter(page.fighter)
	page.show_titan(titans.get_titan("blazehound"))
	check(page.fighter == null and not page.team_slot.visible, "a kind that is not theirs has no team spot")
	page.close()
	await wait_frames(2)


func the_slot_and_the_way_back() -> void:
	var page: DexDetail = await _open()
	var pressed: Array[int] = [0]
	var button := Button.new()
	button.text = "On the team"
	button.custom_minimum_size = Vector2(0.0, DexPageParts.SLOT_TALL)
	button.pressed.connect(func() -> void: pressed[0] += 1)
	page.team_slot.add_child(button)
	page.relink()
	await wait_frames(2)
	var stage: Rect2 = (page.get_node("Panel/Stage") as Control).get_global_rect()
	check(button.is_visible_in_tree() and stage.encloses(button.get_global_rect()), "the button stands on the stage")
	await tap(button)
	check(pressed[0] == 1, "a finger presses it")
	page.first_button().grab_focus()
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == button, "a controller finds it (got %s)" % root.gui_get_focus_owner())
	var gone: Array[bool] = [false]
	page.closed.connect(func() -> void: gone[0] = true)
	await press_button(JOY_BUTTON_B)
	await wait_frames(3)
	check(gone[0] and not is_instance_valid(page) and router.current == "multiplayer", "B closes the page and leaves the screen under it (%s)" % router.current)


func alone_it_has_no_arrows() -> void:
	var page: DexDetail = await _open(false)
	check(not (page.get_node("Pager") as Control).visible, "with nobody to turn to there are no arrows")
	await press_key(KEY_E)
	check(page.fighter.level == 4, "and nothing turns")
	await tap(page.first_button())
	await wait_frames(3)
	check(not is_instance_valid(page) and router.current == "multiplayer", "Back closes it too")


func name_of(page: DexDetail) -> String:
	return (page.get_node("Head/Name") as Label).text


func plate(page: DexDetail) -> String:
	return (page.get_node("Head/NumberPlate/Number") as Label).text


## Each titan's page over another screen is a new one, but Glim says who it is only the first time.
func glim_says_hello_once() -> void:
	var hellos: int = 0
	for i: int in 3:
		var page: DexDetail = await _open()
		hellos += 1 if page.guide().text().contains("I'm Glim") else 0
		page.close()
		await wait_frames(2)
	check(hellos == 0, "the pages before said hello, these do not again (%d of 3)" % hellos)


## A stage in the evolution line: one they own is that very titan's page; else the count and the arrows stay where one was.
func a_stage_tapped_under_grows() -> void:
	var page: DexDetail = await _open()
	page.show_fighter(page._among[1])
	page.show_titan(titans.get_titan("blazehound"))
	check(where(page) == "2 / 3", "a kind that is not theirs: still the second of three (%s)" % where(page))
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(page.titan_id == "zaplet" and where(page) == "3 / 3", "and Next goes on from there (%s, %s)" % [page.titan_id, where(page)])
	page._on_stage_pressed("cinderpup")
	await wait_frames(2)
	check(page.fighter != null and page.fighter.level == 7 and where(page) == "2 / 3" and page.team_slot.visible, "a kind they have: the strongest of it (%s)" % where(page))
	page._on_stage_pressed("cinderpup")
	check(page.fighter != null and page.fighter.level == 7, "its own stage changes nothing")
	page.close()
	await wait_frames(2)


func where(page: DexDetail) -> String:
	return (page.get_node("Pager/WherePlate/Where") as Label).text


func under_dust(view: DexModelView) -> bool:
	return view.find_children("*", "MeshInstance3D", true, false).any(func(mesh: MeshInstance3D) -> bool:
		var look := mesh.get_surface_override_material(0) as ShaderMaterial if mesh.get_surface_override_material_count() > 0 else null
		return look != null and look.shader != null and look.shader.resource_path == NightDust.SHADER)
