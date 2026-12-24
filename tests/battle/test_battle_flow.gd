extends GameTest
## What makes a fight's turn a choice, and its rhythm: the foe shows its big move and its guard a turn
## ahead, a SUPER or fired-up hit breaks either, a guard or a swap blocks the big one; good dodging
## fires ours up; a near miss halves the hit; ours hangs on once; a foe lost to is gentler; a tired
## wild titan stays catchable; the whole team learns; fights stay a fair length. On the screen: the
## cue bubble with the move that answers (FightCues), the gathering scene, the quick waits, the slow
## last hit and the shorter second entrance (FightPace), every hit told long enough to be read whatever
## the foe does next, and a leader's strongest. A made-up save of its own.

var file: String
var fight: BattleScreen
var pace: FightPace


func run() -> void:
	fair_lengths()
	a_big_move_is_shown_and_blocked()
	only_the_strongest_is_the_ace()
	the_best_attack_counts_it_all()
	a_super_hit_stops_it()
	a_guard_halves_and_breaks()
	mixing_attacks_is_a_combo()
	dodges_fire_ours_up()
	a_near_miss_halves()
	ours_hangs_on_once()
	a_foe_lost_to_is_gentler()
	a_tired_wild_titan_stays_tired()
	a_mend_when_healthy_costs_no_turn()
	a_swap_comes_in_on_guard()
	the_whole_team_learns()
	foes_plan_by_their_wits()
	a_guard_is_over_with_the_foes_turn()
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/battle-flow.json" % checkout
	Engine.max_fps = 60
	BattleScreen.shows_in_scripts = true
	await a_met_foes_entrance_is_shorter()
	await the_bubble_says_what_to_do()
	await the_waits_are_quick_and_the_last_hit_slow()
	await a_hit_can_be_read()
	await a_leader_calls_their_strongest()
	await a_calm_foe_lets_us_read()
	await a_level_up_between_two_foes_plays()
	await a_tap_reads_on()
	await a_guard_stops_the_big_move_by_itself()
	await a_quick_last_throw_finds_it_home()
	await one_swapped_in_does_not_burn()
	await a_speed_set_from_outside_stays()
	BattleScreen.shows_in_scripts = false
	if fight != null:
		fight.queue_free()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func party(ids: Array = ["cinderpup"], level: int = 6) -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = GameTitans.of(root)
	for id: String in ids:
		p.fighters.append(Fighter.make(p.titans, id, level))
	return p


func titan(id: String, level: int = 6) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


func index_of(b: Battle, kind: String, type: String = "") -> int:
	var list: Array[GameTitans.Move] = b.moves()
	for i: int in list.size():
		if list[i].kind == kind and (kind != "attack" or list[i].type == type):
			return i
	return -1


func said(b: Battle, words: String) -> bool:
	return b.news.any(func(entry: Array) -> bool: return str(entry[0]).contains(words))


## Puts the fight at the foe's turn with its big move ready to come.
func gather(b: Battle) -> void:
	b.foe_plan = Battle.Plan.GATHER
	b.phase = Battle.Phase.CHOOSE


func fair_lengths() -> void:
	check(BattleRules.evened(10, 30, 10, 3.0) == 10, "a fair hit stays as it is")
	check(BattleRules.evened(10, 120, 10, 3.0) > 15, "a hit on a far tougher titan does more")
	check(BattleRules.evened(20, 20, 20, 4.0) <= 10, "one on a far weaker titan does less")
	check(BattleRules.evened(1, 1, 50, 9.0) == 1, "and never nothing")
	var leader: BattleRules.Wits = BattleRules.Wits.LEADER
	check(BattleRules.we_last(leader, false, 9) == BattleRules.WE_LAST[leader] and BattleRules.we_last(leader, true, 30) < BattleRules.we_last(leader, true, 20), "later leaders hit harder")
	check(BattleRules.we_last(leader, false, 40, true) > BattleRules.we_last(leader, false, 40) and BattleRules.we_last(leader, false, 19, true) == BattleRules.we_last(leader, false, 19), "a gym's rematch less so")
	check(BattleRules.we_last(BattleRules.Wits.WILD, false, 30) == BattleRules.WE_LAST[0], "wild titans do not")
	check(BattleRules.matchup("fire", "nature") == 1 and BattleRules.matchup("fire", "water") == -1 and BattleRules.matchup("fire", "storm") == 0 and BattleRules.matchup("cosmic", "fire") == 0, "the matchup reads the types both ways")


func a_big_move_is_shown_and_blocked() -> void:
	# Magmite (fire) guards, and neither it nor zaplet (storm) beats the other by type.
	var b: Battle = Battle.start(party(["magmite"]), titan("zaplet"), false, 3)
	b.phase = Battle.Phase.ENEMY
	b._foe_turns = 4
	var gathered: bool = false
	for seed_value: int in 60:
		b.rng.seed = seed_value
		b.phase = Battle.Phase.ENEMY
		b._plan_rest = 0
		b.foe_plan = Battle.Plan.NONE
		b.foe_turn()
		if b.foe_plan == Battle.Plan.GATHER:
			gathered = true
			break
		b.phase = Battle.Phase.CHOOSE
	check(gathered and b.phase == Battle.Phase.CHOOSE, "a foe gathers power, and the turn is ours")
	check(said(b, "gathers power for a BIG move!"), "it says so")
	var full: int = b.mine().hp()
	b.play(index_of(b, "guard"))
	b.foe_turn()
	check(b.phase == Battle.Phase.DODGE and b.incoming_big and b.will_block(), "the big hit comes the next turn, at our guard")
	b.dodge(-1.0)
	check(b.mine().hp() == full, "the guard stops it: nothing lost (%d of %d)" % [b.mine().hp(), full])
	check(b.fired_up and said(b, "Blocked!") and b.phase == Battle.Phase.CHOOSE and not b.guarding, "and fires ours up")
	b.news.clear()
	gather(b)
	b.play(index_of(b, "guard"))
	b.foe_turn()
	b.dodge(0.05)
	check(said(b, "Blocked!") and not said(b, "COUNTER!") and b.fired_up, "again while fired up, whatever is pressed")
	b.fired_up = false
	gather(b)
	b.play(index_of(b, "attack"))
	b.foe_turn()
	b.dodge(-1.0)
	var open: int = full - b.mine().hp()
	check(open > 0, "without the guard it hurts (%d)" % open)


func only_the_strongest_is_the_ace() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var b: Battle = Battle.start_gym(party(), "tide", 3)
	b.foe_index = 1
	check(not b.foe_is_ace(), "not before the last")
	b.foe().hurt = b.foe().max_hp() - 1
	b.play(0)
	check(said(b, "The leader sends their strongest!") and not said(b, "the next one"), "their strongest, last of three, is told")
	b.send_next()
	check(b.foe_is_ace(), "and is the ace")
	b = Battle.start_gym(party(), "ember", 3)
	b.foe_index = b.foes.size() - 2
	b.foe().hurt = b.foe().max_hp() - 1
	b.play(0)
	check(b.phase == Battle.Phase.NEXT and not said(b, "strongest"), "a last one weaker than the others is not")
	b.send_next()
	check(not b.foe_is_ace(), "nor does it fight as one")
	b = Battle.start(party(), [Fighter.make(titans, "bubbo", 5), Fighter.make(titans, "bubbo", 9)] as Array[Fighter], true, 3)
	b.foe_index = 1
	check(not b.foe_is_ace(), "two make no ace")


func the_best_attack_counts_it_all() -> void:
	var b: Battle = Battle.start(party(["cinderpup"]), titan("vinelet", 12), false, 3)
	check(b.best_attack() == index_of(b, "attack", "fire"), "fire on nature")
	b.last_attack = b.moves()[b.best_attack()].id
	check(b.best_attack() == index_of(b, "attack", "fire"), "still, though the other would be a combo")
	b.foe().species = GameTitans.of(root).get_titan("bubbo")
	check(b.best_attack() == index_of(b, "attack"), "not on water")


func a_super_hit_stops_it() -> void:
	var b: Battle = Battle.start(party(["cinderpup"]), titan("vinelet", 12), false, 3)
	gather(b)
	check(b.has_super(), "fire has a SUPER hit on nature")
	b.play(index_of(b, "attack", "fire"))
	check(b.foe_plan == Battle.Plan.NONE and said(b, "stops its big move!"), "a SUPER hit stops the big move")
	b.foe_turn()
	check(not b.incoming_big, "the foe's next hit is a plain one")
	b.phase = Battle.Phase.CHOOSE
	gather(b)
	b.play(index_of(b, "attack"))
	check(b.foe_plan == Battle.Plan.GATHER, "a plain hit does not")


func a_guard_halves_and_breaks() -> void:
	var plain: int = 0
	var halved: int = 0
	for guards: bool in [false, true]:
		var b: Battle = Battle.start(party(["cinderpup"]), titan("bubbo", 14), false, 3)
		b.foe_plan = Battle.Plan.GUARD if guards else Battle.Plan.NONE
		b.play(index_of(b, "attack"))
		if guards:
			halved = b.foe().hurt
		else:
			plain = b.foe().hurt
	check(halved > 0 and halved <= ceili(plain / 2.0) + 1, "a foe's guard halves our hit (%d of %d)" % [halved, plain])
	var c: Battle = Battle.start(party(["cinderpup"]), titan("bubbo", 14), false, 3)
	c.foe_plan = Battle.Plan.GUARD
	c.fired_up = true
	c.play(index_of(c, "attack"))
	check(c.foe().hurt > plain and said(c, "breaks its guard!") and not c.fired_up, "a fired-up hit breaks it, once (%d)" % c.foe().hurt)


func mixing_attacks_is_a_combo() -> void:
	var b: Battle = Battle.start(party(["cinderpup", "bubbo"]), titan("bubbo", 14), false, 3)
	var smash: int = index_of(b, "attack")
	check(not b.combo_with(b.moves()[smash]), "a first attack is no combo")
	b.play(smash)
	var alone: int = b.foe().hurt
	check(not said(b, "Combo!") and not b.combo_with(b.moves()[smash]) and b.combo_with(b.moves()[index_of(b, "attack", "fire")]), "the other attack would be one now")
	check(not b.combo_with(b.moves()[index_of(b, "heal")]), "a mend never is")
	b.phase = Battle.Phase.CHOOSE
	b.play(index_of(b, "attack", "fire"))
	check(said(b, "Combo!"), "and it says so")
	b.foe().hurt = 0
	b.phase = Battle.Phase.CHOOSE
	b.play(smash)
	check(b.foe().hurt > alone, "a combo hits harder (%d, %d)" % [b.foe().hurt, alone])
	b.phase = Battle.Phase.CHOOSE
	b.swap(1)
	check(b.last_attack.is_empty(), "a fresh titan starts anew")


func dodges_fire_ours_up() -> void:
	var b: Battle = Battle.start(party(), titan("bubbo", 9), false, 3)
	for k: int in BattleRules.DODGES_TO_FIRE:
		check(not b.fired_up, "not yet after %d dodges" % k)
		b.phase = Battle.Phase.ENEMY
		b._foe_turns = 0
		b.foe_turn()
		b.dodge(0.3)
	check(b.fired_up, "dodges in a row fire ours up")
	b.fired_up = false
	b.phase = Battle.Phase.ENEMY
	b._foe_turns = 0
	b.foe_turn()
	b.dodge(0.05)
	check(b.fired_up and said(b, "COUNTER!"), "so does one counter")


func a_near_miss_halves() -> void:
	var hurt: Array[int] = []
	for press: float in [-1.0, BattleRules.DODGE_EARLY - 0.05, 0.3]:
		var b: Battle = Battle.start(party(), titan("bubbo", 9), false, 5)
		b.phase = Battle.Phase.ENEMY
		b.foe_turn()
		b.dodge(press)
		hurt.append(b.mine().hurt)
		if press > BattleRules.DODGE_OK:
			check(said(b, "Close!"), "it says Close!")
	check(hurt[0] > hurt[1] and hurt[1] > 0 and hurt[2] == 0, "no press, nearly in time, in time: %s" % [hurt])


func ours_hangs_on_once() -> void:
	var b: Battle = Battle.start(party(["cinderpup"], 2), titan("tsunamaw", 40), false, 5)
	for time: int in 2:
		b.mine().hurt = int(b.mine().max_hp() * 0.45)
		b.phase = Battle.Phase.ENEMY
		b._foe_turns = 0
		b.foe_turn()
		b.dodge(-1.0)
		check(b.mine().hp() == 1 and said(b, "hangs on!"), "over half its health it always hangs on at 1 (%d)" % b.mine().hp())
	b._hung_on.clear()
	for time: int in 2:
		b.mine().hurt = ceili(b.mine().max_hp() * 0.58)
		b.phase = Battle.Phase.ENEMY
		b._foe_turns = 0
		b.foe_turn()
		b.dodge(-1.0)
		check(b.mine().hp() == 1 if time == 0 else b.outcome == "lost", "under half its health only once a fight (%d, %s)" % [time, b.outcome])


func a_foe_lost_to_is_gentler() -> void:
	var hurt: Array[int] = []
	for losses: int in [0, 9]:
		var b: Battle = Battle.start(party(), titan("bubbo", 12), false, 5)
		b.ease_by = losses
		b.phase = Battle.Phase.ENEMY
		b.foe_turn()
		b.dodge(-1.0)
		hurt.append(b.mine().hurt)
		if losses > 0:
			check(b.ease_by == BattleRules.EASE_MOST and b.dodge_window() > BattleRules.DODGE_OK and b.dodge_window() <= BattleRules.DODGE_EARLY, "the dodge is easier too")
	check(hurt[1] < hurt[0], "its hits are softer (%s)" % [hurt])


func a_tired_wild_titan_stays_tired() -> void:
	var b: Battle = Battle.start(party(), titan("vinelet", 9), false, 5)
	b.foe().hurt = b.foe().max_hp() - 3
	check(b.can_throw(), "it is tired enough to catch")
	for seed_value: int in 40:
		b.rng.seed = seed_value
		b.phase = Battle.Phase.ENEMY
		b._foe_turns = 5
		b._plan_rest = 0
		b.foe_turn()
		check(b.foe().hp() == 3 and b.foe_plan != Battle.Plan.GATHER, "it neither mends nor gathers power")
		b.phase = Battle.Phase.CHOOSE
	var half: int = ceili(b.foe().max_hp() * (1.0 - BattleRules.MENDS_FROM))
	b.foe().hurt = half
	var mended: int = 0
	for seed_value: int in 40:
		b.rng.seed = seed_value
		b._foe_mended = false
		b.phase = Battle.Phase.ENEMY
		b.foe_turn()
		b.foe().hurt = half
		mended += int(b._foe_mended)
	check(mended > 5, "half worn out it may mend (%d of 40)" % mended)


func a_mend_when_healthy_costs_no_turn() -> void:
	var b: Battle = Battle.start(party(), titan("vinelet"), false, 5)
	b.play(index_of(b, "heal"))
	check(b.phase == Battle.Phase.CHOOSE and said(b, "Healthy!"), "nothing to mend: still our turn")
	b.mine().take(9)
	b.play(index_of(b, "heal"))
	check(b.phase == Battle.Phase.ENEMY and b.mine().hurt < 9, "hurt, it mends")


func a_swap_comes_in_on_guard() -> void:
	var b: Battle = Battle.start(party(["cinderpup", "bubbo"]), titan("magmite", 9), false, 5)
	b.fired_up = true
	b.swap(1)
	check(b.mine().id == "bubbo" and b.guarding and not b.fired_up, "the one swapped in is on guard, the fire stays behind")
	b.foe_plan = Battle.Plan.GATHER
	b.foe_turn()
	b.dodge(-1.0)
	check(b.fired_up and b.mine().hurt == 0, "a swap blocks a big move")


func the_whole_team_learns() -> void:
	var p: Party = party(["cinderpup", "bubbo", "zaplet"], 6)
	p.fighters[2].level = 3
	p.fighters[2].xp = 99
	var b: Battle = Battle.start(p, titan("vinelet", 6), false, 5)
	b.foe().hurt = b.foe().max_hp() - 1
	p.balls = 0
	b.play(0)
	check(b.outcome == "won", "won")
	check(p.fighters[0].xp == BattleRules.WIN_XP, "the one that fought gets it all (%d)" % p.fighters[0].xp)
	check(p.fighters[1].xp == roundi(BattleRules.WIN_XP * BattleRules.BENCH_XP), "one that stayed out half (%d)" % p.fighters[1].xp)
	check(p.fighters[2].level == 4, "a young one learns more from a foe above it")
	check(b.growth.has("Zaplet grew too!") and b.growth_events.is_empty(), "its level is one line, no scene to wait for (%s)" % [b.growth])
	check(BattleRules.xp_for(40, 20, 5) == 20 and BattleRules.xp_for(40, 5, 40) == 80, "XP by level stays inside its bounds")


## Over many turns: a wild titan never guards, a leader's guards and gathers power.
func foes_plan_by_their_wits() -> void:
	var seen: Dictionary = {}
	for who: String in ["wild", "leader"]:
		var team: Array[Fighter] = titan("boulderback", 9)
		var b: Battle = Battle.start(party(["pebblump"], 9), team, who == "leader", 5)
		var plans: Dictionary = {Battle.Plan.NONE: 0, Battle.Plan.GATHER: 0, Battle.Plan.GUARD: 0}
		var twice: bool = false
		var last: Battle.Plan = Battle.Plan.NONE
		for turn: int in 200:
			b.phase = Battle.Phase.ENEMY
			b.foe_turn()
			plans[b.foe_plan] += 1
			twice = twice or (last != Battle.Plan.NONE and b.foe_plan != Battle.Plan.NONE)
			last = b.foe_plan
			if turn == 0:
				check(b.foe_plan == Battle.Plan.NONE, "%s: the first turn is a plain attack" % who)
		seen[who] = plans
		check(not twice, "%s: never two plans running" % who)
	check(seen["wild"][Battle.Plan.GUARD] == 0 and seen["leader"][Battle.Plan.GUARD] > 10, "only the leader's guards (%s)" % [seen])
	check(seen["wild"][Battle.Plan.GATHER] > 5 and seen["leader"][Battle.Plan.GATHER] > 10, "both gather power (%s)" % [seen])


func a_guard_is_over_with_the_foes_turn() -> void:
	var b: Battle = Battle.start(party(["magmite"]), titan("zaplet"), false, 3)
	b._foe_turns = 4
	for seed_value: int in 60:
		b.rng.seed = seed_value
		b._plan_rest = 0
		b.foe_plan = Battle.Plan.NONE
		b.phase = Battle.Phase.CHOOSE
		b.play(index_of(b, "guard"))
		check(b.guarding, "on guard")
		b.foe_turn()
		if b.phase == Battle.Phase.CHOOSE:
			break
		b.dodge(0.3)
	check(b.foe_plan == Battle.Plan.GATHER and not b.guarding, "a guard the foe did not hit is over: it must be raised again for the big move")
	b.foe().hurt = b.foe().max_hp() - 1
	b.play(index_of(b, "attack", "fire"))
	check(not b.foe().is_up() and b.foe_plan == Battle.Plan.NONE, "a foe that goes down gathers no more")


# --- on the screen ------------------------------------------------------------------------------

func open_fight(battle: Battle, scale: float, met: bool = false) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(battle, "Test fight")
	fight.time_scale = scale
	pace = FightPace.attach(fight, met)


func screen_party(ids: Array = ["cinderpup", "bubbo"]) -> Party:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 0}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	for id: String in ids:
		p.fighters.append(Fighter.make(p.titans, id, 6))
	p.balls = 3
	return p


func frames_until(done: Callable, most: int = 2000) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
	return done.call()


func skip_scene() -> void:
	await frames_until(func() -> bool: return fight.show_playing() == null or fight.show_playing().takes_a_skip(), 200)
	fight.skip_show()
	await wait_frames(2)


func a_met_foes_entrance_is_shorter() -> void:
	await open_fight(Battle.start(screen_party(), titan("vinelet"), false, 11), 1.0, true)
	await wait_frames(3)
	check(is_equal_approx(fight.time_scale, FightPace.AGAIN_SPEED), "a foe met before comes in quicker (%.2f)" % fight.time_scale)
	await skip_scene()
	await wait_frames(3)
	check(is_equal_approx(fight.time_scale, 1.0), "the turns are at the fight's own speed (%.2f)" % fight.time_scale)
	await open_fight(Battle.start(screen_party(), titan("vinelet"), false, 11), 1.0, false)
	await wait_frames(3)
	check(is_equal_approx(fight.time_scale, 1.0), "a new one in full")
	await skip_scene()


func the_bubble_says_what_to_do() -> void:
	var battle: Battle = fight.battle
	await wait_frames(20)
	var cues: FightCues = pace.cues
	check(fight.buttons.visible and cues.visible and cues.tip == "Fire beats nature!", "at first it tells how the types stand (%s)" % cues.tip)
	check(cues.answer == fight.move_buttons[index_of(battle, "attack", "fire")], "and glows round the SUPER move")
	check(cues.mouse_filter == Control.MOUSE_FILTER_IGNORE and cues.get_index() < fight.popup.get_index(), "it takes no taps and stays under the popup")
	var frame: Control = cues.answer.get_node_or_null("AnswerFrame") as Control
	check(cues.signs == (["fire", "nature"] as Array[String]) and cues.combo_on < 0, "shown by the two types' signs, and no combo is offered beside it (%s)" % [cues.signs])
	check(frame != null and frame.visible and frame.show_behind_parent and frame.mouse_filter == Control.MOUSE_FILTER_IGNORE, "with a frame behind that button's face that takes no taps")
	battle.foe_plan = Battle.Plan.GATHER
	await frames_until(func() -> bool: return fight.show_playing() != null, 5)
	check(fight.show_playing() != null and fight.show_playing().kind == "gather", "a foe that gathers power gets a scene")
	check(not cues.visible or cues.title.is_empty(), "no bubble while it plays")
	await skip_scene()
	await wait_frames(3)
	check(fight.buttons.visible and fight.camera.shot_name == "wide", "then our turn, seen from the fight's own view")
	check(cues.title == "Big move next!" and cues.answer == fight.move_buttons[index_of(battle, "attack", "fire")], "the bubble warns and points at the move that stops it (%s)" % cues.title)
	check(cues.tip.begins_with(battle.moves()[index_of(battle, "attack", "fire")].name) and cues.signs == (["fire"] as Array[String]), "by its name and sign (%s)" % cues.tip)
	await frames_until(func() -> bool: return cues.acts.charge >= 1.0, 200)
	var held: Node3D = fight.foe_figure.get_child(0) as Node3D
	check(cues.acts.charge >= 1.0 and held.has_meta(&"fx_scale") and held.scale.y < (held.get_meta(&"fx_scale") as Vector3).y * 0.95 and fight.fx.has_node("Aura"), "the foe crouches and glows while we choose")
	battle.foe().species = battle.titans.get_titan("zaplet")
	await wait_frames(2)
	check(cues.answer == fight.swap_button and cues.signs == (["team"] as Array[String]), "with no SUPER hit and no guard it points at the team")
	check(frame.get_parent() == fight.swap_button and frame.visible, "and the frame goes there with it")
	battle.fired_up = true
	await wait_frames(2)
	check(cues.answer == fight.move_buttons[battle.best_attack()], "fired up, any hit stops it: not the team, which would lose the fire (%s)" % cues.tip)
	battle.fired_up = false
	battle.foe().species = battle.titans.get_titan("vinelet")
	battle.foe_plan = Battle.Plan.GUARD
	await wait_frames(2)
	check(cues.title == "It is on guard!", "a guard is told too")
	battle.foe_plan = Battle.Plan.NONE
	await frames_until(func() -> bool: return cues.acts.charge <= 0.0, 200)
	await wait_frames(2)
	check(held.scale.is_equal_approx(held.get_meta(&"fx_scale")) and is_zero_approx(fight.foe_figure.rotation.x) and not fight.fx.has_node("Aura"), "a foe that let go stands as it did")
	battle.foe().hurt = battle.foe().max_hp() - 2
	await wait_frames(2)
	check(cues.signs == (["ball"] as Array[String]) and cues.answer == fight.ball_button, "a tired wild titan: the ball, and its button glows")
	battle.foe().hurt = 0
	battle.fired_up = true
	await wait_frames(2)
	check(fight.mine_figure.has_node("Flames") and cues.title == "Fired up!" and cues.at_side == 0 and cues.answer == fight.move_buttons[battle.best_attack()], "ours fired up burns, and its bubble points at its best hit (%s)" % cues.title)
	battle.fired_up = false
	battle.foe().species = battle.titans.get_titan("zaplet")
	var fire: int = index_of(battle, "attack", "fire")
	battle.last_attack = battle.moves()[index_of(battle, "attack")].id
	await wait_frames(2)
	check(cues.title.is_empty() and cues.combo_on == fire, "with nothing else to tell, the better hit is marked as a combo (%d)" % cues.combo_on)
	battle.last_attack = battle.moves()[fire].id
	battle.foe().species = battle.titans.get_titan("vinelet")
	await wait_frames(2)
	check(cues.combo_on < 0, "but never a worse one than the SUPER hit")
	battle.last_attack = ""
	fight._ask_run()
	await wait_frames(2)
	check(cues.title.is_empty(), "no bubble behind a question")
	fight._close_popup()


func a_guard_stops_the_big_move_by_itself() -> void:
	await open_fight(Battle.start(screen_party(["magmite"]), titan("zaplet"), false, 11), 4.0, true)
	await skip_scene()
	var battle: Battle = fight.battle
	await frames_until(func() -> bool: return fight.buttons.visible, 200)
	battle.foe_plan = Battle.Plan.GATHER
	battle._foe_turns = 3
	await frames_until(func() -> bool: return fight.show_playing() != null, 20)
	await skip_scene()
	await frames_until(func() -> bool: return fight.buttons.visible, 200)
	var guard: int = index_of(battle, "guard")
	check(pace.cues.answer == fight.move_buttons[guard], "the bubble points at the guard")
	fight._on_move(guard)
	var rings: Array[int] = [0]
	var pressed: Array[bool] = [false]
	var done: bool = await frames_until(func() -> bool:
		if battle.phase == Battle.Phase.DODGE and fight.show_playing() == null and not fight.screen_fx.dodge.is_empty():
			rings[0] += 1
		if battle.will_block() and pace.cues._blocking:
			fight.press_dodge()  # what the controller's button does
			pressed[0] = true
		return battle.phase == Battle.Phase.CHOOSE and battle.fired_up, 900)
	check(done and battle.mine().hurt == 0, "the shield stops it with no press, nothing lost (%d)" % battle.mine().hurt)
	check(rings[0] == 0, "and no ring asks for one (%d frames)" % rings[0])
	check(pressed[0] and not fight.message.text.contains("Too early!"), "a press all the same is not told off (%s)" % fight.message.text)
	await frames_until(func() -> bool: return fight.buttons.visible, 600)
	check(pace.cues.title == "Fired up!", "then it is told that ours is fired up (%s)" % pace.cues.title)


func one_swapped_in_does_not_burn() -> void:
	await open_fight(Battle.start(screen_party(), titan("bubbo"), false, 11), 1.0, true)
	await skip_scene()
	var battle: Battle = fight.battle
	await frames_until(func() -> bool: return fight.buttons.visible, 200)
	battle.fired_up = true
	await wait_frames(3)
	check(fight.mine_figure.has_node("Flames"), "ours burns")
	# By number: the screen frees the figure that leaves, and a lambda may not hold a freed one.
	var old: int = fight.mine_figure.get_instance_id()
	battle.swap(1)
	fight._after_action()
	var burnt: Array[bool] = [false]
	await frames_until(func() -> bool:
		burnt[0] = burnt[0] or (fight.mine_figure != null and fight.mine_figure.get_instance_id() != old and fight.mine_figure.has_node("Flames"))
		return battle.phase == Battle.Phase.DODGE, 400)
	check(battle.mine().id == "bubbo" and not burnt[0], "the one swapped in does not")


func a_quick_last_throw_finds_it_home() -> void:
	await open_fight(Battle.start(screen_party(), titan("bubbo"), false, 11), 1.0, true)
	await skip_scene()
	var battle: Battle = fight.battle
	await frames_until(func() -> bool: return fight.buttons.visible, 200)
	battle.foe().hurt = battle.foe().max_hp() - 1
	var home: Vector3 = fight.spot_of(1)
	fight._on_move(index_of(battle, "attack"))
	var far: Array[float] = [0.0]
	await frames_until(func() -> bool:
		far[0] = maxf(far[0], fight.foe_figure.position.distance_to(home))
		return fight.popup.visible and far[0] > 0.3, 300)
	check(battle.phase == Battle.Phase.DIZZY and far[0] > 0.3, "the last hit throws it back (%.2f)" % far[0])
	fight._throw_dizzy()
	await wait_frames(3)
	check(fight.foe_figure.position.distance_to(home) < 0.02 and is_zero_approx(fight.foe_figure.rotation.x), "a throw meanwhile finds it on its pad (%s)" % (fight.foe_figure.position - home))


func the_waits_are_quick_and_the_last_hit_slow() -> void:
	var battle: Battle = fight.battle
	# In lists: a lambda's own copy of a plain number never comes back out.
	var speeds: Array[float] = []
	var in_dodge: Array[float] = []
	fight._on_move(index_of(battle, "attack", "fire"))
	await frames_until(func() -> bool:
		speeds.append(fight.time_scale)
		if battle.phase == Battle.Phase.DODGE and fight.show_playing() == null and fight.dodge_time > 0.2:
			in_dodge.append(fight.time_scale)
		return in_dodge.size() > 5, 900)
	check(is_equal_approx(speeds.max(), FightPace.WAIT_SPEED), "the wait before the foe's turn is quick (%.2f)" % speeds.max())
	check(in_dodge.size() > 5 and is_equal_approx(in_dodge.max(), 1.0) and is_equal_approx(in_dodge.min(), 1.0), "the dodge ring closes at its plain speed (%s)" % [in_dodge])
	await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible, 900)
	battle.party.balls = 0
	battle.foe().hurt = battle.foe().max_hp() - 1
	fight._on_move(1)
	speeds.clear()
	await frames_until(func() -> bool:
		speeds.append(fight.time_scale)
		return fight.end_card_shown(), 1500)
	check(speeds.min() <= FightPace.SLOW + 0.01, "the last hit lands in slow motion (%.2f)" % speeds.min())
	check(fight.end_card_shown() and not pace.slow(), "and the end card still comes")


## Our move by its scene, then a plain strike: either way what it did stands told in the open box for its
## read_time before the foe's move takes its place there, as its ring closes. The box is away until the big move
## has landed.
func a_hit_can_be_read() -> void:
	await open_fight(Battle.start(screen_party(), titan("boulderback", 12), false, 11), 1.0)
	await skip_scene()
	var battle: Battle = fight.battle
	for type: String in ["fire", ""]:
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 900)
		battle.foe_plan = Battle.Plan.NONE
		battle._plan_rest = 9  # it just attacks
		battle.foe().hurt = 0
		var stood: Array[float] = [0.0]
		var line: Array[String] = [""]
		var early: Array[int] = [0]
		var under_show: Array[int] = [0]
		fight._on_move(index_of(battle, "attack", type))
		await frames_until(func() -> bool:
			if fight.log_box.visible:
				if fight._lines[-1].contains(" loses "):
					line[0] = fight._lines[-1]
					stood[0] = fight._stood
					under_show[0] += int(fight.show_playing() != null and fight.show_playing().kind == "power")
				if fight.show_playing() != null and fight.show_playing().kind == "power" and fight.show_playing().t < 1.3 + FightFx.MOVE_TIME:
					early[0] += 1
			return battle.phase == Battle.Phase.DODGE and fight._lines[-1].contains(" uses "), 900)
		check(battle.phase == Battle.Phase.DODGE and not line[0].is_empty(), "'%s': the hit was told, then the foe's turn came (%s)" % [type, line[0]])
		check(fight.dodge_time < BattleRules.DODGE_TIME - BattleRules.DODGE_EARLY, "'%s': the foe's line is there before its ring can be pressed (%.2f s in)" % [type, fight.dodge_time])
		# As last seen: a frame before the foe's move.
		check(stood[0] >= BattleScreen.read_time(line[0]) - BattleScreen.MAX_STEP, "'%s': it stood long enough to read (%.2f of %.2f s)" % [type, stood[0], BattleScreen.read_time(line[0])])
		check(early[0] == 0, "'%s': no box over the move itself" % type)
		check((under_show[0] > 10) == (type == "fire"), "'%s': a big move's hit is read while its scene ends, so the turn is no longer for it (%d frames)" % [type, under_show[0]])


## Whatever the foe does with its turn (it guards, gathers or mends), what our hit did stands its time first. A
## combo is told in the hit's own line.
func a_calm_foe_lets_us_read() -> void:
	for how: String in ["guard", "gather", "heal"]:
		await open_fight(Battle.start_trainer(screen_party(), titan("vinelet" if how == "heal" else "boulderback", 12), "Ann", 5, 11), 1.0)
		await skip_scene()
		var battle: Battle = fight.battle
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 900)
		battle.last_attack = "flame-breath"
		if how == "heal":
			battle.foe().hurt = roundi(battle.foe().max_hp() * 0.6)
		fight._on_move(index_of(battle, "attack"))
		check(battle.phase == Battle.Phase.ENEMY, "%s: the foe's turn is next" % how)
		var line: Array[String] = [""]
		var stood: Array[float] = [0.0]
		var words: Array[String] = []
		battle._foe_turns = 5
		battle._plan_rest = 0
		# The foe's choice is chance: the first seed that makes it so.
		var seed_value: int = range(500).filter(func(n: int) -> bool:
			battle.rng.seed = n
			var first: float = battle.rng.randf()
			return first > 0.4 and battle.rng.randf() < 0.2 if how == "gather" else first < 0.15)[0]
		await frames_until(func() -> bool:
			if battle.phase == Battle.Phase.ENEMY:
				battle.rng.seed = seed_value
			if fight.log_box.visible:
				if not words.has(fight._lines[-1]):
					words.append(fight._lines[-1])
				if fight._lines[-1].contains(" loses "):
					line[0] = fight._lines[-1]
					stood[0] = fight._stood
			return battle.phase == Battle.Phase.CHOOSE and not line[0].is_empty() and fight._lines[-1] != line[0], 900)
		check(words[-1].contains({"guard": " uses ", "gather": " gathers ", "heal": " uses "}[how]), "%s: the foe does it (%s)" % [how, " | ".join(words)])
		check(line[0].begins_with("Combo! ") or line[0].begins_with("Super combo! "), "%s: the combo is told with the hit (%s)" % [how, line[0]])
		check(stood[0] >= BattleScreen.read_time(line[0]) - 2.0 * BattleScreen.MAX_STEP, "%s: our hit's line stood long enough to read (%.2f of %.2f s)" % [how, stood[0], BattleScreen.read_time(line[0])])


## The last and strongest of a leader's team is told as that in one line, and nothing else is written while it
## stands; its ring lights up before it comes. The others just come, with their own face beside the line. A tap
## skips to the titan. The knock-out before it is told by itself.
func a_leader_calls_their_strongest() -> void:
	await open_fight(Battle.start_gym(screen_party(["cinderpup", "bubbo"]), GameGyms.FIRST, 3), 1.0, true)
	await skip_scene()
	var battle: Battle = fight.battle
	var length: Array[float] = []
	for next: int in [1, 2]:
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 900)
		battle.foe().hurt = battle.foe().max_hp() - 1
		var told: Array[String] = []
		fight._on_move(index_of(battle, "attack"))
		await frames_until(func() -> bool:
			if fight.log_box.visible and fight._newest_read(BattleScreen.FOLLOWS) and not fight._lines.is_empty() and (told.is_empty() or told[-1] != fight._lines[-1]):
				told.append(fight._lines[-1])
			return battle.foe_index == next and fight.show_playing() != null, 900)
		check(told.any(func(l: String) -> bool: return l.contains(" loses ")), "titan %d: the knock-out before it could be read (%s)" % [next + 1, " | ".join(told)])
		check(fight._lines[-1] == ("The leader sends the next one!" if next == 1 else "The leader sends their strongest!"), "titan %d: and then what the leader does, in one line (%s)" % [next + 1, fight._lines[-1]])
		check(fight.log_face._sent["picture"] == HudArt.face(battle.foe().species), "titan %d: with the face of the one that comes" % (next + 1))
		check(fight.show_playing() != null and fight.show_playing().kind == "send_out", "titan %d is sent out" % (next + 1))
		length.append(fight.show_playing().length)
		await wait_frames(4)
		var calls: Array[Node] = fight.screen_fx.texts.find_children("Shout*", "Label", true, false)
		check(calls.is_empty(), "titan %d: nothing else is written beside it" % (next + 1))
		check(fight.foe_figure.visible == (next == 1), "titan %d: %s" % [next + 1, "not there before the ring has lit up" if next == 2 else "it comes at once"])
		await skip_scene()
		check(fight.foe_figure.visible and fight.show_playing() == null, "titan %d stands there after a skip" % (next + 1))
	check(is_equal_approx(length[1] - length[0], FightShows.LAST_ONE), "only the last one's send-out is longer (%s)" % [length])


## Ours grows as one of a leader's or trainer's titans goes down, with more to come: its scene plays before the
## next one is sent out, and then the fight shows ours as it is now, also after a swap away and back.
func a_level_up_between_two_foes_plays() -> void:
	for how: String in ["level", "evolve", "counter", "trainer"]:
		var p: Party = screen_party(["cinderpup", "bubbo"])
		var ours: Fighter = p.fighters[0]
		ours.level = ours.species.evolves_at_level - (1 if how == "evolve" else 3)
		ours.xp = BattleRules.XP_PER_LEVEL - 1
		var from: String = ours.id
		var level: int = ours.level
		var their: Array[Fighter] = [Fighter.make(p.titans, "boulderback", 4), Fighter.make(p.titans, "thornbeast", 4)]
		var battle: Battle = Battle.start_trainer(p, their, "Ann", 5, 3) if how == "trainer" else Battle.start(p, their, true, 3)
		await open_fight(battle, 6.0, true)
		await skip_scene()
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 600)
		battle.foe().hurt = battle.foe().max_hp() - 1
		if how == "counter":
			battle.phase = Battle.Phase.ENEMY
			battle.foe_turn()
			# Again while its counter is answered by one of the foe's own.
			for press: int in 20:
				if battle.phase == Battle.Phase.DODGE:
					battle.dodge(0.0)
			fight._after_action()
		else:
			fight._on_move(index_of(battle, "attack"))
		check(battle.phase == Battle.Phase.NEXT and ours.level == level + 1, "%s: the first one is down and ours grew" % how)
		var scenes: Array[int] = [0]
		var early: Array[bool] = [false]
		var spoilt: Array[bool] = [false]
		var seen: Array[String] = [""]
		var before: Array[String] = []
		var after: Array[String] = []
		await frames_until(func() -> bool:
			if fight._scene == null and fight.log_box.visible:
				var said_now: Array[String] = before if scenes[0] == 0 else after
				if not said_now.has(fight._lines[-1]):
					said_now.append(fight._lines[-1])
			scenes[0] += int(fight._scene != null)
			if fight._scene != null and fight._scene.evolving and fight._scene_t < GrowthScene.FLASH_AT:
				spoilt[0] = spoilt[0] or fight._lines[-1].contains("Blazehound") or fight.log_face._sent["picture"] == HudArt.face(ours.species)
			elif fight._scene != null and fight._scene.evolving:
				seen[0] = fight._lines[-1]
			early[0] = early[0] or (battle.foe_index == 1 and fight._growth_pending())
			return battle.foe_index == 1 and battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 2400)
		check(battle.foe_index == 1 and scenes[0] > 0, "%s: its scene played (%d frames)" % [how, scenes[0]])
		check(not early[0] and not fight._growth_pending(), "%s: before the next one came" % how)
		check(before.any(func(l: String) -> bool: return l.contains(" loses ")) and not before.any(func(l: String) -> bool: return l.contains("sends the next one")) \
				and after.any(func(l: String) -> bool: return l.contains("sends the next one")), "%s: right after the hit was told, not after the leader's line too (%s | %s)" % [how, before, after])
		if how == "evolve":
			check(not spoilt[0] and seen[0] == "Cinderpup evolved into Blazehound!", "evolve: what it turns into is told when it is seen, not before (%s)" % seen[0])
		check((ours.id != from) == (how == "evolve"), "%s: it evolved only then (%s)" % [how, ours.id])
		for swapped: bool in [false, true]:
			if swapped:
				# Away and back, as the Team card does it.
				for to: int in [1, 0]:
					battle.phase = Battle.Phase.CHOOSE
					battle.swap(to)
					fight.refresh()
					await skip_scene()
			check(fight.mine_figure != null and fight._shown[0] == "%s %s" % [ours.uid, ours.id], "%s: the fight shows ours as it is now (swapped: %s)" % [how, swapped])
			check(is_equal_approx(fight._bars[0].max_value, ours.max_hp()) and is_equal_approx(fight._bar_shown[0], ours.hp()), "%s: and its health (%s of %s, swapped: %s)" % [how, fight._bar_shown[0], fight._bars[0].max_value, swapped])


## A tap or A between turns goes on at once when the line has been told, never before the hit has landed nor with
## the press that chose the move; alone, the line stands its time.
func a_tap_reads_on() -> void:
	var took: Dictionary[String, float] = {}
	for by: String in ["nothing", "tap", "button"]:
		await open_fight(Battle.start(screen_party(), titan("boulderback", 12), false, 11), 1.0, true)
		await skip_scene()
		var battle: Battle = fight.battle
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 600)
		battle._plan_rest = 9
		fight._on_move(index_of(battle, "attack"))
		var event: InputEvent = null
		if by == "tap":
			event = InputEventMouseButton.new()
			(event as InputEventMouseButton).button_index = MOUSE_BUTTON_LEFT
			(event as InputEventMouseButton).pressed = true
		elif by == "button":
			event = InputEventAction.new()
			(event as InputEventAction).action = &"ui_accept"
			(event as InputEventAction).pressed = true
		var time: Array[float] = [0.0]
		var hit_told: Array[bool] = [false]
		await frames_until(func() -> bool:
			hit_told[0] = hit_told[0] or fight._lines[-1].contains(" loses ")
			if battle.phase != Battle.Phase.ENEMY:
				return true
			time[0] += minf(root.get_process_delta_time(), BattleScreen.MAX_STEP)
			if event != null:
				fight._input(event)  # mashed, from the first frame on
			return false, 900)
		took[by] = time[0]
		check(battle.phase == Battle.Phase.DODGE and hit_told[0], "%s: the hit was told before the foe's turn (%s)" % [by, fight._lines])
		check(battle.incoming != null and fight.dodge_pressed < 0.0 and fight.show_playing() != null, "%s: then comes its wind-up, in full, and nothing is pressed for its ring" % by)
	check(took["tap"] < took["nothing"] - 0.3 and took["button"] < took["nothing"] - 0.3, "a tap or A shortens the wait (%s s)" % [took])
	check(took["tap"] > FightFx.DASH_TIME + BattleScreen.MOVE_STANDS + FightShow.SETTLE, "but not to nothing (%s s)" % [took])


func a_speed_set_from_outside_stays() -> void:
	await open_fight(Battle.start(screen_party(), titan("vinelet"), false, 11), 1.0)
	await skip_scene()
	fight.time_scale = 3.0
	await wait_frames(4)
	check(is_equal_approx(fight.time_scale, 3.0), "a speed set from outside is kept (%.2f)" % fight.time_scale)
