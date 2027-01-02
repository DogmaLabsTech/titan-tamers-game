extends GameTest
## Press just outside the usual bands and listen for the controller at the moments the fight shows.

var settings: GameSettings
var pulses: Array[Vector3] = []
var fight: BattleScreen


func run() -> void:
	var folder: String = "user://tests/%s/" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(folder)
	var file: String = folder + "comfort-battle.json"
	GameSave.of(root).use_file(file)
	GameAudio.of(root).use_settings_file(folder + "comfort-battle-settings.json")
	settings = GameAudio.of(root).settings
	var original: Callable = Rumble.vibrate
	Rumble.vibrate = func(weak: float, strong: float, seconds: float) -> void:
		check(weak <= 0.25 and strong <= 0.2 and seconds > 0.0 and seconds <= 0.2, "a short soft pulse")
		pulses.append(Vector3(weak, strong, seconds))
	for easy: bool in [false, true]:
		settings.easy_timing = easy
		settings.gentle_effects = easy
		await open_fight(true)
		effects(easy)
		await ring(easy)
		await open_fight()
		await hearts(easy)
	await open_fight()
	hits_and_growth()
	Rumble.vibrate = original
	fight.queue_free()
	if FileAccess.file_exists(file):
		DirAccess.remove_absolute(file)


func open_fight(storm: bool = false) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	var p := Party.new()
	p.save = GameSave.of(root)
	p.titans = GameTitans.of(root)
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 9))
	p.balls = 5
	fight = BattleScreen.new()
	if storm:
		fight.where = FightPlaces.where("hearthfield", false, "", true)
	root.add_child(fight)
	fight.begin(Battle.start(p, [Fighter.make(p.titans, "vinelet", 8)] as Array[Fighter], false, 4), "A wild Vinelet!")
	# Hold the clock still between presses.
	fight.time_scale = 0.0
	await wait_frames(3)
	pulses.clear()


func effects(gentle: bool) -> void:
	var stage: FightSet = fight.stage_set
	stage.strike()
	stage._process(FightSet.FLASH_TIME * 0.14)
	check(stage.flash.light_energy < 0.1 if gentle else stage.flash.light_energy > 0.9, "the storm's light rises softly")
	var camera: FightCamera = fight.camera
	camera.shake(1.0)
	camera.punch(10.0)
	check(camera._shake < 0.25 if gentle else camera._shake == 1.0, "a much smaller shake with gentle on")
	check(camera._punch < 2.5 if gentle else camera._punch == 10.0, "the zoom kick too")
	var fx: FightScreenFx = fight.screen_fx
	fx.flash(Color.WHITE, 0.12, 0.3)
	fx.advance(0.01)
	var first: float = fx.flash_rect.color.a
	fx.advance(0.15)
	check(fx.flash_rect.visible == gentle, "a gentle flash takes longer")
	if gentle:
		check(first < fx.flash_rect.color.a and fx.flash_rect.color.a <= 0.04, "it comes in softly")
	else:
		check(first > 0.10, "the ordinary flash starts bright")
	fx.finish_all()
	fx.flash(Color.WHITE, 0.5, 0.9)
	fx.advance(0.32)
	check(fx.flash_rect.color.a <= 0.10 if gentle else fx.flash_rect.color.a > 0.18, "the light at evolution")
	fx.finish_all()


func ring(easy: bool) -> void:
	var b: Battle = fight.battle
	var by: float = 1.25 if easy else 1.0
	for chain: int in [0, 4, 16]:
		b.chain = chain
		check(is_equal_approx(b.counter_window(), BattleRules.counter_window(b.chain_round()) * by), "the gold band follows the setting")
		check(is_equal_approx(b.dodge_window(), BattleRules.dodge_window(b.chain_round()) * by), "the blue band follows it too")
	b.chain = 0
	b.phase = Battle.Phase.ENEMY
	b._attack_us(b.moves_of(b.foe())[1])
	fight._after_action()
	fight.duel.advance(b.ring_time() - 0.16)
	check(is_equal_approx(fight.screen_fx.dodge["dodge"], b.dodge_window()), "the ring shows the time we have")
	await press_button(JOY_BUTTON_A)
	check(fight.duel.state == ("counter" if easy else "dodge"), "a press 0.16 s early counters only on easy")
	check(pulses.size() == (1 if easy else 0), "only a counter gives a thump")


func hearts(easy: bool) -> void:
	var b: Battle = fight.battle
	b.foe().take(b.foe().hp() - 1)
	fight.refresh()
	fight._on_ball()
	var game: CatchGame = fight.catch_game
	game.clock = CatchGame.beat_time(0) - 0.20
	check(game.cue() == easy, "TAP comes a little sooner")
	game.clock = CatchGame.beat_time(0) - 0.30
	await press_key(KEY_ENTER)
	check(game.scores[0] == (CatchGame.GOOD_SCORE if easy else 0.0), "a tap 0.30 s early")
	game.clock = CatchGame.beat_time(1) + 0.14
	await tap(game)
	check(game.scores[1] == (1.0 if easy else CatchGame.GOOD_SCORE), "a finger 0.14 s late")
	game.clock = CatchGame.beat_time(2) + 0.35
	check(not game.tap_counts(), "too late even on easy")
	# Try both endings with the same score.
	var roll := RandomNumberGenerator.new()
	for value: int in 100:
		roll.seed = value
		if (roll.randf() < b.chance_for(0.5)) == easy:
			b.rng.seed = value
			break
	fight.end_catch(0.5)
	check(pulses.is_empty(), "no click at the end of the beats")
	fight.time_scale = 1.0
	for i: int in ceili(BallThrow.THROW_TIME * 60.0) + 2:
		fight._process(1.0 / 60.0)
	check(fight.ball_throw.caught == easy and pulses.size() == BallThrow.ROCKS + int(easy), "each rock, and a click only when it holds")


func hits_and_growth() -> void:
	for text: String in ["-4", "-8 Super!", "-8 Critical!"]:
		fight._show_news(text, 1)
		fight.fx.finish_all()
	check(pulses.size() == 3 and pulses[0].y < pulses[1].y and pulses[1] == pulses[2], "one pulse per hit, stronger on super or critical")
	pulses.clear()
	fight._growth.append({"from": "cinderpup", "to": "blazehound", "level": 10, "fighter": fight.battle.mine()})
	fight._play_growth(GrowthScene.FLASH_AT - 0.1)
	check(pulses.is_empty(), "the new titan has not appeared yet")
	fight._play_growth(0.2)
	fight._play_growth(0.2)
	check(pulses.size() == 1, "one roll as the titan evolves")
	settings.rumble = false
	Rumble.tap(fight)
	Rumble.thump(fight)
	Rumble.roll(fight)
	check(pulses.size() == 1, "rumble off keeps every pulse quiet")
