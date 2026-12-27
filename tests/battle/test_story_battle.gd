extends GameTest
## Fighting in Story Mode, driven as a player would (scripts/battle/battle_life.gd, wild_life.gd,
## battle_screen.gd): walking into a wild titan starts a fight; a move, a dodge, a catch with the
## ball, by controller, keyboard and touch; cancel never leaves the story mid-fight; the shop sells
## items, the healer heals, the gym leader fights; losing wakes the tamer in the Medical Center.
## A made-up save of its own, never the player's.

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	WildLife.meet_in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/story-battle-save.json" % checkout
	clear()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	await router.go("story")
	await settle()
	check(screen() != null and life() != null, "Story Mode has its battle side")
	if life() == null:
		return
	check(life().wild.wanderers.size() == 3, "three wild titans wander")
	check(not FileAccess.file_exists(file), "opening Story Mode writes nothing")
	await walking_into_a_titan_starts_a_fight()
	await a_move_and_a_dodge()
	await cancel_asks_and_stays_in_story()
	await a_catch()
	await the_grass_surprise()
	await the_shop_sells_balls()
	await the_healer_heals()
	await the_gym_and_losing()
	await a_foe_that_won_is_gentler()
	WildLife.meet_in_scripts = false
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func life() -> BattleLife:
	return screen().get_node_or_null("BattleLife") as BattleLife


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## Waits (in game frames) until `done` is true.
func until(done: Callable, what: String, most: int = 900) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
		await physics_frame
	check(false, "timed out waiting for " + what)
	return false


func stand(at: Vector3) -> void:
	screen().tamer().place_at(at)
	await steps(3)


func fight() -> BattleScreen:
	return life().fight


func meet_wanderer() -> void:
	life().wild._calm = 0.0
	var node: Node3D = life().wild.wanderers[0]["node"]
	await stand(node.position + Vector3(0.0, 0.2, 0.0))
	await until(func() -> bool: return fight() != null, "a fight to start")


func walking_into_a_titan_starts_a_fight() -> void:
	await meet_wanderer()
	if fight() == null:
		return
	fight().time_scale = 6.0
	check(screen().tamer().held, "the tamer waits during the fight")
	check(not (screen().get_node("World") as Node3D).visible, "the world is not drawn behind it")
	check(not (screen().get_node("PauseMenu") as PauseMenu).can_open(), "no pause menu in a fight")
	check(fight().move_buttons[0].visible and not fight().move_buttons[0].disabled, "the moves can be pressed")
	check(fight().ball_button.disabled, "no ball at a fresh titan")


func a_move_and_a_dodge() -> void:
	var battle: Battle = fight().battle
	var full: int = battle.foe().hp()
	await press_button(JOY_BUTTON_DPAD_UP)
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	check(battle.foe().hp() < full, "the controller's A uses the first move")
	if battle.phase == Battle.Phase.OVER or battle.phase == Battle.Phase.DIZZY:
		return
	await until(func() -> bool: return battle.phase == Battle.Phase.DODGE, "the foe's attack")
	await until(func() -> bool: return fight().dodge_time > BattleRules.DODGE_DEAF, "the ring")
	await press_key(KEY_SPACE)
	check(fight().dodge_pressed < 0.0, "a press far too early does not count")
	check(battle.stumbles == 1, "ours stumbles on it, and can still dodge")
	await until(func() -> bool: return fight().dodge_time >= BattleRules.DODGE_TIME - 0.28, "the ring to close in")
	var mine: int = battle.mine().hp()
	await press_key(KEY_SPACE)
	await until(func() -> bool: return battle.phase != Battle.Phase.DODGE, "the attack to land")
	check(battle.mine().hp() == mine, "a press in time dodges")


func cancel_asks_and_stays_in_story() -> void:
	var battle: Battle = fight().battle
	await until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE, "my turn")
	await press_key(KEY_ESCAPE)
	await settle()
	check(current_scene is StoryScreen, "Escape does not leave Story Mode mid-fight")
	check(fight() != null and fight().popup.visible, "it asks whether to run")
	await press_button(JOY_BUTTON_B)
	check(fight() != null and not fight().popup.visible, "B closes the question")
	# A player is slower than this: for a moment after a card opened, a press is the second half of a double tap.
	await until(func() -> bool: return fight()._deaf <= 0.0, "the buttons to listen")


func a_catch() -> void:
	var battle: Battle = fight().battle
	battle.foe().take(battle.foe().hp() - 1)
	fight().refresh()
	check(not fight().ball_button.disabled, "a tired titan can be thrown at")
	var balls: int = battle.party.balls
	var had: int = battle.party.fighters.size()
	battle.rng.seed = 1
	# The catch game at the fight's own speed: each beat is tapped on its ring, a frame or two after
	# the beat at most (at 6x a slow frame lands a tap past the beat's reach).
	fight().time_scale = 1.0
	await tap(fight().ball_button)
	check(battle.phase == Battle.Phase.THROWN and battle.party.balls == balls - 1, "a tap throws a ball")
	# The Heartbeat by finger: a tap on each beat (the first two by touch, then A and Enter).
	var game: CatchGame = fight().catch_game
	check(game != null and game.running, "the catch game starts")
	for i: int in CatchGame.BEATS:
		await until(func() -> bool: return game.clock >= CatchGame.beat_time(i) - 0.02, "beat %d" % (i + 1))
		if i < 2:
			await tap(game)
		elif i < 4:
			await press_button(JOY_BUTTON_A)
		else:
			await press_key(KEY_ENTER)
		check(game.scores[i] > 0.0, "beat %d counts (%.1f)" % [i + 1, game.scores[i]])
	await until(func() -> bool: return not game.running, "the catch game to end")
	fight().time_scale = 6.0
	check(CatchGame.calm_of(game.scores) >= CatchGame.GOOD_SCORE, "the titan got calm (%.2f)" % CatchGame.calm_of(game.scores))
	await until(func() -> bool: return battle.phase == Battle.Phase.OVER, "the ball to settle")
	check(battle.outcome == "caught", "a good throw at a tired common titan catches it (got %s)" % battle.outcome)
	var already: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check((already["fighters"] as Array).size() == had + 1, "the catch is saved before the end card is pressed")
	await end_fight()
	check(life().party.fighters.size() == had + 1, "it joined")
	var written: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check((written["fighters"] as Array).size() == had + 1 and int(written["balls"]) == balls - 1, "and the save says so")
	check((written["titans"] as Array).is_empty(), "the card collection is not touched")


## Waits for the end card's button to be ready, presses it and waits for the town.
func end_fight() -> void:
	if not await until(func() -> bool: return fight().popup.visible and fight().popup_buttons.has_node("GoOn") and not (fight().popup_buttons.get_node("GoOn") as Button).disabled, "the end card"):
		return
	var go: Button = fight().popup_buttons.get_node("GoOn") as Button
	await wait_frames(2)
	check(Rect2(Vector2.ZERO, fight().root.size).encloses(go.get_global_rect()), "the end card's button is on the screen (%s)" % go.get_global_rect())
	await click(go)
	await steps(4)
	check(fight() == null, "the fight closes")
	check((screen().get_node("World") as Node3D).visible and (screen().get_node("PauseMenu") as PauseMenu).can_open(), "the town is back")
	check(not screen().tamer().held or life().panel.visible, "and the tamer can walk")


func the_grass_surprise() -> void:
	life().wild.start_rustle()
	life().wild._calm = 0.0
	await stand(life().wild.rustle.position + Vector3(0.0, 0.2, 0.0))
	await until(func() -> bool: return fight() != null, "the grass to spring a fight")
	if fight() == null:
		return
	check(fight().message.text.contains("Surprise!"), "it says so")
	fight().time_scale = 6.0
	fight().battle.run_away()
	fight()._after_action()
	await end_fight()


func enter(building: String) -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside(building, rooms.counter_spot(building), 0.0)
	await steps(5)


func the_shop_sells_balls() -> void:
	await enter("shop")
	check(life().buy_prompt.visible, "the shop's counter offers balls")
	var pack: Button = screen().get_node("RoomLife/Prompt/RipAPack") as Button
	var area := Rect2(Vector2.ZERO, screen().size)
	check(area.encloses(life().buy_prompt.get_global_rect()) and area.encloses(pack.get_global_rect()), "both counter buttons are on the screen")
	check(not life().buy_prompt.get_global_rect().intersects(pack.get_global_rect()), "and do not overlap")
	life().party.coins += GameItems.price(GameItems.TAMER_BALL)
	var coins: int = life().party.coins
	var balls: int = life().party.balls
	await press_button(JOY_BUTTON_X)
	check(life().shop.visible, "the controller's X opens the shop's counter")
	var counter: Rect2 = life().shop.get_global_rect()
	check(area.encloses(counter), "the counter fits on the screen")
	check(not (screen().get_node("Title") as Control).visible, "the title makes room for it")
	await click(life().shop.buy_button(GameItems.TAMER_BALL))
	check(life().party.balls == balls + 1 and life().party.coins == coins - GameItems.price(GameItems.TAMER_BALL), "a ball bought")
	await press_key(KEY_ESCAPE)
	await settle()
	check(current_scene is StoryScreen and not life().shop.visible, "Escape closes the counter, not the story")
	await steps(3)
	await tap(life().buy_prompt)
	check(life().shop.visible, "a tap opens it too")
	await click(life().shop.done_button)
	await steps(3)
	check(not life().shop.visible and not screen().tamer().held, "Done closes it and the tamer walks again")


func the_healer_heals() -> void:
	life().party.fighters[0].take(7)
	await enter("medical")
	check(life().prompt.visible and life().prompt.text == "Heal my titans", "the healer offers it")
	await press_key(KEY_ENTER)
	check(life().party.fighters[0].hurt == 0 and life().panel.visible, "Enter heals")
	await click(life().panel_buttons.get_node("Done") as Button)
	await steps(3)


func the_gym_and_losing() -> void:
	await enter("gym")
	check(life().prompt.visible, "the gym leader offers a fight")
	await tap(life().prompt)
	check(life().panel.visible, "and asks first")
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	check(fight() != null and fight().battle.gym, "the gym fight starts")
	if fight() == null:
		return
	fight().time_scale = 6.0
	check(not fight().ball_button.visible, "no balls in the gym")
	var coins: int = life().party.coins
	# Never dodge and let every titan be nearly worn out: the leader wins.
	for f: Fighter in life().party.team():
		f.hurt = f.max_hp() - 1
	await until(func() -> bool:
		if fight().battle.phase == Battle.Phase.CHOOSE and not fight().popup.visible:
			fight()._on_move(0)
		return fight().battle.phase == Battle.Phase.OVER, "the fight to be lost", 3000)
	check(fight().battle.outcome == "lost", "lost (got %s)" % fight().battle.outcome)
	await end_fight()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	check(doors.building == "medical" and doors.trip == BuildingDoors.Trip.INSIDE, "the tamer wakes in the Medical Center")
	check(life().party.fighters.all(func(f: Fighter) -> bool: return f.hurt == 0) and life().party.coins == coins, "healed, nothing lost")
	check(life().party.badges.is_empty(), "no badge")
	check(not (screen().get_node("TouchStick") as CanvasItem).visible or GameInput.of(root).last_kind == GameInput.TOUCH, "no on-screen stick for a mouse player after the fight")


## A trainer's fight, ended as told: "lost", "fled" or "won". Returns how gentle its foe was.
func trainer_fight(ending: String) -> int:
	check(life().start_trainer("test-ann", "Ann", [["vinelet", 2]], 5), "Ann fights")
	await steps(2)
	fight().time_scale = 6.0
	var battle: Battle = fight().battle
	var ease_by: int = battle.ease_by
	match ending:
		"lost":
			for f: Fighter in life().party.team():
				f.hurt = f.max_hp()
			battle._mine_down()
		"fled":
			battle.run_away()
		"won":
			battle._hit_foe(9999, 99, "")
	check(battle.outcome == ending, "%s (got %s)" % [ending, battle.outcome])
	fight()._after_action()
	await end_fight()
	return ease_by


func a_foe_that_won_is_gentler() -> void:
	check(await trainer_fight("lost") == 0, "the first time Ann holds nothing back")
	check(await trainer_fight("fled") == 1, "after a loss she is gentler")
	await router.go("menu")
	await router.go("story")
	await settle()
	check(await trainer_fight("won") == 1, "running away and the menu do not change that")
	BattleScreen.shows_in_scripts = true
	life().start_trainer("test-ann", "Ann", [["vinelet", 2]], 5)
	await steps(2)
	var pace: FightPace = fight().get_node_or_null("FightPace") as FightPace
	check(fight().battle.ease_by == 0, "beaten, she holds nothing back again")
	check(pace != null and pace.met_before and fight().root.get_node_or_null("FightCues") != null, "Story Mode's fights have their rhythm and cues, and Ann is known")
	BattleScreen.shows_in_scripts = false
	fight().battle.run_away()
	fight()._after_action()
	await end_fight()
