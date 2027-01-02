extends GymPlayKit
## A save with Clover beaten, from before rematches. Talk, decline, win and lose, by key, controller,
## touch and mouse. The first healing tip is still due: a rematch must not even set that flag.


func run() -> void:
	place = GamePlaces.HEARTHFIELD
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/rematch.json" % checkout
	clear()
	write({"version": 1, "titans": [], "coins": 81, "balls": 5, "fighters": team(1, 10), "badges": ["first"],
			"flags": DONE_FLAGS[1] + ["beat_clover", "tip_catch", "tip_grass"], "unknown_field": {"kept": true}})
	if await open_file():
		await play_again()
	finish()
	clear()


func play_again() -> void:
	await talk_to_person("bramble")
	check(not life().panel.visible, "a townsperson still just talks")
	var before: Dictionary = saved()
	var goal: String = title()
	await stand(story().figures["clover"].global_position + Vector3(1.3, 0.0, 0.0))
	check(story().near == "clover" and not story().busy(), "a beaten trainer waits for Talk")
	await press_key(KEY_ENTER)
	var said: String = await read(PAD, "Clover chats")
	check(said.contains("bridge"), "Clover says the usual line first (%s)" % said)
	if not life().panel.visible:
		check(false, "Clover offers a rematch")
		return
	check(life().panel_text.text == "Battle again?" and fight() == null, "the fight waits for the answer")
	check(screen().tamer().held and not life().wild.is_physics_processing(), "the world waits too")
	check(root.gui_get_focus_owner() == life().panel_buttons.get_node("NotNow"), "Not now starts picked")
	await press_button(JOY_BUTTON_A)
	await calm()
	check(fight() == null and not screen().tamer().held, "Not now gives back the walk")
	await tap(story().talk_button)
	await read(TOUCH, "Clover chats again")
	await tap(life().panel_buttons.get_node("Fight") as Button)
	check(life().panel.visible and fight() == null, "a quick second tap cannot start a fight")
	await press_key(KEY_ESCAPE)
	await calm()
	check(fight() == null and saved() == before, "Back leaves the save alone")
	await click(story().talk_button)
	await read(PAD, "Clover offers a fight")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_A)
	if fight() == null:
		check(false, "Yes starts a fight")
		return
	var b: Battle = fight().battle
	check(b.is_trainer() and b.trainer_name == "Clover" and not fight().ball_button.visible, "no catching Clover's team")
	var theirs: Array = b.foes.map(func(f: Fighter) -> Array: return [f.id, f.level])
	check(theirs == [["mossling", 4], ["vinelet", 4]], "the same two titans at the same levels (%s)" % [theirs])
	await win_by(TOUCH)
	await calm()
	var xp: int = 2 * BattleRules.xp_for(BattleRules.GYM_XP, 10, 4)
	check(b.outcome == "won" and b.coins_won == 0, "a friendly win pays no prize")
	check(party().fighters[0].xp == xp and int(saved()["fighters"][0]["xp"]) == xp, "both foes gave the usual XP")
	same_story(before, goal)
	await tap(story().talk_button)
	await read(TOUCH, "another game straight away")
	await create_timer(PauseChoice.TOO_SOON).timeout
	await tap(life().panel_buttons.get_node("Fight") as Button)
	if fight() == null:
		check(false, "a tap starts another rematch")
		return
	await lose_fight()
	await calm()
	check(doors().building == "medical" and party().fighters[0].hurt == 0, "a loss brings the healed team to the Medical Center")
	same_story(before, goal)


func same_story(before: Dictionary, goal: String) -> void:
	var after: Dictionary = saved()
	for key: String in ["coins", "balls", "badges", "flags", "unknown_field"]:
		check(after[key] == before[key], "%s stayed the same (%s)" % [key, after[key]])
	check(title() == goal and not story().heard.has("fight:any"), "no story fight or change of goal")
	check(not screen().tamer().held and story().holds() == 0, "the tamer is free")


## One hit wears out the only titan.
func lose_fight() -> void:
	fight().time_scale = 6.0
	var b: Battle = fight().battle
	b.foe().level = 90
	b.mine().hurt = b.mine().max_hp() - 1
	for i: int in 1200:
		if b.phase == Battle.Phase.OVER:
			break
		if b.phase == Battle.Phase.CHOOSE and not fight().popup.visible and not fight().move_buttons[0].disabled:
			await click(fight().move_buttons[0])
		await physics_frame
	check(b.outcome == "lost", "Clover won (%s)" % b.outcome)
	await end_fight()
