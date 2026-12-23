extends DexTest
## Opening a caught titan shows its card, name, type, stats, moves and evolution line, and "Drawn by
## a drawing" exactly on the drawn titans; a titan not caught shows only "???" and gives nothing away. The
## evolution line opens the other stages. Every titan's detail fits on 4:3 and 16:9.


func run() -> void:
	await caught_titan()
	await locked_titan()
	await clues()
	await pages_turn()
	await highlight_stays_when_the_page_turns()
	await grid_rests_under_an_open_page()
	await dark_area_closes_only_on_a_tap()
	await every_titan_fits()


## blazehound caught with cinderpup; emberclaw (its next stage) not caught.
func caught_titan() -> void:
	var dex: TitanDex = await open_dex(["cinderpup", "blazehound"])
	await tap(cell_of(dex, "blazehound"))
	await wait_frames(2)
	var detail: DexDetail = dex.detail
	var t: GameTitans.Titan = titans.get_titan("blazehound")
	check(detail.visible and detail.titan_id == "blazehound", "a tap on a caught card opens its detail")
	check(text_of(detail, "Name") == "Blazehound", "the detail shows the name")
	check(text_of(detail, "TypeName") == "Fire", "the detail shows the type (got %s)" % text_of(detail, "TypeName"))
	var card: TextureRect = detail.find_child("Card", true, false) as TextureRect
	check(card.texture == null, "the card picture is not loaded while the 3D model shows")
	check(not card.visible and detail.model_view().shown_id() == "blazehound", "blazehound has a 3D model: it shows in place of the card (tests/dex/test_dex_model.gd)")
	check(detail.find_child("DrawnBy", true, false) == null, "a titan that did not begin as a drawing says nothing of one")
	for key: String in DexBook.STAT_NAMES:
		var bar: MenuMeter = detail.find_child("StatBar_" + key, true, false) as MenuMeter
		check(text_of(detail, "StatValue_" + key) == str(DexBook.stat(t, key)), "%s shows as %d" % [key, DexBook.stat(t, key)])
		check(await until(func() -> bool: return is_equal_approx(bar.value, detail.stat_share(t, key))), "the %s bar fills up to its share (%.2f, got %.2f)" % [key, detail.stat_share(t, key), bar.value])
	var move_names: PackedStringArray = []
	for pill: Node in detail.find_child("Moves", true, false).get_children():
		move_names.append(text_of(pill, "Words"))
	var expected: PackedStringArray = []
	for move_id: String in t.moves:
		expected.append(titans.get_move(move_id).name)
	check(move_names == expected, "the moves are %s (got %s)" % [expected, move_names])
	check(text_of(detail, "Flavor") == t.flavor and text_of(detail, "Lore") == t.lore, "the left page says what blazehound is like")
	check(text_of(detail, "Number") == "No. 2" and text_of(detail, "Where") == "2 / %d" % titans.count(), "its number is 2 (got %s, %s)" % [text_of(detail, "Number"), text_of(detail, "Where")])
	var stages: Array[Button] = detail.evolution_buttons()
	var stage_ids: PackedStringArray = []
	for b: Button in stages:
		stage_ids.append(str(b.get_meta("titan")))
	check(stage_ids == PackedStringArray(["cinderpup", "blazehound", "emberclaw"]), "the evolution line is cinderpup, blazehound, emberclaw (got %s)" % stage_ids)
	if stages.size() == 3:
		check((stages[2].find_child("Name", true, false) as Label).text == DexDetail.UNKNOWN, "an evolution not caught yet is ???")
		await tap(stages[0])
		await wait_frames(2)
		check(detail.titan_id == "cinderpup" and text_of(detail, "Name") == "Cinderpup", "tapping cinderpup in the line shows cinderpup")
		check(not card.visible and detail.model_view().shown_id() == "cinderpup", "cinderpup has a 3D model too: it shows in place of the card")
		await tap(detail.evolution_buttons()[2])
		await wait_frames(2)
		check(detail.titan_id == "emberclaw" and detail.is_locked() and text_of(detail, "Name") == DexDetail.UNKNOWN, "tapping a stage not caught shows only ???")
	await tap(dex.detail.first_button())
	await wait_frames(2)
	check(not detail.visible and router.current == "dex", "Back in the detail closes it and stays in the dex")


## A titan not caught (magmaw): tapping its card shows "???" and the hint, and none of its name,
## type, stats, moves or evolution.
func locked_titan() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	var t: GameTitans.Titan = titans.get_titan("magmaw")
	await tap(cell_of(dex, "magmaw"))
	await wait_frames(2)
	var detail: DexDetail = dex.detail
	check(detail.visible and detail.is_locked(), "a tap on a card not caught opens the ??? view")
	check(text_of(detail, "Name") == DexDetail.UNKNOWN, "the name is ???")
	check((detail.find_child("Locked", true, false) as Label).visible, "the ??? view says how to see it")
	var card: TextureRect = detail.find_child("Card", true, false) as TextureRect
	check(card.self_modulate == DexDetail.SILHOUETTE, "the picture is a dark shape")
	for node_name: String in ["Tags", "Stats", "Moves", "Evolution", "MovesHeading", "EvolutionHeading", "Flavor", "Lore", "Hello"]:
		check(not (detail.find_child(node_name, true, false) as Control).is_visible_in_tree(), "the ??? view hides %s" % node_name)
	check(card.material is ShaderMaterial and (card.material as ShaderMaterial).shader.resource_path == DexLook.SHAPE, "the shape is drawn as ink: none of its colours show")
	for label: Label in visible_labels(detail):
		check(not label.text.containsn(t.name) and not label.text.containsn(DexBook.type_name(t.type)), "the ??? view never shows the name or type (%s)" % label.text)
	await click(dex.detail.first_button())
	await wait_frames(2)
	check(not detail.visible, "a click on Back closes the ??? view")


## The page of a titan not caught yet says where to look: a wild place the player can go to, or their own titan that turns
## into it (then its line shows too); never a place they have not been to.
func clues() -> void:
	var dex: TitanDex = await open_dex(["blazehound"])
	var said: Dictionary[String, String] = {}
	for id: String in ["mossling", "magmite", "emberclaw", "splashfin", "hackeen", "grovecolossus"]:
		dex.open_titan(id)
		await wait_frames(2)
		said[id] = text_of(dex.detail, "Clue")
		check((dex.detail.find_child("Clue", true, false) as Label).is_visible_in_tree(), "%s has a clue" % id)
		check((dex.detail.find_child("Evolution", true, false) as Control).visible == (id == "emberclaw"), "%s: only the line of a titan of theirs shows" % id)
	check(said["mossling"].contains(GamePlaces.PLACES[GamePlaces.HEARTHFIELD]["wild"]), "mossling: look near home (%s)" % said["mossling"])
	check(said["emberclaw"].contains("Blazehound") and said["emberclaw"].contains(str(titans.get_titan("blazehound").evolves_at_level)), "emberclaw: their Blazehound turns into it (%s)" % said["emberclaw"])
	check(said["splashfin"] == DexClue.FAR, "splashfin lives where they have not been (%s)" % said["splashfin"])
	check(said["grovecolossus"] == DexClue.GROWS_FROM, "grovecolossus grows from one they do not have (%s)" % said["grovecolossus"])
	check(said["hackeen"] == DexClue.NOWHERE, "hackeen is nowhere in the wild (%s)" % said["hackeen"])
	GameSave.of(root).set_field("badges", ["first", 7])
	dex.detail.close()
	dex.open_titan("splashfin")
	await wait_frames(2)
	check(text_of(dex.detail, "Clue").contains(GamePlaces.title("shellport")), "with the first badge the clue names the next place (%s)" % text_of(dex.detail, "Clue"))
	# The rare ones are told only after the ending.
	var every: Array[String] = ["first", "tide", "ember", "gale", "star"]
	GameSave.of(root).set_field("badges", every)
	for done: bool in [false, true]:
		GameSave.of(root).set_field("flags", [StoryLife.GAME_COMPLETE] if done else [])
		dex.detail.close()
		dex.open_titan("obsidraan")
		await wait_frames(2)
		var clue: String = text_of(dex.detail, "Clue")
		check(clue.contains(GamePlaces.title("starfall-summit")) if done else clue == DexClue.NOWHERE, "obsidraan, the story %s: %s" % ["done" if done else "not done", clue])
	dex.detail.close()


## The controller's highlight on a button that the next page does not have goes to one it has.
func highlight_stays_when_the_page_turns() -> void:
	var dex: TitanDex = await open_dex(["magmite", "coalcub"])
	dex.open_titan("magmite")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(3)
	dex.detail.evolution_buttons()[0].grab_focus()
	for turn: int in 4:
		await press_button(JOY_BUTTON_RIGHT_SHOULDER)
		await wait_frames(4)
		var on: Control = root.gui_get_focus_owner()
		check(on != null and on.is_visible_in_tree() and dex.detail.is_ancestor_of(on), "on %s the highlight is on a button of its page (got %s)" % [dex.detail.titan_id, on])
	dex.detail.close()
	await wait_frames(2)


## Under an open page nothing of the grid is drawn, so no card can stand out over it; closing brings it back.
func grid_rests_under_an_open_page() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	await click(cell_of(dex, "cinderpup"))
	await wait_frames(3)
	check(dex.detail.visible and is_zero_approx(dex.scroll.modulate.a), "the cards are not drawn under an open page")
	dex.detail.close()
	await wait_frames(2)
	check(is_equal_approx(dex.scroll.modulate.a, 1.0), "they are back when it closes")


## Before and After, by finger, by the shoulder buttons and by Q and E, go through every titan in order and round the ends,
## also to those not caught; the leaf that is turned ends by itself; closing leads to the card of the titan shown last.
func pages_turn() -> void:
	var dex: TitanDex = await open_dex(["cinderpup", "blazehound"])
	var ids: PackedStringArray = all_ids()
	dex.open_titan(ids[0])
	await wait_frames(2)
	await tap(dex.detail.find_child("After", true, false) as Control)
	await wait_frames(2)
	check(dex.detail.titan_id == ids[1], "After turns to %s (got %s)" % [ids[1], dex.detail.titan_id])
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(dex.detail.titan_id == ids[2] and dex.detail.is_locked(), "the right shoulder button turns to %s, not caught (got %s)" % [ids[2], dex.detail.titan_id])
	await press_key(KEY_Q)
	await press_key(KEY_Q)
	await press_key(KEY_Q)
	await wait_frames(2)
	check(dex.detail.titan_id == ids[ids.size() - 1], "three back goes round to the last, %s (got %s)" % [ids[ids.size() - 1], dex.detail.titan_id])
	var leaf: Control = dex.detail.get_node("Leaf") as Control
	check(await until(func() -> bool: return not leaf.visible), "the turned leaf is gone after a moment")
	check(leaf.mouse_filter == Control.MOUSE_FILTER_IGNORE, "the turned leaf is never in the way of a press")
	await press_button(JOY_BUTTON_B)
	await wait_frames(3)
	var last: Button = dex.cells[dex.cells.size() - 1]
	check(root.gui_get_focus_owner() == last, "closing puts the highlight on the last card (got %s)" % root.gui_get_focus_owner())
	check(dex.scroll.get_global_rect().intersects(last.get_global_rect()), "and that card is on the page")
	await press_key(KEY_E)
	await wait_frames(2)
	check(not dex.detail.visible, "turning the page does nothing while no titan is open")


## A press on the panel let go over the dark area keeps the view open; a click on the dark area
## closes it.
func dark_area_closes_only_on_a_tap() -> void:
	var dex: TitanDex = await open_dex(["cinderpup"])
	dex.open_titan("cinderpup")
	await wait_frames(2)
	var panel: Control = dex.detail.get_node("Panel") as Control
	var on_panel: Vector2 = centre_of(panel)
	var panel_rect: Rect2 = panel.get_global_rect()
	var dark: Vector2 = root.get_final_transform() * Vector2(panel_rect.position.x + 200.0, (panel_rect.end.y + root.get_visible_rect().end.y) / 2.0)
	var press := InputEventMouseButton.new()
	press.button_index = MOUSE_BUTTON_LEFT
	press.position = on_panel
	press.pressed = true
	await send(press)
	var slide := InputEventMouseMotion.new()
	slide.position = dark
	slide.button_mask = MOUSE_BUTTON_MASK_LEFT
	await send(slide)
	var release := InputEventMouseButton.new()
	release.button_index = MOUSE_BUTTON_LEFT
	release.position = dark
	await send(release)
	await wait_frames(2)
	check(dex.detail.visible, "a press on the panel let go over the dark area keeps the view open")
	for pressed: bool in [true, false]:
		var click_dark := InputEventMouseButton.new()
		click_dark.button_index = MOUSE_BUTTON_LEFT
		click_dark.position = dark
		click_dark.pressed = pressed
		await send(click_dark)
	await wait_frames(2)
	check(not dex.detail.visible, "a click on the dark area closes the view")


## With every titan caught: each detail shows the right name and the Drawn by line exactly on
## The drawn titans, and everything in it sits inside its panel, without overlaps, at both sizes.
func every_titan_fits() -> void:
	var dex: TitanDex = await open_dex(all_ids())
	var drawn_titans: int = 0
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		for t: GameTitans.Titan in titans.all():
			dex.open_titan(t.id)
			await wait_frames(2)
			var drawn: Label = dex.detail.find_child("DrawnBy", true, false) as Label
			check((drawn != null) == t.from_drawing and (drawn == null or drawn.is_visible_in_tree() and drawn.text == DexDetail.DRAWN_BY), "%s: the line shows only on the drawn titans" % t.id)
			if t.from_drawing and size == SIZES[0]:
				drawn_titans += 1
			check(text_of(dex.detail, "Name") == t.name, "%s: the detail shows its name" % t.id)
			check_fits(dex.detail, "%s %s" % [size, t.id])
			dex.detail.close()
	check(drawn_titans >= 1, "at least one titan began as a drawing (got %d)" % drawn_titans)
	root.size = BASE_SIZE


func check_fits(detail: DexDetail, what: String) -> void:
	var panel: Rect2 = (detail.get_node("Panel") as Control).get_global_rect()
	check(root.get_visible_rect().encloses(panel), "%s: the panel is on screen" % what)
	check(not (detail.get_node("CloseButton") as Control).get_global_rect().intersects(panel), "%s: Back is clear of the panel" % what)
	check((detail.get_node("CloseButton") as Control).size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: a finger finds Back over the open page" % what)
	check((detail.get_node("CloseButton") as Control).get_theme_stylebox("normal") is StyleBoxTexture, "%s: and it is of paper" % what)
	for label: Label in visible_labels(detail.get_node("Panel")):
		check(panel.encloses(label.get_global_rect()), "%s: %s (%s) is inside the panel" % [what, label.name, label.text])
		if label.text.find("\n") < 0 and label.autowrap_mode == TextServer.AUTOWRAP_OFF:
			check(text_fits(label), "%s: %s fits (%s)" % [what, label.name, label.text])
	var info: Rect2 = (detail.find_child("Info", true, false) as Control).get_global_rect()
	var card: Rect2 = (detail.find_child("CardFrame", true, false) as Control).get_global_rect()
	check(not info.intersects(card), "%s: the card and the facts do not overlap" % what)
	var bottom: float = 0.0
	for part: Node in detail.find_child("Info", true, false).get_children():
		if (part as Control).visible:
			bottom = maxf(bottom, (part as Control).get_global_rect().end.y)
	check(bottom <= panel.end.y, "%s: the facts end inside the panel" % what)


func cell_of(dex: TitanDex, id: String) -> Button:
	for cell: Button in dex.cells:
		if str(cell.get_meta("titan")) == id:
			return cell
	return null


func text_of(node: Node, node_name: String) -> String:
	var label: Label = node.find_child(node_name, true, false) as Label
	return "" if label == null else label.text
