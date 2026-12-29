extends "res://tests/battle/test_battle_flow.gd"
## Every line of a turn can be read: what our hit did stands whole and once, whatever a foe that does not attack does
## next, and what a turn ends on stands as long for every titan's name. One press brings one thing.


func run() -> void:
	show_fights("battle-reading")
	await a_calm_foe_lets_us_read()
	await a_tap_before_the_gathering_brings_it()
	await the_last_words_stand_for_every_name()
	await the_last_hit_is_read_once()
	put_away()


## Every line of the box while it is in sight, in order, as [text, seconds it stood there told in full]: one that
## goes away and comes back is there twice. Call it once a frame.
func note_stand(stands: Array[Array], was: Array[String]) -> void:
	var now: String = fight._lines[-1] if fight.log_box.visible and not fight._lines.is_empty() else ""
	if now != was[0]:
		was[0] = now
		if not now.is_empty():
			stands.append([now, 0.0])
	if not now.is_empty() and fight._told < 0.0:
		stands[-1][1] += fight.step_of(root.get_process_delta_time())


## The rolls that make a foe with a free turn guard or mend (the first one low) or gather (only the second).
func seed_for(battle: Battle, how: String) -> int:
	return range(500).filter(func(n: int) -> bool:
		battle.rng.seed = n
		var first: float = battle.rng.randf()
		return first > 0.4 and battle.rng.randf() < 0.2 if how == "gather" else first < 0.15)[0]


## Whatever the foe does with its turn (it guards, gathers or mends), what our hit did stands its time first, in one
## piece, then what the foe does: each line once, also round the scene of a foe that gathers power, which plays over
## the foe's own line. A combo is told in the hit's own line.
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
		battle._foe_turns = 5
		battle._plan_rest = 0
		var seed_value: int = seed_for(battle, how)
		var stands: Array[Array] = []
		var was: Array[String] = [""]
		var under_scene: Array[String] = []
		var ours: bool = await frames_until(func() -> bool:
			if battle.phase == Battle.Phase.ENEMY:
				battle.rng.seed = seed_value
			note_stand(stands, was)
			if fight.show_playing() != null and fight.show_playing().kind == "gather" and not under_scene.has(was[0]):
				under_scene.append(was[0])
			return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 900)
		check(ours, "%s: then it is our turn again" % how)
		var lines: Array = stands.map(func(stand: Array) -> String: return stand[0])
		var all: String = " | ".join(stands.map(func(stand: Array) -> String: return "%s %.2f" % stand))
		var hit: int = lines.find_custom(func(l: String) -> bool: return l.contains(" loses "))
		var does: int = lines.find_custom(func(l: String) -> bool: return l.begins_with(battle.foe().title()) and l.contains({"guard": " uses ", "gather": " powers up!", "heal": " uses "}[how]))
		check(hit >= 0 and does == hit + 1, "%s: our hit, then what the foe does (%s)" % [how, all])
		if hit < 0 or does < 0:
			continue
		check(lines[hit].begins_with("Combo! ") or lines[hit].begins_with("Super combo! "), "%s: the combo is told with the hit (%s)" % [how, lines[hit]])
		check(lines.all(func(l: String) -> bool: return lines.count(l) == 1), "%s: no line goes away and comes back (%s)" % [how, all])
		check(stands[hit][1] >= BattleScreen.read_time(lines[hit]) - 2.0 * BattleScreen.MAX_STEP, "%s: our hit's line stood long enough to read in one piece (%.2f of %.2f s)" % [how, stands[hit][1], BattleScreen.read_time(lines[hit])])
		if how == "gather":
			check(stands[does][1] >= 2.0, "gather: so did the foe's own (%.2f s)" % stands[does][1])
			check(under_scene == ([lines[does]] as Array[String]), "gather: which stands under its scene (%s)" % [under_scene])
			check(pace.cues.title == "Big move next!", "gather: and the buttons come with the bubble that warns (%s)" % pace.cues.title)


## One whole tap in the middle of the screen, or A on a controller.
func press_by(by: String) -> void:
	if by == "button":
		await press_button(JOY_BUTTON_A)
		return
	for down: bool in [true, false]:
		var event := InputEventScreenTouch.new()
		event.position = root.get_visible_rect().size * 0.5
		event.pressed = down
		await send(event)


## A tap or A while our hit is still read, once the foe has made up its mind to gather power, brings what the foe
## does and its scene, and no more: the buttons come after them. The second half of a double tap does nothing.
func a_tap_before_the_gathering_brings_it() -> void:
	for by: String in ["tap", "button"]:
		await open_fight(Battle.start_trainer(screen_party(), titan("boulderback", 12), "Ann", 5, 11), 1.0)
		await skip_scene()
		var battle: Battle = fight.battle
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 900)
		fight._on_move(index_of(battle, "attack"))
		battle._foe_turns = 5
		battle._plan_rest = 0
		var seed_value: int = seed_for(battle, "gather")
		await frames_until(func() -> bool:
			if battle.phase == Battle.Phase.ENEMY:
				battle.rng.seed = seed_value
			return battle.phase == Battle.Phase.CHOOSE, 900)
		check(battle.foe_plan == Battle.Plan.GATHER and fight._lines[-1].contains(" loses ") and fight.show_playing() == null, "%s: the foe gathers, and our hit is still told (%s)" % [by, fight._lines[-1]])
		var buttons_came: Array[int] = [0]
		fight.buttons.visibility_changed.connect(func() -> void: buttons_came[0] += int(fight.buttons.visible))
		fight.set_process(false)  # what the press does itself, however slow this machine is
		await press_by(by)
		check(fight._stood >= BattleScreen.READ_MOST and fight.log_box.visible, "%s: our hit's line has been read then (%.2f)" % [by, fight._stood])
		fight.set_process(true)
		await frames_until(func() -> bool: return fight.show_playing() != null, 20)
		fight.set_process(false)  # in one breath
		await press_by(by)
		fight.set_process(true)
		check(fight.show_playing() != null and fight.show_playing().kind == "gather" and not fight.show_playing().skipped, "%s: it brings the scene, and twice does not skip it" % by)
		check(fight.log_box.visible and fight._lines[-1].ends_with(" powers up!"), "%s: with the foe's line under it (%s)" % [by, fight._lines[-1]])
		check(buttons_came[0] == 0 and battle.phase == Battle.Phase.CHOOSE, "%s: no buttons before it, and no move is played" % by)
		await frames_until(func() -> bool: return fight.buttons.visible, 900)
		check(pace.cues.title == "Big move next!", "%s: then the buttons (%s)" % [by, pace.cues.title])


## What a turn ends on, ours fired up or the foe powering up, is five words at most and stands as long whatever the
## titan is called.
func the_last_words_stand_for_every_name() -> void:
	for t: GameTitans.Titan in GameTitans.of(root).all() + GameTitans.of(root).fusions():
		var b: Battle = Battle.start(party([t.id]), titan(t.id), false, 3)
		b._fire_up()
		var fired: String = b.news[-1][0]
		for seed_value: int in 500:
			b.rng.seed = seed_value
			b.phase = Battle.Phase.ENEMY
			b._foe_turns = 4
			b._plan_rest = 0
			b.foe_plan = Battle.Plan.NONE
			b.foe_turn()
			if b.foe_plan == Battle.Plan.GATHER:
				break
		var powers: String = b.news[-1][0]
		check(fired == t.name + " is fired up!" and powers == t.name + " powers up!", "%s: told in these words (%s | %s)" % [t.id, fired, powers])
		check(maxi(fired.split(" ").size(), powers.split(" ").size()) <= 5, "%s: five words at most" % t.id)
		check(BattleScreen.hold_time(fired) == BattleScreen.FIRED_UP_HOLD and BattleScreen.hold_time(powers) == BattleScreen.POWERS_UP_HOLD, "%s: as long as for any other" % t.id)
	for id: String in ["bubbo", "hackerlord", "grovecolossus"]:
		await open_fight(Battle.start(screen_party([id]), titan("boulderback", 12), false, 11), 1.0, true)
		await skip_scene()
		var battle: Battle = fight.battle
		await frames_until(func() -> bool: return fight.buttons.visible, 300)
		# The box is open, as in the foe's turn, and the screen leaves that turn to us.
		battle.phase = Battle.Phase.ENEMY
		fight._wait = 99.0
		fight.refresh()
		await frames_until(func() -> bool: return fight.log_box.visible and not fight.buttons.visible, 120)
		battle._foe_turns = 0
		battle.foe_turn()
		battle._dodges = BattleRules.DODGES_TO_FIRE - 1
		battle.dodge(0.3)
		fight.refresh()
		var shown: Array[float] = [0.0]
		await frames_until(func() -> bool:
			if fight.log_box.visible and fight._lines[-1].ends_with(" is fired up!"):
				shown[0] += fight.step_of(root.get_process_delta_time())
			return shown[0] > 0.0 and fight.buttons.visible, 600)
		check(shown[0] >= 1.8 and shown[0] <= 2.1, "%s: its line is on the screen long enough, and no longer (%.2f s)" % [battle.mine().title(), shown[0]])


## The hit that wins the fight stands its whole time, once: it does not come back between the victory and the end
## card. A tap or A brings the victory sooner, and does not skip it.
func the_last_hit_is_read_once() -> void:
	var took: Dictionary[String, float] = {}
	for by: String in ["nothing", "tap", "button"]:
		await open_fight(Battle.start_trainer(screen_party(), titan("boulderback", 4), "Ann", 5, 11), 1.0, true)
		await skip_scene()
		var battle: Battle = fight.battle
		await frames_until(func() -> bool: return battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible and fight.show_playing() == null, 900)
		battle.foe().hurt = battle.foe().max_hp() - 1
		fight._on_move(index_of(battle, "attack"))
		check(battle.phase == Battle.Phase.OVER, "%s: that was the last hit" % by)
		var stands: Array[Array] = []
		var was: Array[String] = [""]
		var scenes: Array[String] = []
		var time: Array[float] = [0.0]
		var watch: Callable = func() -> void:
			note_stand(stands, was)
			time[0] += fight.step_of(root.get_process_delta_time())
			if fight.show_playing() != null and not scenes.has(fight.show_playing().kind):
				scenes.append(fight.show_playing().kind)
		await frames_until(func() -> bool:
			watch.call()
			return was[0].contains(" loses ") and fight._between_turns() and not fight.fx.acting(), 900)
		if by != "nothing":
			await press_by(by)
		await frames_until(func() -> bool:
			watch.call()
			return scenes.has("victory"), 900)
		took[by] = time[0]
		await frames_until(func() -> bool:
			watch.call()
			return fight.end_card_shown(), 900)
		var hits: Array[Array] = stands.filter(func(s: Array) -> bool: return str(s[0]).contains(" loses "))
		check(fight.end_card_shown() and scenes.has("victory"), "%s: the victory, then the end card (%s)" % [by, scenes])
		check(hits.size() == 1, "%s: the last hit is told once (%s)" % [by, stands])
		if by == "nothing":
			check(hits[0][1] >= BattleScreen.read_time(hits[0][0]) - 2.0 * BattleScreen.MAX_STEP, "and stands its whole time (%.2f of %.2f s)" % [hits[0][1], BattleScreen.read_time(hits[0][0])])
	check(took["tap"] < took["nothing"] - 0.5 and took["button"] < took["nothing"] - 0.5, "a tap or A brings the victory sooner (%s)" % [took])
