extends GameTest
## Where a controller's (or keyboard's) highlight starts when it is the player's turn: on the button the cue
## bubble points at (a SUPER hit, what stops the foe's big move, Throw! for a tired wild titan), else on our
## best attack; one press of A then plays it. It stays where the player moved it, and touch shows none.
## A made-up save of its own.

var file: String
var fight: BattleScreen


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/fight-highlight.json" % checkout
	await touch_shows_none()
	await it_starts_on_the_best_attack()
	await it_starts_on_what_stops_the_big_move()
	await it_starts_on_throw_when_it_is_tired()
	await it_stays_where_the_player_moved_it()
	await a_fight_without_cues_has_one_too()
	fight.queue_free()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func open_fight(ours: Array, foe: String, balls: int = 3, cues: bool = true) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 0}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	for id: String in ours:
		p.fighters.append(Fighter.make(p.titans, id, 8))
	p.balls = balls
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(p, [Fighter.make(p.titans, foe, 9)] as Array[Fighter], false, 11), "Test fight")
	fight.time_scale = 6.0
	if cues:
		FightPace.attach(fight)
	await wait_frames(4)


func on() -> Control:
	return root.gui_get_focus_owner()


func words() -> String:
	return str(on().name) if on() != null else "none"


func index_of(kind: String, type: String = "") -> int:
	var list: Array[GameTitans.Move] = fight.battle.moves()
	for i: int in list.size():
		if list[i].kind == kind and (kind != "attack" or list[i].type == type):
			return i
	return -1


## The buttons go and come back, as at the start of a turn, with the fight as it is now.
func a_new_turn() -> void:
	fight.buttons.visible = false
	fight._update_view()
	fight.refresh()
	await wait_frames(3)


func touch_shows_none() -> void:
	await open_fight(["cinderpup"], "vinelet")
	var poke := InputEventScreenTouch.new()
	poke.position = Vector2(20.0, 20.0)
	poke.pressed = true
	await send(poke)
	await a_new_turn()
	check(on() == null, "touch: no highlight (%s)" % words())


func it_starts_on_the_best_attack() -> void:
	await open_fight(["cinderpup"], "vinelet")
	await press_button(JOY_BUTTON_DPAD_UP)
	await wait_frames(2)
	var fire: int = index_of("attack", "fire")
	check(on() == fight.move_buttons[fire], "the first press shows it on the SUPER hit (%s)" % words())
	# Against water the fire is weak: the plain strike.
	fight.battle.foe().species = fight.battle.titans.get_titan("bubbo")
	await a_new_turn()
	var plain: int = index_of("attack")
	check(plain != fire and on() == fight.move_buttons[plain], "a new turn, a foe it is weak against: on the plain strike (%s)" % words())
	fight.battle.foe().species = fight.battle.titans.get_titan("vinelet")
	await a_new_turn()
	await press_button(JOY_BUTTON_A)
	check(fight.battle.phase != Battle.Phase.CHOOSE and fight.battle.last_attack == fight.battle.moves()[fire].id, "one A plays the best move")


func it_starts_on_what_stops_the_big_move() -> void:
	# Magmite guards; neither it nor zaplet beats the other by type.
	await open_fight(["magmite", "bubbo"], "zaplet")
	await press_button(JOY_BUTTON_DPAD_UP)
	fight.battle.foe_plan = Battle.Plan.GATHER
	await a_new_turn()
	check(on() == fight.move_buttons[index_of("guard")], "a big move comes: on the guard (%s)" % words())
	fight.battle.foe_plan = Battle.Plan.NONE


func it_starts_on_throw_when_it_is_tired() -> void:
	await open_fight(["cinderpup"], "vinelet")
	await press_button(JOY_BUTTON_DPAD_UP)
	var foe: Fighter = fight.battle.foe()
	foe.hurt = foe.max_hp() - 2
	await a_new_turn()
	check(on() == fight.ball_button, "a tired wild titan: on Throw! (%s)" % words())
	fight.battle.party.balls = 0
	await a_new_turn()
	check(on() == fight.move_buttons[fight.battle.best_attack()], "with no ball left: on the best attack (%s)" % words())


func it_stays_where_the_player_moved_it() -> void:
	await open_fight(["cinderpup"], "vinelet")
	await press_button(JOY_BUTTON_DPAD_UP)
	var other: Button = fight.move_buttons[index_of("heal")]
	other.grab_focus()
	fight.refresh()
	await wait_frames(3)
	check(on() == other, "it stays where the player put it while they choose (%s)" % words())


func a_fight_without_cues_has_one_too() -> void:
	await open_fight(["cinderpup"], "vinelet", 3, false)
	await press_button(JOY_BUTTON_DPAD_UP)
	await wait_frames(2)
	check(on() == fight.move_buttons[fight.battle.best_attack()], "no cue bubble: on the best attack (%s)" % words())
