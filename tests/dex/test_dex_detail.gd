extends DexTest
## Opening a caught titan shows its name and four tabs: what it is like, its stats and moves, where it lives on the map
## and its evolution line, with "Began as a drawing" exactly on the drawn ones; a titan not caught shows only "???" and a clue
## and gives nothing away. The evolution line opens the other stages. Every titan's page fits on every tab on 4:3 and 16:9.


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
	check(text_of(detail, "TypeName") == "Fire titan", "the detail shows the type (got %s)" % text_of(detail, "TypeName"))
	var card: TextureRect = detail.find_child("Card", true, false) as TextureRect
	check(card.texture == null, "the card picture is not loaded while the 3D model shows")
	check(not card.visible and detail.model_view().shown_id() == "blazehound", "blazehound has a 3D model: it shows in place of the card (tests/dex/test_dex_model.gd)")
	check(detail.find_child("DrawnBy", true, false) == null, "a titan that did not begin as a drawing says nothing of one")
	check(text_of(detail, "Flavor") == t.flavor, "About says what blazehound is like")
	for fact: String in ["Loves", "Fun"]:
		var says: String = DexTalk.fact("blazehound", fact.to_lower())
		check(not says.is_empty() and text_of(detail.find_child(fact, true, false), "Words") == says, "and what it %s (%s)" % [fact, says])
	check(shown_tab(detail) == "about", "the page opens at About")
	await tap(detail.tab_button("power"))
	check(shown_tab(detail) == "power", "a tap on Power shows its stats (got %s)" % shown_tab(detail))
	for key: String in DexBook.STAT_NAMES:
		check(text_of(detail, "StatValue_" + key) == str(DexBook.stat(t, key)), "%s shows as %d" % [key, DexBook.stat(t, key)])
		var pips: int = (detail.find_child("StatPips_" + key, true, false) as DexFacts.DexPips).full
		check(pips >= 1 and pips <= DexFacts.PIPS and pips == DexFacts.pips_of(DexBook.stat(t, key), DexBook.stat_maxes(titans)[key]), "%s fills %d pips" % [key, pips])
	for key: String in DexBook.STAT_NAMES:
		check(DexFacts.pips_of(DexBook.stat_maxes(titans)[key], DexBook.stat_maxes(titans)[key]) == DexFacts.PIPS, "the best %s of all fills every pip" % key)
	check(text_of(detail.find_child("Strong", true, false), "Words") == "Nature" and text_of(detail.find_child("Weak", true, false), "Words") == "Water", "fire is strong against nature and weak to water")
	var move_names: PackedStringArray = []
	for pill: Node in detail.find_child("Moves", true, false).get_children():
		move_names.append(text_of(pill, "Words"))
	var expected: PackedStringArray = []
	for move_id: String in t.moves:
		expected.append(titans.get_move(move_id).name)
	check(move_names == expected, "the moves are %s (got %s)" % [expected, move_names])
	check(text_of(detail, "Number") == "No. 2" and text_of(detail, "Where") == "2 / %d" % titans.count(), "its number is 2 (got %s, %s)" % [text_of(detail, "Number"), text_of(detail, "Where")])
	await tap(detail.tab_button("home"))
	var map: DexMap = detail.find_child("Map", true, false) as DexMap
	check(shown_tab(detail) == "home" and map.lit() == PackedStringArray(["cinder-hollow"]), "Home lights up Cinder Hollow on the map (got %s)" % map.lit())
	check(text_of(detail.find_child("Spot_cinder-hollow", true, false), "Words").contains(str(GamePlaces.PLACES["cinder-hollow"]["wild"])), "and names the wild area")
	check(detail.evolution_buttons().is_empty(), "the evolution line waits on its own tab")
	await tap(detail.tab_button("grows"))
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
		check(shown_tab(detail) == "about", "a new titan starts at About")
		check(not card.visible and detail.model_view().shown_id() == "cinderpup", "cinderpup has a 3D model too: it shows in place of the card")
		await tap(detail.tab_button("grows"))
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
	for node_name: String in ["Tabs", "Hello", "Stats", "Moves", "Evolution", "Flavor", "Lore", "Match", "Ways"]:
		var part: Control = detail.find_child(node_name, true, false) as Control
		check(part == null or not part.is_visible_in_tree(), "the ??? view hides %s" % node_name)
	check(card.material is ShaderMaterial and (card.material as ShaderMaterial).shader.resource_path.ends_with("holo_shape.gdshader"), "the shape is only an outline of light: none of its colours show")
	for label: Label in visible_labels(detail):
		check(not label.text.containsn(t.name) and not label.text.containsn(DexBook.type_name(t.type)), "the ??? view never shows the name or type (%s)" % label.text)
	check(not detail.guide().text().containsn(t.name) and not detail.guide().text().containsn(t.type), "nor does Glim say it (%s)" % detail.guide().text())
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
		check(dex.detail.evolution_buttons().is_empty() == (id != "emberclaw"), "%s: only the line of a titan of theirs shows" % id)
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
	dex.detail.open_tab("grows")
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
## also to those not caught; closing leads to the card of the titan shown last.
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


## With every titan caught: each page shows the right name and the line "Began as a drawing" exactly on the drawn titans, and everything
## on every tab sits inside its sheet of paper, without overlaps, at both sizes; so do Glim's words.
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
			check(text_of(dex.detail, "Name") == t.name, "%s: the page shows its name" % t.id)
			for tab: String in DexDetail.TABS:
				dex.detail.open_tab(tab)
				await wait_frames(1)
				check_fits(dex.detail, "%s %s %s" % [size, t.id, tab])
			dex.detail.close()
	check(drawn_titans >= 1, "at least one titan began as a drawing (got %d)" % drawn_titans)
	# And one not caught, with a clue, a map and the ones it grows from.
	dex = await open_dex(["cinderpup", "blazehound"])
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		for t: GameTitans.Titan in titans.all():
			dex.open_titan(t.id)
			await wait_frames(2)
			check_fits(dex.detail, "%s %s not caught" % [size, t.id])
			dex.detail.close()
	root.size = BASE_SIZE


func check_fits(detail: DexDetail, what: String) -> void:
	var screen: Rect2 = root.get_visible_rect()
	var panel: Rect2 = (detail.get_node("Panel") as Control).get_global_rect()
	var guide: Rect2 = detail.guide().get_global_rect()
	var close: Control = detail.get_node("CloseButton") as Control
	check(screen.encloses(panel) and screen.encloses(guide), "%s: the page is on screen" % what)
	check(not close.get_global_rect().intersects(panel) and not panel.intersects(guide), "%s: Back, the page and Glim's words are clear of each other" % what)
	check(close.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: a finger finds Back over the open page" % what)
	check(close.get_theme_stylebox("normal") is StyleBoxTexture, "%s: and it is of paper" % what)
	var name_label: Label = detail.get_node("Head/Name") as Label
	check(text_fits(name_label), "%s: its whole name fits (%s)" % [what, name_label.text])
	var stage: Rect2 = (detail.get_node("Panel/Stage") as Control).get_global_rect()
	var sheet: Rect2 = (detail.find_child("Pages", true, false) as Control).get_global_rect()
	check(not sheet.intersects(stage), "%s: the hologram and the facts do not overlap" % what)
	var page: Control
	for one: Node in detail.find_child("Pages", true, false).get_children():
		if (one as Control).visible:
			check(page == null, "%s: one page shows at a time" % what)
			page = one as Control
	check(page != null and page.get_child_count() > 0, "%s: a page shows and is not empty" % what)
	for part: Node in page.get_children():
		check(sheet.grow(1.0).encloses((part as Control).get_global_rect()), "%s: %s is inside its sheet (%s in %s)" % [what, part.name, (part as Control).get_global_rect(), sheet])
	for label: Label in visible_labels(page):
		check(sheet.grow(1.0).encloses(label.get_global_rect()), "%s: %s (%s) is inside the sheet" % [what, label.name, label.text])
		if label.text.find("\n") < 0 and label.autowrap_mode == TextServer.AUTOWRAP_OFF:
			check(text_fits(label), "%s: %s fits (%s)" % [what, label.name, label.text])
	var says: RichTextLabel = detail.guide().words
	check(says.get_content_height() <= says.size.y + 1.0, "%s: Glim's words fit (%d in %d)" % [what, says.get_content_height(), says.size.y])
	check(says.get_theme_font_size("normal_font_size") >= 26, "%s: and are big enough to read (%d)" % [what, says.get_theme_font_size("normal_font_size")])


## The tab whose page shows ("" when none or more than one does).
func shown_tab(detail: DexDetail) -> String:
	var found: String = ""
	for one: Node in detail.find_child("Pages", true, false).get_children():
		if (one as Control).visible:
			found = String(one.name).to_lower() if found.is_empty() else "two"
	return found


func cell_of(dex: TitanDex, id: String) -> Button:
	for cell: Button in dex.cells:
		if str(cell.get_meta("titan")) == id:
			return cell
	return null


func text_of(node: Node, node_name: String) -> String:
	var label: Label = node.find_child(node_name, true, false) as Label
	return "" if label == null else label.text
