extends GymPlayKit
## A rematch belongs to the player who beat the trainer. Player one has beaten Clover and is asked; for player two, on the
## same machine, she is still a first fight with a prize. The controller alone plays all of it. Made-up saves only.

const PRIZE: int = 40


func run() -> void:
	place = GamePlaces.HEARTHFIELD
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var kit := PlayersKit.new("rematch")
	kit.start()
	kit.write("save.json", save_text(["beat_clover"]))
	kit.write("save-2.json", save_text([]))
	var save: GameSave = GameSave.of(root)
	save.use_file(kit.first())
	var other: String = kit.text("save-2.json")
	if await play("the first player"):
		await rematch()
	check(kit.text("save-2.json") == other, "the second player's save is untouched")
	await router.go(GameRouter.MENU)
	await settle()
	check(GamePlayers.change_to(save, 2) == OK, "the second player's turn")
	other = kit.text("save.json")
	if await play("the second player"):
		await first_fight()
	check(kit.text("save.json") == other, "the first player's save is untouched")
	await router.go(GameRouter.MENU)
	kit.finish()
	finish()


func save_text(beaten: Array) -> String:
	return JSON.stringify({"version": 1, "titans": [], "coins": 81, "balls": 5, "fighters": team(1, 10), "badges": ["first"],
			"flags": DONE_FLAGS[1] + ["tip_catch", "tip_grass", "tip_heal"] + beaten})


func play(who: String) -> bool:
	await router.go("story")
	await settle()
	check(story() != null, "%s is in Story Mode" % who)
	if story() == null:
		return false
	story().box.speed_override = 6.0
	await calm_after_talk()
	return true


func rematch() -> void:
	await stand(story().figures["clover"].global_position + Vector3(1.3, 0.0, 0.0))
	check(story().near == "clover" and not story().busy(), "she lets the one who beat her walk by")
	await press_button(JOY_BUTTON_A)
	await read(PAD, "Clover chats")
	check(life().panel.visible and life().panel_buttons.get_node("NotNow").has_focus(), "she asks, and Not now is under the highlight")
	await press_button(JOY_BUTTON_START)
	check(life().panel.visible and not paused, "Start does not open the pause menu over the question")
	await press_button(JOY_BUTTON_B)
	await calm()
	check(current_scene == screen() and not life().panel.visible and not screen().tamer().held, "B is Not now, and Story Mode stays")
	await press_button(JOY_BUTTON_A)
	await read(PAD, "Clover asks again")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_A)
	check(fight() != null, "Yes starts the fight")
	if fight() == null:
		return
	var won: int = party().album.counts["wins"]
	await win_by(PAD)
	await calm()
	check(party().coins == 81, "no coins for it")
	check(party().album.counts["wins"] == won + 1, "the Album counts it among the fights won")


func first_fight() -> void:
	await stand(story().figures["clover"].global_position + Vector3(1.3, 0.0, 0.0))
	await read(PAD, "Clover sees the second player")
	if not await until(func() -> bool: return fight() != null, "Clover's first fight"):
		return
	await win_by(PAD)
	await read(PAD, "Clover lost")
	await calm()
	var kept: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(GameSave.of(root).path))
	check(int(kept["coins"]) == 81 + PRIZE and "beat_clover" in kept["flags"], "the first win pays and is kept (%s)" % kept["coins"])
