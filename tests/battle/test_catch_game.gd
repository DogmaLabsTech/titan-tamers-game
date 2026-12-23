extends GameTest
## The Heartbeat catch game (scripts/battle/catch_game.gd) and its odds (BattleRules.calm_chance,
## Battle.land_calm): never impossible, never certain; calmer is always easier; a missed beat costs a
## little; mashing helps far less than tapping on the beat; taps by finger, mouse, A and Enter; the catch is decided and saved
## when the game ends, so closing the game loses nothing and gives nothing twice. Dizzy titans, the
## Lucky Charm, ball counts and "no catching a trainer's titans" keep working. A made-up save of its own.

var file: String
var fight: BattleScreen


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/catch-game.json" % checkout
	odds_stay_inside()
	scores_and_length()
	what_is_a_tap()
	taps_on_a_game()
	the_hearts_meet_on_the_beat()
	engine_rules()
	await a_played_catch()
	await closing_during_the_game()
	await closing_while_the_ball_flies()
	await the_result_waits_for_the_ball()
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func fresh_party() -> Party:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 20, "badges": ["first"]}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 5))
	p.balls = 5
	p.persist()
	return p


func reload() -> Party:
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	return Party.open(save, GameTitans.of(root))


func wild(id: String = "vinelet", level: int = 3) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


func odds_stay_inside() -> void:
	for rarity: String in BattleRules.CATCH_RARITY.keys():
		for health: float in [0.0, 0.01, 0.2, 0.35, 1.0]:
			for dizzy: bool in [false, true]:
				for luck: float in [0.0, 0.2, 1.0]:
					var last: float = -1.0
					var ok: bool = true
					for step: int in 11:
						var c: float = BattleRules.calm_chance(step / 10.0, rarity, health, dizzy, luck)
						ok = ok and c >= BattleRules.CATCH_MIN_CHANCE and c <= BattleRules.CATCH_MAX_CHANCE and c >= last
						last = c
					check(ok, "never impossible or certain, calmer never lower (%s %.2f dizzy %s luck %.1f)" % [rarity, health, dizzy, luck])
	check(BattleRules.CATCH_MIN_CHANCE > 0.0 and BattleRules.CATCH_MAX_CHANCE < 1.0, "the bounds are inside 0 and 1")
	for calm: float in [-3.0, 7.0]:
		var c: float = BattleRules.calm_chance(calm, "legendary", 2.0, false, -1.0)
		check(c >= BattleRules.CATCH_MIN_CHANCE and c <= BattleRules.CATCH_MAX_CHANCE, "odd inputs stay inside the bounds")
	check(BattleRules.calm_chance(1.0, "common", 0.3, false) > BattleRules.calm_chance(0.0, "common", 0.3, false) + 0.3,
		"a calm titan is much easier than a wild one")
	var all: float = BattleRules.calm_chance(1.0, "rare", 0.3, false)
	var one_missed: float = BattleRules.calm_chance(0.8, "rare", 0.3, false)
	check(all - one_missed > 0.0 and all - one_missed < 0.15, "a missed beat costs a little (%.3f)" % (all - one_missed))
	check(is_equal_approx(BattleRules.calm_grade(1.0), 0.95) and is_equal_approx(BattleRules.calm_grade(0.0), BattleRules.CALM_GRADE_LOW),
		"calm sets the grade on the throw's old scale (a perfect throw is 0.95)")
	check(BattleRules.calm_chance(0.0, "epic", 0.3, true) > BattleRules.calm_chance(0.0, "epic", 0.3, false), "a dizzy titan is easier")
	check(BattleRules.calm_chance(0.0, "epic", 0.3, false, 0.2) > BattleRules.calm_chance(0.0, "epic", 0.3, false), "the charm helps")


func scores_and_length() -> void:
	check(CatchGame.score_of(0.0) == 1.0 and CatchGame.score_of(-CatchGame.PERFECT) == 1.0, "on the beat is perfect")
	check(CatchGame.score_of(CatchGame.GOOD) == CatchGame.GOOD_SCORE, "near the beat is good")
	check(CatchGame.score_of(CatchGame.GOOD + 0.01) == 0.0, "far off counts nothing")
	var scores: Array[float] = [1.0, 1.0, 0.0, 0.6, 1.0]
	check(is_equal_approx(CatchGame.calm_of(scores), 3.6 / 5.0), "calm is the beats' average")
	check(is_equal_approx(CatchGame.BEAT, 60.0 / 72.0), "the heart beats at half the fight tune's 144 bpm")
	check(CatchGame.length() < 8.0, "the game is short (%.1f s)" % CatchGame.length())
	check(CatchGame.REACH < CatchGame.BEAT / 2.0, "a tap can only count for one beat")


func what_is_a_tap() -> void:
	check(CatchGame.is_tap(_click(MOUSE_BUTTON_LEFT, true)), "a left click is a tap")
	check(CatchGame.is_tap(_touch(true)), "a finger going down is a tap")
	check(not CatchGame.is_tap(_touch(false)) and not CatchGame.is_tap(_click(MOUSE_BUTTON_LEFT, false)), "letting go is no tap")
	check(not CatchGame.is_tap(_click(MOUSE_BUTTON_RIGHT, true)) and not CatchGame.is_tap(_click(MOUSE_BUTTON_WHEEL_UP, true)), "right click and wheel are no taps")
	var copy: InputEventScreenTouch = _touch(true)
	copy.device = InputEvent.DEVICE_ID_EMULATION
	check(not CatchGame.is_tap(copy), "the touch Godot makes from a click is no second tap")


func _click(button: MouseButton, pressed: bool) -> InputEventMouseButton:
	var e := InputEventMouseButton.new()
	e.button_index = button
	e.pressed = pressed
	return e


func _touch(pressed: bool) -> InputEventScreenTouch:
	var e := InputEventScreenTouch.new()
	e.pressed = pressed
	return e


func taps_on_a_game() -> void:
	var game := CatchGame.new()
	root.add_child(game)
	game.start(Vector2(600, 500))
	game.clock = 0.2
	game.tap()
	check(game.scores.all(func(s: float) -> bool: return s < 0.0), "a tap during the get-ready counts for nothing")
	game.clock = CatchGame.beat_time(0)
	game.tap()
	check(game.scores[0] == 1.0, "a tap on beat 1 is perfect")
	game.clock = CatchGame.beat_time(1) + 0.2
	game.tap()
	check(game.scores[1] == CatchGame.GOOD_SCORE, "a tap a little late is good")
	game.tap()
	check(game.scores[1] == CatchGame.GOOD_SCORE * CatchGame.MASH_PENALTY, "a second tap on the same beat halves it (mashing helps far less)")
	game.clock = CatchGame.beat_time(2) - 0.35
	game.tap()
	check(game.scores[2] == 0.0, "a tap well before the beat is off beat")
	game.clock = CatchGame.beat_time(2)
	game.tap()
	check(game.scores[2] == 1.0, "a tap on time after an off-beat one still counts in full")
	# Beat 4 is let go by; the game marks it missed and ends by itself, sending how calm it got.
	var ended: Array[float] = [-1.0]
	game.finished.connect(func(calm: float) -> void: ended[0] = calm)
	game.clock = CatchGame.beat_time(4)
	game._gui_input(_click(MOUSE_BUTTON_LEFT, true))
	game._gui_input(copy_of_touch())
	check(game.scores[4] == 1.0, "a click on beat 5 (with Godot's touch copy of it) is perfect, not halved")
	for i: int in 40:
		game.advance(0.05)
	check(game.scores[3] == 0.0, "an untapped beat is missed")
	check(not game.running and is_equal_approx(ended[0], CatchGame.calm_of(game.scores)), "it ends by itself and reports the calm (%.2f)" % ended[0])
	check(game.mouse_filter == Control.MOUSE_FILTER_IGNORE, "after the game taps go through to the fight")
	game.tap()
	check(game.scores[4] == 1.0, "no tap counts after the end")
	game.queue_free()
	# Mashing all the way through calms it far less than tapping on the beat (all five: calm 1).
	var mash := CatchGame.new()
	root.add_child(mash)
	mash.start(Vector2.ZERO)
	while mash.running:
		mash.advance(1.0 / 30.0)
		mash.tap()
	check(CatchGame.calm_of(mash.scores) < 0.35, "tapping every frame calms it far less than tapping on the beat (%.2f)" % CatchGame.calm_of(mash.scores))
	mash.queue_free()


## The cue is right: a closing heart is as big as the frame just when its beat falls, and TAP! shows only while a
## tap counts. The word for a ball that does not hold waits until it bursts; nothing is left of the game under it.
func the_hearts_meet_on_the_beat() -> void:
	var game := CatchGame.new()
	root.add_child(game)
	game.start(Vector2(700.0, 400.0))
	for i: int in CatchGame.BEATS:
		game.clock = CatchGame.beat_time(i)
		check(is_equal_approx(game._closing().x, CatchGame.TARGET), "beat %d: the closing heart meets the frame (%.0f px)" % [i + 1, game._closing().x])
		check(game.cue(), "and TAP! shows")
		check(absf(game.spark_share() * CatchGame.BEATS - (i + 0.5)) < 0.001, "and the spark is on heart %d of the line (%.3f along)" % [i + 1, game.spark_share()])
		game.clock = CatchGame.beat_time(i) - CatchGame.RING_TRAVEL * 0.5
		var sizes: Vector4 = game._closing()
		check(maxf(sizes.x, sizes.z) > CatchGame.TARGET * 1.4 and not game.cue(), "half a way before, it is still far out and there is no TAP! (%s)" % sizes)
		game.clock = CatchGame.beat_time(i) - CatchGame.CUE_EARLY
		check(game._closing().x < CatchGame.TARGET * 1.2 and game.cue(), "as TAP! comes the hearts all but touch (%.0f px)" % game._closing().x)
		game.scores[i] = 1.0
	game.clock = 0.5
	check(not game.cue() and game._closing() == Vector4.ZERO, "nothing closes in and no TAP! while it says to get ready")
	game.stop(false)
	check(not game.cue() and game._closing() == Vector4.ZERO, "nor once the game has ended")
	game.show_result(false)
	check(not game._word_layer.visible, "IT BROKE FREE! waits while the ball strains")
	game.advance(BallThrow.OUTCOME_TIME * BallThrow.STRAIN + 0.01)
	check(game._word_layer.visible, "and shows as it bursts")
	game.show_result(true)
	check(game._word_layer.visible, "GOTCHA! shows at once")
	game.free()


func copy_of_touch() -> InputEventScreenTouch:
	var e: InputEventScreenTouch = _touch(true)
	e.device = InputEvent.DEVICE_ID_EMULATION
	return e


func engine_rules() -> void:
	var p: Party = fresh_party()
	var b: Battle = Battle.start(p, wild(), false, 3)
	check(not b.land_calm(1.0), "no landing without a throw")
	b.foe().take(b.foe().max_hp() - 1)
	check(b.throw_ball() and p.balls == 4, "a throw takes one ball")
	b.rng.seed = 2  # first roll 0.70
	var chance: float = b.chance_for(0.0)
	check(chance < 0.70, "a wild titan's chance is under that roll (%.2f)" % chance)
	check(not b.land_calm(0.0) and b.phase == Battle.Phase.CHOOSE and p.fighters.size() == 1, "it breaks free and the fight goes on")
	check(b.news.any(func(line: Array) -> bool: return line[0] == "Wild..."), "the throw's word is said")
	check(not b.land_calm(1.0) and p.fighters.size() == 1, "landing twice gives nothing")
	# A dizzy titan: a break-out still wins the fight.
	var d: Battle = Battle.start(p, wild("zaplet", 1), false, 3)
	d.foe().take(d.foe().max_hp())
	d.phase = Battle.Phase.DIZZY
	check(d.throw_ball(), "a dizzy titan can be thrown at")
	d.rng.seed = 11  # first roll 0.83
	check(d.chance_for(0.0) < 0.83 and not d.land_calm(0.0) and d.outcome == "won", "a dizzy break-out wins (%.2f)" % d.chance_for(0.0))
	# Trainers' titans cannot be caught.
	var t: Battle = Battle.start_trainer(p, wild("zaplet", 1), "Rook", 30, 3)
	t.foe().take(t.foe().max_hp() - 1)
	check(not t.can_throw() and not t.throw_ball(), "no catching a trainer's titan")
	check(not t.land_calm(1.0) and t.outcome == "", "and no landing either")
	# The charm is used up by the throw and helps even a wild one.
	p.add_item(GameItems.LUCKY_CHARM)
	var c: Battle = Battle.start(p, wild(), false, 5)
	check(c.use_item(GameItems.LUCKY_CHARM), "a charm")
	c.phase = Battle.Phase.CHOOSE
	c.foe().take(c.foe().max_hp() - 1)
	var with_luck: float = c.chance_for(0.0)
	c.throw_ball()
	c.land_calm(0.0)
	check(c.luck == 0.0 and with_luck > BattleRules.calm_chance(0.0, "common", c.foe().health_share(), false), "the charm adds to the chance and is used up")


func open_fight(p: Party, their: Array[Fighter]) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(p, their, false, 11), "Test catch")
	fight.changed.connect(func() -> void: p.persist())
	await wait_frames(3)
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()


## A whole catch played by hand: A, Enter and a click on the beats; then the 3D ball and GOTCHA!.
func a_played_catch() -> void:
	var p: Party = fresh_party()
	await open_fight(p, wild())
	fight._on_ball()
	await wait_frames(2)
	var game: CatchGame = fight.catch_game
	check(game != null and game.running and fight.battle.phase == Battle.Phase.THROWN, "the Tamer Ball starts the catch game")
	check(fight.ball_button.disabled or not fight.ball_button.is_visible_in_tree(), "no Tamer Ball to press during the game")
	check(reload().balls == 4, "the ball is spent and saved when the game starts")
	fight.battle.rng.seed = 1  # first roll 0.33: a calm titan is caught
	var presses: Array[Callable] = [
		func() -> void: await press_button(JOY_BUTTON_A),
		func() -> void: await press_key(KEY_ENTER),
		func() -> void: await click(game),
		func() -> void: await tap(game),
		func() -> void: await press_button(JOY_BUTTON_A),
	]
	for i: int in CatchGame.BEATS:
		# Hold the clock just before the beat, as a player's tap would land.
		fight.time_scale = 0.0
		game.clock = CatchGame.beat_time(i) - 0.01
		await presses[i].call()
		check(game.scores[i] > 0.0, "press %d on the beat counts (%.1f)" % [i + 1, game.scores[i]])
	fight.time_scale = 4.0
	var saw_ball: bool = false
	for i: int in 600:
		if fight.popup.visible:
			break
		saw_ball = saw_ball or fight.ball_throw.stage == "rocking"
		await process_frame
	check(saw_ball, "the 3D ball flies and rocks after the game")
	check(fight.battle.outcome == "caught" and p.fighters.size() == 2, "a calm titan and a low roll: caught (%s)" % fight.battle.outcome)
	check(fight.popup.visible, "the end card shows after the ball")


## Closing the game while the heartbeat runs: the ball is gone (as it was thrown), no titan is added.
func closing_during_the_game() -> void:
	var p: Party = fresh_party()
	await open_fight(p, wild())
	fight._on_ball()
	await wait_frames(3)
	check(fight.catch_game != null and fight.catch_game.running, "the game runs")
	fight.queue_free()
	fight = null
	await wait_frames(2)
	var back: Party = reload()
	check(back.balls == 4 and back.fighters.size() == 1, "closed mid-game: the thrown ball stays thrown, no titan given (%d balls, %d titans)" % [back.balls, back.fighters.size()])
	check(back.badges.size() == 1 and back.badges[0] == "first", "an old save's badges are kept")


## Closing the game while the ball flies: the catch was saved when the game ended; letting the ball
## finish does not add it twice.
func closing_while_the_ball_flies() -> void:
	var p: Party = fresh_party()
	await open_fight(p, wild())
	fight._on_ball()
	await wait_frames(3)
	fight.battle.rng.seed = 1
	fight.end_catch(1.0)
	check(fight.battle.outcome == "caught" and fight._throw >= 0.0, "decided as the game ends; the ball is only now on its way")
	var mid: Party = reload()
	check(mid.fighters.size() == 2 and mid.balls == 4, "the catch is saved right then (%d titans)" % mid.fighters.size())
	fight.end_catch(1.0)
	check(p.fighters.size() == 2, "ending the game twice gives nothing twice")
	fight.time_scale = 6.0
	for i: int in 600:
		if fight.popup.visible:
			break
		await process_frame
	fight._finish()
	await wait_frames(3)
	var after: Party = reload()
	check(after.fighters.size() == 2 and after.balls == 4, "after the ball and the end card: still one catch, one ball (%d, %d)" % [after.fighters.size(), after.balls])


## GOTCHA! / IT BROKE FREE! show only once the 3D ball has told.
func the_result_waits_for_the_ball() -> void:
	for caught: bool in [true, false]:
		var p: Party = fresh_party()
		p.fighters.append(Fighter.make(p.titans, "bubbo", 4))
		await open_fight(p, wild())
		fight._on_ball()
		await wait_frames(2)
		var game: CatchGame = fight.catch_game
		fight.battle.rng.seed = 1 if caught else 2  # first rolls 0.33 and 0.70
		var calm: float = 1.0 if caught else 0.0
		check((fight.battle.chance_for(calm) > 0.33) if caught else (fight.battle.chance_for(calm) < 0.70), "the roll decides as wanted")
		fight.end_catch(calm)
		fight.time_scale = 3.0
		var early: bool = false
		var shown: String = ""
		for i: int in 600:
			if not fight._ball_busy() or not is_instance_valid(game):
				break
			if fight.ball_throw.stage in ["flying", "taking in", "dropping", "rocking"]:
				early = early or not game.result.is_empty()
			if not game.result.is_empty():
				shown = game.result
			await process_frame
		check(not early, "nothing big is said while the ball is on its way")
		check(shown == ("GOTCHA!" if caught else "IT BROKE FREE!"), "then it says %s (%s)" % ["GOTCHA!" if caught else "IT BROKE FREE!", shown])
		check(fight.catch_game == null and not is_instance_valid(game), "the game is gone after the ball's show")
