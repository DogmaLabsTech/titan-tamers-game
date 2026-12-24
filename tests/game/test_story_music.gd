extends GameTest
## Story Mode's music and the fight's sounds (scripts/game/story_music.gd, fight_sound.gd): the town
## tune in the town and its buildings, the wild tune past the gate, the fight tune in a wild fight
## and the gym tune in the gym's, the place's tune back after each; a sound for a hit, a super hit,
## a weak hit, a guarded hit, a heal, a dodge and a faint; the ball's throw, landing, rocks and
## outcome; a blip for new text; the jingles at the end (win, catch, badge, level-up, evolve);
## Story Mode's own sounds on the Sfx bus. A made-up save of its own, never the player's, and its
## own settings file.

var router: GameRouter
var audio: GameAudio
var file: String
var heard: Array[String] = []
var jingles: Array[String] = []


func run() -> void:
	router = GameRouter.of(root)
	audio = GameAudio.of(root)
	audio.crossfade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/story-music-save.json" % checkout
	clear()
	audio.use_settings_file(file.replace("save.json", "settings.json"))
	GameSave.of(root).use_file(file)
	audio.sound_played.connect(func(sound: String) -> void: heard.append(sound))
	audio.jingle_started.connect(func(tune: String) -> void: jingles.append(tune))
	await router.go("story")
	await settle()
	if not current_scene is StoryScreen:
		check(false, "Story Mode opens")
		return
	await steps(3)
	check(audio.current == "town", "the town plays its tune (%s)" % audio.current)
	story_sounds_on_sfx()
	await the_wild_and_back()
	await rooms_play_the_town()
	await a_wild_fight_and_its_sounds()
	await the_ball()
	await a_gym_fight()
	await router.go(GameRouter.MENU)
	await settle()
	check(audio.current == "title", "leaving Story Mode, the title piece (%s)" % audio.current)
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		for path: String in [file, file.replace("save.json", "settings.json")]:
			if FileAccess.file_exists(path + suffix):
				DirAccess.remove_absolute(path + suffix)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func life() -> BattleLife:
	return screen().get_node("BattleLife") as BattleLife


func fight() -> BattleScreen:
	return life().fight


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame
		await process_frame


func until(done: Callable, what: String, most: int = 900) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
		await physics_frame
	check(false, "timed out waiting for " + what)
	return false


func story_sounds_on_sfx() -> void:
	var sound: StorySound = screen().get_node("World/Sound") as StorySound
	for tag: StringName in [&"steps", &"birds", &"gate", &"bell"]:
		check(StringName(sound.player(tag).get(&"bus")) == GameAudio.SFX_BUS, "Story Mode's %s play on the Sfx bus" % tag)


## Stands the tamer on the wild path, on the ground (placed under it, it would fall and start over).
func go_wild() -> void:
	screen().tamer().place_at(WildLife.ground(Vector2(0.0, -30.0)) + Vector3(0.0, 0.2, 0.0))


func the_wild_and_back() -> void:
	go_wild()
	await steps(3)
	check(audio.current == "wild", "past the gate, the wild tune (%s)" % audio.current)
	var line: float = WildLayout.SOUTH
	screen().tamer().place_at(Vector3(0.0, WildLife.ground(Vector2(0.0, line)).y + 0.2, line + 0.3))
	await steps(3)
	check(audio.current == "wild", "on the hedge line the tune stays as it was (%s)" % audio.current)
	screen().tamer().place_at(Vector3(0.0, 0.0, 5.0))
	await steps(3)
	check(audio.current == "town", "back in town, the town tune (%s)" % audio.current)


func enter(building: String) -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside(building, rooms.counter_spot(building), 0.0)
	await steps(5)


func leave_room() -> void:
	(screen().get_node("Doors") as BuildingDoors)._back_in_town()
	await steps(3)


func rooms_play_the_town() -> void:
	go_wild()
	await steps(3)
	await enter("medical")
	check(audio.current == "town", "in a building, the town tune (%s)" % audio.current)
	await leave_room()
	go_wild()
	await steps(3)


## Shows the news on the screen and waits for its hit to land: it is heard then. (The blip of its line is left out.)
func the_hit_lands() -> void:
	fight().refresh()
	await until(func() -> bool: return not fight().fx.shot_flying(), "the hit to land")
	await steps(1)
	while heard.has("text_blip"):
		heard.erase("text_blip")


func start_wild_fight(level: int = 3) -> void:
	# These fights start without meeting a wild titan, so none may roam while they run (one that
	# walks into the waiting tamer mid-fight leaves engine errors in the log when the fight closes).
	while not life().wild.wanderers.is_empty():
		life().wild._remove(0)
	var their: Array[Fighter] = [Fighter.make(GameTitans.of(root), BattleRules.WILD_POOL[0], level)]
	life().start_fight(their, false, "A wild zorblax!")
	await steps(2)


## Plays the hits and other lines straight on the Battle, as its turns would, and listens.
func a_wild_fight_and_its_sounds() -> void:
	await start_wild_fight()
	if fight() == null:
		check(false, "the fight starts")
		return
	check(audio.current == "fight", "a wild fight plays the fight tune (%s)" % audio.current)
	var battle: Battle = fight().battle
	var neutral := GameTitans.Move.new()
	neutral.type = ""
	neutral.power = 1
	heard.clear()
	battle.phase = Battle.Phase.DODGE
	battle.incoming = neutral
	battle.dodge(-1.0)
	await the_hit_lands()
	check(heard == ["hit"], "a plain hit (heard %s)" % [heard])
	heard.clear()
	battle.phase = Battle.Phase.DODGE
	battle.guarding = true
	battle.dodge(-1.0)
	await the_hit_lands()
	check(heard == ["guard"], "a guarded hit clangs (heard %s)" % [heard])
	var foe_type: String = battle.foe().species.type
	for pair: Array in [[1.5, "super_hit"], [0.75, "weak_hit"]]:
		var move_type: String = ""
		for t: String in BattleRules.BEATS:
			if BattleRules.type_multiplier(t, foe_type) == pair[0]:
				move_type = t
		if move_type.is_empty():
			continue
		heard.clear()
		battle._hit_foe(1, 1, move_type)
		await the_hit_lands()
		check(heard.has(pair[1]), "%s (heard %s)" % [pair[1], heard])
	heard.clear()
	battle.mine().hurt = 5
	battle._say("+5", "me")
	fight().refresh()
	check(heard == ["heal"], "a heal (heard %s)" % [heard])
	heard.clear()
	battle.phase = Battle.Phase.DODGE
	battle.dodge(BattleRules.DODGE_OK * 0.99)
	fight().refresh()  # its sound comes as the screen shows the line
	check(heard.has("dodge"), "a dodge (heard %s)" % [heard])
	fight().refresh()
	await steps(2)
	check(heard.has("text_blip"), "new text blips (heard %s)" % [heard])
	heard.clear()
	fight().time_scale = 6.0
	battle.phase = Battle.Phase.CHOOSE
	battle._hit_foe(9999, 99, "")
	fight().refresh()
	await steps(30)
	check(heard.has("hit") and heard.has("faint"), "a titan worn out faints after the hit (heard %s)" % [heard])
	if battle.phase == Battle.Phase.DIZZY:
		fight()._let_go()
	await until(func() -> bool: return battle.phase == Battle.Phase.OVER and not jingles.is_empty(), "the win jingle")
	check(jingles.size() > 0 and jingles[0] == "win", "a win plays the win jingle (%s)" % [jingles])
	# The music ducks on the audio's next update after the jingle starts. Two process frames: the
	# signal comes before the nodes' _process, and a slow frame runs several physics steps before
	# any _process, so steps(1) can end before the audio has updated at all.
	await wait_frames(2)
	check(audio.duck < 1.0, "the fight tune ducks under it")
	await end_fight()
	check(audio.current == "wild", "after the fight, the place's tune again (%s)" % audio.current)
	audio.stop_jingles()


func end_fight() -> void:
	if not await until(func() -> bool: return fight().popup.visible and fight().popup_buttons.has_node("GoOn") and not (fight().popup_buttons.get_node("GoOn") as Button).disabled, "the end card"):
		return
	(fight().popup_buttons.get_node("GoOn") as Button).pressed.emit()
	await steps(3)


func the_ball() -> void:
	go_wild()
	await steps(3)
	check(audio.current == "wild", "out in the wild again (%s)" % audio.current)
	await start_wild_fight(2)
	if fight() == null:
		return
	fight().time_scale = 6.0
	var battle: Battle = fight().battle
	battle.party.balls = maxi(battle.party.balls, 3)
	battle.foe().take(battle.foe().hp() - 1)
	fight().refresh()
	heard.clear()
	jingles.clear()
	fight()._on_ball()
	await until(func() -> bool: return fight().catch_game != null and fight().catch_game.running, "the catch game to start")
	battle.rng.seed = 1
	fight().end_catch(1.0)
	await until(func() -> bool: return not fight()._ball_busy(), "the ball to land and show its outcome")
	await steps(2)
	check(heard.has("throw"), "the ball whooshes (heard %s)" % [heard])
	check(heard.count("ball_rock") >= 1 + BallThrow.ROCKS, "it lands and rocks three times (heard %s)" % [heard])
	if battle.outcome == "caught":
		# With the end card, after any level-up or evolution scene (the team learns from a catch too).
		await until(func() -> bool: return jingles.has("caught"), "the caught jingle")
		check(jingles.has("caught"), "a catch plays the caught jingle (%s)" % [jingles])
	else:
		check(heard.has("break_free"), "it breaks free (heard %s)" % [heard])
		battle.run_away()
		fight()._after_action()
	await end_fight()
	check(audio.current == "wild", "after the fight, the wild tune again (%s)" % audio.current)
	audio.stop_jingles()


func a_gym_fight() -> void:
	screen().tamer().place_at(Vector3(0.0, 0.0, 5.0))
	await steps(3)
	await enter("gym")
	life().start_gym()
	await steps(2)
	if fight() == null:
		check(false, "the gym fight starts")
		return
	check(audio.current == "gym", "the gym fight plays the gym tune (%s)" % audio.current)
	fight().time_scale = 6.0
	var battle: Battle = fight().battle
	jingles.clear()
	battle.foe_index = battle.foes.size() - 1
	battle.growth.append("Zorblax evolved into Quibbet!")
	battle.growth.append("Zorblax is now level 9.")
	battle._hit_foe(9999, 99, "")
	fight().refresh()
	fight()._after_action()
	await until(func() -> bool: return jingles.size() >= 1, "the badge jingle")
	audio._on_jingle_finished()
	audio._on_jingle_finished()
	check(jingles == ["badge", "evolve", "level_up"], "the badge, then the evolution and the level-up (%s)" % [jingles])
	await end_fight()
	check(audio.current == "town", "after the gym fight, the town tune (%s)" % audio.current)
	audio.stop_jingles()
