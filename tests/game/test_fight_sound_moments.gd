extends GameTest
## The fight's sounds come at their moments (scripts/game/fight_sound.gd, scripts/battle/fight_shows.gd), on the
## real screen with its entrances and cutscenes on: each opening plays the sounds made for it, no two loud ones
## on top of each other, and its boom as the titan is there; a power move has its own sound, not the healing
## chime; a hit is heard in the frame it lands, ours and the foe's; the end plays one level-up and one evolution
## tune at most, and a new fight starts with none of the last one's. A made-up party, nothing saved.

## The loud ones of an opening, and the least time (s) between the starts of two of them.
const LOUD: Array[String] = ["entrance", "versus", "shout", "villain_laugh", "super_hit", "hit"]
const APART: float = 0.3

var audio: GameAudio
var fight: HeardScreen
## Every sound of the fight: [its name, the playing scene's clock, the frame].
var heard: Array[Array] = []


## Notes the frame each hit lands in.
class HeardScreen extends BattleScreen:
	var landed: Array[int] = []

	func _hit_lands(side: int, colour: Color, big: bool, weak: bool) -> void:
		landed.append(Engine.get_process_frames())
		super(side, colour, big, weak)


func run() -> void:
	audio = GameAudio.of(root)
	Engine.max_fps = 60
	audio.sound_played.connect(_on_sound)
	BattleScreen.shows_in_scripts = true
	await a_villain_comes_in()
	await a_leader_and_a_trainer_call_out()
	await a_wild_titan_bursts_out_on_its_boom()
	await a_power_move_has_its_own_sound()
	BattleScreen.shows_in_scripts = false
	await hits_are_heard_as_they_land()
	await one_tune_each_and_none_in_the_next_fight()
	fight.queue_free()


func _on_sound(sound: String) -> void:
	var show: FightShow = fight.show_playing() if is_instance_valid(fight) else null
	heard.append([sound, show.t if show != null else -1.0, Engine.get_process_frames()])


func party() -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = GameTitans.of(root)
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 6))
	return p


func titan(id: String, level: int = 14) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


func open(battle: Battle, speed: float = 1.0) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	heard.clear()
	fight = HeardScreen.new()
	root.add_child(fight)
	fight.begin(battle, "Test fight")
	fight.time_scale = speed


func until(ready: Callable, what: String) -> void:
	for i: int in 3000:
		if ready.call():
			return
		await process_frame
	check(false, "in time: " + what)


func count(sound: String) -> int:
	return heard.filter(func(h: Array) -> bool: return h[0] == sound).size()


## When in the scene `sound` first played (s; INF: never).
func when(sound: String) -> float:
	for h: Array in heard:
		if h[0] == sound:
			return h[1]
	return INF


func names() -> Array:
	return heard.map(func(h: Array) -> String: return "%s %.2f" % [h[0], h[1]])


func watch_the_entrance() -> void:
	await until(func() -> bool: return fight.show_playing() == null, "the entrance ends")


func loud_ones_keep_apart(whose: String) -> void:
	var last: float = -INF
	for h: Array in heard:
		if LOUD.has(h[0]):
			check(float(h[1]) - last >= APART, "%s: %s has its moment to itself (%s)" % [whose, h[0], names()])
			last = h[1]


func a_villain_comes_in() -> void:
	await open(Battle.start_trainer(party(), titan("hackerlord", 9), "Hackerlord", 100, 3), 3.0)
	await watch_the_entrance()
	for sound: String in ["entrance", "villain_laugh", "shout", "versus"]:
		check(count(sound) == 1, "a villain's opening plays %s once (%s)" % [sound, names()])
	loud_ones_keep_apart("a villain")
	check(when("villain_laugh") - when("cries/hackerlord") >= 0.6, "their titan's cry is mostly over as they laugh (%s)" % [names()])
	check(when("shout") - when("villain_laugh") >= 1.1, "and the laugh as our tamer calls (%s)" % [names()])


func a_leader_and_a_trainer_call_out() -> void:
	for battle: Battle in [Battle.start(party(), GameGyms.team_of(GameGyms.FIRST, GameTitans.of(root)), true, 3, GameGyms.FIRST), Battle.start_trainer(party(), titan("bubbo"), "Juno", 25, 3)]:
		var who: String = "a trainer" if battle.is_trainer() else "a leader"
		await open(battle, 3.0)
		await watch_the_entrance()
		check(count("shout") == 2, "%s calls out, then our tamer (%s)" % [who, names()])
		check(count("versus") == 1 and count("villain_laugh") == 0, "%s: VERSUS slams, nobody laughs (%s)" % [who, names()])
		loud_ones_keep_apart(who)


## The boom of the "entrance" sound comes as the titan bursts out, at the plain speed and at the quicker one of a
## foe met before.
func a_wild_titan_bursts_out_on_its_boom() -> void:
	for speed: float in [1.0, FightPace.AGAIN_SPEED]:
		await open(Battle.start(party(), titan("bubbo"), false, 3), speed)
		await watch_the_entrance()
		check(count("entrance") == 1 and count("versus") == 1 and count("shout") == 1, "a wild titan's opening plays its sounds once each (%s)" % [names()])
		check(count("hit") + count("super_hit") == 0, "and no hit's sound (%s)" % [names()])
		var boom: float = when("entrance") + FightShows.BOOM_AT * speed
		check(absf(boom - FightShows.BURST) < 0.12, "x%.1f: it booms as the titan bursts out (%.2f s, it does at %.2f)" % [speed, boom, FightShows.BURST])
		loud_ones_keep_apart("a wild titan")


func a_power_move_has_its_own_sound() -> void:
	for how: String in ["full", "short"]:
		await open(Battle.start(party(), titan("bubbo"), false, 11))
		await until(func() -> bool: return fight.show_playing().takes_a_skip(), "the entrance can be skipped")
		fight.skip_show()
		await until(func() -> bool: return fight.buttons.visible, "our turn")
		var move: int = _fire_move()
		if how == "short":
			fight._seen_power["0 " + fight.battle.moves()[move].id] = true
		heard.clear()
		fight._on_move(move)
		check(fight.show_playing() != null and fight.show_playing().kind == "power", "a power move has its scene")
		await until(func() -> bool: return fight.show_playing() == null, "the power move ends")
		check(count("power_move") == 1, "%s: a power move plays its sound (%s)" % [how, names()])
		check(count("heal") == 0, "%s: and not the healing chime (%s)" % [how, names()])
		_heard_as_it_landed("%s power move" % how)


func _fire_move() -> int:
	var list: Array[GameTitans.Move] = fight.battle.moves()
	for i: int in list.size():
		if list[i].kind == "attack" and list[i].type == "fire":
			return i
	return 0


## Each hit's sound came in the frame its hit landed (or the next).
func _heard_as_it_landed(what: String) -> void:
	var hits: Array = heard.filter(func(h: Array) -> bool: return h[0] in ["hit", "super_hit", "weak_hit"])
	check(not hits.is_empty() and hits.size() == fight.landed.size(), "%s: every hit has its sound (%d landed, %s)" % [what, fight.landed.size(), names()])
	for i: int in mini(hits.size(), fight.landed.size()):
		var late: int = int(hits[i][2]) - fight.landed[i]
		check(late >= 0 and late <= 1, "%s: a hit is heard as it lands (%d frames after)" % [what, late])


func hits_are_heard_as_they_land() -> void:
	await open(Battle.start(party(), titan("bubbo", 20), false, 11))
	await until(func() -> bool: return fight.buttons.visible, "our turn")
	for plain: bool in [false, true]:
		var list: Array[GameTitans.Move] = fight.battle.moves()
		for i: int in list.size():
			if list[i].kind == "attack" and list[i].type.is_empty() == plain:
				heard.clear()
				fight.landed.clear()
				fight._on_move(i)
				break
		await until(func() -> bool: return fight.battle.phase == Battle.Phase.ENEMY and not fight.fx.shot_flying(), "ours has landed")
		await wait_frames(2)
		_heard_as_it_landed("our %s move" % ("plain" if plain else "typed"))
		# The foe's own attack, not dodged.
		heard.clear()
		fight.landed.clear()
		fight.battle._attack_us(_foe_attack())
		fight._after_action()
		await until(func() -> bool: return fight.battle.phase != Battle.Phase.DODGE and not fight.fx.shot_flying(), "the foe's has landed")
		await wait_frames(2)
		_heard_as_it_landed("the foe's move")
		await until(func() -> bool: return fight.buttons.visible, "our turn")


func _foe_attack() -> GameTitans.Move:
	for move: GameTitans.Move in fight.battle.moves_of(fight.battle.foe()):
		if move.kind == "attack":
			return move
	return null


func one_tune_each_and_none_in_the_next_fight() -> void:
	var tunes: Array[String] = []
	var note := func(tune: String) -> void: tunes.append(tune)
	audio.jingle_started.connect(note)
	await open(Battle.start(party(), titan("bubbo"), false, 3))
	for line: String in ["Quix is now level 5.", "Quix evolved into Quibbet!", "Zork is now level 5.", "Zork evolved into Zorblax!", "Mim grew too!"]:
		fight.battle.growth.append(line)
	fight.battle.outcome = "won"
	(fight.get_node("FightSound") as FightSound)._play_end(fight.battle)
	check([audio.jingle_playing] + audio.jingle_queue == ["win", "level_up", "evolve"], "two that evolve: one level-up and one evolution tune (%s, then %s)" % [audio.jingle_playing, audio.jingle_queue])
	await open(Battle.start(party(), titan("bubbo"), false, 4))
	check(audio.jingle_playing.is_empty() and audio.jingle_queue.is_empty(), "the next fight starts without them (%s, then %s)" % [audio.jingle_playing, audio.jingle_queue])
	await wait_frames(2)
	check(tunes == ["win"], "and hears none of them (%s)" % [tunes])
	audio.jingle_started.disconnect(note)
