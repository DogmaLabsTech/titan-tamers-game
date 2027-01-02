extends GymPlayKit
## A trainer beaten on an old save. The walk's sky and rain reach the ring. A win with an
## evolution still gets a goodbye, and the next ordinary fight has its own light again.


func run() -> void:
	place = GamePlaces.HEARTHFIELD
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/trainer-rematch.json" % checkout
	clear()
	var level: int = GameTitans.of(root).get_titan("cinderpup").evolves_at_level - 1
	write({"version": 1, "titans": [], "coins": 81, "balls": 5, "badges": ["first"],
			"fighters": [{"uid": "pup", "id": "cinderpup", "level": level, "xp": 99, "hurt": 0}],
			"flags": DONE_FLAGS[1] + ["beat_puddle", "tip_catch", "tip_grass"], "unknown_field": "kept"})
	if await open_file():
		each_trainer_has_lines()
		await by_the_pond()
	Weather.force("")
	BattleScreen.shows_in_scripts = false
	finish()
	clear()


func each_trainer_has_lines() -> void:
	for id: String in story().book.trainers:
		var data: Dictionary = story().book.trainers[id]
		if data["where"] not in ["town", "wild"]:
			continue
		var words: Array = TrainerRematch.WORDS.get(id, [])
		check(words.size() == 2, "%s has greetings and goodbyes" % id)
		for group: Array in words:
			check(group.size() >= 2, "%s has a choice of lines" % id)
			for line: String in group:
				check(not line.is_empty() and line.length() <= 32, "%s says a short line (%s)" % [id, line])


func by_the_pond() -> void:
	var day := screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.72
	Weather.force(Weather.RAIN, 0.5)
	day.apply()
	var at: Vector3 = story().figures["puddle"].global_position
	await stand(at + Vector3(1.3, 0, 0))
	await press_key(KEY_ENTER)
	await read(PAD, "Puddle chats")
	BattleScreen.shows_in_scripts = true
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_A)
	if fight() == null or fight().friendly == null:
		check(false, "Yes starts a friendly battle")
		return
	var again: TrainerRematch = fight().friendly
	check(fight().where == FightPlaces.where(place, true, "", false, at), "the set is picked at Puddle's feet")
	var words: Array = TrainerRematch.WORDS["puddle"]
	check(again.hello in words[0] and fight().told_lines[0] == "Puddle: " + again.hello, "Puddle greets us in the log")
	if await until(func() -> bool: return fight().screen_fx.find_child("Shout", true, false) != null, "the greeting", 90):
		var shout := fight().screen_fx.find_child("Shout", true, false) as Label
		check(shout.text == again.hello, "the entrance says the same thing")
	await press_key(KEY_ENTER)
	BattleScreen.shows_in_scripts = false
	await the_sky_over_the_ring(day, again)
	fight().time_scale = 6.0
	fight().battle.foe().hurt = fight().battle.foe().max_hp() - 1
	await create_timer(0.4).timeout
	await tap(fight().move_buttons[0])
	if not await until(func() -> bool: return fight().end_card_shown(), "the win"):
		return
	check(fight().popup_title.text == "Friendly battle" and fight().popup_text.text.contains("Cinderpup evolved!"), "both pieces of news")
	check(again.goodbye in words[1] and fight().popup_text.text.contains("Puddle: " + again.goodbye), "Puddle says goodbye")
	await end_fight()
	await calm()
	check(saved()["unknown_field"] == "kept" and party().coins == 81 and party().fighters[0].id == "blazehound", "growth, no prize, old field kept")
	await an_ordinary_fight()


func the_sky_over_the_ring(day: DayCycle, again: TrainerRematch) -> void:
	var stage: Node = fight().stage_set.get_parent()
	var sky := stage.get_node("LookEnvironment") as WorldEnvironment
	var outside := screen().get_node("World/WorldEnvironment") as WorldEnvironment
	var sun := stage.get_node("Sun") as DirectionalLight3D
	var dusk: Color = sun.light_color
	check(sky.environment == outside.environment, "the same overcast sky")
	check(again.visible and again.multimesh != day.weather.falling_row().multimesh, "rain over the ring has its own count")
	var drops: int = again.multimesh.visible_instance_count
	Weather.force(Weather.RAIN)
	await wait_frames(3)
	check(drops > 0 and again.multimesh.visible_instance_count > drops, "a heavier shower reaches the ring")
	Weather.force(Weather.CLEAR)
	day.time = 0.9
	await wait_frames(3)
	check(not again.visible and fight().stage_set.weather.visible, "the shower stops, the petals stay")
	check(sun.light_color != dusk and sun.light_color == (screen().get_node("World/Sun") as DirectionalLight3D).light_color,
			"the light follows the walk into night")
	Weather.force(Weather.SNOW)
	await wait_frames(3)
	check(again.visible and (again.material_override as ShaderMaterial).get_shader_parameter(&"snow") == true, "flakes in snow")


## Even a trainer with no prize is an ordinary fight unless asked for again.
func an_ordinary_fight() -> void:
	life().start_trainer("puddle", "Puddle", story().book.trainers["puddle"]["team"], 0)
	var outside := screen().get_node("World/WorldEnvironment") as WorldEnvironment
	var own := fight().stage_set.get_parent().get_node("LookEnvironment") as WorldEnvironment
	check(fight().friendly == null and own.environment != outside.environment, "the next fight has its own sky")
	check(fight().told_lines[0] == "Puddle wants to fight!" and fight().where.at == screen().tamer().global_position, "ordinary greeting and spot")
	await create_timer(0.4).timeout
	await click(fight().run_button)
	await create_timer(0.4).timeout
	await click(fight().popup_buttons.get_node("Leave") as Button)
	if await until(func() -> bool: return fight().end_card_shown(), "leaving the ordinary fight"):
		check(fight().popup_title.text == "You got away" and not fight().popup_text.visible, "ordinary card")
		await end_fight()
