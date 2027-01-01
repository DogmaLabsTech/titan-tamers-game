extends GameTest
## The fight's details: the titans stand on their pads, the
## throw shows no stale line, the break-out flash stays on the ball, greyed buttons can be read, and
## more (each check names what it guards). A fight on its own screen, with a made-up save of its own.

var file: String
var fight: BattleScreen


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/fight-polish.json" % checkout
	await feet_on_the_pads()
	await no_stale_throw_line()
	break_out_flash_stays()
	await greyed_buttons_read()
	await the_stage_is_the_field()
	only_what_the_cameras_see()
	await letting_go_says_so()
	await a_dizzy_catch_cleans_up()
	await a_dizzy_throw_keeps_its_target()
	await stars_go_with_their_titan()
	moves_know_their_side()
	thinning_spares_the_trees()
	await stepping_in_grows_smoothly()
	await a_lost_fight_shows_the_knock_out()
	await lines_take_the_buttons_place()
	await a_hit_flies_and_lands()
	await a_swap_steps_in()
	await titans_by_stage()
	await ball_keeps_off_our_face()
	await a_level_up_scene()
	await an_evolution_scene()
	await saves_keep_their_shape()
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func fresh_party(ids: Array = ["cinderpup", "bubbo"], level: int = 4) -> Party:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	# Only the titans asked for (a fresh save starts with the starter).
	p.fighters.clear()
	for id: String in ids:
		p.fighters.append(Fighter.make(p.titans, id, level))
	p.balls = 5
	return p


func open_fight(p: Party, their: Array[Fighter], gym: bool = false) -> BattleScreen:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(p, their, gym, 11, GameGyms.FIRST), "Test fight")
	fight.time_scale = 8.0
	await wait_frames(3)
	return fight


func wild(id: String, level: int) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


## Plays frames until `done` says so (or `most` frames).
func frames_until(done: Callable, most: int = 2000) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
	return done.call()


## The lowest point of a figure's model in the stage (its feet), or INF without a model.
func feet_y(figure: TitanFigure) -> float:
	var low: float = INF
	if figure == null or figure.model == null:
		return low
	for found: Node in figure.model.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = found as MeshInstance3D
		var box: AABB = mesh.global_transform * mesh.get_aabb()
		low = minf(low, box.position.y)
	return low


func feet_on_the_pads() -> void:
	await open_fight(fresh_party(), wild("vinelet", 4))
	await wait_frames(2)
	for figure: TitanFigure in [fight.mine_figure, fight.foe_figure]:
		check(is_equal_approx(figure.position.y, BattleScreen.PAD_TOP), "a titan stands on its pad's top, not %.3f m into it" % (BattleScreen.PAD_TOP - figure.position.y))
		var low: float = feet_y(figure)
		if low < INF:
			# The rest pose's lowest skin is at the feet; a few mm of toe below is the model's own.
			check(low > BattleScreen.PAD_TOP - 0.02, "its feet are on the pad (lowest %.3f, pad top %.3f)" % [low, BattleScreen.PAD_TOP])


func no_stale_throw_line() -> void:
	await open_fight(fresh_party(), wild("vinelet", 4))
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	fight._on_ball()
	await wait_frames(2)
	check(fight.battle.phase == Battle.Phase.THROWN, "the ball is thrown")
	check(not fight.message.text.to_lower().contains("tap"), "the throw adds no line under the catch game that stays after it (%s)" % fight.message.text)
	fight.end_catch(0.5)
	await wait_frames(2)
	check(not fight.message.text.to_lower().contains("tap"), "after the game no line tells to tap (%s)" % fight.message.text)


func break_out_flash_stays() -> void:
	var throw := BallThrow.new()
	root.add_child(throw)
	throw.hold_at = Vector3(-1.0, 1.0, 1.0)
	throw.aim(null, Vector3(1.9, 0.04, -0.8), FightCamera.WIDE_EYE)
	throw.throw_pose(BallThrow.THROW_TIME - 0.01)
	throw.decide(false)
	var start: Vector3 = Vector3.ZERO
	var drift: float = 0.0
	var seen: int = 0
	for i: int in 31:
		throw.outcome_pose(BallThrow.OUTCOME_TIME * i / 30.0)
		if not throw._flash.visible:
			continue
		if seen == 0:
			start = throw._flash.position
		drift = maxf(drift, throw._flash.position.distance_to(start))
		seen += 1
	check(seen > 5, "the break-out shows its flash (%d frames)" % seen)
	check(drift < 0.05, "the break-out flash stays where the ball burst, not drifting up with it (%.2f m)" % drift)
	throw.queue_free()


func greyed_buttons_read() -> void:
	await open_fight(fresh_party(), wild("vinelet", 4))
	var b: Button = fight.ball_button
	check(b.disabled, "the ball is greyed while the wild titan is fit")
	# The contrast ratio of the words on the face (WCAG: luminance of the linear colours).
	fight.hud.advance(0.0)
	var tile: HudTile = b as HudTile
	var text: float = tile.note.get_theme_color("font_color").srgb_to_linear().get_luminance()
	var face: float = tile.shown_face().srgb_to_linear().get_luminance()
	var contrast: float = (maxf(text, face) + 0.05) / (minf(text, face) + 0.05)
	check(contrast >= 3.0, "a greyed button's words can be read (contrast %.1f, needs 3)" % contrast)


func the_stage_is_the_field() -> void:
	await open_fight(fresh_party(), wild("vinelet", 4))
	var stage: Node = fight.camera.get_parent()
	check(stage.get_node_or_null("LookEnvironment") != null and stage.get_node_or_null("Sun") != null, "the fight has the style's sky and light")
	check(stage.get_node_or_null("Grass") != null and stage.get_node_or_null("Props") != null, "the fight stands in the style's grass, trees and rocks")
	for i: int in 2:
		var pad: MeshInstance3D = stage.get_node_or_null("Pad%d" % i) as MeshInstance3D
		check(pad != null, "pad %d is there" % i)
		if pad != null:
			var box: AABB = pad.global_transform * pad.get_aabb()
			check(is_equal_approx(box.end.y, BattleScreen.PAD_TOP) and box.position.y < -0.2, "pad %d's top is the titans' ground and its foot is sunk into the land" % i)
	var spots: Array[Transform3D] = FightGrass.spots_of(FightStage.SEED, FightStage.clear_spots([BattleScreen.MINE_AT, BattleScreen.FOE_AT]))
	var on_pad: int = 0
	for spot: Transform3D in spots:
		for at: Vector3 in [BattleScreen.MINE_AT, BattleScreen.FOE_AT]:
			if Vector2(spot.origin.x - at.x, spot.origin.z - at.z).length() < FightStage.PAD_RADIUS - 0.05:
				on_pad += 1
	check(on_pad == 0, "no grass grows through a pad (%d clumps)" % on_pad)


func only_what_the_cameras_see() -> void:
	var camera := Transform3D(Basis(), FightCamera.WIDE_EYE).looking_at(FightCamera.WIDE_LOOK, Vector3.UP)
	var views: Array[Transform3D] = [camera]
	check(FightStage.sees(BattleScreen.FOE_AT, 0.1, views, 40.0) and FightStage.sees(BattleScreen.MINE_AT, 0.1, views, 40.0), "the pads are in view")
	check(FightStage.sees(Vector3(0.0, 0.0, -30.0), 0.1, views, 40.0), "the far field is in view")
	check(FightStage.sees(Vector3(-6.4, 0.25, 0.0), 0.05, views, 40.0), "the sides an ultrawide (21:9) screen sees are kept")
	check(not FightStage.sees(Vector3(0.0, 0.0, 12.0), 0.1, views, 40.0), "the grass behind the camera is left out")
	check(not FightStage.sees(Vector3(25.0, 0.0, 0.0), 0.1, views, 40.0), "the grass far off to the side is left out")
	check(not FightStage.sees(Vector3(0.0, 0.0, 5.5), 0.1, views, 40.0), "the grass under the buttons is left out")
	# The ground just above the box of lines at 1920x1080 (its top 230 px up): 0.55 of the half-height below the middle.
	var v: float = deg_to_rad(40.0) / 2.0
	var ray: Vector3 = (-camera.basis.z - camera.basis.y * tan(v) * 0.55).normalized()
	var ground: Vector3 = camera.origin + ray * (camera.origin.y / -ray.y)
	check(FightStage.sees(ground, 0.05, views, 40.0), "the grass just above the box of lines is kept (%s)" % ground)
	var props: Node3D = LookProps.place(FightStage.SEED, [])
	var tree: GeometryInstance3D = props.get_node("Trees").find_children("*", "MultiMeshInstance3D", true, false)[0]
	var grass: Node3D = FightGrass.plant(FightStage.SEED, [])
	var blades: GeometryInstance3D = grass.find_children("*", "MultiMeshInstance3D", true, false)[0]
	check(FightStage.shadow_reach(tree) > 3.0 and FightStage.shadow_reach(blades) == 0.0, "a tree just out of view stays for its shadow; grass does not")
	props.free()
	grass.free()
	check(FightStage.sees(Vector3(25.0, 0.0, 0.0), 2.0, [Transform3D(Basis(), Vector3(20.0, 3.0, 8.0)).looking_at(Vector3(25.0, 0.0, 0.0), Vector3.UP)], 40.0),
		"what another camera sees stays")


func reach_dizzy() -> void:
	var early: bool = false
	for i: int in 2000:
		if fight.fx.shot_flying() and fight.foe_figure != null and fight.fx.is_dizzy(fight.foe_figure):
			early = true
		if fight.popup.visible and fight.battle.phase == Battle.Phase.DIZZY and fight._settle <= 0.0:
			break
		if fight.battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy():
			fight._on_move(0)
		await process_frame
	check(fight.battle.phase == Battle.Phase.DIZZY, "the wild titan gets dizzy")
	check(not early, "its stars come once the last hit has landed, not while the shot flies")


func letting_go_says_so() -> void:
	await open_fight(fresh_party(), wild("vinelet", 2))
	await reach_dizzy()
	var foe: TitanFigure = fight.foe_figure
	# At the fight's own speed, so the run-off (FightFx.RUN_TIME) spans enough frames to be seen.
	fight.time_scale = 1.0
	fight._let_go()
	check(fight.message.text.contains("Vinelet runs off into the grass."), "letting it go says it runs off (%s)" % fight.message.text)
	var went: float = 0.0
	for i: int in 3000:
		if not is_instance_valid(foe) or not foe.visible:
			break
		went = maxf(went, Vector2(foe.position.x - BattleScreen.FOE_AT.x, foe.position.z - BattleScreen.FOE_AT.z).length())
		await process_frame
	check(went > 1.0, "it runs off its pad, not sinking into it (%.2f m)" % went)


func a_dizzy_catch_cleans_up() -> void:
	await open_fight(fresh_party(), wild("vinelet", 2))
	await reach_dizzy()
	var foe: TitanFigure = fight.foe_figure
	check(fight.fx.is_dizzy(foe), "a dizzy titan has stars")
	# The catch game, skipped here, gives the bar its time to drain.
	check(await frames_until(func() -> bool: return fight._bars_still()), "its bar drains")
	fight._throw_dizzy()
	await wait_frames(2)
	check(not fight.fx.is_dizzy(foe), "the stars stop when the throw starts")
	fight.battle.rng.seed = 1
	fight.end_catch(1.0)
	var bar_early: float = 0.0
	for i: int in 4000:
		if not fight._ball_busy() or fight.popup.visible:
			break
		bar_early = maxf(bar_early, fight._bar_shown[1])
		await process_frame
	check(fight.battle.outcome == "caught", "a calm dizzy titan and a low roll: caught (%s)" % fight.battle.outcome)
	check(bar_early < 0.5, "its bar stays empty while the ball is out (%.1f)" % bar_early)
	check(not fight.fx.is_dizzy(foe) and fight.fx.find_children("DizzyStars", "", true, false).is_empty(), "no stars are left behind after the catch")


func a_dizzy_throw_keeps_its_target() -> void:
	await open_fight(fresh_party(), wild("vinelet", 2))
	await reach_dizzy()
	var foe: TitanFigure = fight.foe_figure
	fight._throw_dizzy()
	# A second into the catch game, by its own clock (frames counted could outlast it on a slow machine).
	await frames_until(func() -> bool: return fight.catch_game == null or fight.catch_game.clock >= 1.0, 600)
	check(fight.catch_game != null and fight.catch_game.running, "the catch game still runs")
	check(fight.battle.phase == Battle.Phase.THROWN and foe.visible and not foe.has_meta(&"fainted"),
		"while the catch game runs the dizzy titan stays up for the ball (visible %s, fainted %s)" % [foe.visible, foe.has_meta(&"fainted")])
	# No beat tapped and a roll above the chance that gives: it breaks free.
	var chance: float = fight.battle.chance_for(0.0)
	var seed_value: int = 0
	while true:
		var r := RandomNumberGenerator.new()
		r.seed = seed_value
		if r.randf() > chance:
			break
		seed_value += 1
	fight.battle.rng.seed = seed_value
	fight.end_catch(0.0)
	var sank_in_air: bool = false
	for i: int in 4000:
		if not fight._ball_busy():
			break
		sank_in_air = sank_in_air or foe.has_meta(&"fainted")
		await process_frame
	check(fight.battle.outcome == "won", "it broke free, so the dizzy throw wins the fight (%s)" % fight.battle.outcome)
	check(not sank_in_air, "it does not sink while the ball is out")
	await wait_frames(3)
	check(foe.has_meta(&"fainted"), "once it broke free it sinks")


func stars_go_with_their_titan() -> void:
	await open_fight(fresh_party(), wild("vinelet", 2))
	var other: TitanFigure = fight.foe_figure.duplicate()
	fight.foe_figure.get_parent().add_child(other)
	fight.fx.dizzy(other, true)
	var before: int = fight.fx.find_children("DizzyStars", "", true, false).size()
	other.free()
	fight.fx.advance(0.1)
	await wait_frames(2)
	check(before == 1 and fight.fx.find_children("DizzyStars", "", true, false).is_empty(),
		"a dizzy titan freed without dizzy(false) takes its stars with it (%d before)" % before)


func stepping_in_grows_smoothly() -> void:
	await open_fight(fresh_party(), wild("vinelet", 4))
	var figure: TitanFigure = fight.foe_figure
	fight.fx.finish_all()
	fight.fx.step_in(figure)
	var part: Node3D = figure.model if figure.model != null else figure.picture
	var last: float = part.scale.x
	var jump: float = 0.0
	for i: int in 200:
		fight.fx.advance(FightFx.IN_TIME / 200.0)
		jump = maxf(jump, absf(part.scale.x - last))
		last = part.scale.x
	check(jump < 0.05, "a titan grows out of its flash without a pop (biggest step %.3f)" % jump)


func a_lost_fight_shows_the_knock_out() -> void:
	await open_fight(fresh_party(["cinderpup"], 2), wild("tsunamaw", 30))
	fight.battle.mine().take(fight.battle.mine().hp() - 1)
	fight.refresh()
	var hit: int = -1
	var moves: Array[GameTitans.Move] = fight.battle.moves()
	for m: int in moves.size():
		if moves[m].kind != "guard" and moves[m].kind != "heal":
			hit = m
			break
	check(hit >= 0, "our titan has a damaging move")
	var lowest: float = 999.0
	var sank: bool = false
	var early: bool = false
	for i: int in 3000:
		if fight.battle.phase == Battle.Phase.OVER and fight.popup.visible:
			break
		lowest = minf(lowest, fight._bar_shown[0])
		sank = sank or (fight.mine_figure != null and fight.mine_figure.has_meta(&"fainted"))
		if fight.battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy():
			fight._on_move(hit)
		if fight.mine_figure != null and fight.fx.shot_flying() and fight.mine_figure.has_meta(&"fainted"):
			early = true
		await process_frame
	check(fight.battle.phase == Battle.Phase.OVER, "the fight reaches its end (stuck at phase %s)" % Battle.Phase.keys()[fight.battle.phase])
	check(not early, "our titan does not sink while a shot still flies")
	check(fight.battle.outcome == "lost", "the fight is lost (%s)" % fight.battle.outcome)
	check(lowest < 0.5, "our bar runs down to nothing, though the team is healed at once (%.1f)" % lowest)
	check(sank, "our worn-out titan sinks down")


func moves_know_their_side() -> void:
	var p: Party = fresh_party(["cinderpup"], 6)
	var b: Battle = Battle.start(p, wild("cinderpup", 6), false, 5)
	b.play(0)
	if b.phase == Battle.Phase.ENEMY:
		b.foe_turn()
	var sides: Array = []
	for line: Array in b.news:
		if (line[0] as String).contains(" uses "):
			sides.append(line[2] if line.size() > 2 else "?")
	check(sides.size() >= 2 and sides[0] == "me" and sides[1] == "foe", "two titans with one name: each move says whose it is (%s)" % [sides])


func thinning_spares_the_trees() -> void:
	var props: Node3D = LookProps.place(FightStage.SEED, [])
	var trees: Node = props.get_node("Trees")
	var tree: Node = trees.find_children("*", "MultiMeshInstance3D", true, false)[0]
	var flower: Node = props.get_node("Flowers").find_children("*", "MultiMeshInstance3D", true, false)[0]
	check(FightStage._share_of(tree, props) == 1.0, "no tree is thinned (its near and far copies would not match)")
	check(FightStage._share_of(flower, props) == FightStage.THIN["Flowers"], "flowers thin by the flowers' share")
	check(FightStage._pick(1.25, -3.5) == FightStage._pick(1.25, -3.5), "the pick goes by place, the same for every copy")
	props.free()


func lines_take_the_buttons_place() -> void:
	await open_fight(fresh_party(), wild("vinelet", 4))
	check(fight.buttons.visible and not fight.log_box.visible, "while the player chooses: the buttons")
	fight._on_move(0)
	await wait_frames(1)
	check(fight.log_box.visible and (fight.hud.leaving() or not fight.buttons.visible), "after a move the buttons go and the box of lines comes")
	for i: int in 60:
		if not fight.buttons.visible:
			break
		await process_frame
	check(not fight.buttons.visible and fight.log_box.visible, "while the fight goes on: the box of lines, not greyed buttons")
	check(fight.message.get_parent() == fight.log_box and fight.message.text.contains("uses"), "the lines are in the box (%s)" % fight.message.text)
	var box: Rect2 = fight.log_box.get_global_rect()
	var head: Vector2 = fight.camera.unproject_position(fight.foe_figure.position + Vector3(0.0, fight.foe_figure.height, 0.0))
	check(not box.has_point(head), "the lines never cover a titan")
	for i: int in 600:
		if fight.battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible:
			break
		if fight.battle.phase == Battle.Phase.DODGE and fight.dodge_time > 1.2:
			fight.press_dodge()
		await process_frame
	check(fight.buttons.visible and not fight.log_box.visible, "the buttons come back for the next turn")


func a_hit_flies_and_lands() -> void:
	await open_fight(fresh_party(["cinderpup"], 6), wild("vinelet", 6))
	fight.time_scale = 1.0
	var foe: Fighter = fight.battle.foe()
	var full: float = fight._bars[1].value
	fight._on_move(0)
	await wait_frames(1)
	var shots: Array = fight.fx.find_children("Shot", "", false, false)
	check(not shots.is_empty(), "a move fires a shot at the wild titan")
	check(foe.hp() < foe.max_hp() and is_equal_approx(fight._bars[1].value, full), "the bar waits for the shot to land")
	var rose: bool = false
	var dropped_at: Array[float] = []
	# As long as the move and the bar take, however fast the frames come.
	for i: int in 1200:
		await process_frame
		rose = rose or not fight.fx.find_children("Rise", "", false, false).is_empty()
		dropped_at.append(fight._bars[1].value)
		if rose and is_equal_approx(dropped_at.back(), foe.hp()):
			break
	check(rose, "the damage rises off it in words")
	var between: bool = dropped_at.any(func(v: float) -> bool: return v < full - 0.5 and v > foe.hp() + 0.5)
	check(between and is_equal_approx(fight._bars[1].value, foe.hp()), "the bar runs down to its health, not jumping (%s)" % [dropped_at.slice(0, 40)])
	check(fight.hud.plates[1].says().contains("%d/%d" % [foe.hp(), foe.max_hp()]), "its words say the health it ran to")


func a_swap_steps_in() -> void:
	await open_fight(fresh_party(["cinderpup", "bubbo"], 6), wild("vinelet", 6))
	fight.time_scale = 1.0
	await wait_frames(30)
	var old: TitanFigure = fight.mine_figure
	fight._swap_to(1)
	await process_frame
	check(is_instance_valid(old) and old != fight.mine_figure, "the titan called back is still there, shrinking")
	var model: Node3D = fight.mine_figure.model if fight.mine_figure.model != null else fight.mine_figure.picture
	check(model != null and model.scale.x < 0.05, "the new one waits in its flash (scale %.3f)" % (model.scale.x if model != null else -1.0))
	for i: int in 3000:
		if not is_instance_valid(old) and not fight.fx.busy():
			break
		await process_frame
	check(not is_instance_valid(old), "the old one is gone once called back")
	check(fight.mine_figure.scale.is_equal_approx(Vector3.ONE), "the figure keeps its own scale (the ball relies on it)")
	model = fight.mine_figure.model if fight.mine_figure.model != null else fight.mine_figure.picture
	check(model != null and model.scale.x > 0.05 and model.get_meta(&"fx_scale").is_equal_approx(model.scale), "the new one has grown to its size")


func titans_by_stage() -> void:
	var titans: GameTitans = GameTitans.of(root)
	check(BattleScreen.tall_of(titans.get_titan("cinderpup")) < BattleScreen.tall_of(titans.get_titan("blazehound")), "a stage-2 titan stands taller than a stage-1")
	await open_fight(fresh_party(["cinderpup"], 6), wild("tsunamaw", 6))
	check(fight.foe_figure.height > fight.mine_figure.height, "a big wild titan towers over a pup (%.2f, %.2f)" % [fight.foe_figure.height, fight.mine_figure.height])


func ball_keeps_off_our_face() -> void:
	await open_fight(fresh_party(["cinderpup"], 6), wild("vinelet", 6))
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	fight._on_ball()
	await wait_frames(2)
	var ball: Vector2 = fight.camera.unproject_position(fight.ball_throw.ball.global_position)
	var mine: TitanFigure = fight.mine_figure
	var head: Vector2 = fight.camera.unproject_position(mine.position + Vector3(0.0, mine.height * 0.75, 0.0))
	var reach: float = (fight.camera.unproject_position(mine.position + Vector3(0.0, mine.height, 0.0)) - fight.camera.unproject_position(mine.position)).length()
	check(ball.distance_to(head) > reach * 0.55, "the waiting ball is clear of our titan's head (%.0f px, needs %.0f)" % [ball.distance_to(head), reach * 0.55])
	fight.end_catch(0.5)


## Plays on (first move, dodges, letting a dizzy one go) until the end card shows.
func play_to_card() -> Array:
	var scenes: Array = []
	for i: int in 4000:
		if fight.popup.visible and fight.battle.phase == Battle.Phase.OVER:
			break
		var scene: Object = fight._scene
		if scene != null and not scenes.has(scene):
			scenes.append(scene)
			check(fight.battle.phase == Battle.Phase.OVER and not fight.popup.visible, "the scene plays before the end card")
			check(not fight.buttons.visible, "no buttons over the scene")
		if fight.popup.visible and fight.battle.phase == Battle.Phase.DIZZY and fight._settle <= 0.0:
			fight._let_go()
		elif fight.battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy():
			fight._on_move(0)
		await process_frame
	return scenes


func a_level_up_scene() -> void:
	var p: Party = fresh_party(["vinelet"], 4)
	p.fighters[0].xp = BattleRules.XP_PER_LEVEL - 1
	await open_fight(p, wild("sparkit", 2))
	# Slow enough that the wild titan's run-off (FightFx.RUN_TIME) spans several frames.
	fight.time_scale = 2.0
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	var seen: Array = []
	var facts: Array[Dictionary] = []
	var level_shown: Array[int] = []
	var ran: float = 0.0
	var framed: float = 1.0
	var saved_early: Array[bool] = [false]
	var sound: FightSound = fight.get_node("FightSound")
	var jingle_early: bool = false
	fight.changed.connect(func() -> void:
		if fight.battle.phase == Battle.Phase.OVER and not fight.popup.visible and fight._growth_pending():
			saved_early[0] = true)
	for i: int in 4000:
		if fight.popup.visible and fight.battle.phase == Battle.Phase.OVER:
			break
		jingle_early = jingle_early or (sound._ended and not fight.popup.visible)
		if fight._scene == null and fight.foe_figure != null and fight.foe_figure.visible:
			ran = maxf(ran, Vector2(fight.foe_figure.position.x - BattleScreen.FOE_AT.x, fight.foe_figure.position.z - BattleScreen.FOE_AT.z).length())
		if fight._scene != null and not fight._scene.evolving and fight._scene_t > 1.0 and fight._scene_t < 1.5:
			var want: Transform3D = GrowthScene.close_up(BattleScreen.MINE_AT + Vector3(0.0, BattleScreen.PAD_TOP, 0.0), fight._scene.old_figure.height)
			framed = minf(framed, 1.0 if fight.camera.transform.origin.distance_to(want.origin) < 0.01 else 0.0)
		if fight._scene != null:
			if not seen.has(fight._scene):
				seen.append(fight._scene)
				facts.append({"evolving": fight._scene.evolving, "title": fight._scene.title, "model": fight._scene.old_figure.model != null,
					"ran": ran})
			level_shown.append(fight.hud.plates[0].says().get_slice("Lv ", 1).get_slice(" ", 0).to_int())
		if fight.popup.visible and fight.battle.phase == Battle.Phase.DIZZY and fight._settle <= 0.0:
			fight._let_go()
		elif fight.battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy():
			fight._on_move(0)
		await process_frame
	check(facts.size() == 1, "one level-up scene plays (%d)" % facts.size())
	if facts.size() == 1:
		check(not facts[0]["evolving"] and str(facts[0]["title"]).contains("level 5"), "it says the new level (%s)" % facts[0]["title"])
		check(facts[0]["model"], "it shows the titan's 3D model")
		check(framed == 1.0, "the close-up frames the titan by its own height")
		check(facts[0]["ran"] > 1.0, "the wild titan is seen running off before the scene starts (%.2f m)" % facts[0]["ran"])
	check(not level_shown.is_empty() and level_shown.all(func(l: int) -> bool: return l == 4), "the bar's level waits for the scene")
	check(fight.popup.visible and fight.hud.plates[0].says().contains("Lv 5"), "then the end card, and the new level shows")
	check(saved_early[0], "the won fight is saved when it is decided, not after its scenes")
	check(not jingle_early and sound._ended, "the win and level-up jingles start with the end card, not before the scene")


func an_evolution_scene() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var p: Party = fresh_party(["cinderpup"], 4)
	var lead: Fighter = p.fighters[0]
	lead.level = titans.get_titan("cinderpup").evolves_at_level - 1
	lead.xp = BattleRules.XP_PER_LEVEL - 1
	await open_fight(p, wild("vinelet", 3))
	var home: Transform3D = fight.camera.transform
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	var seen: Array = []
	var evolving: bool = false
	var showed_old: bool = false
	var showed_new: bool = false
	var close: bool = false
	var cards: int = 0
	for i: int in 6000:
		if fight.popup.visible and fight.battle.phase == Battle.Phase.OVER:
			break
		var scene: GrowthScene = fight._scene
		if scene != null:
			if not seen.has(scene):
				seen.append(scene)
				evolving = scene.evolving
			showed_old = showed_old or (scene.old_figure.visible and scene.old_figure.model != null and scene.old_figure.model.titan_id == "cinderpup")
			showed_new = showed_new or (scene.new_figure.visible and scene.new_figure.model != null and scene.new_figure.model.titan_id == "blazehound")
			close = close or fight.camera.position.distance_to(BattleScreen.MINE_AT) < home.origin.distance_to(BattleScreen.MINE_AT) - 1.0
			cards += scene.find_children("*", "Sprite3D", true, false).size()
			check(fight.mine_figure == null or not fight.mine_figure.visible, "the fight's own figure steps out of the picture")
		if fight.popup.visible and fight.battle.phase == Battle.Phase.DIZZY and fight._settle <= 0.0:
			fight._let_go()
		elif fight.battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy():
			fight._on_move(0)
		await process_frame
	check(seen.size() == 1 and evolving, "one evolution scene plays")
	check(showed_old and showed_new, "it shows the old titan's 3D model, then the new one's (old %s, new %s)" % [showed_old, showed_new])
	check(cards == 0, "no card picture stands in the scene")
	check(close, "the camera comes close")
	check(fight.camera.transform.is_equal_approx(home), "and goes back")
	check(fight.popup.visible and fight.mine_figure != null and fight.mine_figure.model != null and fight.mine_figure.model.titan_id == "blazehound" and fight.mine_figure.visible,
		"then the end card, with the evolved titan's model on our pad")


## Playing a fight (a catch, a level-up and an evolution) writes the save in the shape it had: the
## same fields at the top and in every titan's entry, nothing new.
func saves_keep_their_shape() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var p: Party = fresh_party(["cinderpup", "bubbo"], 4)
	p.persist()
	var before: Dictionary = read_save()
	var lead: Fighter = p.fighters[0]
	lead.level = titans.get_titan("cinderpup").evolves_at_level - 1
	lead.xp = BattleRules.XP_PER_LEVEL - 1
	await open_fight(p, wild("vinelet", 3))
	fight.changed.connect(func() -> void: p.persist())
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.refresh()
	fight._on_move(0)
	for i: int in 4000:
		if fight.battle.phase == Battle.Phase.DIZZY and fight.popup.visible and fight._settle <= 0.0:
			fight._throw_dizzy()
		if fight.battle.phase == Battle.Phase.THROWN and fight.catch_game != null and fight.catch_game.running:
			fight.end_catch(1.0)
		if fight.popup.visible and fight.battle.phase == Battle.Phase.OVER:
			break
		await process_frame
	check(fight.battle.phase == Battle.Phase.OVER, "the fight ends (%s)" % fight.battle.outcome)
	p.persist()
	var after: Dictionary = read_save()
	var keys_before: Array = before.keys()
	var keys_after: Array = after.keys()
	keys_before.sort()
	keys_after.sort()
	check(keys_before == keys_after, "the save's fields are the same (%s, then %s)" % [keys_before, keys_after])
	var entry_keys: Array = ["friendship", "hurt", "id", "level", "nickname", "uid", "xp"]
	for list_name: String in ["fighters"]:
		for entry: Variant in after.get(list_name, []):
			var keys: Array = (entry as Dictionary).keys()
			keys.sort()
			check(keys == entry_keys, "a titan's entry has only its fields (%s)" % [keys])


func read_save() -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	return parsed if parsed is Dictionary else {}
