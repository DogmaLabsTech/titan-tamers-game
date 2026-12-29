extends GameTest
## Dodging, countering and chains: the rules (Battle, BattleRules), the ring and its presses on the screen
## (FightDuel) by controller, key and tap, and that every titan has a dodge and a counter of its own that moves its
## body and brings it home (TitanMoves, TitanClips).

var titans: GameTitans
var fight: BattleScreen


func run() -> void:
	titans = GameTitans.of(root)
	the_windows_are_tighter_than_they_were()
	one_good_press()
	pressing_over_and_over_costs()
	a_chain_goes_on_until_one_misses()
	a_chain_gets_harder_and_always_ends()
	who_answers()
	await every_titan_moves_and_comes_home()
	await no_titan_sinks_into_the_ground()
	await a_masher_trips()
	await a_double_tap_is_one_press()
	await one_early_press_can_still_dodge()
	await a_press_in_the_blue_never_trips()
	await a_counter_strikes_back()
	await a_chain_on_the_screen()
	await one_move_flows_into_the_next()
	await a_hit_lands_as_the_ring_ends()
	await a_fight_leaves_nothing_behind()


func party(ids: Array = ["cinderpup"], level: int = 9) -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = titans
	for id: String in ids:
		p.fighters.append(Fighter.make(titans, id, level))
	return p


## A fight in which the foe's plain attack is on its way.
func attacked(foe: String = "blazehound", level: int = 9) -> Battle:
	var b: Battle = Battle.start(party(), [Fighter.make(titans, foe, level)] as Array[Fighter], false, 4)
	attack(b)
	return b


func attack(b: Battle) -> void:
	b.phase = Battle.Phase.ENEMY
	b._attack_us(b.moves_of(b.foe())[1])


func said(b: Battle, words: String) -> int:
	return b.news.filter(func(line: Array) -> bool: return (line[0] as String).contains(words)).size()


# --- the rules ----------------------------------------------------------------------------------

func the_windows_are_tighter_than_they_were() -> void:
	check(BattleRules.DODGE_OK < 0.5 and BattleRules.DODGE_COUNTER < 0.16, "a dodge and a counter take good timing")
	check(BattleRules.DODGE_OK >= 0.3 and BattleRules.DODGE_COUNTER >= 0.12, "and a child can still hit them")


func one_good_press() -> void:
	var b: Battle = attacked()
	b.dodge(BattleRules.DODGE_OK - 0.01)
	check(b.mine().hurt == 0 and said(b, "Dodged!") == 1 and b.phase == Battle.Phase.CHOOSE, "in the blue: dodged")
	b = attacked()
	b.foe_answers = 0.0
	b.dodge(BattleRules.DODGE_COUNTER - 0.01)
	check(b.mine().hurt == 0 and b.foe().hurt > 0 and b.fired_up and b.last_chain == 1, "in the gold: countered, and fired up")
	b = attacked()
	b.dodge(BattleRules.DODGE_OK + 0.05)
	check(said(b, "Close!") == 1 and b.mine().hurt > 0, "just too early: Close!, half the hit")


func pressing_over_and_over_costs() -> void:
	var plain: Battle = attacked()
	plain.dodge(-1.0)
	var once: Battle = attacked()
	check(not once.stumble() and not once.tripped() and once.counter_window() == 0.0, "one early press: ours stumbles, the gold band is gone")
	once.dodge(0.05)
	check(said(once, "Dodged!") == 1 and said(once, "COUNTER!") == 0, "it can still dodge, not counter")
	var mashed: Battle = attacked()
	mashed.fired_up = true
	mashed.stumble()
	check(mashed.stumble() and mashed.tripped(), "a second one trips it")
	check(not mashed.fired_up and said(mashed, "fire goes out") == 1, "and its fire goes out")
	mashed.dodge(0.05)
	check(said(mashed, "Close!") == 0 and mashed.mine().hurt > plain.mine().hurt, "then no press saves it, and the hit is harder than with no press at all (%d, %d)" % [mashed.mine().hurt, plain.mine().hurt])
	check(mashed.stumbles == 0, "the next attack starts fresh")


func a_chain_goes_on_until_one_misses() -> void:
	var b: Battle = attacked()
	b.foe_answers = 99.0
	b.dodge(0.05)
	check(b.phase == Battle.Phase.DODGE and b.chain == 2 and said(b, "COUNTER!") == 2, "the foe answers ours with a counter of its own")
	check(b.mine().hurt == 0 and b.foe().hurt == 0, "nobody is hit yet")
	b.dodge(0.05)
	check(b.chain == 4 and b.phase == Battle.Phase.DODGE, "and again")
	# The foe misses.
	b.foe_answers = 0.0
	b.dodge(0.05)
	check(b.phase == Battle.Phase.CHOOSE and b.last_chain == 5 and b.chain == 0 and b.foe().hurt > 0 and b.mine().hurt == 0, "the foe misses: it is hit")
	var one: Battle = attacked()
	one.foe_answers = 0.0
	one.dodge(0.05)
	check(b.foe().hurt > one.foe().hurt, "harder than by one counter (%d, %d)" % [b.foe().hurt, one.foe().hurt])
	# We miss.
	b = attacked()
	b.foe_answers = 99.0
	b.dodge(0.05)
	b.dodge(-1.0)
	var plain: Battle = attacked()
	plain.dodge(-1.0)
	check(b.mine().hurt > 0 and b.foe().hurt == 0 and b.phase == Battle.Phase.CHOOSE, "we miss: ours is hit")
	check(b.mine().hurt <= plain.mine().hurt, "never harder than by the attack itself (%d, %d)" % [b.mine().hurt, plain.mine().hurt])
	# We get out.
	b = attacked()
	b.foe_answers = 99.0
	b.dodge(0.05)
	b.dodge(b.dodge_window() - 0.01)
	check(b.mine().hurt == 0 and b.foe().hurt == 0 and b.phase == Battle.Phase.CHOOSE and not b.fired_up, "a dodge ends a chain with nobody hit")


func a_chain_gets_harder_and_always_ends() -> void:
	for n: int in 6:
		check(BattleRules.ring_time(n + 1) <= BattleRules.ring_time(n) and BattleRules.counter_window(n + 1) <= BattleRules.counter_window(n) \
				and BattleRules.dodge_window(n + 1) <= BattleRules.dodge_window(n), "round %d is no easier than the one before" % (n + 1))
		check(BattleRules.answer_chance(BattleRules.Wits.LEADER, n + 1, false) < BattleRules.answer_chance(BattleRules.Wits.LEADER, n, false), "and the foe answers less often")
	check(BattleRules.ring_time(3) < BattleRules.ring_time(0) * 0.65, "a few rounds in it is much faster")
	check(BattleRules.ring_time(50) - BattleRules.dodge_window(50) > BattleRules.DODGE_DEAF, "there is always time to see it")
	var longest: int = 0
	var sum: int = 0
	for seed_value: int in 200:
		var b: Battle = attacked("blazehound", 30)
		b.gym = true  # a leader's wits
		b.rng.seed = seed_value
		var rounds: int = 0
		while b.phase == Battle.Phase.DODGE and rounds < 100:
			b.dodge(0.05)
			rounds += 1
		longest = maxi(longest, rounds)
		sum += rounds
	check(longest < 30, "a player who never misses beats a leader in the end (%d rounds at most, %.1f on average)" % [longest, sum / 200.0])
	check(sum / 200.0 > 1.8, "after a real exchange")


func who_answers() -> void:
	var often: Array[float] = []
	for wits: int in 3:
		often.append(BattleRules.answer_chance(wits as BattleRules.Wits, 0, false))
	check(often[0] < often[1] and often[1] < often[2] and often[2] < 1.0, "a leader answers more often than a trainer, a trainer than a wild titan (%s)" % [often])
	check(BattleRules.answer_chance(BattleRules.Wits.WILD, 0, true) < often[0], "a tired one less")


# --- the titans' moves ----------------------------------------------------------------------------

func every_titan_moves_and_comes_home() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var evades: Dictionary[String, int] = {}
	for species: GameTitans.Titan in titans.all() + titans.fusions():
		var id: String = species.id
		if not TitanModel.has_model(id):
			continue
		var figure: TitanFigure = TitanFigure.make(species, BattleScreen.tall_of(species))
		figure.stand_on_ground(true)
		stage.add_child(figure)
		await process_frame
		var moves: TitanMoves = TitanMoves.of(figure)
		check(moves != null, "%s has moves" % id)
		if moves == null:
			continue
		evades[moves.evade] = evades.get(moves.evade, 0) + 1
		var rest: Transform3D = figure.model.transform
		for clip: String in [moves.evade, moves.strike, "stumble", moves.trip]:
			var strikes: bool = clip in TitanClips.STRIKES
			var turn: int = moves.take(Vector3.ZERO, Vector3.BACK, 2.0)
			var least: float = 0.0
			var turned: float = 0.0
			var length: float = TitanClips.length(clip)
			var t: float = 0.0
			while t < length:
				moves.step(turn, clip, t, 1.0, 1.0, strikes)
				least = minf(least, figure.position.y)
				turned = maxf(turned, figure.model.transform.basis.orthonormalized().get_rotation_quaternion().angle_to(rest.basis.get_rotation_quaternion()))
				if is_equal_approx(t, 0.0):
					await process_frame
				t += 0.02
			check(least > -0.001 and figure.position.is_finite(), "%s's %s stays over the ground" % [id, clip])
			check(turned > 0.12, "%s's %s turns its body (%.2f)" % [id, clip, turned])
			if clip == moves.evade:
				moves.step(turn, clip, TitanClips.CLEAR, 1.0, 1.0)
				check(absf(figure.position.x) > 0.4, "%s is out of the way in time (%.2f m)" % [id, figure.position.x])
			if strikes:
				moves.step(turn, clip, TitanClips.HIT, 1.0, 1.0, true)
				check(figure.position.z > 1.7, "%s gets to the other one (%.2f m of 2)" % [id, figure.position.z])
			moves.finish(turn)
			check(figure.position == Vector3.ZERO and figure.model.transform.is_equal_approx(rest), "%s stands as it was after its %s" % [id, clip])
			check(not moves.active, "and costs nothing while it waits")
		figure.free()
	check(evades.size() >= 6, "bodies of different kinds dodge their own way (%s)" % [evades])
	stage.queue_free()


## How far (m) the drawn skin of a titan may go under the ground it stands on: a toe in the grass.
const TOE: float = 0.07


## No move takes any part of a titan under the ground, whatever its body: a tripped one lies on it.
func no_titan_sinks_into_the_ground() -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	for species: GameTitans.Titan in titans.all() + titans.fusions():
		if not TitanModel.has_model(species.id):
			continue
		var figure: TitanFigure = TitanFigure.make(species, BattleScreen.tall_of(species))
		figure.stand_on_ground(true)
		stage.add_child(figure)
		var moves: TitanMoves = TitanMoves.of(figure)
		var skeleton: Skeleton3D = moves.get_skeleton()
		var skin: Array = skin_of(figure, skeleton)
		var low: Array[float] = [INF]
		skeleton.skeleton_updated.connect(func() -> void: low[0] = lowest(skeleton, skin))
		await wait_frames(3)
		var stands: float = minf(low[0], 0.0)
		for clip: String in [moves.evade, moves.strike, "stumble", moves.trip]:
			var turn: int = moves.take(Vector3.ZERO, Vector3.BACK, 2.0)
			var least: float = INF
			var when: float = 0.0
			for n: int in 13:
				var t: float = TitanClips.length(clip) * n / 12.0
				moves.step(turn, clip, t, 1.0, 1.0, clip in TitanClips.STRIKES)
				await process_frame
				if low[0] < least:
					least = low[0]
					when = t
				if clip == moves.trip and moves.evade != "whirl" and absf(t - TitanClips.TRIP_HOLD) < 0.05:
					check(low[0] < TOE, "%s lies on the ground, not over it (%.2f m)" % [species.id, low[0]])
			moves.finish(turn)
			check(least > stands - TOE, "%s stays on top of the ground in its %s (%.2f m at %.2f s)" % [species.id, clip, least, when])
		figure.free()
	stage.queue_free()


## Every eighth point of a titan's skin, by the bone that moves it most: bone -> its points as that bone sees them.
func skin_of(figure: TitanFigure, skeleton: Skeleton3D) -> Array:
	var out: Array = []
	out.resize(skeleton.get_bone_count())
	for mesh: MeshInstance3D in figure.model.find_children("*", "MeshInstance3D", true, false):
		if mesh.skin == null:
			continue
		for s: int in mesh.mesh.get_surface_count():
			var arrays: Array = mesh.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = bones.size() / points.size()
			for i: int in range(0, points.size(), 8):
				var most: int = 0
				for k: int in per:
					if weights[i * per + k] > weights[i * per + most]:
						most = k
				var bind: int = bones[i * per + most]
				var bone: int = mesh.skin.get_bind_bone(bind)
				if bone < 0:
					bone = skeleton.find_bone(mesh.skin.get_bind_name(bind))
				if out[bone] == null:
					out[bone] = PackedVector3Array()
				out[bone].append(mesh.skin.get_bind_pose(bind) * points[i])
	return out


func lowest(skeleton: Skeleton3D, skin: Array) -> float:
	var low: float = INF
	for bone: int in skin.size():
		if skin[bone] != null:
			for point: Vector3 in (skeleton.global_transform * skeleton.get_bone_global_pose(bone)) * (skin[bone] as PackedVector3Array):
				low = minf(low, point.y)
	return low


# --- on the screen ----------------------------------------------------------------------------------

## A fight on the screen with the foe's ring closing.
func into_the_ring(answers: float = 0.0) -> void:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	var b: Battle = Battle.start(party(), [Fighter.make(titans, "blazehound", 9)] as Array[Fighter], false, 4)
	b.foe_answers = answers
	fight = BattleScreen.new()
	root.add_child(fight)
	fight.begin(b, "Test")
	await wait_frames(3)
	attack(b)
	fight._after_action()


func until(left: float) -> void:
	for i: int in 2000:
		if fight.battle.phase != Battle.Phase.DODGE or fight.battle.ring_time() - fight.dodge_time <= left:
			return
		await process_frame


func resolved() -> void:
	for i: int in 2000:
		if fight.battle.phase != Battle.Phase.DODGE:
			return
		await process_frame


func still() -> void:
	for i: int in 3000:
		if not fight.fx.acting():
			return
		await process_frame


func a_masher_trips() -> void:
	await into_the_ring()
	var tick: int = 0
	while fight.battle.phase == Battle.Phase.DODGE and tick < 3000:
		if tick % 8 == 0:
			await press_button(JOY_BUTTON_A)
		await process_frame
		tick += 1
	check(fight.message.text.contains("trips") or said_line("trips"), "a masher's titan trips (%s)" % fight.message.text)
	check(fight.battle.mine().hurt > 0, "and is hit")
	await still()
	check(fight.mine_figure.position.distance_to(fight.spot_of(0)) < 0.01, "it is back on its feet at home")
	check(not fight.fx.is_dizzy(fight.mine_figure), "with no stars left")


func said_line(words: String) -> bool:
	return fight._lines.any(func(line: String) -> bool: return line.contains(words))


func a_double_tap_is_one_press() -> void:
	await into_the_ring()
	await until(1.1)
	fight.press_dodge()
	fight.press_dodge()
	check(fight.battle.stumbles == 1, "the second half of a double tap is no second press")
	await into_the_ring()
	fight.press_dodge()
	check(fight.battle.stumbles == 0, "nor is a press still meant for what came before")


func one_early_press_can_still_dodge() -> void:
	await into_the_ring()
	await until(1.1)
	await press_key(KEY_SPACE)
	check(fight.battle.stumbles == 1 and fight.duel.state == "stumble", "too early: it stumbles")
	check(float(fight.screen_fx.dodge.get("counter", -1.0)) == 0.0 or fight.battle.counter_window() == 0.0, "the gold band goes")
	await until(0.25)
	await press_key(KEY_SPACE)
	await resolved()
	check(fight.battle.mine().hurt == 0, "and dodges after all")


## The ring says "only blue" to one that stumbled: a press in the blue is what it asks for, however soon after.
func a_press_in_the_blue_never_trips() -> void:
	await into_the_ring()
	await until(BattleRules.DODGE_EARLY + 0.03)
	fight.press_dodge()
	check(fight.duel.state == "stumble", "just before it counts: it stumbles (%s)" % fight.duel.state)
	await until(fight.battle.dodge_window() - 0.05)
	fight.press_dodge()
	check(fight.duel.state == "dodge" and not fight.battle.tripped(), "a press in the blue dodges though it still stumbles (%s)" % fight.duel.state)
	await resolved()
	check(fight.battle.mine().hurt == 0, "and nothing hits it")
	await into_the_ring()
	await until(1.0)
	fight.press_dodge()
	await until(0.7)
	fight.press_dodge()
	check(fight.battle.tripped(), "a second press before the blue still trips it")


func a_counter_strikes_back() -> void:
	await into_the_ring()
	await until(0.10)
	var foe: int = fight.battle.foe().hp()
	fight._on_overlay_input(a_tap())
	check(fight.duel.state == "counter", "a tap in the gold counters (%s)" % fight.duel.state)
	await resolved()
	var near: float = INF
	for i: int in 600:
		near = minf(near, fight.mine_figure.position.distance_to(fight.spot_of(1)))
		if not fight.fx.acting():
			break
		await process_frame
	check(fight.battle.foe().hp() < foe and fight.battle.mine().hurt == 0, "it hits back")
	check(near < 2.0, "our titan goes for the foe (%.2f m)" % near)
	check(fight.mine_figure.position.distance_to(fight.spot_of(0)) < 0.01 and fight.foe_figure.position.distance_to(fight.spot_of(1)) < 0.01, "and both stand at home after")


func a_tap() -> InputEventMouseButton:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.pressed = true
	return event


func a_chain_on_the_screen() -> void:
	await into_the_ring(99.0)
	var rings: Array[float] = []
	for n: int in 3:
		rings.append(fight.battle.ring_time())
		await until(fight.battle.counter_window() * 0.6)
		fight.press_dodge()
		check(fight.duel.state == "counter", "round %d: in time (%s)" % [n, fight.duel.state])
		var chain: int = fight.battle.chain
		for i: int in 600:
			if fight.battle.chain != chain or fight.battle.phase != Battle.Phase.DODGE:
				break
			await process_frame
	check(fight.battle.chain == 6 and fight.battle.phase == Battle.Phase.DODGE, "six counters in a row, and it goes on (%d)" % fight.battle.chain)
	check(rings[2] < rings[1] and rings[1] < rings[0], "each ring faster than the last (%s)" % [rings])
	check(fight.battle.mine().hurt == 0 and fight.battle.foe().hurt == 0, "nobody hit so far")
	await resolved()
	check(fight.battle.mine().hurt > 0, "no press: the chain breaks on us")
	await still()
	check(fight.mine_figure.position.distance_to(fight.spot_of(0)) < 0.01 and fight.foe_figure.position.distance_to(fight.spot_of(1)) < 0.01, "both home")
	for i: int in 1500:
		if fight.buttons.visible:
			break
		await process_frame
	check(fight.buttons.visible, "and it is our turn")


## A titan called away from one move by the next goes on from where it is: it never jumps across the ground.
func one_move_flows_into_the_next() -> void:
	await into_the_ring(99.0)
	fight.time_scale = 0.3
	await until(0.08)
	fight.press_dodge()
	var was: Array[Vector3] = [fight.mine_figure.position, fight.foe_figure.position]
	var most: float = 0.0
	while fight.battle.phase == Battle.Phase.DODGE:
		await process_frame
		for side: int in 2:
			var now: Vector3 = fight.figure_of(side).position
			most = maxf(most, now.distance_to(was[side]))
			was[side] = now
	check(most < 0.9, "from the dodge to the strike to the next ring in one flow (%.2f m in a frame at most)" % most)


func a_hit_lands_as_the_ring_ends() -> void:
	await into_the_ring()
	await until(0.05)
	var foe_near: float = fight.foe_figure.position.distance_to(fight.spot_of(0))
	check(foe_near < 2.2, "the foe is at ours as the ring ends (%.2f m)" % foe_near)
	await resolved()
	await wait_frames(2)
	check(fight.fx.get_children().any(func(n: Node) -> bool: return n is Label3D), "the number rises at once")
	fight.queue_free()
	fight = null
	await wait_frames(2)


## A fight that is over leaves none of its objects in memory, however much was pressed in it.
func a_fight_leaves_nothing_behind() -> void:
	var left: Array[int] = []
	for n: int in 4:
		await into_the_ring(99.0)
		await until(0.08)
		fight.press_dodge()
		await resolved_or_round(2)
		await until(1.0)
		fight.press_dodge()
		await until(0.6)
		fight.press_dodge()
		await resolved()
		await still()
		fight.battle.party.save.free()  # the made-up save is this test's own
		fight.queue_free()
		fight = null
		await wait_frames(4)
		left.append(int(Performance.get_monitor(Performance.OBJECT_COUNT)))
	# The first ones also fill what the game keeps (textures, looks).
	check(left[3] - left[2] <= 0 and left[2] - left[1] <= 0, "no fight leaves objects behind (%s)" % [left])


func resolved_or_round(chain: int) -> void:
	for i: int in 2000:
		if fight.battle.phase != Battle.Phase.DODGE or fight.battle.chain >= chain:
			return
		await process_frame
