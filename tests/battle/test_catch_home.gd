extends GameTest
## The card at the end of a catch, about where the new titan goes: with room on the team it joins and there is nothing to ask; with a
## full team it lives in Glimmerland, and can trade places with one of the team right there (TeamSwap), by controller, keyboard or
## finger, or not. A made-up save of its own.

const SIX: Array[String] = ["cinderpup", "bubbo", "vinelet", "sparkit", "pebblump", "zaplet"]

var file: String
var fight: BattleScreen


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/catch-home.json" % checkout
	await with_room_it_joins()
	await put_on_the_team_by_controller()
	await not_now_and_go_on()
	await by_finger()
	fight.queue_free()
	await wait_frames(2)
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


## A fight with a wild Mossling, caught, on its end card. `ids`: who the player has.
func catch_one(ids: Array) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 0}\n')
	out.close()
	GameSave.of(root).use_file(file)
	var party: Party = Party.open(GameSave.of(root), GameTitans.of(root))
	party.fighters.clear()
	for id: String in ids:
		party.fighters.append(Fighter.make(party.titans, id, 6))
	party.balls = 3
	var wild: Array[Fighter] = [Fighter.make(party.titans, "mossling", 4)]
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(party, wild, false, 3), "A wild Mossling!")
	await wait_frames(3)
	fight.skip_show()
	await wait_frames(2)
	# Calm, and the first lucky roll: caught.
	fight.battle.foe().hurt = fight.battle.foe().max_hp() - 1
	fight.battle.phase = Battle.Phase.THROWN
	var roll := RandomNumberGenerator.new()
	while roll.randf() > 0.3:
		roll.seed += 1
	fight.battle.rng.seed = roll.seed
	fight.battle.land_calm(1.0)
	fight.battle.growth_events.clear()
	if not fight._end_shown:
		fight._show_end()
	for i: int in 200:
		if fight._settle <= 0.0 and not button("GoOn").disabled:
			break
		await process_frame
	await wait_frames(2)


func button(named: String) -> Button:
	return fight.popup_buttons.get_node_or_null(named) as Button


## The card takes no second press for a moment after each (BattleScreen.DEAF): a double tap must not pick someone too.
func rested() -> void:
	await wait_frames(3)
	while fight._deaf > 0.0:
		await process_frame
	await wait_frames(1)


func written() -> Array:
	return (JSON.parse_string(FileAccess.get_file_as_string(file))["fighters"] as Array).map(func(f: Dictionary) -> String: return f["id"])


func with_room_it_joins() -> void:
	await catch_one(SIX.slice(0, 5))
	check(fight.battle.outcome == "caught" and fight.popup_text.text.contains("It joins your team.") and button("ToTeam") == null, "with room it joins (%s)" % fight.popup_text.text)


func put_on_the_team_by_controller() -> void:
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await catch_one(SIX)
	check(fight.popup_text.text.contains("lives in Glimmerland now"), "with a full team it says where it lives (%s)" % fight.popup_text.text)
	check(root.gui_get_focus_owner() == button("GoOn"), "Go on is what a quick press means (%s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == button("ToTeam"), "under it: put it on my team")
	await press_button(JOY_BUTTON_A)
	await rested()
	check(fight._team_swap != null and fight._team_swap.cards.size() == 6 and root.gui_get_focus_owner() == fight._team_swap.cards[0], "who makes room")
	await press_button(JOY_BUTTON_B)
	await rested()
	check(fight._team_swap == null and fight.popup.visible and not fight._done and root.gui_get_focus_owner() == button("ToTeam"), "B goes back to the card")
	await press_button(JOY_BUTTON_A)
	await rested()
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == fight._team_swap.cards[2], "down is the third")
	await press_button(JOY_BUTTON_A)
	await rested()
	var team: Array[Fighter] = fight.battle.party.team()
	check(team[2] == fight.battle.foe() and team.size() == 6 and fight.battle.party.fighters.size() == 7, "it took Vinelet's place")
	check(written().size() == 7 and written()[2] == "mossling" and written()[6] == "vinelet", "saved at once, Vinelet too (%s)" % [written()])
	check(fight.popup_text.text == "Mossling is on your team! Vinelet lives in Glimmerland now." and not button("ToTeam").visible, "the card says so (%s)" % fight.popup_text.text)
	check(root.gui_get_focus_owner() == button("GoOn"), "and what is left is Go on")
	var over: Array[String] = []
	fight.finished.connect(func(how: String) -> void: over.append(how))
	await press_button(JOY_BUTTON_A)
	check(over == ["caught"], "which goes on")


func not_now_and_go_on() -> void:
	await catch_one(SIX)
	button("ToTeam").grab_focus()
	await press_key(KEY_ENTER)
	await rested()
	await press_key(KEY_ESCAPE)
	await rested()
	check(fight._team_swap == null and not fight.battle.party.on_team(fight.battle.foe().uid) and fight.battle.party.fighters.size() == 7, "Escape changes nothing, and it is still theirs")


func by_finger() -> void:
	await catch_one(SIX)
	await tap(button("ToTeam"))
	await tap(fight._team_swap.cards[5])
	check(fight._team_swap != null, "a second tap right after the first picks nobody")
	await rested()
	await tap(fight._team_swap.cards[5])
	await rested()
	check(fight.battle.party.team()[5] == fight.battle.foe(), "two taps put it on the team")
	await tap(button("GoOn"))
	check(fight._done, "and a third goes on")
