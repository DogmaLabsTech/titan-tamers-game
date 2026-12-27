extends GameTest
## The pause menu's Team page and name page beyond what test_pause_menu.gd plays through: what a card and the big side
## say, the moves in words, and that no name is cut at either screen size; a card dragged by its dots onto another one,
## from the team to one at home, and by a finger; a finger that picks by letting go; who is shown, and who gets an item,
## after another copy of the game changed the team; the letter count, a surprise name and the hello after a new name;
## that a sleeping titan is whole. A made-up save of its own, never the player's.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const SAVE: String = '{"version": 1, "titans": [], "coins": 5, "bag": {"potion": 2}, "badges": [], "fighters": [{"uid": "a0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "a1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 0, "hurt": 999}, {"uid": "a2", "id": "abyssa", "nickname": "WWMMWWMMWWMM", "level": 14, "xp": 0, "hurt": 3}, {"uid": "a3", "id": "grovecolossus", "nickname": "", "level": 100, "xp": 0, "hurt": 0}]}'

## The same with a team of six and two at home.
const MANY: String = '{"version": 1, "titans": [], "coins": 5, "bag": {}, "badges": [], "fighters": [{"uid": "b0", "id": "blazehound", "nickname": "", "level": 6, "xp": 0, "hurt": 0}, {"uid": "b1", "id": "cinderpup", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "b2", "id": "bubbo", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "b3", "id": "zaplet", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "b4", "id": "thornbeast", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "b5", "id": "abyssa", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "b6", "id": "drageen", "nickname": "", "level": 5, "xp": 0, "hurt": 0}, {"uid": "b7", "id": "grovecolossus", "nickname": "", "level": 5, "xp": 0, "hurt": 0}]}'

var file: String


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/team-save.json" % checkout
	StoryPlace.force_on = true
	await open_team(SAVE)
	what_the_page_says()
	await no_name_is_cut()
	await a_card_is_dragged()
	await a_finger_picks_by_letting_go()
	await another_copy_changed_the_team()
	await another_copy_wrote_the_file()
	await the_name_page()
	await leave()
	await open_team(MANY)
	await from_the_team_to_home()
	await dragged_by_a_finger()
	await a_finger_scrolls()
	await words_go_away()
	await a_flight_with_a_controller()
	await who_is_worn_out()
	await a_berry_wakes_it()
	await other_buttons_while_moving()
	await leave()
	sleepers_keep_their_shape()
	await models_are_read_once_for_all()
	paused = false
	StoryPlace.force_on = false
	clear()


## Story Mode on a fresh file with `save` in it, its pause menu open on the Team page.
func open_team(save: String) -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(save)
	out.close()
	GameSave.of(root).use_file(file)
	await GameRouter.of(root).go("story")
	await settle()
	await wait_frames(5)
	menu().open()
	await wait_frames(3)
	menu().push(PauseTeam.make(menu()), "Team")
	await wait_frames(4)


func leave() -> void:
	menu().close()
	await wait_frames(2)
	await GameRouter.of(root).go("menu")
	await settle()


func clear() -> void:
	for f: String in [file, file + ".bak", file + ".tmp"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func menu() -> PauseMenu:
	return current_scene.get_node("PauseMenu") as PauseMenu


func team() -> PauseTeam:
	return menu().stack[-1] as PauseTeam


func uids() -> Array:
	return menu().party.fighters.map(func(f: Fighter) -> String: return f.uid)


func what_the_page_says() -> void:
	var t: PauseTeam = team()
	check(t.name_label.text == "Zorb" and t.level_label.text == "Level 6", "the big side says who it is (%s, %s)" % [t.name_label.text, t.level_label.text])
	check((t.type_pill.get_node("Row/Words") as Label).text == "Fire", "and its type")
	check(t.species_label.text == "Blazehound, goes first in a fight", "what kind it is and that it goes first (%s)" % t.species_label.text)
	check(t.hp_label.text == "Health 71 / 80", "its health (%s)" % t.hp_label.text)
	check(t.xp_label.text.ends_with(" to level 7"), "and what is left to the next level (%s)" % t.xp_label.text)
	check(t.move_names().size() == 3, "three moves (%s)" % ", ".join(t.move_names()))
	check(t.row(0).lead_badge != null and t.row(1).lead_badge == null, "only the first card says it goes first")
	check(t.row(1).hp_label.text == "Worn out" and not t.row(1).meter.visible, "a worn-out titan's card says so")
	t.show_fighter(1)
	check(t.stage.asleep and t.hp_label.text.begins_with("Worn out"), "and it sleeps in the big picture")
	t.show_fighter(3)
	check(not t.stage.asleep and t.xp_label.text == "Top level!" and is_equal_approx(t.xp_bar.value, 1.0), "at the top level the bar is full (%s)" % t.xp_label.text)
	var ids: Dictionary = {}
	for one: GameTitans.Titan in menu().party.titans.all():
		for id: String in one.moves:
			ids[id] = true
	for id: String in ids:
		var does: String = PauseTeam._does(menu().party.titans.get_move(id))
		check(not does.is_empty() and does.length() <= 13, "%s: what it does in a few words (%s)" % [id, does])
	t.show_fighter(0)


## Every name, on the cards and in the big side, fits its label (they clip) at both sizes.
func no_name_is_cut() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(4)
		var t: PauseTeam = team()
		for i: int in menu().party.fighters.size():
			t.show_fighter(i)
			await wait_frames(2)
			for l: Label in [t.row(i).name_label, t.name_label]:
				var wide: float = l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x
				check(wide <= l.size.x + 0.5, "%s fits at %s (%.0f in %.0f)" % [l.text, size, wide, l.size.x])
			for move: Node in t.moves.get_children():
				for l: Label in move.find_children("*", "Label", true, false):
					check(l.get_theme_font("font").get_string_size(l.text, HORIZONTAL_ALIGNMENT_LEFT, -1, l.get_theme_font_size("font_size")).x <= l.size.x + 0.5, "%s fits at %s" % [l.text, size])
			# (Measured each time: the page may still be sliding in.)
			var area: Rect2 = t.get_global_rect().grow(1.0)
			check(area.encloses(t.detail.get_global_rect()), "%s: the big side is on the page at %s" % [t.name_label.text, size])
			check(t.stage.size.y >= 230.0, "%s: the picture stays big at %s (%s)" % [t.name_label.text, size, t.stage.size])
	root.size = SIZES[0]
	await wait_frames(4)
	team().show_fighter(0)


## Presses the mouse on `from`, moves over `to` and lets go.
func drag(from: Control, to: Control) -> void:
	var start: Vector2 = centre_of(from)
	var end: Vector2 = centre_of(to)
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.button_mask = MOUSE_BUTTON_MASK_LEFT
	down.position = start
	down.pressed = true
	await send(down)
	for k: int in 6:
		var move := InputEventMouseMotion.new()
		move.button_mask = MOUSE_BUTTON_MASK_LEFT
		move.position = start.lerp(end, float(k + 1) / 6.0)
		move.relative = (end - start) / 6.0
		await send(move)
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	up.position = end
	await send(up)
	await wait_frames(3)


func a_card_is_dragged() -> void:
	await drag(team().row(0).grip, team().row(2).grip)
	check(uids() == ["a2", "a1", "a0", "a3"], "a card dragged by its dots onto another: they trade places (%s)" % [uids()])
	check(team().name_label.text == "Zorb" and team().selected == 2, "the one that moved is shown (%s)" % team().name_label.text)
	var saved: Array = (JSON.parse_string(FileAccess.get_file_as_string(file)) as Dictionary)["fighters"].map(func(f: Dictionary) -> String: return f["uid"])
	check(saved == ["a2", "a1", "a0", "a3"], "and it is saved (%s)" % [saved])
	await drag(team().row(1).grip, team().row(0))
	check(uids() == ["a2", "a1", "a0", "a3"], "a worn-out one dragged to the front stays")
	check(team().note.text.contains("worn out"), "and the page says why (%s)" % team().note.text)
	await drag(team().row(2).grip, team().row(0))
	check(uids() == ["a0", "a1", "a2", "a3"], "dragged back (%s)" % [uids()])
	await click(team().row(3).grip)
	check(team().selected == 3, "a click on the dots is a click on the card")


## The team stands in another order when the item is picked than when the item page was opened.
func another_copy_changed_the_team() -> void:
	team().show_fighter(0)
	team().item_button.pressed.emit()
	await wait_frames(3)
	check(menu().stack[-1] is PauseChoice, "Give item opens the items")
	var list: Array[Fighter] = menu().party.fighters
	var first: Fighter = list[0]
	list[0] = list[2]
	list[2] = first
	var others: int = list[0].hurt
	(menu().stack[-1] as PauseChoice).act.call("potion")
	check(first.hurt == 0, "the potion heals the titan it was picked for (%d)" % first.hurt)
	check(list[0].hurt == others, "not the one that stands in its old place")
	list[2] = list[0]
	list[0] = first
	menu().step_back()
	await wait_frames(3)
	check(menu().stack[-1] is PauseTeam, "back on the team")


## Another copy of the game traded a1 away meanwhile: moving two titans here takes that in, and the one that moved is
## still the one shown.
func another_copy_wrote_the_file() -> void:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	data["fighters"] = (data["fighters"] as Array).filter(func(f: Dictionary) -> bool: return f["uid"] != "a1")
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(JSON.stringify(data))
	out.close()
	await drag(team().row(3).grip, team().row(2).grip)
	check(uids() == ["a0", "a3", "a2"], "the other copy's change and this one's are both there (%s)" % [uids()])
	check(team().name_label.text == "Grovecolossus" and team().selected == 1, "the one that moved is shown (%s, %d)" % [team().name_label.text, team().selected])
	check(team().row(3) == null and team().row(2).uid == "a2", "and the list has the three that are left")


## A finger down on a card may be the start of a scroll: only letting go picks it.
func a_finger_picks_by_letting_go() -> void:
	team().show_fighter(0)
	var down := InputEventScreenTouch.new()
	down.position = centre_of(team().row(1))
	down.pressed = true
	await send(down)
	check(team().selected == 0, "a finger that lands on a card does not pick it yet (%d)" % team().selected)
	var up := InputEventScreenTouch.new()
	up.position = down.position
	await send(up)
	check(team().selected == 1, "letting go does (%d)" % team().selected)


func the_name_page() -> void:
	team().show_fighter(1)
	team().rename_button.pressed.emit()
	await wait_frames(3)
	var page: PauseRename = menu().stack[-1] as PauseRename
	check(page != null and page.tag_label.text == "Grovecolossus", "the tag says who it is")
	check(page.count_label.text == "0 of 12", "and the letters are counted (%s)" % page.count_label.text)
	page.key("A").pressed.emit()
	check(page.tag_label.text == "A" and page.count_label.text == "1 of 12", "a letter shows on the tag (%s, %s)" % [page.tag_label.text, page.count_label.text])
	for k: int in 12:
		page.key("B").pressed.emit()
	check(page.field.text.length() == 12 and page.note.text.contains("12"), "no more than twelve, and it says so (%s)" % page.note.text)
	var seen: Dictionary = {}
	for k: int in 12:
		var before: String = page.field.text
		page.idea_button.pressed.emit()
		check(page.field.text != before, "a new surprise each time (%s)" % page.field.text)
		seen[page.field.text] = true
	check(seen.size() > 2, "more than one of them (%s)" % [seen.keys()])
	for type: String in PauseRename.IDEAS:
		for idea: String in PauseRename.IDEAS[type]:
			check(idea.length() <= Party.NAME_LONGEST and idea == idea.strip_edges(), "%s can be kept" % idea)
	var name_now: String = page.field.text
	page.done_button.pressed.emit()
	await wait_frames(3)
	check(menu().stack[-1] is PauseTeam and team().name_label.text == name_now, "Done keeps it (%s)" % name_now)
	check(team().note.text == "Hello, %s!" % name_now, "and the page says hello (%s)" % team().note.text)


func mouse(at: Vector2, by: Vector2 = Vector2.ZERO) -> void:
	var move := InputEventMouseMotion.new()
	move.button_mask = MOUSE_BUTTON_MASK_LEFT
	move.position = at
	move.relative = by
	await send(move)


## A card held at the list's lower edge scrolls it, and can be let go on one at home.
func from_the_team_to_home() -> void:
	var t: PauseTeam = team()
	check(t.rows.has_node("AtHome") and t.row(7) != null, "two are at home")
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.button_mask = MOUSE_BUTTON_MASK_LEFT
	down.position = centre_of(t.row(1).grip)
	down.pressed = true
	await send(down)
	await mouse(down.position + Vector2(0.0, 30.0), Vector2(0.0, 30.0))
	var list: Rect2 = t.scroll.get_global_rect()
	await mouse(Vector2(down.position.x, list.end.y - 12.0), Vector2(0.0, 300.0))
	check(root.gui_is_dragging(), "the card is taken by its dots")
	var waited: int = 0
	var end: float = t.scroll.get_v_scroll_bar().max_value - t.scroll.size.y
	while t.scroll.scroll_vertical < end - 1.0 and waited < 4000:
		await process_frame
		waited += 1
	check(t.scroll.scroll_vertical >= end - 1.0, "held at the lower edge it scrolls the list to its end (%d of %d)" % [t.scroll.scroll_vertical, end])
	check(t.row(7)._swap.visible, "the card under it says it would trade places")
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	up.position = Vector2(down.position.x, list.end.y - 12.0)
	await send(up)
	await wait_frames(3)
	check(uids() == ["b0", "b7", "b2", "b3", "b4", "b5", "b6", "b1"], "one from home came into the team for it (%s)" % [uids()])
	check(not t.row(7)._swap.visible, "and no card is marked any more")


func dragged_by_a_finger() -> void:
	var t: PauseTeam = team()
	t.scroll.scroll_vertical = 0
	await wait_frames(3)
	var from: Vector2 = centre_of(t.row(0).grip)
	var to: Vector2 = centre_of(t.row(2).grip)
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	for k: int in 6:
		var move := InputEventScreenDrag.new()
		move.position = from.lerp(to, float(k + 1) / 6.0)
		move.relative = (to - from) / 6.0
		await send(move)
	check(t.scroll.scroll_vertical == 0, "a finger on the dots does not scroll the list")
	var up := InputEventScreenTouch.new()
	up.position = to
	await send(up)
	await wait_frames(3)
	check(uids().slice(0, 3) == ["b2", "b7", "b0"], "a finger drags a card too (%s)" % [uids()])


## A sleeping titan is the same model with its eyes shut: nothing of it is lost, and its head hangs. One that blinks in its
## idle move does not blink in its sleep.
func sleepers_keep_their_shape() -> void:
	for id: String in ["cinderpup", "blazehound", "bubbo", "zaplet", "stormzilla"]:
		var model := TitanModel.new()
		root.add_child(model)
		check(model.load_titan(id) == OK, "%s has a model" % id)
		var mesh := model.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D
		var awake: Mesh = mesh.mesh
		TeamSleep.put(model, id)
		check(mesh.mesh != awake and mesh.mesh.get_surface_count() == awake.get_surface_count(), "%s sleeps with all its parts" % id)
		var shut: bool = false
		for s: int in awake.get_surface_count():
			var before: Array = awake.surface_get_arrays(s)
			var after: Array = mesh.mesh.surface_get_arrays(s)
			check((before[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() == (after[Mesh.ARRAY_VERTEX] as PackedVector3Array).size(), "%s: part %d keeps its points" % [id, s])
			check(before[Mesh.ARRAY_BONES] == after[Mesh.ARRAY_BONES], "%s: part %d keeps its bones" % [id, s])
			shut = shut or (mesh.mesh.surface_get_material(s).resource_name == "TeamLash")
		check(shut, "%s has its eyes shut" % id)
		check(model.find_children("Sleep", "TeamSleep", true, false).size() == 1, "%s hangs its head" % id)
		if id == "stormzilla":
			_sleeps_through_its_blink(model, id)
		model.free()


func _sleeps_through_its_blink(model: TitanModel, id: String) -> void:
	var bones := model.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
	var eye: int = bones.find_bone("eye.L")
	var lash: int = bones.find_bone("lash.L")
	var blinks: int = 0
	var seen: int = 0
	for frame: int in roundi(model.animation_player().get_animation(TitanModel.IDLE).length * 30.0):
		model.hold(TitanModel.IDLE, frame / 30.0)
		blinks += int(bones.get_bone_pose_scale(lash).y > 0.5)
		(bones.get_node("Sleep") as TeamSleep)._process_modification_with_delta(0.0)
		seen += int(bones.get_bone_pose_scale(lash).y > 0.1 or not bones.get_bone_pose(eye).is_equal_approx(bones.get_bone_rest(eye)))
	check(blinks > 0 and seen == 0, "%s does not blink in its sleep (%d of its %d blinking frames show)" % [id, seen, blinks])


## A finger that starts on a card's body scrolls the list and picks nobody.
func a_finger_scrolls() -> void:
	var t: PauseTeam = team()
	t.scroll.scroll_vertical = 0
	await wait_frames(3)
	var before: int = t.selected
	var order: Array = uids()
	var from: Vector2 = centre_of(t.row(3).name_label)
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	for k: int in 8:
		var move := InputEventScreenDrag.new()
		move.position = from - Vector2(0.0, 20.0 * (k + 1))
		move.relative = Vector2(0.0, -20.0)
		await send(move)
	var up := InputEventScreenTouch.new()
	up.position = from - Vector2(0.0, 160.0)
	await send(up)
	await wait_frames(3)
	check(t.scroll.scroll_vertical > 60, "a finger on a card scrolls the list (%d)" % t.scroll.scroll_vertical)
	check(t.selected == before and uids() == order, "and picks and moves nobody")


## What was said goes by itself, and the highlight stays where it is.
func words_go_away() -> void:
	var t: PauseTeam = team()
	t._swap(2, 3)
	check(t.note.text.contains("traded places"), "it says who traded places (%s)" % t.note.text)
	await wait_frames(3)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	var held: Control = root.gui_get_focus_owner()
	check(held is TeamCard, "a card has the highlight")
	t.say("Something.", "swap")
	t._hush_after(PauseTeam.SAID)
	Engine.time_scale = 20.0
	var waited: int = 0
	while not t.note.text.is_empty() and waited < 4000:
		await process_frame
		waited += 1
	Engine.time_scale = 1.0
	check(t.note.text.is_empty() and not t._toast.visible, "and is quiet after a while")
	check(root.gui_get_focus_owner() == held, "the highlight stays where it was")


## Cards fly to their new places: the highlight's card is in sight when it lands, also when another swap comes between.
func a_flight_with_a_controller() -> void:
	var t: PauseTeam = team()
	t.flies = true
	t.row(0).grab_focus()
	await wait_frames(3)
	check(t.scroll.scroll_vertical == 0, "the list is at its top")
	t.row(7).grab_focus()
	await wait_frames(3)
	var mover: String = uids()[1]
	t._swap(1, 7)
	await wait_frames(6)
	check(not t._from.is_empty() and t.note.text.is_empty(), "the cards are on their way, and nothing is said yet")
	var highest_passed: int = 0
	for i: int in range(2, 7):
		highest_passed = maxi(highest_passed, t.row(i).z_index)
	check(mini(t.row(1).z_index, t.row(7).z_index) > highest_passed, "both cards that trade fly in front of the ones they pass (%d and %d, over %d)" % [t.row(7).z_index, t.row(1).z_index, highest_passed])
	await landed(t)
	check(uids()[7] == mover and t.note.text.contains("traded places"), "they are there, and it says so")
	var at: Rect2 = t.row(7).get_global_rect()
	check(t.row(7).has_focus() and t.scroll.get_global_rect().encloses(Rect2(at.position + Vector2(0.0, 4.0), at.size - Vector2(0.0, 8.0))), "the one that moved has the highlight and is seen whole (%s in %s)" % [at, t.scroll.get_global_rect()])
	t._swap(7, 0)
	await wait_frames(4)
	check(not t.row(0).lead_badge.visible, "the flag waits for the new first one")
	check(t.species_label.text.to_lower().ends_with("in the team"), "and so do the words (%s)" % t.species_label.text)
	check(t.row(2).get_mouse_filter_with_override() == Control.MOUSE_FILTER_IGNORE, "a finger meets no card that is on its way")
	t._swap(0, 2)
	await wait_frames(3)
	await landed(t)
	check(uids()[2] == mover and t.scroll.clip_contents and t.row(0).lead_badge.visible, "a second swap in the middle of a flight ends well")
	for i: int in 8:
		check(is_equal_approx(t.row(i).position.y, t._rest[i]) and t.row(i).position.x < 1.0, "card %d lies in its place" % i)
	check(t.row(2).get_mouse_filter_with_override() != Control.MOUSE_FILTER_IGNORE, "and the cards can be touched again")
	t._swap(0, 3)
	await wait_frames(3)
	t.rename_button.pressed.emit()
	await wait_frames(3)
	check(menu().stack.back() is PauseRename, "the name page opens in the middle of a flight")
	await landed(t)
	await press_button(JOY_BUTTON_B)
	await wait_frames(4)
	check(menu().stack.back() == t and t.scroll.clip_contents and t.row(0).lead_badge.visible, "and the list is whole when it is left")
	t.flies = false
	# The no goes by itself too, with the highlight on a card.
	t.party.fighters[1].hurt = 999
	t._swap(1, 0)
	await wait_frames(3)
	var held: Control = root.gui_get_focus_owner()
	check(held is TeamCard and t.row(1)._no, "a no: its card is red")
	Engine.time_scale = 20.0
	var waited: int = 0
	while not t.note.text.is_empty() and waited < 4000:
		await process_frame
		waited += 1
	Engine.time_scale = 1.0
	check(t.note.text.is_empty() and not t.row(1)._no and root.gui_get_focus_owner() == held, "and goes by itself, the highlight stays")
	check(t.row(1).face.asleep, "a worn-out one sleeps on its card")
	t.party.fighters[1].hurt = 0
	t.refresh()
	await wait_frames(2)


func landed(t: PauseTeam) -> void:
	var waited: int = 0
	while not t._from.is_empty() and waited < 4000:
		await process_frame
		waited += 1
	await wait_frames(3)


## Two are worn out, one of them in front: the no is about the one that would come to the front.
func who_is_worn_out() -> void:
	var t: PauseTeam = team()
	for i: int in [0, 3]:
		t.party.fighters[i].hurt = 999
	t.refresh()
	var asked: String = t.party.fighters[3].title()
	t._swap(3, 0)
	check(t.note.text.begins_with(asked), "moved to the front: it is the one named (%s)" % t.note.text)
	t._swap(0, 3)
	check(t.note.text.begins_with(asked), "and when the front one is moved onto it (%s)" % t.note.text)
	check(t.row(3)._no and not t.row(0)._no, "and its card is the red one")
	for i: int in [0, 3]:
		t.party.fighters[i].hurt = 0
	t.refresh()
	await wait_frames(2)


## TeamStudio: an awake and a sleeping card of one kind and the big picture all get the same read model; one nobody
## waits for is not read, and nothing is kept after.
func models_are_read_once_for_all() -> void:
	var cinderpup: GameTitans.Titan = GameTitans.of(root).get_titan("cinderpup")
	# In the cache already: the headless renderer cannot take a model's textures from another thread.
	var held: Resource = load(TitanModel.path_for("cinderpup"))
	check(held != null, "cinderpup has a model")
	var stage: TeamStage = TeamStage.make()
	stage.size = Vector2(400.0, 400.0)
	root.add_child(stage)
	stage.species = cinderpup
	stage.waits_for = "cinderpup"
	var faces: Array[TeamFace] = [TeamFace.make(cinderpup), TeamFace.make(cinderpup)]
	faces[1].sleep(true)
	for face: TeamFace in faces:
		root.add_child(face)
		face.add_to_group(TeamStudio.WAITING)
	TeamStudio._asked.assign(["cinderpup", "cinderpup~", "zaplet"])
	var before: int = TeamStudio.reads
	for id: String in ["cinderpup", "bubbo", "zaplet"]:
		TeamStudio.read(id)
	var others: bool = false
	var waited: int = 0
	while (stage.subject == null or not TeamStudio._asked.is_empty()) and waited < 4000:
		await process_frame
		waited += 1
		for id: String in ["bubbo", "zaplet"]:
			others = others or TeamStudio._reading.has(id) or TeamStudio._read.has(id)
	check(stage.model() != null and stage.waits_for.is_empty(), "the big picture has its model")
	# A key goes when it is served, or when no card waits for it: these two still wait here.
	check(waited < 4000, "both cards were served")
	check(TeamStudio.reads == before + 1, "its model was read once for all three (%d)" % (TeamStudio.reads - before))
	check(not others, "models nobody waits for were not read")
	for face: TeamFace in faces:
		face.free()
	stage.free()
	waited = 0
	while is_instance_valid(TeamStudio._one) and waited < 400:
		await process_frame
		waited += 1
	check(not is_instance_valid(TeamStudio._one), "the studio goes when all is done")
	check(TeamStudio._read.is_empty() and TeamStudio._queue.is_empty() and TeamStudio._reading.is_empty() and TeamStudio._asked.is_empty(), "and keeps no model")


## A worn-out titan that gets a berry wakes up, on its card and in the big picture; and nobody goes on with an attack
## it was left in.
func a_berry_wakes_it() -> void:
	var t: PauseTeam = team()
	t.party.fighters[1].hurt = 999
	t.refresh()
	t.show_fighter(1)
	check(t.stage.asleep and t.row(1).face.asleep, "worn out it sleeps")
	t.stage.hello()
	check(t.stage.model().animation_player().current_animation != "attack", "and is left alone")
	t.party.fighters[1].hurt = 0
	t.refresh()
	check(not t.stage.asleep and not t.row(1).face.asleep, "healed it is awake")
	t.stage.hello()
	check(t.stage.model().animation_player().current_animation == "attack", "and says hello")
	t.show_fighter(2)
	t.show_fighter(1)
	check(t.stage.model().animation_player().current_animation == TitanModel.IDLE, "come back to, it stands")
	await wait_frames(2)


## With a card lifted, the other buttons still work: they stop the picking first.
func other_buttons_while_moving() -> void:
	var t: PauseTeam = team()
	t.row(1).grab_focus()
	await wait_frames(2)
	t.move_button.pressed.emit()
	check(t.moving >= 0 and str(t.acts()).contains("Stop"), "a card is lifted")
	await wait_frames(6)
	t.rename_button.grab_focus()
	await wait_frames(2)
	check(not str(t.acts()).contains("Swap here"), "on Rename the line does not say Swap here (%s)" % [t.acts()])
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(menu().stack.back() is PauseRename and t.moving < 0, "Rename stops the picking and opens")
	await press_button(JOY_BUTTON_B)
	await wait_frames(4)
	check(menu().stack.back() == t, "and Back comes back")
