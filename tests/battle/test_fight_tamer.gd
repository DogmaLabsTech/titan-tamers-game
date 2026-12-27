extends GameTest
## The player's kid in a fight (FightTamer), in the real BattleScreen with its scenes on:
## - it runs in, throws the ball our titan comes out of, and does its move at each moment: calling an attack, using an
##   item, calling a titan back, aiming, throwing and watching the Tamer Ball, a catch, a break-out, our titan hit, our
##   titan down, a win, a loss, running away; and swapping titans stays quick;
## - the Tamer Ball lies in its hand until it lets go, and flies from there;
## - it is lit by the fight's own light, not by the hour of the town it walked in from;
## - it stands on the ground, as tall against the titans as in the world, and in the fight's own view does not
##   hide the foe and stands behind our titan, with its face off the plates, whatever the titans' sizes and the screen's shape.
## A made-up save of its own.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
## Our titan and the foe, small to big.
const PAIRS: Array[Array] = [["cinderpup", "vinelet"], ["blazehound", "tsunamaw"]]
const MOVES: Array[StringName] = [FightTamer.READY, FightTamer.POINT, FightTamer.ITEM, FightTamer.RECALL, FightTamer.THROW,
	FightTamer.AIM, FightTamer.PITCH, FightTamer.WATCH, FightTamer.CAUGHT, FightTamer.BROKE, FightTamer.FLINCH, FightTamer.OH_NO,
	FightTamer.CHEER, FightTamer.SLUMP, FightTamer.RUN, FightTamer.STOP]
## Metres the ball's middle may be from the hand while it is held, and a sole from the ground.
const HELD: float = 0.02
const ON_GROUND: float = 0.06
## Seconds a titan's send-out may take at most, the kid's throw included.
const SEND_OUT: float = 1.4
## How far to the side of the iPad's picture the kid's middle may be while a titan is swapped (1 its edge).
const KID_INSIDE: float = 0.88
## Degrees a bone may turn away and back again from one picture to the next as a move begins.
const FLASH: float = 20.0

var file: String
var fight: BattleScreen
## Every move the kid has shown since watch() was last cleared, in order.
var seen: Array[StringName] = []


func run() -> void:
	file = "user://tests/%s/fight-tamer.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	Engine.max_fps = 60
	no_move_begins_with_a_flash()
	the_ball_goes_from_the_hand()
	BattleScreen.shows_in_scripts = true
	await it_runs_in_and_throws()
	await it_calls_an_attack_and_flinches()
	await it_uses_an_item()
	await it_calls_one_back_and_throws_the_next()
	await it_catches(true)
	await it_catches(false)
	await it_cheers()
	await it_slumps()
	await it_stands_aside()
	await it_runs_away()
	BattleScreen.shows_in_scripts = false
	for size: Vector2i in SIZES:
		root.size = size
		for pair: Array in PAIRS:
			await it_hides_nothing(pair, size)
	root.size = BASE_SIZE
	fight.queue_free()
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func open(mine: Array, foe: String, level: int = 6) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 0}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	for id: String in mine:
		p.fighters.append(Fighter.make(p.titans, id, level))
	p.balls = 3
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(p, [Fighter.make(p.titans, foe, level)] as Array[Fighter], false, 11), "Test fight")
	fight.time_scale = 4.0
	seen.clear()


func kid() -> FightTamer:
	return fight.tamer


## How far a finger's joint is bent (degrees).
func bent(bone: String) -> float:
	var sk: Skeleton3D = kid().find_children("*", "Skeleton3D", true, false)[0]
	var at: int = sk.find_bone(bone)
	return rad_to_deg(sk.get_bone_rest(at).basis.get_rotation_quaternion().angle_to(sk.get_bone_pose_rotation(at)))


## Plays frames until `done` (or `most`), noting the kid's moves.
func until(done: Callable, most: int = 1500) -> bool:
	for i: int in most:
		if seen.is_empty() or seen.back() != kid().move:
			seen.append(kid().move)
		if done.call():
			return true
		await process_frame
	return done.call()


func into_the_fight(mine: Array = ["cinderpup", "bubbo"], foe: String = "vinelet") -> void:
	await open(mine, foe)
	await until(func() -> bool: return fight.show_playing() == null)
	await until(func() -> bool: return fight.buttons.visible, 200)
	seen.clear()


func it_runs_in_and_throws() -> void:
	await open(["cinderpup"], "vinelet")
	check(kid() != null, "the kid is in the fight")
	it_has_the_fights_light()
	for move: StringName in MOVES:
		check(kid().player.has_animation(move), "the kid has the move %s" % move)
	var start: Vector3 = kid().position
	check(start.distance_to(BattleScreen.TAMER_AT) > 2.0, "it begins off to the side (%.1f m away)" % start.distance_to(BattleScreen.TAMER_AT))
	await until(func() -> bool: return kid().move == FightTamer.THROW)
	check(seen.has(FightTamer.RUN) and seen.has(FightTamer.STOP), "it runs in and stops (%s)" % [seen])
	check(kid().position.is_equal_approx(BattleScreen.TAMER_AT), "it stands at its place before it throws (%s)" % kid().position)
	var ball: Node3D = kid().get_node("HandBall") as Node3D
	check(ball.visible, "with the ball in its hand")
	await until(func() -> bool: return fight.mine_figure.visible)
	check(not ball.visible or ball.global_position.distance_to(fight.spot_of(0)) < 1.2, "our titan steps out where the ball lands")
	await until(func() -> bool: return fight.show_playing() == null)
	check(not ball.visible and kid().is_free(), "then it stands ready (%s)" % kid().move)


func it_calls_an_attack_and_flinches() -> void:
	await into_the_fight()
	# At the game's own speed, so that the number is still up as the attack is called. It frees itself when it is over (at
	# once on a very busy computer): it is looked up by its id each time, never held.
	fight.time_scale = 1.0
	var number: int = fight.fx.rise(fight.chest_of(0), "-7", Color.WHITE).get_instance_id()
	var up := func() -> bool: return is_instance_id_valid(number) and (instance_from_id(number) as Label3D).visible
	check(await until(up, 10), "a number rises")
	fight._on_move(0)
	await until(func() -> bool: return kid().move == FightTamer.POINT, 5)
	check(kid().move == FightTamer.POINT, "calling an attack, it points (%s)" % [seen])
	check(not up.call(), "and the number of the hit before is gone from its face")
	fight.time_scale = 4.0
	await until(func() -> bool: return bent("index_tip.R") < 25.0 and bent("middle_tip.R") > 80.0, 20)
	check(kid().move == FightTamer.POINT and bent("index_tip.R") < 25.0 and bent("middle_tip.R") > 80.0,
		"with one finger (the index finger is bent %.0f degrees, the next one %.0f)" % [bent("index_tip.R"), bent("middle_tip.R")])
	await until(func() -> bool: return kid().move == FightTamer.READY)
	var phase: Battle.Phase = fight.battle.phase
	fight.battle.phase = Battle.Phase.DODGE
	fight._kid_waits(0.0)
	check(kid().move == FightTamer.WATCH, "the foe's attack on its way, it waits tense (%s)" % kid().move)
	fight.battle.phase = phase
	fight._kid_waits(0.1)
	check(kid().move == FightTamer.WATCH, "still tense while the attack flies (%s)" % kid().move)
	fight._bar_wait[0] = BattleScreen.KID_BRACES
	fight._kid_waits(0.0)
	check(kid().move == FightTamer.FLINCH, "its arm goes up just before the blow lands (%s)" % kid().move)
	fight._bar_wait[0] = 0.0
	kid().play(FightTamer.WATCH)
	fight._kid_waits(BattleScreen.KID_EASES + FightFx.MOVE_TIME)
	check(kid().move == FightTamer.READY, "and stands easy when that is over (%s)" % kid().move)
	fight._hit_lands(0, Color.WHITE, false, false)
	await until(func() -> bool: return kid().move == FightTamer.FLINCH, 5)
	check(kid().move == FightTamer.FLINCH, "our titan hit, it flinches (%s)" % [seen])


func it_uses_an_item() -> void:
	await into_the_fight()
	fight.battle.party.add_item("potion", 1)
	fight.battle.mine().take(4)
	fight._use_item("potion", 0)
	var shown: Array[bool] = [false]
	await until(func() -> bool:
		shown[0] = shown[0] or (kid()._thing.node != null and kid()._thing.node.visible)
		return kid().move == FightTamer.READY)
	check(seen.has(FightTamer.ITEM) and shown[0], "using an item, it holds it up (%s, seen: %s)" % [seen, shown[0]])


func it_calls_one_back_and_throws_the_next() -> void:
	await into_the_fight()
	var old: int = fight.mine_figure.get_instance_id()  # freed as the next one comes
	fight._swap_to(1)
	var show: FightShow = fight.show_playing()
	check(show != null and show.kind == "send_out" and show.length <= SEND_OUT + 0.01, "a swap is over soon enough (%.2f s)" % (show.length if show != null else -1.0))
	var near: Array[float] = [INF]
	var out: Array[float] = [0.0]
	await until(func() -> bool:
		if is_instance_id_valid(old):
			near[0] = (instance_from_id(old) as TitanFigure).position.distance_to(kid().hand())
		if fight.camera.shot_name != "wide":
			out[0] = maxf(out[0], out_on_ipad(kid().global_position + Vector3(0.0, 0.8, 0.0)))
		return fight.show_playing() == null)
	check(out[0] > 0.0 and out[0] < KID_INSIDE, "the kid stays well inside the iPad's picture all the while (at most %.2f of the way to its edge)" % out[0])
	check(near[0] < 0.45, "the one called back goes into the ball in its hand (last seen %.2f m from it)" % near[0])
	check(seen.has(FightTamer.RECALL) and seen.has(FightTamer.THROW) and seen.find(FightTamer.RECALL) < seen.find(FightTamer.THROW), "it calls ours back and throws the next one's ball (%s)" % [seen])
	check(fight.mine_figure.visible and fight.camera.shot_name == "wide", "the next one stands there")
	await wait_frames(30)
	var titans: Array[Node] = fight.mine_figure.get_parent().get_children().filter(func(n: Node) -> bool: return n is TitanFigure)
	check(titans.size() == 2, "and the one before is gone (%d titans)" % titans.size())


## How far to the side of a 4:3 picture `at` is: 0 its middle, 1 its edge.
func out_on_ipad(at: Vector3) -> float:
	var seen_at: Vector3 = fight.camera.global_transform.affine_inverse() * at
	return absf(seen_at.x / seen_at.z) / (tan(deg_to_rad(fight.camera.fov / 2.0)) * 4.0 / 3.0)


func it_catches(caught: bool) -> void:
	await into_the_fight()
	var foe: Fighter = fight.battle.foe()
	foe.take(foe.hp() - 1)
	fight._on_ball()
	fight.catch_game.set_process(false)
	await until(func() -> bool: return kid().move == FightTamer.AIM, 5)
	await wait_frames(10)
	check(kid().move == FightTamer.AIM, "with the Tamer Ball it aims (%s)" % kid().move)
	var ball: Node3D = fight.ball_throw.ball
	check(ball.position.distance_to(kid().hand()) < HELD, "the ball is in its hand (%.3f m off)" % ball.position.distance_to(kid().hand()))
	fight.end_catch(1.0 if caught else 0.0)
	fight._landed = caught
	var jump: float = 0.0
	var before: Vector3 = ball.position
	var held: float = 0.0
	var sparkles: bool = false
	var trail: bool = false
	for i: int in 30:
		await process_frame
		if fight.ball_throw.stage == "flying" and fight._throw < FightTamer.PITCH_GOES - 0.02:
			held = maxf(held, ball.position.distance_to(kid().hand()))
			trail = trail or is_instance_valid(fight.fx._ball_trail)
			sparkles = sparkles or (is_instance_valid(fight.fx._ball_trail) and fight.fx._ball_trail.emitting)
		jump = maxf(jump, ball.position.distance_to(before))
		before = ball.position
	check(held < HELD * 3.0, "it stays in the hand until it is thrown (%.3f m off)" % held)
	check(not sparkles and trail, "its sparkles fly only once it has left the hand")
	check(jump < 1.3, "and flies from there without a jump (%.2f m in one frame)" % jump)
	seen.clear()
	await until(func() -> bool: return fight._outcome >= 0.0)
	var into: Array[float] = [-1.0]
	await until(func() -> bool:
		if fight._outcome >= 0.0 and kid().move == FightTamer.CAUGHT:
			into[0] = kid().player.current_animation_position
		return fight._outcome < 0.0)
	if caught:
		check(into[0] > 0.25 and into[0] < 0.70, "its jump is still on as the camera comes back from the ball (%.2f s in)" % into[0])
	check(seen.has(FightTamer.WATCH), "it watches the ball rock (%s)" % [seen])
	check(seen.has(FightTamer.CAUGHT if caught else FightTamer.BROKE) and not seen.has(FightTamer.BROKE if caught else FightTamer.CAUGHT),
		"%s (%s)" % ["caught: it jumps for joy" if caught else "broken out: its arms drop", seen])


func it_cheers() -> void:
	await into_the_fight(["cinderpup"])
	var foe: Fighter = fight.battle.foe()
	foe.take(foe.hp())
	fight.battle._foe_down()
	if fight.battle.phase == Battle.Phase.DIZZY:
		fight._let_go()
	await until(func() -> bool: return fight.popup.visible and fight.popup_buttons.has_node("GoOn"))
	check(kid().move == FightTamer.CHEER, "won, it cheers on (%s)" % [seen])
	await wait_frames(20)
	check(kid()._to_player > 0.8, "turned to the player")


func it_slumps() -> void:
	await into_the_fight(["cinderpup"])
	var mine: Fighter = fight.battle.mine()
	mine.take(mine.hp())
	fight.battle._mine_down()
	fight._after_action()
	await until(func() -> bool: return fight.popup.visible and fight.popup_buttons.has_node("GoOn"))
	check(seen.has(FightTamer.OH_NO), "our last titan down, it is shocked (%s)" % [seen])
	await wait_frames(60)
	check(kid().move == FightTamer.SLUMP, "lost, it hangs its head and stays so (%s)" % kid().move)


func it_runs_away() -> void:
	await into_the_fight()
	fight._leave()
	await until(func() -> bool: return kid().move == FightTamer.RUN, 5)
	await wait_frames(30)
	check(kid().position.distance_to(BattleScreen.TAMER_AT) > 1.5, "running away, it is off (%.1f m)" % kid().position.distance_to(BattleScreen.TAMER_AT))


## Seen from the front of our titan the kid stands beside it, not behind its head; it hops back as the camera glides home.
func it_stands_aside() -> void:
	await into_the_fight()
	for shot: String in FightCamera.BEHIND_OURS:
		fight.camera.cut("wide")
		fight.camera.cut(shot)
		var aside: Vector3 = FightStage.TAMER_ASIDE + (FightStage.TAMER_ASIDE_LOW if shot == "mine_low" else Vector3.ZERO)
		check(kid().position.is_equal_approx(BattleScreen.TAMER_AT + aside), "%s: it is there in the very picture the camera cuts" % shot)
		await wait_frames(2)
		var off: float = absf(fight.on_screen(kid().face_at()).x - fight.on_screen(fight.chest_of(0)).x) / fight.screen_fx.screen_size().y
		check(off > 0.12, "%s: it stands beside our titan (%.2f of the picture's height)" % [shot, off])
	fight.camera.glide("wide", 0.35)
	var most: float = 0.0
	var before: Vector3 = kid().position
	for i: int in 60:
		await process_frame
		most = maxf(most, kid().position.distance_to(before))
		before = kid().position
	check(most < 0.35, "it hops back, no jump (%.2f m in a picture)" % most)
	check(kid().position.is_equal_approx(BattleScreen.TAMER_AT), "to its own place (%s)" % kid().position)


## The ball it sends out lies in its hand from the first picture, goes where the hand lets go, before its face, and only
## ever nearer to where it lands.
func the_ball_goes_from_the_hand() -> void:
	var spot := Vector3(1.6, 0.0, 0.85)
	for called: bool in [false, true]:
		for lands: float in [FightShows.OURS_LANDS, FightShows.NEXT_LANDS, FightShows.SWAP_LANDS - FightShows.CALL_BACK]:
			var one: FightTamer = FightTamer.make(Vector3.ZERO, Vector3(3.8, 0.0, -1.8) + spot)
			root.add_child(one)
			for i: int in 15:
				one.advance(1.0 / 30.0)
			var what: String = "landing after %.2f s%s: " % [lands, ", called back first" if called else ""]
			if called:
				one.call_back()
				check(ball_of(one).distance_to(one.hand()) < 0.01, what + "the ball is in the hand at once")
				for i: int in 10:
					one.advance(1.0 / 30.0)
			one.send_out(spot, lands)
			check(ball_of(one).distance_to(one.hand()) < 0.01, what + "in the hand from the first picture")
			var left: float = INF
			while one.get_node("HandBall").visible:
				var held: bool = one._ball_t + 1.0 / 30.0 < one._ball_waits
				one.advance(1.0 / 30.0)
				if held:
					check(ball_of(one).distance_to(one.hand()) < 0.01, what + "it stays in the hand")
				elif one.get_node("HandBall").visible:
					var to: float = Vector2(ball_of(one).x - spot.x, ball_of(one).z - spot.z).length()
					if left == INF:
						var before_face: float = (ball_of(one) - one.face_at()).dot(-one.global_basis.z)
						check(before_face > 0.15, what + "it goes before its face (%.2f m)" % before_face)
					check(to < left, what + "always nearer (%.2f m, before %.2f)" % [to, left])
					left = to
			one.queue_free()


## The middle of the ball of `one`, in the stage's space.
func ball_of(one: FightTamer) -> Vector3:
	return one.transform * ((one.get_node("HandBall") as Node3D).transform * Vector3(0.0, FightTamer.BALL * 0.45, 0.0))


## From one move to the next no picture shows another pose in between: a bone that jumps away and is back a picture later is
## a flash (Godot's own cross-fade let the rest pose through).
func no_move_begins_with_a_flash() -> void:
	var one: FightTamer = FightTamer.make(Vector3.ZERO, Vector3(4.0, 0.0, 0.0))
	root.add_child(one)
	for change: Array in [[FightTamer.READY, FightTamer.FLINCH], [FightTamer.READY, FightTamer.POINT], [FightTamer.READY, FightTamer.THROW],
			[FightTamer.AIM, FightTamer.PITCH], [FightTamer.WATCH, FightTamer.CAUGHT], [FightTamer.WATCH, FightTamer.BROKE],
			[FightTamer.READY, FightTamer.OH_NO], [FightTamer.POINT, FightTamer.FLINCH]]:
		for fps: float in [30.0, 60.0]:
			one.play(change[0], change[0])
			for i: int in roundi(fps * 0.5):
				one.advance(1.0 / fps)
			var before: Array[Quaternion] = turns_of(one)
			var now: Array[Quaternion] = before
			one.play(change[1])
			var worst: float = 0.0
			for i: int in roundi(fps * 0.2):
				one.advance(1.0 / fps)
				var next: Array[Quaternion] = turns_of(one)
				for k: int in next.size():
					worst = maxf(worst, rad_to_deg(before[k].angle_to(now[k]) + now[k].angle_to(next[k]) - before[k].angle_to(next[k])))
				before = now
				now = next
			print("fight flash %s > %s at %d: %.1f" % [change[0], change[1], fps, worst])
			check(worst < FLASH, "from %s to %s at %d pictures a second nothing flashes (%.1f degrees there and back)" % [change[0], change[1], fps, worst])
	one.queue_free()


func turns_of(one: FightTamer) -> Array[Quaternion]:
	var out: Array[Quaternion] = []
	for bone: String in ["spine", "chest", "upper_arm.L", "upper_arm.R", "forearm.L", "forearm.R", "thigh.L", "thigh.R"]:
		out.append(one.skeleton.get_bone_global_pose(one.skeleton.find_bone(bone)).basis.get_rotation_quaternion())
	return out


## The kid as the screen sees it: a box round its bones, a little wider for the body round them.
func box_of_kid() -> Rect2:
	var sk: Skeleton3D = kid().skeleton
	var out := Rect2(fight.on_screen(kid().position), Vector2.ZERO)
	for bone: int in sk.get_bone_count():
		out = out.expand(fight.on_screen(sk.global_transform * sk.get_bone_global_pose(bone).origin))
	return out.grow(out.size.y * 0.06)


func box_of(titan: TitanFigure) -> Rect2:
	var middle: Vector3 = titan.position + Vector3(0.0, titan.height * 0.5, 0.0)
	var top: Vector2 = fight.on_screen(titan.position + Vector3(0.0, titan.height, 0.0))
	var foot: Vector2 = fight.on_screen(titan.position)
	var tall: float = foot.y - top.y
	return Rect2(fight.on_screen(middle) - Vector2(tall * 0.42, tall * 0.5), Vector2(tall * 0.84, tall))


func it_hides_nothing(pair: Array, size: Vector2i) -> void:
	await open([pair[0]], pair[1], 30)
	await wait_frames(6)
	var what: String = "%s at %dx%d: " % [pair, size.x, size.y]
	var screen := Rect2(Vector2.ZERO, fight.screen_fx.screen_size())
	var box: Rect2 = box_of_kid()
	var face: Vector2 = fight.on_screen(kid().face_at())
	check(screen.has_point(face) and screen.grow(-4.0).has_point(box.get_center()), what + "the kid is in the picture (%s)" % box)
	check(not box.intersects(box_of(fight.foe_figure)), what + "it does not hide the foe")
	check(BattleScreen.TAMER_AT.z < BattleScreen.MINE_AT.z, what + "it stands behind our titan")
	for plate: Control in fight.hud.plates:
		check(not plate.get_global_rect().has_point(face), what + "no plate lies over its face (%s, %s)" % [face, plate.get_global_rect()])
	for foot: String in ["foot.L", "foot.R"]:
		var sk: Skeleton3D = kid().skeleton
		var ankle: Vector3 = sk.global_transform * sk.get_bone_global_pose(sk.find_bone(foot)).origin
		check(absf(ankle.y - 0.1) < ON_GROUND, what + "%s stands on the ground (ankle at %.3f m)" % [foot, ankle.y])


## The town's hour is written on the walking tamer's looks (DayCycle), which are one for all of the same model: the fight has its own.
func it_has_the_fights_light() -> void:
	var shared: Dictionary = {}
	var walker: Node3D = (load(FightTamer.MODEL) as PackedScene).instantiate() as Node3D
	LookToon.apply(walker)
	for mesh: MeshInstance3D in walker.find_children("*", "MeshInstance3D", true, false):
		for i: int in mesh.get_surface_override_material_count():
			shared[mesh.get_surface_override_material(i)] = true
	var found: int = 0
	for mesh: MeshInstance3D in kid().skeleton.find_children("*", "MeshInstance3D", true, false):
		for i: int in mesh.get_surface_override_material_count():
			var look := mesh.get_surface_override_material(i) as ShaderMaterial
			if look != null and look.shader.resource_path in DayCycle.BACK_SHADERS:
				found += 1
				check(not shared.has(look), "%s has a look of its own in the fight" % mesh.name)
				check(look.get_shader_parameter(&"shade_light") == Vector3.ONE, "and stands in daylight (%s)" % look.get_shader_parameter(&"shade_light"))
	check(found > 0, "the kid's skin and clothes are toon shaded (%d)" % found)
	walker.free()
