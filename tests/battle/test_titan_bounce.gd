extends "res://tests/battle/test_dodge_counter.gd"
## Every titan crouches, springs and lands as its weight has it (TitanBounce): a soft one gives a lot, one of stone hardly, and
## none of it moves the moment a blow lands, takes a foot through the ground, jerks, or stays behind when it is over.

const FRAME: float = 1.0 / 60.0
## The most a body's height may change from one frame to the next (a share of it): a landing from a leap is the fastest there is.
const JERK: float = 0.115
## Krakashell's own strike sweeps the tips of its tentacles this deep through the grass (m).
const SWEEPS: Dictionary[String, float] = {"krakashell": 0.11}


func run() -> void:
	titans = GameTitans.of(root)
	blows_land_when_they_did()
	the_curves_are_smooth()
	stone_gives_less_than_fur()
	await every_titan_strikes_and_lands("strike")
	await every_titan_strikes_and_lands("entry")
	await every_titan_strikes_and_lands("drop")
	await every_titan_strikes_and_lands("hit")
	await every_evolution_shoots_up_and_settles()
	await a_wild_one_lands_on_its_feet()


## Players read these moments: a change here is a change to the game, not to how it looks.
func blows_land_when_they_did() -> void:
	check(is_equal_approx(FightFx.DASH_TIME, 0.28) and is_equal_approx(FightFx.MOVE_TIME, 0.30), "a strike and a shot keep their time")
	check(is_equal_approx(TitanClips.HIT, 0.32) and is_equal_approx(TitanClips.CLEAR, 0.15), "and so do a counter and a dodge")


func the_curves_are_smooth() -> void:
	for curve: Callable in [TitanBounce.landing, TitanBounce.overshoot]:
		check(curve.call(0.0) == 0.0 and curve.call(1.0) == 0.0, "nothing is left of it when it is over")
		var most: float = 0.0
		var high: float = 0.0
		var low: float = 0.0
		for i: int in 200:
			var now: float = curve.call(i / 200.0)
			most = maxf(most, absf(curve.call((i + 1) / 200.0) - now))
			high = maxf(high, now)
			low = minf(low, now)
		check(most < 0.12, "it never jumps (%.3f)" % most)
		check(high > 0.9 and high < 1.1 and low < -0.15 and low > -0.7, "it goes all the way, past its rest and back (%.2f, %.2f)" % [high, low])
	var round: Vector3 = TitanBounce.size(0.2)
	check(is_equal_approx(round.x * round.y * round.z, 1.0), "a body pressed flat keeps its size (%s)" % round)


func stone_gives_less_than_fur() -> void:
	for species: GameTitans.Titan in titans.all() + titans.fusions():
		var gives: float = TitanBounce.of(species.id, species.stage)
		check(gives >= 0.2 and gives <= 1.25, "%s has a weight (%.2f)" % [species.id, gives])
	for id: String in TitanBounce.HARD_ONES + TitanBounce.JELLIES:
		check(titans.get_titan(id) != null, "%s is a titan" % id)
	check(gives_of("cinderpup") > gives_of("blazehound") and gives_of("blazehound") > gives_of("emberclaw"), "a puppy gives more than it does grown")
	check(gives_of("pebblump") < gives_of("mossling") * 0.5 and gives_of("bubbo") > gives_of("cinderpup"), "a pebble less than a sprite, a bubble most")
	var dark: TitanFigure = TitanFigure.make(titans.dark_of("boulderback"), 1.75)
	check(is_equal_approx(dark.bounce, gives_of("boulderback")), "a dark one weighs what its kind does")
	dark.free()


func gives_of(id: String) -> float:
	return TitanBounce.of(id, titans.get_titan(id).stage)


## The fight's own clock, step by step, over the drawn titan: its lowest point, how fast its height changes, when the blow lands.
func every_titan_strikes_and_lands(what: String) -> void:
	var stage := Node3D.new()
	root.add_child(stage)
	var fx := FightFx.new()
	stage.add_child(fx)
	var pressed: Dictionary[String, float] = {}
	for species: GameTitans.Titan in titans.all() + titans.fusions():
		var id: String = species.id
		if not TitanModel.has_model(id):
			continue
		var figure: TitanFigure = TitanFigure.make(species, BattleScreen.tall_of(species))
		figure.stand_on_ground(true)
		stage.add_child(figure)
		figure.set_process(false)
		figure._next_fidget = INF
		if OS.get_cmdline_user_args().has("--stiff"):  # to look at: its own moves alone
			figure.bounce = 0.0
			figure._fold_most = 0.0
		var player: AnimationPlayer = figure.model.animation_player()
		player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		var skeleton: Skeleton3D = figure._skeleton
		var skin: Array = skin_of(figure, skeleton)
		var low: Array[float] = [INF]
		var look: Array[bool] = [false]
		var root: Array[float] = [0.0]
		skeleton.skeleton_updated.connect(func() -> void:
			if look[0]:
				low[0] = lowest(skeleton, skin)
				root[0] = (skeleton.global_transform * skeleton.get_bone_global_pose(0)).origin.y)
		await wait_frames(2)
		var rest: Transform3D = figure.model.transform
		var hit_at: Array[int] = [-1]
		var least: float = INF
		var least_at: int = 0
		var jerk: float = 0.0
		var jerk_at: int = 0
		var flat: float = 1.0
		var was: float = -1.0
		var frames: int = 66
		var hips: float = 0.0
		var hips_were: float = 0.0
		match what:
			"strike":
				figure.act("attack")
				fx.dash(figure, Vector3(0.0, 0.0, 3.0), func() -> void: hit_at[0] = 0)
			"hit":  # it braces as the other one comes, and is hit
				figure.brace()
				frames = 75
			"entry":
				fx.pop_in(figure)
				frames = 48
			"drop":
				fx.drop_in(figure, 9.0, 0.45)
		for n: int in frames:
			if what == "hit" and n == 17:
				figure.act("hit")
				fx.flinch(figure, Vector3.BACK)
			fx.advance(FRAME)
			player.advance(FRAME)
			figure._live(FRAME)
			if hit_at[0] == 0:
				hit_at[0] = n + 1
				check(figure.position.distance_to(Vector3(0.0, 0.0, 1.86)) < 0.01, "%s stands before the other one as its blow lands (%s)" % [id, figure.position])
			var tall: float = figure.model.transform.basis.y.length() / rest.basis.y.length() * figure.body.transform.basis.y.length() / figure._body_rest.basis.y.length()
			if was > 0.0 and (what != "entry" or n > 16) and absf(tall - was) > jerk:
				jerk = absf(tall - was)
				jerk_at = n
			was = tall
			flat = minf(flat, tall if what != "entry" or n > 18 else 1.0)
			look[0] = (n % 3 == 0 or what == "hit") and (what != "entry" or n > 6)
			await process_frame
			if what == "hit" and n > 14 and n < 30:
				hips = maxf(hips, absf(root[0] - hips_were))
			hips_were = root[0]
			if look[0] and low[0] < least:
				least = low[0]
				least_at = n
		if what == "strike":
			check(hit_at[0] == ceili(FightFx.DASH_TIME / FRAME), "%s's blow lands on time (frame %d)" % [id, hit_at[0]])
		pressed[id] = 1.0 - flat
		if what == "hit":
			check(hips < 0.12, "%s: a hit does not throw its hips about in one frame (%.3f m)" % [id, hips])
			if OS.get_cmdline_user_args().has("--tell"): print("hips %s %.3f" % [id, hips])
		check(what == "hit" or least > -SWEEPS.get(id, TOE), "%s: no foot goes through the ground in its %s (%.3f m at %d)" % [id, what, least, least_at])
		check(jerk < JERK, "%s: its %s does not jerk (%.3f at %d)" % [id, what, jerk, jerk_at])
		check(absf(figure.press) < 0.001 and absf(figure.landed) < 0.001 and is_zero_approx(figure.sprung), "%s: nothing of its %s stays (%.3f, %.3f, %.3f)" % [id, what, figure.press, figure.landed, figure.sprung])
		check(figure.model.transform.is_equal_approx(rest) and figure.position.length() < 0.001, "%s stands as it did after its %s" % [id, what])
		if OS.get_cmdline_user_args().has("--tell"):
			print("%s %s: gives %.2f, pressed %.3f, lowest %.3f, jerk %.3f at %d" % [what, id, figure.bounce, pressed[id], least, jerk, jerk_at])
		figure.free()
	if what == "hit":
		stage.queue_free()
		await process_frame
		return
	check(pressed["cinderpup"] > 0.09 and pressed["bubbo"] > pressed["blazehound"], "%s: a soft one is seen to give (%.3f, %.3f)" % [what, pressed["cinderpup"], pressed["bubbo"]])
	check(pressed["rooktan"] < 0.05 and pressed["boulderback"] < 0.07, "%s: one of stone hardly does (%.3f, %.3f)" % [what, pressed["rooktan"], pressed["boulderback"]])
	stage.queue_free()
	await process_frame


func every_evolution_shoots_up_and_settles() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	for species: GameTitans.Titan in titans.all():
		if species.evolves_to.is_empty():
			continue
		var fighter: Fighter = Fighter.make(titans, species.id, 9)
		var scene: GrowthScene = GrowthScene.make({"fighter": fighter, "from": species.id, "to": species.evolves_to, "from_level": 9, "level": 10}, titans, Vector3.ZERO, camera)
		root.add_child(scene)
		var rest: float = scene.new_figure.model.get_meta(&"fx_scale", scene.new_figure.model.scale).y
		var tallest: float = 0.0
		var lowest_after: float = 2.0
		var was: float = -1.0
		var jerk: float = 0.0
		var t: float = GrowthScene.FLASH_AT + 0.001
		while t < GrowthScene.REVEAL_TO + 0.4:
			scene.pose(t)
			var tall: float = scene.new_figure.model.scale.y / rest
			if was > 0.0:
				jerk = maxf(jerk, absf(tall - was))
			was = tall
			tallest = maxf(tallest, tall)
			if t > GrowthScene.FLASH_AT + 0.3:
				lowest_after = minf(lowest_after, tall)
			t += FRAME
		check(tallest > 1.05 and tallest < 1.38, "%s: %s comes out of the light too tall (%.2f)" % [species.id, species.evolves_to, tallest])
		check(lowest_after < 0.99 and lowest_after > 0.84, "and sinks back a little (%.2f)" % lowest_after)
		check(jerk < 0.10, "without a jerk (%.3f)" % jerk)
		check(scene.new_figure.model.scale.is_equal_approx(Vector3.ONE * rest), "and stands at its own size (%s)" % (scene.new_figure.model.scale / rest))
		if OS.get_cmdline_user_args().has("--tell"):
			print("evolve %s: tallest %.2f, lowest %.2f, jerk %.3f" % [species.evolves_to, tallest, lowest_after, jerk])
		scene.end()
		scene.free()
	camera.free()


## A titan that does not live as a fighter (a wild one) is pressed round its feet, and gives its shape back.
func a_wild_one_lands_on_its_feet() -> void:
	var figure: TitanFigure = TitanFigure.make(titans.get_titan("cinderpup"), 1.0)
	root.add_child(figure)
	figure.stand_on_ground(false)
	var stands: Transform3D = figure.model.transform
	var patch: Transform3D = figure.contact.transform
	figure.squash(1.0)
	check(figure.model.scale.y < stands.basis.y.length() * 0.85 and figure.model.scale.x > stands.basis.x.length() * 1.05, "it lands flat and wide (%s)" % figure.model.scale)
	check(figure.contact.transform.is_equal_approx(patch), "over the same dark patch")
	figure.squash(0.0)
	check(figure.model.transform.is_equal_approx(stands), "and stands as it did")
	figure.free()
	await process_frame
