extends GameTest
## The fight's painted HUD (FightHud, HudTile, HudSlab, HudBar, HudArt) and the cards and box of lines
## of BattleScreen: every name and move fits, tags and power say what the rules say, faces exist,
## what moves never moves the place to tap, and a line's words are told in full.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1820, 1024)]

var titans: GameTitans
var fight: BattleScreen
## The made-up save, one per checkout (they share the user folder).
var file: String


func run() -> void:
	titans = GameTitans.of(root)
	file = "user://tests/%s/battle-hud.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	every_titan_has_a_face()
	await every_move_fits_its_tile()
	await every_name_fits_its_plate()
	await tiles_move_but_the_tap_stands_still()
	await the_box_tells_its_lines()
	await the_card_hides_the_box_and_fits()
	await the_team_strip_shows_the_team()
	await the_plate_moves_as_it_should()
	await only_a_controller_gets_the_ring()
	await a_hit_is_told_when_it_lands()
	await a_press_is_answered()
	await the_line_shows_who_it_is_about()
	await the_end_card_says_what_happened()
	await a_rematch_wins_no_badge()
	await a_tap_after_the_foes_hit()
	await the_dizzy_question_waits()
	every_face_is_framed()
	fight.queue_free()
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)


func party(ids: Array, level: int = 6) -> Party:
	for suffix: String in ["", ".bak", ".tmp"]:
		DirAccess.remove_absolute(file + suffix)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	f.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, titans)
	p.fighters.clear()
	for id: String in ids:
		p.fighters.append(Fighter.make(titans, id, level))
	p.balls = 5
	return p


func open(ids: Array, foe: String = "vinelet") -> void:
	if fight != null:
		fight.queue_free()
		await process_frame
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(party(ids), [Fighter.make(titans, foe, 6)] as Array[Fighter], false, 3), "A wild one!")
	fight.time_scale = 6.0
	await frames(12)


func frames(count: int) -> void:
	for i: int in count:
		await process_frame


func every_titan_has_a_face() -> void:
	for t: GameTitans.Titan in titans.all() + titans.fusions():
		var face: Texture2D = HudArt.face(t)
		check(face != null and face.get_width() == HudArt.FACE and face.get_height() == HudArt.FACE, "%s has a face for the team and the lists" % t.id)
		check(HudArt.face(t, false) != null and Rect2i(4, 4, HudArt.FACE - 8, HudArt.FACE - 8).encloses(face.get_image().get_used_rect()), "%s: nothing of the whole picture is cut off" % t.id)
	check(HudArt.face(titans.all()[0]) == HudArt.face(titans.all()[0]), "a face is made once")
	for id: String in ["fire", "water", "nature", "storm", "cosmic", "strike", "heal", "guard", "bag", "team", "run", "back", "next", "up", "down"]:
		check(HudArt.icon(id) != null, "the %s icon is there" % id)


func words_fit(label: Label, inside: Control, what: String) -> void:
	check(HudArt.width_of(label) <= label.size.x + 0.5, "%s: its words fit (%s: %.0f of %.0f px)" % [what, label.text, HudArt.width_of(label), label.size.x])
	check(Rect2(Vector2.ZERO, inside.size).grow(1.0).encloses(label.get_rect()), "%s: its words are on it (%s %s)" % [what, label.text, label.get_rect()])


## All 39 titans' moves, against a foe each type is strong, weak and even against.
func every_move_fits_its_tile() -> void:
	await open(["cinderpup"])
	var seen: Dictionary[String, bool] = {}
	for t: GameTitans.Titan in titans.all() + titans.fusions():
		for move: GameTitans.Move in fight.battle.moves_of(Fighter.make(titans, t.id, 5)):
			for foe: String in ["fire", "water", "nature", "storm", "cosmic"]:
				var key: String = "%s %s" % [move.id, foe]
				if seen.has(key):
					continue
				seen[key] = true
				fight.hud.show_move(0, move, foe)
				var tile: FightHud.MoveTile = fight.move_buttons[0] as FightHud.MoveTile
				check(tile.title.text == move.name, "the tile says %s" % move.name)
				words_fit(tile.title, tile, key)
				if tile.note.visible:
					words_fit(tile.note, tile, key)
				var caring: bool = move.kind == "heal" or move.kind == "guard"
				check(tile.power.shape == (move.kind if caring else "") and tile.power.strong > 0 and (caring or tile.power.strong == move.power), "%s shows its power, or what it does" % key)
				if move.kind == "heal":
					check(is_equal_approx(float(tile.power.strong) / FightHud.MoveTile.HEARTS, BattleRules.MEND_SHARE), "%s: as many hearts as it heals" % key)
				var mult: float = 1.0 if caring else BattleRules.type_multiplier(move.type, foe)
				check(tile.tag.visible == (mult != 1.0), "%s: a tag only when it matters" % key)
				if tile.tag.visible:
					check(tile.tag.word.text == ("SUPER!" if mult > 1.0 else "weak"), "%s: the tag says what the rules say" % key)
					check(tile.tag.position.x > 0.0 and tile.tag.position.x + tile.tag.size.x <= tile.size.x, "%s: the tag stays on its tile's width" % key)
	check(seen.size() > 100, "all moves were looked at (%d)" % seen.size())


func every_name_fits_its_plate() -> void:
	for side: int in 2:
		var plate: FightHud.Plate = fight.hud.plates[side]
		for t: GameTitans.Titan in titans.all() + titans.fusions():
			plate.show_words(t.name, 100, 888, 888)
			check(plate.title.position.x >= 0.0 and plate.title.position.x + HudArt.width_of(plate.title) < plate.level.position.x, "%s fits the plate next to its level" % t.name)
			check(plate.health.position.x + HudArt.width_of(plate.health) <= plate.size.x and plate.level.position.x + HudArt.width_of(plate.level) <= plate.size.x, "%s: its numbers are on the plate" % t.name)
		check(plate.title.text == titans.fusions()[-1].name and plate.level.text == "Lv 100" and plate.health.text == "888/888", "it shows the name, the level and the health")
		check(plate.says() == "%s  Lv 100   888/888" % titans.fusions()[-1].name, "a plate can be read out (%s)" % plate.says())


func tiles_move_but_the_tap_stands_still() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await open(["cinderpup", "bubbo"])
		var screen := Rect2(Vector2.ZERO, fight.root.size)
		var tile: HudTile = fight.move_buttons[1] as HudTile
		var home: Rect2 = tile.get_global_rect()
		tile.arrive(0.0)
		tile.advance(0.02)
		check(tile.offset_transform_position.length() > 30.0, "%s: a tile sweeps in" % size)
		check(tile.offset_transform_visual_only and tile.get_global_rect().is_equal_approx(home), "%s: the place to tap stands still meanwhile" % size)
		for i: int in 20:
			tile.advance(0.05)
		check(tile.offset_transform_position.length() < 0.5 and is_equal_approx(tile.modulate.a, 1.0), "%s: then it is home and whole" % size)
		for b: HudTile in fight.hud.tiles():
			check(screen.encloses(b.get_global_rect()), "%s: %s is on the screen" % [size, b.name])
	root.size = BASE_SIZE
	await frames(2)


func the_box_tells_its_lines() -> void:
	await open(["cinderpup"])
	for line: String in ["One", "Two [b]x[/b]", "Super hit! Zorb loses 9."]:
		fight._say_line(line)
	check(fight.message.get_parsed_text() == "Two [b]x[/b]\nSuper hit! Zorb loses 9.", "a name with brackets is told as it is (%s)" % fight.message.get_parsed_text())
	check(fight.message.visible_characters >= 0 and fight.message.visible_characters < fight.message.get_total_character_count(), "the newest line is told letter by letter")
	fight.log_box.visible = true
	for i: int in 20:
		fight._tell(0.05)
	check(fight.message.visible_characters == -1, "and then it is all there")
	check(BattleScreen.told_as("Zorb", "-9 Super!") == "Super hit! Zorb loses 9." and BattleScreen.told_as("Zorb", "-9 Weak...") == "Weak hit. Zorb loses 9."
		and BattleScreen.told_as("Zorb", "-9") == "Zorb loses 9." and BattleScreen.told_as("Zorb", "+9") == "Zorb heals 9!" and BattleScreen.told_as("Zorb", "Dodged!") == "Zorb: Dodged!"
		and BattleScreen.told_as("Zorb", "-9 Close! Super!") == "Close! Super hit! Zorb loses 9.", "hits and heals are told in plain words")
	fight._on_move(0)
	await frames(2)
	check(fight.message.get_content_height() <= BattleScreen.LOG_SIZE.y, "the lines fit the box (%d of %d px)" % [fight.message.get_content_height(), int(BattleScreen.LOG_SIZE.y)])


func the_card_hides_the_box_and_fits() -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await open(["cinderpup", "grovecolossus", "vinelet", "sparkit", "diamondknite", "zaplet"])
		var p: Party = fight.battle.party
		p.fighters[2].hurt = p.fighters[2].max_hp()
		for item: String in GameItems.bag_items():
			p.add_item(item, 12)
		for card: Callable in [fight._on_swap, fight.open_bag, func() -> void: fight._pick_item(GameItems.WAKE_UP_BERRY), fight._ask_run]:
			fight.popup.visible = false
			fight._update_view()
			card.call()
			await frames(3)
			check(fight.popup.visible and not fight.log_box.visible, "%s: a card hides the box of lines" % size)
			check(Rect2(Vector2.ZERO, fight.root.size).encloses(fight.popup.get_global_rect()), "%s: the card '%s' fits (%s)" % [size, fight.popup_title.text, fight.popup.get_global_rect()])
			for child: Node in fight.popup_buttons.get_children():
				var tile: HudTile = child as HudTile
				words_fit(tile.title, tile, "%s %s" % [size, tile.name])
				if tile.note.visible:
					words_fit(tile.note, tile, "%s %s" % [size, tile.name])
		fight._close_popup()
	root.size = BASE_SIZE
	await frames(2)


func the_team_strip_shows_the_team() -> void:
	await open(["cinderpup", "bubbo", "vinelet"])
	var strip: FightHud.TeamStrip = fight.hud.team_strip
	check(strip.tokens.filter(func(t: HudSlab) -> bool: return t.visible).size() == 3, "a face for each titan, none for empty places")
	var team: Array[Fighter] = fight.battle.party.team()
	team[1].hurt = team[1].max_hp()
	fight.hud.show_team(team, 0)
	check(float(strip.tokens[1].look.get_shader_parameter("grey")) > 0.5 and float(strip.tokens[0].look.get_shader_parameter("grey")) == 0.0, "a worn-out titan's face is grey")
	for plate: FightHud.Plate in fight.hud.plates:
		check(not plate.get_global_rect().intersects(strip.tokens[0].get_global_rect().grow(-10.0)), "the faces are clear of the plates")


## No frame at home before the slide in; XP never runs backwards at a new level.
func the_plate_moves_as_it_should() -> void:
	await open(["cinderpup"])
	var plate: FightHud.Plate = fight.hud.plates[0]
	plate.slide_in()
	check(plate.offset_transform_position.x < -100.0 and plate.modulate.a < 0.5, "a plate is away at once when it starts to slide in")
	plate.advance(1.0)
	check(plate.offset_transform_position.is_zero_approx() and is_equal_approx(plate.modulate.a, 1.0), "then it is home")
	var f: Fighter = fight.battle.mine()
	f.xp = 90
	plate.show_fighter(f, "")
	plate.advance(2.0)
	check(is_equal_approx(plate._xp_shown, 0.9), "the XP bar runs up")
	f.level += 1
	f.xp = 35
	plate.show_fighter(f, "")
	var last: float = -1.0
	for i: int in 40:
		plate.advance(0.05)
		check(plate._xp_shown >= last, "at a new level the XP fills up, never backwards")
		last = plate._xp_shown
	check(is_equal_approx(last, 0.35), "to where it is (%.2f)" % last)


func only_a_controller_gets_the_ring() -> void:
	await open(["cinderpup"])
	var tile: HudTile = fight.move_buttons[0] as HudTile
	tile.grab_focus(true)
	tile.advance(0.1)
	check(float(tile.slab.look.get_shader_parameter("rim_width")) < 5.0, "a finger's or mouse's press shows no ring")
	tile.release_focus()
	tile.grab_focus()
	tile.advance(0.1)
	check(is_equal_approx(float(tile.slab.look.get_shader_parameter("rim_width")), 5.0), "a controller's highlight does")


## The box does not tell a hit before it lands, what follows waits until the hit could be read, and lines
## keep their order.
func a_hit_is_told_when_it_lands() -> void:
	await open(["cinderpup"])
	fight.set_process(false)
	fight._say_line("Zorb uses Flame Breath!", fight.battle.mine())
	fight._say_line("Super hit! Quix loses 9.", null, 0.5)
	fight._say_line("Quix is dizzy!")
	fight.log_box.visible = true
	check(fight.message.get_parsed_text().ends_with("Zorb uses Flame Breath!"), "the move is told, its hit not yet (%s)" % fight.message.get_parsed_text())
	fight._tell(0.3)
	check(not fight.message.text.contains("loses"), "nor on its way")
	fight._tell(0.3)
	check(fight.message.get_parsed_text().ends_with("Super hit! Quix loses 9."), "then it is, by itself (%s)" % fight.message.get_parsed_text())
	fight._tell(0.5)  # all its letters
	fight._tell(BattleScreen.read_time("Super hit! Quix loses 9.") - 0.05)
	check(fight.message.get_parsed_text().ends_with("Super hit! Quix loses 9.") and not fight.lines_read(), "it stands until it could be read")
	fight._tell(0.05)
	fight._tell(0.05)
	check(fight.message.get_parsed_text() == "Super hit! Quix loses 9.\nQuix is dizzy!", "then comes what followed it (%s)" % fight.message.get_parsed_text())
	check(BattleScreen.read_time("A") < BattleScreen.read_time("Super hit! Quix loses 9.") and BattleScreen.read_time("A long line, ".repeat(20)) == BattleScreen.READ_MOST, "a longer line stands longer, to a limit")
	fight.set_process(true)


## The pressed button stays a moment while the others sweep out, and takes no second press; the buttons
## come back only when the last hit has been told and the box is gone. Every item has its drawing.
func a_press_is_answered() -> void:
	for item: String in GameItems.ORDER + ["coin"]:
		check(HudArt.item(item) != null, "%s has its picture" % item)
	await open(["cinderpup"])
	fight.set_process(false)
	var pressed: HudTile = fight.move_buttons[0] as HudTile
	pressed.pressed.emit()
	check(fight.hud.leaving() and fight.buttons.visible and pressed.disabled, "the buttons are going, and take no press")
	fight._ask_run()
	check(not fight.popup.visible, "nor does Run's key")
	fight.hud.advance(HudTile.SWEEP)
	check(pressed.modulate.a > 0.9 and fight.move_buttons[1].modulate.a < 0.1, "the chosen one goes last")
	fight.set_process(true)
	# The real wiring: the hit is told when the bar starts to fall, not before.
	var too_soon: bool = false
	var told: Array[String] = []
	for i: int in 1500:
		var words: String = fight.message.get_parsed_text()
		too_soon = too_soon or (fight._bar_wait[1] > 0.0 and words.contains("%s loses" % fight.battle.foe().title()))
		if told.is_empty() or told[-1] != words:
			told.append(words)
		if fight.popup.visible or (fight.battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and not fight.hud.leaving()):
			break
		if fight.battle.phase == Battle.Phase.DODGE and fight.dodge_time > 1.2:
			fight.press_dodge()
		await frames(1)
	check(not too_soon and told.any(func(w: String) -> bool: return w.contains("loses")), "the hit is told as it lands (%s)" % " | ".join(told))
	check(not fight.popup.visible and fight._later.is_empty() and fight._hold <= 0.0 and not fight.log_box.visible, "the buttons are back only after the last line was told and stood")
	# A line told in the open box when the turn is ours again holds them back too.
	fight.buttons.visible = false
	fight.log_box.visible = true
	fight._say_line("Quix heals 9!")
	fight._update_view()
	check(fight._hold > 0.0 and not fight.buttons.visible and fight.log_box.visible, "the foe's heal can be read before the buttons come")
	# Nobody has to wait: a tap brings the buttons, and presses none of them.
	var turn: int = fight.battle.phase
	var tap := InputEventMouseButton.new()
	tap.button_index = MOUSE_BUTTON_LEFT
	tap.pressed = true
	fight._input(tap)
	check(fight.buttons.visible and not fight.log_box.visible and fight.battle.phase == turn, "a tap brings them at once")
	check(fight._deaf > 0.0, "and a second one so soon presses nothing")
	fight.buttons.visible = false
	fight.log_box.visible = true
	fight._say_line("Quix heals 9!")
	fight._ask_run()
	check(fight.popup.visible, "Escape asks at once too")
	await frames(3)
	var feet: Vector2 = fight.on_screen(fight.foe_figure.position)
	check(fight.popup.get_global_rect().position.y > feet.y, "and the card stands under the foe (%.0f, its feet %.0f)" % [fight.popup.get_global_rect().position.y, feet.y])
	# A real second click in that moment presses nothing; a later one does.
	fight._close_popup()
	await frames(3)
	fight._deaf = 60.0
	await click(fight.move_buttons[1])
	check(fight.battle.phase == Battle.Phase.CHOOSE and not fight.hud.leaving(), "a second tap at once presses no button")
	fight._deaf = 0.0
	await click(fight.move_buttons[1])
	check(fight.battle.phase != Battle.Phase.CHOOSE, "a later one does")


## The face in the box is the titan the line is about, one on the bench too.
func the_line_shows_who_it_is_about() -> void:
	await open(["cinderpup", "bubbo"])
	var b: Battle = fight.battle
	check(fight._who_of_line(["%s is up again!" % b.party.team()[1].title(), ""]) == b.party.team()[1], "a benched titan's line has its face")
	check(fight._who_of_line(["A wild %s!" % b.foe().title(), ""]) == b.foe(), "the foe's has the foe's")
	check(fight._who_of_line(["%s uses Smash!" % b.foe().title(), "", "me"]) == b.mine(), "a move's has its user's")


## A win with an evolution is about it; a catch, a badge and a loss keep their own title.
func the_end_card_says_what_happened() -> void:
	for case: Array in [["won", "Cinderpup evolved!"], ["caught", "You caught"], ["badge", "You won the badge!"], ["lost", "Your titans are worn out"]]:
		await open(["blazehound"])
		fight.set_process(false)
		fight._evolved = {"fighter": fight.battle.mine(), "from": "cinderpup", "to": "blazehound"}
		fight.battle.outcome = case[0]
		fight.battle.growth.assign(["Cinderpup is now level 6.", "Cinderpup evolved into Blazehound!", "Cinderpup is now level 6."])
		fight._show_end()
		check(fight.popup_title.text.begins_with(case[1]), "%s with an evolution: \"%s\"" % [case[0], fight.popup_title.text])
		if case[0] == "won":
			check(fight.popup_text.text == "Meet Blazehound, level 6!\nCinderpup is now level 6.", "a namesake's level-up is still told (%s)" % fight.popup_text.text)


## Beating a gym again wins the fight, not the badge a second time.
func a_rematch_wins_no_badge() -> void:
	for title: String in ["You won the badge!", "You won!"]:
		await open(["blazehound"])
		fight.set_process(false)
		fight.battle.gym_data = GameGyms.of(GameGyms.FIRST)
		if title == "You won!":
			fight.battle.party.badges.append(str(fight.battle.gym_data["badge"]))
		fight.battle._finish("badge")
		fight._show_end()
		check(fight.popup_title.text == title, "%s gym win: \"%s\"" % ["a first" if title.contains("badge") else "a second", fight.popup_title.text])


## With the cutscenes, as the player sees it: a tap while the foe's hit still flies tells nothing early
## and does not make the box come and go; then the buttons come.
func a_tap_after_the_foes_hit() -> void:
	BattleScreen.shows_in_scripts = true
	await open(["cinderpup"])
	var tap := InputEventMouseButton.new()
	tap.button_index = MOUSE_BUTTON_LEFT
	tap.pressed = true
	var tapped: int = 0
	var played: bool = false
	var early: bool = false
	var blinked: bool = false
	for i: int in 3000:
		if fight.show_playing() != null and fight.show_playing().skippable:
			fight.skip_show()
		elif not played and fight.battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible:
			played = true
			fight._on_move(1)
		elif played and fight.battle.phase == Battle.Phase.CHOOSE:
			if fight.buttons.visible and not fight.hud.leaving():
				break
			if not fight._later.is_empty():
				var box: bool = fight.log_box.visible
				var said: String = fight.message.text
				fight._input(tap)
				tapped += 1
				early = early or fight.message.text != said
				blinked = blinked or fight.log_box.visible != box
		elif fight.popup.visible:
			break
		await frames(1)
	BattleScreen.shows_in_scripts = false
	check(played and tapped > 0, "the foe's hit was tapped through (%d)" % tapped)
	check(not early and not blinked, "a tap tells no hit early and leaves the box")
	check(fight.buttons.visible and fight.camera.shot_name == "wide", "then the buttons come")


## The dizzy question comes when the hit has been told and the bar has run down, in the fight's own view.
func the_dizzy_question_waits() -> void:
	await open(["cinderpup"])
	fight.time_scale = 2.0
	var foe: Fighter = fight.battle.foe()
	foe.take(foe.hp() - 1)
	fight.refresh()
	fight._on_move(1)
	if fight.battle.phase != Battle.Phase.DIZZY:
		check(false, "the foe is dizzy (phase %d)" % fight.battle.phase)
		return
	check(not fight.popup.visible, "the hit flies first")
	fight.camera.cut("mine_hit")
	for i: int in 900:
		if fight.popup.visible:
			break
		await frames(1)
	check(fight.popup.visible and fight._later.is_empty() and fight.message.text.contains("loses") and is_zero_approx(fight._bar_shown[1]), "then it asks, the hit told and the bar empty")
	check(fight.camera.shot_name == "wide" and not fight.camera.moving(), "where the foe can be seen")


## Each titan has its own close-up for the team strip, inside its picture and with something on it.
func every_face_is_framed() -> void:
	for t: GameTitans.Titan in titans.all() + titans.fusions():
		check(HudArt.FACES.has(t.id), "%s has a close-up" % t.id)
		var close: Image = HudArt.face(t, false).get_image()
		var seen: int = 0
		for i: int in 100:
			seen += int(close.get_pixel((i % 10 * 2 + 1) * close.get_width() / 20, (i / 10 * 2 + 1) * close.get_height() / 20).a > 0.5)
		check(seen >= 55, "%s: the close-up is mostly titan (%d of 100)" % [t.id, seen])
