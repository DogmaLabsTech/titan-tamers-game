extends GameTest
## The Tamer Ball in a fight is the 3D model (scripts/items/ball_throw.gd in
## scripts/battle/battle_screen.gd), never a flat drawing: it waits in the hand, flies to the wild
## titan, takes it in, drops and rocks, and then either stays shut (caught) or bursts open and lets
## the titan out (broke free). Watched frame by frame in a real Story Mode fight, with a made-up
## save of its own, never the player's.

var file: String
## The sounds since the throw began, in order.
var heard: Array[String] = []


func run() -> void:
	WildLife.meet_in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/battle-ball-save.json" % checkout
	clear()
	GameSave.of(root).use_file(file)
	GameAudio.of(root).sound_played.connect(func(sound: String) -> void: heard.append(sound))
	await GameRouter.of(root).go("story")
	await settle()
	var life: BattleLife = current_scene.get_node_or_null("BattleLife") as BattleLife
	check(life != null, "Story Mode has its battle side")
	if life != null:
		var methods: Array = (BattleScreen as Script).get_script_method_list().map(func(m: Dictionary) -> String: return m["name"])
		check(not methods.has("draw_ball"), "no flat-drawn ball is left in the fight")
		the_joins()
		await a_catch(life)
		await a_break_out(life)
	WildLife.meet_in_scripts = false
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func start(life: BattleLife) -> BattleScreen:
	var titans: GameTitans = GameTitans.of(root)
	life.party.balls = maxi(life.party.balls, 3)
	if life.party.fighters.is_empty():
		life.party.fighters.append(Fighter.make(titans, "bubbo", 4))
	var their: Array[Fighter] = [Fighter.make(titans, "vinelet", 4)]
	life.start_fight(their, false, "A wild Vinelet!")
	await wait_frames(10)
	var fight: BattleScreen = life.fight
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	# The health bar runs down first, as it has when a player gets to throw.
	for i: int in 600:
		if fight._bars_still():
			break
		await process_frame
	return fight


## The 3D ball of the fight, or null (as on a screen that still draws it flat).
func ball_of(fight: BattleScreen) -> BallThrow:
	return fight.get("ball_throw") as BallThrow


## Throws, ends the catch game with the titan `calm` (0..1) and records the ball frame by frame until
## the outcome is shown. Returns [stages seen in order, frames, what was true right after the game].
func throw_and_watch(fight: BattleScreen, throw: BallThrow, calm: float) -> Array:
	fight._on_ball()
	await wait_frames(4)
	check(fight.battle.phase == Battle.Phase.THROWN, "the ball is thrown")
	check(throw.ball.visible and throw.stage == "waiting", "the ball waits in 3D while the catch game runs (%s)" % throw.stage)
	check(not throw.ball.find_children("*", "MeshInstance3D", true, false).is_empty(), "it is the item model")
	check(fight.foe_figure.weary > 0.99 and is_zero_approx(fight.mine_figure.weary), "a titan tired enough to throw at droops, a fresh one does not (%.2f, %.2f)" % [fight.foe_figure.weary, fight.mine_figure.weary])
	var held: Vector3 = throw.ball.global_position
	await wait_frames(6)
	check(throw.ball.global_position.distance_to(held) > 0.001 or throw.ball.rotation.length() > 0.001, "it bobs while it waits")
	var seen: Array[String] = [throw.stage]
	check(fight.catch_game != null and fight.catch_game.running, "the catch game runs")
	var held_at: Vector3 = throw.ball.position
	var held_turn: Vector3 = throw.ball.rotation
	heard.clear()
	fight._say_line("An old line.")
	fight.end_catch(calm)
	check(throw.golden == (calm >= 0.9), "it flies gold after a perfect game, and only then")
	check(not "An old line." in fight.message.text and BattleScreen.THROW_CALL in fight.message.text, "the box calls the ball, with nothing old left in it (%s)" % fight.message.text)
	check(fight._throw >= 0.0 and not fight.catch_game.running, "the game ends and the ball flies")
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	var saved: Dictionary = parsed if parsed is Dictionary else {}
	check(saved.has("fighters") and saved.has("balls"), "the save can be read right after the game")
	var at_stop: Dictionary = {"phase": fight.battle.phase, "outcome": fight.battle.outcome, "said": fight.message.text,
		"saved_fighters": (saved.get("fighters", []) as Array).size(), "saved_balls": int(saved.get("balls", -1)), "card": fight.popup.visible}
	# In the real screen too, the flight starts from the pose the ball last waited in (no jump).
	check(throw._from_at.is_equal_approx(held_at) and throw._from_turn.is_equal_approx(held_turn), "the flight starts where the ball waited")
	var frames: Array = []
	# Bounded in frames, not real seconds: the fight's clock moves at most BattleScreen.MAX_STEP a
	# frame, so on a slow machine the throw takes longer in real time but not in frames.
	for i: int in 3000:
		await process_frame
		if throw.stage != "" and (seen.is_empty() or seen.back() != throw.stage):
			seen.append(throw.stage)
		frames.append({
			"stage": throw.stage, "at": throw.ball.global_position, "lean": throw.ball.rotation.z,
			"bottom": throw.ball.global_position.y - throw._half * throw.ball.scale.y, "shadow_on": throw._shadow.visible,
			"shadow_y": throw._shadow.global_position.y, "said": fight.message.text,
			"shown": throw.ball.visible, "foe": fight.foe_figure.visible, "swap_off": fight.swap_button.disabled, "foe_scale": fight.foe_figure.scale.x, "foe_y": fight.foe_figure.position.y,
			"lit": lit_parts(fight.foe_figure), "in_picture": throw.ball.find_children("*", "MeshInstance3D", true, false).all(func(n: Node) -> bool: return (n as MeshInstance3D).layers != 0),
			"shines": fight.foe_figure.has_meta(FxKit.SHINE), "puffs": throw._puffs, "told": throw._told,
			"in_hand": throw.in_hand and fight._throw < BallThrow.FLY * BallThrow.WIND_UP, "lens": fight.camera.fov, "ball_in_view": in_view(fight, throw.ball.position), "foe_in_view": in_view(fight, BattleScreen.FOE_AT + Vector3(0.0, 0.5, 0.0)),
			"domes": fight.fx.find_children("TakeIn*", "", true, false).size() + fight.fx.find_children("Breaks*", "", true, false).size(),
			"says": fight.hud.plates[1].tag.word.text if fight.hud.plates[1].tag.visible else "",
		})
		if fight.popup.visible or not fight._ball_busy():
			break
	return [seen, frames, at_stop]


## Whether `at` (on the stage) is on the screen, clear of its edges.
func in_view(fight: BattleScreen, at: Vector3) -> bool:
	var share: Vector2 = fight.share_on_screen(at)
	return share.x > 0.03 and share.x < 0.97 and share.y > 0.03 and share.y < 0.97


## A child sees it happen: the camera is close for the take-in with the ball and the titan's place both in view, closer
## for the rocks, and the box says a word for each rock.
func the_view(frames: Array) -> void:
	var taking: Array = frames.filter(func(f: Dictionary) -> bool: return f["stage"] == "taking in")
	var last: Dictionary = taking[-1]
	check(last["lens"] < FightCamera.WIDE_FOV - 10.0, "the camera is close by the end of the take-in (lens %.1f)" % last["lens"])
	check(frames.filter(func(f: Dictionary) -> bool: return f["stage"] == "rocking").back()["lens"] < last["lens"], "and closer at the last rock")
	check(frames.filter(func(f: Dictionary) -> bool: return f["shown"] and not f["in_hand"] and f["stage"] in ["flying", "taking in", "dropping", "rocking", "caught"]).all(func(f: Dictionary) -> bool: return f["ball_in_view"]), "the ball is never off the screen once it leaves the kid's hand (drawn back, the hand passes the edge of a narrow picture)")
	check(taking.all(func(f: Dictionary) -> bool: return f["foe_in_view"]), "nor the titan as it is taken in")
	check(frames.all(func(f: Dictionary) -> bool: return f["domes"] == 0), "no guard's dome lies over the ball")
	for k: int in BattleScreen.ROCK_LINES.size():
		var with_it: Array = frames.filter(func(f: Dictionary) -> bool: return (f["said"] as String).get_slice("\n", (f["said"] as String).get_slice_count("\n") - 1).contains(BattleScreen.ROCK_LINES[k]))
		check(with_it.size() >= 3 and with_it.all(func(f: Dictionary) -> bool: return f["stage"] == "rocking"), "rock %d has its line (%s)" % [k + 1, BattleScreen.ROCK_LINES[k]])


func the_flight(throw: BallThrow, frames: Array, foe_at: Vector3) -> void:
	var flying: Array = frames.filter(func(f: Dictionary) -> bool: return f["stage"] == "flying")
	check(flying.size() >= 3, "the flight is seen over several frames (%d)" % flying.size())
	if flying.size() >= 3:
		var first: Vector3 = flying[0]["at"]
		var last: Vector3 = flying[-1]["at"]
		check(Vector2(last.x, last.z).distance_to(Vector2(foe_at.x, foe_at.z)) < Vector2(first.x, first.z).distance_to(Vector2(foe_at.x, foe_at.z)) - 1.0,
			"it flies to the wild titan")
	var rocking: Array = frames.filter(func(f: Dictionary) -> bool: return f["stage"] == "rocking")
	var leans: Array = rocking.map(func(f: Dictionary) -> float: return f["lean"])
	check(not leans.is_empty() and leans.max() > deg_to_rad(8.0) and leans.min() < -deg_to_rad(8.0), "it rocks both ways on the ground")
	check(rocking.all(func(f: Dictionary) -> bool: return not f["foe"]), "the titan is inside while it rocks")
	# On the wild titan's pad (its top is the ground here), not sunk into it or floating, and its
	# shadow lies on the pad where it can be seen, from the drop to the end.
	var top: float = BattleScreen.PAD_TOP
	check(rocking.all(func(f: Dictionary) -> bool: return absf(f["bottom"] - top) < 0.01),
		"it rocks on the pad (bottom at %.3f m, the pad's top %.2f)" % [rocking[0]["bottom"] if not rocking.is_empty() else -1.0, top])
	var after: Array = frames.filter(func(f: Dictionary) -> bool: return f["stage"] in ["dropping", "rocking", "caught"] and f["shown"])
	check(not after.is_empty() and after.all(func(f: Dictionary) -> bool: return f["shadow_on"] and f["shadow_y"] > top and f["bottom"] > top - 0.005),
		"the ball stays on the pad and its shadow shows on it")
	# The result is shown only once the ball gets there.
	check(frames.all(func(f: Dictionary) -> bool: return not (f["stage"] in ["flying", "taking in", "dropping", "rocking"]) or ["broke free", "Perfect!", "Good!", "OK", "Wild...", "GOTCHA", "BROKE FREE"].all(func(w: String) -> bool: return not w in f["said"])),
		"nothing tells the result while the ball is still on its way")
	var taking: Array = frames.filter(func(f: Dictionary) -> bool: return f["stage"] == "taking in")
	check(taking.any(func(f: Dictionary) -> bool: return f["foe_scale"] < 0.9 and f["foe_scale"] > 0.05), "the titan shrinks into the ball")
	check(taking.any(func(f: Dictionary) -> bool: return f["foe_y"] > 0.3), "it is drawn up to the ball, not down into the ground")
	check(flying.all(func(f: Dictionary) -> bool: return f["lit"] == 0 and not f["shines"]) and taking.any(func(f: Dictionary) -> bool: return f["foe"] and (f["lit"] > 0 or f["shines"])),
		"it turns to light as the ball opens, not before")
	check(frames.all(func(f: Dictionary) -> bool: return f["foe"] or f["lit"] == 0) and rocking.all(func(f: Dictionary) -> bool: return not f["shines"]), "and no light is left on it once it is inside")
	# Dust once as it lands and once for each rock, never twice; stars for the knock, the snap and the ending.
	var puffs: Array = frames.map(func(f: Dictionary) -> int: return f["puffs"])
	check(_climbs(puffs) and puffs.max() == 1 + BallThrow.ROCKS, "dust as it lands and once a rock, in order (%d puffs)" % puffs.max())
	check(_climbs(frames.map(func(f: Dictionary) -> int: return f["told"])), "each lot of stars is thrown once")


static func _climbs(counts: Array) -> bool:
	for i: int in range(1, counts.size()):
		if counts[i] < counts[i - 1] or counts[i] > counts[i - 1] + 1:
			return false
	return true


## Nothing of the throw's lights and dust is left showing.
func all_quiet(throw: BallThrow) -> bool:
	return not (throw._flash.visible or throw._ring.visible or throw._stream.visible or throw._dust.emitting or throw._sparks.emitting)


## How many parts of the titan the ball's own light lies on (beside the fight's effects theirs does it: FxKit.SHINE).
func lit_parts(figure: Node3D) -> int:
	return figure.find_children("*", "MeshInstance3D", true, false).filter(func(n: Node) -> bool: return (n as MeshInstance3D).material_overlay == BallThrow._light).size()


## Every sound of the throw is heard once, in order: it leaves, knocks, opens, shuts, lands, rocks three
## times; then the click and the hop's landing, or four rattles and the burst.
func the_sounds(want: Array[String]) -> void:
	var ball: Array[String] = heard.filter(func(sound: String) -> bool: return sound == "throw" or sound == "break_free" or sound == "catch_lock" or sound.begins_with("ball_"))
	check(ball == want, "the ball's sounds in order (heard %s)" % [ball])


func a_catch(life: BattleLife) -> void:
	var fight: BattleScreen = await start(life)
	var throw: BallThrow = ball_of(fight)
	check(throw != null, "the fight has a 3D Tamer Ball")
	if throw == null:
		return
	fight.battle.rng.seed = 1
	var had: int = life.party.fighters.size()
	var got: Array = await throw_and_watch(fight, throw, 1.0)
	var seen: Array[String] = got[0]
	var at_stop: Dictionary = got[2]
	check(at_stop["outcome"] == "caught" and at_stop["saved_fighters"] == had + 1 and not at_stop["card"],
		"the catch is decided and saved the moment the catch game ends (closing the game then keeps it), the card waits")
	check(seen == ["waiting", "flying", "taking in", "dropping", "rocking", "caught"],
		"a catch shows wait, flight, take-in, drop, rocks and the click (%s)" % [seen])
	the_flight(throw, got[1], BattleScreen.FOE_AT)
	the_view(got[1])
	var ending: Dictionary = got[1][-2]
	check(ending["says"] == "CAUGHT" and "You caught Vinelet!" in ending["said"], "the plate and the box say it is caught (%s, %s)" % [ending["says"], ending["said"]])
	check(got[1].all(func(f: Dictionary) -> bool: return f["stage"] == "caught" or f["stage"] == "" or not (f["says"] == "CAUGHT" or "You caught" in f["said"])), "and not before the ball does")
	the_sounds(["throw", "ball_rock", "ball_open", "ball_shut", "ball_rock", "ball_rock", "ball_rock", "ball_rock", "catch_lock", "ball_rock"])
	check(fight.battle.outcome == "caught" and life.party.fighters.size() == had + 1, "it was caught")
	check(throw.ball.visible and not fight.foe_figure.visible, "the shut ball stays on the field, the titan inside it")
	# The catch teaches the titan in front: its level-up scene comes before the card.
	for i: int in 1500:
		if fight.popup.visible:
			break
		await process_frame
	check(fight.popup.visible, "then the end card shows")
	fight._finish()
	await wait_frames(5)


func a_break_out(life: BattleLife) -> void:
	var fight: BattleScreen = await start(life)
	var throw: BallThrow = ball_of(fight)
	if throw == null:
		return
	# No beat tapped, and a seed whose first roll is over the chance: it must break free.
	var chance: float = fight.battle.chance_for(0.0)
	var probe := RandomNumberGenerator.new()
	var seed_found: int = -1
	for s: int in 500:
		probe.seed = s
		if probe.randf() >= chance + 0.02:
			seed_found = s
			break
	check(seed_found >= 0, "a seed that breaks free exists (chance %.2f)" % chance)
	fight.battle.rng.seed = seed_found
	# Two titans that can fight, so Swap is on before the throw (it must go off for the burst only).
	life.party.heal_all()
	if life.party.team().size() < 2:
		life.party.fighters.append(Fighter.make(GameTitans.of(root), "bubbo", 4))
	fight.refresh()
	check(fight.battle.can_swap() and not fight.swap_button.disabled, "Swap is on before the throw")
	var scale_before: Vector3 = fight.foe_figure.scale
	var balls_before: int = life.party.balls
	var got: Array = await throw_and_watch(fight, throw, 0.0)
	var seen: Array[String] = got[0]
	var at_stop: Dictionary = got[2]
	check(at_stop["phase"] == Battle.Phase.CHOOSE and at_stop["saved_balls"] == balls_before - 1 and not "broke free" in at_stop["said"],
		"the break-out is decided and saved when the catch game ends, and told only when the ball gets there")
	check(seen == ["waiting", "flying", "taking in", "dropping", "rocking", "breaking out"],
		"a break-out shows wait, flight, take-in, drop, rocks and the burst (%s)" % [seen])
	the_flight(throw, got[1], BattleScreen.FOE_AT)
	the_view(got[1])
	the_sounds(["throw", "ball_rock", "ball_open", "ball_shut", "ball_rock", "ball_rock", "ball_rock", "ball_rock",
		"ball_rock", "ball_rock", "ball_rock", "ball_rock", "break_free"])
	var frames: Array = got[1]
	var bursting: Array = frames.filter(func(f: Dictionary) -> bool: return f["stage"] == "breaking out")
	check(bursting.any(func(f: Dictionary) -> bool: return f["foe"] and f["foe_scale"] < scale_before.x * 0.95), "the titan grows back out of the ball")
	check(not bursting.is_empty() and bursting.all(func(f: Dictionary) -> bool: return f["swap_off"]), "Swap is off while it breaks out")
	check(bursting.any(func(f: Dictionary) -> bool: return f["shown"] and f["in_picture"] and f["told"] == 4), "the open ball is seen to tumble aside")
	await wait_frames(3)
	check(fight.battle.outcome == "" and fight.battle.phase == Battle.Phase.CHOOSE, "it broke free and the fight goes on")
	check(not throw.ball.visible and throw.stage == "", "the burst ball is gone")
	check(all_quiet(throw), "and its lights, ring, stars and dust with it")
	check(fight.foe_figure.visible and fight.foe_figure.scale.is_equal_approx(scale_before), "the titan stands at its full size again")
	check(lit_parts(fight.foe_figure) == 0, "in its own colours, with no light left on it")
	check(not fight.move_buttons[0].disabled, "the player can choose again")
	check(not fight.swap_button.disabled, "Swap is on again")
	fight.battle.run_away()
	fight._after_action()
	fight._finish()
	await wait_frames(5)


## Every stage starts where the one before it ended: no snap in place, turn or size at a join.
func the_joins() -> void:
	var throw := BallThrow.new()
	root.add_child(throw)
	throw.aim(null, Vector3(1.9, 0.0, -0.8), Vector3(0.0, 3.0, 8.0))
	# Waiting long enough that it has turned well away from straight (so a jump would show).
	throw.wait_pose(1.2)
	var e: float = 0.0005
	var held: Transform3D = throw.ball.transform
	throw.throw_pose(e)
	check(_close(held, throw.ball.transform), "the ball does not jump when the throw starts")
	# An arc: well above the straight line from the hand to where it takes the titan in (poses at fixed
	# times, whatever the frame rate).
	throw.throw_pose(0.0)
	var from: Vector3 = throw.ball.position
	throw.throw_pose(BallThrow.FLY - e)
	var to: Vector3 = throw.ball.position
	var lift: float = 0.0
	for k: int in 101:
		throw.throw_pose((BallThrow.FLY - e) * k / 100.0)
		lift = maxf(lift, throw.ball.position.y - lerpf(from.y, to.y, k / 100.0))
	check(lift > 0.3, "it flies in an arc (%.2f m over the straight line)" % lift)
	# Squashed as it lands and swelling before a burst, its bottom stays on the ground (y 0).
	throw.throw_pose(BallThrow.FLY + BallThrow.TAKE_IN + BallThrow.DROP * (BallThrow.LANDS + BallThrow.UP_AGAIN) * 0.5)
	check(throw.ball.scale.y < 0.9 and absf(throw.ball.position.y - throw._half * throw.ball.scale.y) < 0.005,
		"it lands and squashes on the ground (height %.2f, bottom at %.3f m)" % [throw.ball.scale.y, throw.ball.position.y - throw._half * throw.ball.scale.y])
	# It squashes only while it sits on the ground, and long enough to be seen (a few frames).
	var in_air: Array[String] = []
	var squashed_ms: int = 0
	for ms: int in int(BallThrow.DROP * 1000.0):
		throw.throw_pose(BallThrow.FLY + BallThrow.TAKE_IN + ms / 1000.0)
		var bottom: float = throw.ball.position.y - throw._half * throw.ball.scale.y
		if throw.ball.scale.y < 0.97:
			squashed_ms += 1
			if bottom > 0.005:
				in_air.append("%d ms" % ms)
	check(in_air.is_empty(), "it squashes only on the ground (squashed in the air at %s)" % [in_air.slice(0, 3)])
	check(squashed_ms >= 30, "the squash is seen (%d ms)" % squashed_ms)
	# Even at 30 frames a second, whenever the frames fall, one of them shows it clearly squashed.
	var worst: float = 0.0
	for phase: int in 33:
		var deepest: float = 1.0
		var at: float = phase / 1000.0
		while at < BallThrow.DROP:
			throw.throw_pose(BallThrow.FLY + BallThrow.TAKE_IN + at)
			at += 1.0 / 30.0
			deepest = minf(deepest, throw.ball.scale.y)
		worst = maxf(worst, deepest)
	check(worst < 0.93, "a 30 fps player sees the squash (shallowest best frame %.3f)" % worst)
	var joins: Array = [["flying", BallThrow.FLY], ["taking in", BallThrow.FLY + BallThrow.TAKE_IN],
		["dropping", BallThrow.FLY + BallThrow.TAKE_IN + BallThrow.DROP]]
	for join: Array in joins:
		throw.throw_pose(join[1] - e)
		var was: Transform3D = throw.ball.transform
		var glow: float = throw._look.get_shader_parameter(&"glow")
		throw.throw_pose(join[1] + e)
		check(_close(was, throw.ball.transform), "the ball goes smoothly on from %s" % join[0])
		check(absf(float(throw._look.get_shader_parameter(&"glow")) - glow) < 0.1, "and so does its light (%.2f to %.2f)" % [glow, throw._look.get_shader_parameter(&"glow")])
	# Nor does its light blink as it springs open and as it starts to shut.
	for at: float in [BallThrow.OPENS, BallThrow.OPENED, BallThrow.SHUTS, BallThrow.SHUT]:
		throw.throw_pose(BallThrow.FLY + BallThrow.TAKE_IN * at - e)
		var glow: float = throw._look.get_shader_parameter(&"glow")
		throw.throw_pose(BallThrow.FLY + BallThrow.TAKE_IN * at + e)
		var now: float = throw._look.get_shader_parameter(&"glow")
		check(absf(now - glow) < 0.1 or (at == BallThrow.SHUT and now > glow), "its light does not blink at %.2f of the take-in (%.2f to %.2f)" % [at, glow, now])
	throw.decide(false)
	throw.outcome_pose(BallThrow.OUTCOME_TIME * BallThrow.STRAIN - e)
	check(absf(throw.ball.position.y - throw._half * throw.ball.scale.y) < 0.01,
		"it swells on the ground before it bursts (bottom at %.3f m)" % (throw.ball.position.y - throw._half * throw.ball.scale.y))
	var shaking: Transform3D = throw.ball.transform
	var flash: Array = [throw.flash_strength(), throw._flash.scale.x]
	throw.outcome_pose(BallThrow.OUTCOME_TIME * BallThrow.STRAIN + e)
	check(_close(shaking, throw.ball.transform), "it bursts from where and how big it was shaking")
	check(absf(throw.flash_strength() - flash[0]) < 0.05 and absf(throw._flash.scale.x - flash[1]) < 0.05,
		"the flash goes smoothly on as it bursts")
	# A big titan would hide the ball: it knocks and opens further out and nearer to the camera, and lands as before.
	var hit: Vector3 = throw._hit_at()
	var over: Vector3 = throw._over()
	var land: Vector3 = throw.land_at
	var big := TitanFigure.new()
	big.height = 2.2
	throw.aim(big, Vector3(1.9, 0.0, -0.8), Vector3(0.0, 3.0, 8.0))
	check(throw.is_big() > 0.5 and throw._hit_at().z > hit.z + 0.25 and throw._over().z > over.z + 0.25 and throw._over().x < over.x - 0.2 and throw.land_at.is_equal_approx(land),
		"the ball keeps clear of a big titan (knock %s, open %s)" % [throw._hit_at(), throw._over()])
	throw.aim(null, Vector3(1.9, 0.0, -0.8), Vector3(0.0, 3.0, 8.0))
	big.free()
	throw.free()


static func _close(a: Transform3D, b: Transform3D) -> bool:
	return a.origin.distance_to(b.origin) < 0.02 and (a.basis.x - b.basis.x).length() < 0.1 \
		and (a.basis.y - b.basis.y).length() < 0.1 and (a.basis.z - b.basis.z).length() < 0.1
