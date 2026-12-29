extends GameTest
## What the battle effects are made of (FxKit) and how a hit behaves (FightFx): every type has its own
## paint, cards and Blender pieces; each type's move flies, lands once and leaves nothing behind; a
## hit holds the picture for a moment; no more lights than an iPad can take; the light on a titan
## comes off again; an evolution swaps the shapes inside the light and gives the camera back; the camera
## leans in on a hit and comes back; a flash is gentle, and words are not cut off by the screen.

const TYPES: Array[String] = ["fire", "water", "nature", "storm", "cosmic", ""]
const PIECES: Array[String] = ["leaf", "petal", "rock_a", "rock_b", "rock_c", "star", "crown", "droplet", "shard", "vine_leafpair"]

var fx: FightFx


func run() -> void:
	the_kit_has_everything()
	a_colour_finds_its_paint()
	await each_move_lands_once_and_clears_up()
	await a_hit_holds_the_picture()
	await a_cosmic_hit_touches_first()
	await a_guard_holds_and_bursts()
	await the_lights_stay_few()
	await the_shine_comes_off()
	await a_worn_out_titan_goes_from_its_own_place()
	await a_ball_moment_finds_its_titan()
	await an_evolution_gives_everything_back()
	await the_camera_leans_in_and_comes_back()
	await one_lean_goes_on_from_another()
	await a_dodge_stays_in_the_picture()
	await a_flash_is_gentle_and_words_stay_on_the_screen()
	await rising_words_all_go_when_hushed()
	a_pulse_is_slow_and_soft()
	await a_dark_and_a_fused_titan_bring_their_own_light()
	await the_ball_carries_its_light()


func same(got: Variant, want: Variant, what: String) -> void:
	check(got == want, "%s (%s, not %s)" % [what, got, want])


func stage() -> void:
	fx = FightFx.new()
	root.add_child(fx)
	fx.advance(1.0)
	await process_frame


func the_kit_has_everything() -> void:
	for piece: String in PIECES:
		var mesh: Mesh = FxKit.shape(piece)
		check(mesh != null and mesh.get_faces().size() > 0, "the Blender piece %s is there" % piece)
	for look: String in ["fx_card", "fx_flow", "fx_ground", "fx_shape", "fx_vine", "fx_shine", "fx_bolt", "fx_rays"]:
		check(FxKit.shader(look) != null, "the shader %s loads" % look)
	for type: String in TYPES:
		check(FxKit.PAINT.has(type) and FxKit.paint(type).size() == 3, "'%s' has three paints" % type)


func a_colour_finds_its_paint() -> void:
	for type: String in FightScreenFx.TYPE_COLOURS:
		same(FxKit.kind_of(FightScreenFx.TYPE_COLOURS[type]), type, "a type's own colour finds its paint")
	same(FxKit.kind_of(Color("e0401a")), "fire", "a red finds fire's paint")
	same(FxKit.kind_of(Color("8a4af0")), "cosmic", "a purple finds the night's paint")


func each_move_lands_once_and_clears_up() -> void:
	for type: String in TYPES:
		await stage()
		var landed: Array[int] = [0]
		fx.move(type, Vector3(-2.0, 0.8, 0.0), Vector3(2.0, 0.8, 0.0), FightFx.MOVE_TIME, func() -> void:
			landed[0] += 1
			fx.impact(Vector3(2.0, 0.8, 0.0), FightScreenFx.TYPE_COLOURS.get(type, Color.WHITE), type == "fire"))
		check(fx.shot_flying(), "'%s' is on its way" % type)
		for i: int in 100:
			fx.advance(1.0 / 30.0)
		same(landed[0], 1, "'%s' lands once" % type)
		check(not fx.shot_flying(), "'%s' is no longer flying" % type)
		check(not fx.busy(), "'%s' is over by itself within three seconds" % type)
		await process_frame
		for node: Node in fx.get_children():
			if not node.is_queued_for_deletion():
				check(node.name in ["Backdrop", "Warm"], "'%s' leaves nothing behind (%s)" % [type, node.name])
		fx.queue_free()
		await process_frame


func a_hit_holds_the_picture() -> void:
	await stage()
	fx.impact(Vector3(0.0, 0.8, 0.0), Color.WHITE)
	var before: float = fx._clock
	fx.advance(0.05)
	check(fx._clock - before < 0.01, "the picture holds as the hit lands")
	for i: int in 10:
		fx.advance(0.05)
	check(fx._clock - before > 0.3, "and then goes on")
	fx.queue_free()


## The cosmic ball of night is seen whole against what it hit, then a core of it, then nothing.
func a_cosmic_hit_touches_first() -> void:
	await stage()
	fx.move("cosmic", Vector3(-2.0, 0.8, 0.0), Vector3(2.0, 0.8, 0.0), FightFx.MOVE_TIME, func() -> void:
		fx.impact(Vector3(2.0, 0.8, 0.0), FightScreenFx.TYPE_COLOURS["cosmic"]))
	var night: MeshInstance3D = null
	for i: int in 60:
		fx.advance(1.0 / 60.0)
		night = fx.get_node_or_null("Night") as MeshInstance3D
		if night != null:
			break
	check(night != null, "the ball of night is there as the hit lands")
	if night == null:
		return
	fx.advance(1.0 / 60.0)
	check(night.visible and night.scale.x > 0.95, "whole (%s)" % night.scale)
	check(night.position.x < 2.0 and night.position.x > 1.2, "against the side it was hit on (%.2f)" % night.position.x)
	# (The hit's hold slows the clock at first.)
	for i: int in 14:
		fx.advance(1.0 / 60.0)
	check(is_instance_valid(night) and night.scale.x < 1.0 and night.scale.x > 0.3, "then a smaller core of it hangs there")
	for i: int in 60:
		fx.advance(1.0 / 60.0)
	await process_frame
	check(fx.get_node_or_null("Night") == null, "and it is gone")
	fx.queue_free()


## A guard's shields stand round the figure, move and flare while they hold, leap outward and are gone.
func a_guard_holds_and_bursts() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan("cinderpup"), 1.2)
	place.add_child(figure)
	fx = FightFx.new()
	place.add_child(fx)
	await process_frame
	fx.shield(figure)
	var ring: Node3D = fx.get_node_or_null("Shield") as Node3D
	check(ring != null and ring.get_child_count() == FightFx.GUARD_PLATES, "the shields are there")
	if ring == null:
		return
	var look := (ring.get_child(0) as MeshInstance3D).material_override as StandardMaterial3D
	var wide: Array[float] = []
	var light: Array[float] = []
	var turn: Array[float] = []
	for i: int in int(FightFx.GUARD_TIME * 60.0) - 2:
		fx.advance(1.0 / 60.0)
		wide.append((ring.get_child(0) as Node3D).scale.x)
		light.append(look.albedo_color.r)
		turn.append(ring.rotation.y)
	var hold: int = int(FightFx.GUARD_TIME * FightFx.GUARD_BURST * 60.0) - 2
	check(turn[hold] - turn[12] > 0.5, "they turn while they hold (%.2f rad)" % (turn[hold] - turn[12]))
	var flares: int = 0
	for i: int in range(1, hold):
		if light[i] > light[i - 1] + 0.3:
			flares += 1
	check(flares == 2, "they flare twice (%d)" % flares)
	check(wide.back() > wide[hold] * 1.4, "and leap outward at the end (%.2f to %.2f m)" % [wide[hold], wide.back()])
	for i: int in 90:
		fx.advance(1.0 / 60.0)
	await process_frame
	check(fx.get_node_or_null("Shield") == null and not fx.busy(), "nothing of it stays")
	place.queue_free()


func the_lights_stay_few() -> void:
	await stage()
	for i: int in 6:
		fx.impact(Vector3(i * 0.3, 0.8, 0.0), Color.WHITE, true)
	await process_frame
	var burning: int = 0
	for node: Node in fx.get_children():
		if node is OmniLight3D:
			burning += 1
	check(burning <= FightFx.LIGHTS, "at most %d lights burn at once (%d)" % [FightFx.LIGHTS, burning])
	fx.queue_free()


func the_shine_comes_off() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var titans: GameTitans = GameTitans.of(root)
	var figure: TitanFigure = TitanFigure.make(titans.get_titan("cinderpup"), 1.2)
	place.add_child(figure)
	fx = FightFx.new()
	place.add_child(fx)
	fx.advance(1.0)
	fx.flinch(figure, Vector3.RIGHT)
	fx.advance(0.05)
	check(figure.has_meta(FxKit.SHINE), "a hit titan lights up")
	fx.finish_all()
	check(not figure.has_meta(FxKit.SHINE), "and its own colours come back")
	place.queue_free()
	await process_frame


## Our hit wears it out: the stars and the sit-down are where it stands, not where the hit threw it,
## and it is gone before a leader's next titan steps in.
func a_worn_out_titan_goes_from_its_own_place() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan("cinderpup"), 1.2)
	place.add_child(figure)
	var stands := Vector3(2.0, 0.06, 0.0)
	figure.position = stands
	fx = FightFx.new()
	place.add_child(fx)
	fx.flinch(figure, Vector3.RIGHT)
	for i: int in 6:
		fx.advance(1.0 / 60.0)
	check(figure.position.distance_to(stands) > 0.2, "the hit throws it back")
	fx.dizzy(figure, true)
	fx.advance(1.0)
	var stars: Node3D = fx.get_node("DizzyStars")
	check(Vector2(stars.position.x - stands.x, stars.position.z - stands.z).length() < 0.01, "the stars go round its head once it is back")
	fx.flinch(figure, Vector3.RIGHT)
	fx.advance(0.1)
	fx.faint(figure)
	fx.advance(0.05)
	check(figure.position.distance_to(stands) > 0.2, "its last hit still throws it back as it faints")
	fx.advance(FightFx.FAINT_TIME * 0.6)
	check(figure.position.distance_to(stands) < 0.05, "it sits down in its own place")
	fx.advance(1.0)
	check(not figure.visible and figure.position.is_equal_approx(stands), "and is gone, its place kept")
	check(not figure.has_meta(&"fx_rest"), "nothing holds its place any more")
	check(FightFx.MOVE_TIME + FightFx.HIT_HOLD / FightFx.HOLD_SPEED * 0.2 + FightFx.FAINT_TIME < BattleScreen.NEXT_WAIT + 0.1, "it is gone before the next one comes")
	place.queue_free()
	await process_frame


## The ball beside the effects: the titan it takes in lights up, and again as it breaks out.
func a_ball_moment_finds_its_titan() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan("cinderpup"), 1.2)
	place.add_child(figure)
	var ball := BallThrow.new()
	ball.name = "BallThrow"
	place.add_child(ball)
	fx = FightFx.new()
	place.add_child(fx)
	ball.stage = "taking in"
	fx.advance(0.05)
	check(figure.has_meta(FxKit.SHINE), "a titan going into the ball turns to light")
	fx.finish_all()
	figure.visible = false
	ball.stage = "breaking out"
	fx.advance(0.05)
	fx.advance(BallThrow.OUTCOME_TIME * 0.3 + 0.05)
	fx.advance(0.05)
	check(figure.has_meta(FxKit.SHINE), "and comes out of it as light")
	fx.finish_all()
	var parts: int = 0
	for part: Node in figure.find_children("*", "Node3D", true, false):
		if part.has_meta(&"fx_scale"):
			parts += 1
			check((part as Node3D).scale.is_equal_approx(part.get_meta(&"fx_scale")), "and stands there at its own size")
	check(parts > 0, "it was stretched on the way out")
	place.queue_free()
	await process_frame


func an_evolution_gives_everything_back() -> void:
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.fov = FightCamera.WIDE_FOV
	camera.position = Vector3(0.0, 2.0, 6.0)
	var home: Transform3D = camera.transform
	var titans: GameTitans = GameTitans.of(root)
	var growth: Dictionary = {"fighter": Fighter.make(titans, "cinderpup", 5), "from": "cinderpup", "to": "blazehound", "from_level": 4, "level": 5}
	var show: GrowthScene = GrowthScene.make(growth, titans, Vector3.ZERO, camera)
	root.add_child(show)
	var old_one: TitanFigure = show.old_figure
	show.pose(GrowthScene.FLASH_AT - 0.1)
	check(old_one.visible != show.new_figure.visible, "one shape at a time inside the light")
	show.pose(GrowthScene.FLASH_AT + 0.05)
	check(show.new_figure.visible and not old_one.visible, "the new titan stands there after the flash")
	for after: float in [0.32, 0.4, 0.5, 1.2]:
		show.pose(GrowthScene.FLASH_AT + after)
		for words: String in ["Blazehound!", "Grovecolossus!"]:
			show._label.text = words
			for aspect: float in [4.0 / 3.0, 16.0 / 9.0]:
				var fit: Vector2 = show.fit_words(Vector3(0.0, 1.1, 0.0), 2.1, 1.7 if after < 0.45 else 1.0, aspect)
				var half: float = show._label.font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, show._label.font_size).x * 0.5 * show._label.pixel_size * fit.y
				var seen: Vector3 = camera.transform.affine_inverse() * (Vector3(0.0, 1.1, 0.0) + camera.basis.x * fit.x)
				check((seen.x + half) / (tan(deg_to_rad(camera.fov) / 2.0) * -seen.z * aspect) < 1.0, "%s fits a %.2f picture" % [words, aspect])
				check(fit.x > 0.5 and fit.y > 0.5, "beside it, and large (%.2f m, %.2f)" % [fit.x, fit.y])
	show.pose(show.length())
	var model: TitanModel = show.new_figure.model
	check(model.scale.is_equal_approx(model.get_meta(&"fx_scale")), "it stands at its own size")
	show.end()
	check(camera.transform.is_equal_approx(home), "the camera is back where it was")
	check(not show.new_figure.has_meta(FxKit.SHINE), "no light left on it")
	show.queue_free()
	camera.queue_free()
	await process_frame


func the_camera_leans_in_and_comes_back() -> void:
	var camera := FightCamera.new()
	root.add_child(camera)
	camera.set_up(BattleScreen.MINE_AT, BattleScreen.FOE_AT)
	camera.advance(0.016)
	var home: Transform3D = camera.transform
	var lens: float = camera.fov
	camera.lean(BattleScreen.FOE_AT, 6.0, 0.7)
	for i: int in 12:
		camera.advance(0.016)
	check(camera.fov < lens - 3.0, "a lean brings the hit closer (%.1f of %.1f)" % [camera.fov, lens])
	check(not camera.moving(), "the buttons do not wait for a lean")
	for i: int in 40:
		camera.advance(0.016)
	check(camera.transform.is_equal_approx(home) and is_equal_approx(camera.fov, lens), "after a lean the view is as it was")
	for way: String in ["cut", "home", "glide"]:
		camera.lean(BattleScreen.FOE_AT, 6.0, 5.0)
		for i: int in 12:
			camera.advance(0.016)
		match way:
			"cut": camera.cut("wide")
			"home": camera.home()
			"glide": camera.glide("wide", 0.05)
		for i: int in 6:
			camera.advance(0.016)
		check(camera.transform.is_equal_approx(home) and is_equal_approx(camera.fov, lens), "%s ends a lean" % way)
	camera.queue_free()
	await process_frame


func one_lean_goes_on_from_another() -> void:
	var camera := FightCamera.new()
	root.add_child(camera)
	camera.set_up(BattleScreen.MINE_AT, BattleScreen.FOE_AT)
	camera.lean(BattleScreen.FOE_AT, 19.0, 5.0, 0.1, 0.82)
	for i: int in 30:
		camera.advance(0.016)
	var lens: float = camera.fov
	var most: float = 0.0
	var turned: float = 0.0
	camera.lean(BattleScreen.FOE_AT, 8.0, 1.5, 0.45, 0.35, 0.6)
	for i: int in 130:
		var before: Basis = camera.basis
		var lens_before: float = camera.fov
		camera.advance(0.016)
		most = maxf(most, absf(camera.fov - lens_before))
		turned = maxf(turned, rad_to_deg(before.get_rotation_quaternion().angle_to(camera.basis.get_rotation_quaternion())))
	check(lens < 24.0 and most < 1.6 and turned < 1.6, "a new lean goes on from the old one (%.1f lens, %.1f turned in one frame)" % [most, turned])
	check(is_equal_approx(camera.fov, FightCamera.WIDE_FOV), "and ends at the wide view")
	camera.queue_free()
	await process_frame


func a_dodge_stays_in_the_picture() -> void:
	var camera := FightCamera.new()
	var place := Node3D.new()
	root.add_child(place)
	place.add_child(camera)
	await stage()
	for tall: float in [1.35, 1.75, 2.2]:
		var id: String = "cinderpup" if tall < 1.5 else "blazehound"
		var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(id), tall)
		place.add_child(figure)
		figure.position = BattleScreen.MINE_AT
		camera.set_up(BattleScreen.MINE_AT, BattleScreen.FOE_AT, tall)
		camera.make_current()
		camera.cut("mine_hit")
		fx.hop(figure, Vector3(0.0, 0.0, 1.0))
		var furthest: float = 0.0
		var highest: float = -1.0
		for i: int in ceili(FightFx.HOP_TIME / 0.016):
			fx.advance(0.016)
			camera.advance(0.016)
			var seen: Vector3 = camera.transform.affine_inverse() * (figure.position + Vector3(0.0, tall * 0.5, 0.0))
			# How far to the side of a 4:3 picture its middle is (1: the edge).
			furthest = maxf(furthest, absf(seen.x / -seen.z) / (tan(deg_to_rad(camera.fov) / 2.0) * 4.0 / 3.0))
			var head: Vector3 = camera.transform.affine_inverse() * (figure.position + Vector3(0.0, tall, 0.0))
			highest = maxf(highest, head.y / -head.z / tan(deg_to_rad(camera.fov) / 2.0))
		check(furthest < 0.62, "a %.2f m titan's dodge stays in an iPad's picture (%.2f)" % [tall, furthest])
		check(highest < 0.95, "and its head stays under the top edge (%.2f)" % highest)
		fx.finish_all()
		# The fight glides home before the lean is over: from the picture as it is, with no jump.
		camera.cut("mine_hit")
		fx.hop(figure, Vector3(0.0, 0.0, 1.0))
		for i: int in int(FightFx.HOP_TIME / 0.016):
			camera.advance(0.016)
		var facing: Vector3 = camera.basis.z  # where it points; its hand-held roll ends with the close view
		var lens: float = camera.fov
		camera.glide("wide", 0.35)
		camera.advance(0.00005)  # so short that the glide itself has hardly moved: only a jump would show
		var jump: float = rad_to_deg(facing.angle_to(camera.basis.z))
		check(lens > 40.5 and absf(camera.fov - lens) < 0.1 and jump < 0.1, "and the way home starts there (%.2f lens, %.2f turned)" % [camera.fov - lens, jump])
		fx.finish_all()
		figure.free()
	place.queue_free()
	fx.queue_free()
	await process_frame


func a_flash_is_gentle_and_words_stay_on_the_screen() -> void:
	var screen := FightScreenFx.new()
	root.add_child(screen)
	await process_frame
	for strength: float in [0.85, 1.0]:
		screen.flash(Color.WHITE, 0.5, strength)
		var most: float = 0.0
		for i: int in 60:
			screen.advance(0.016)
			if screen.flash_rect.visible:
				most = maxf(most, screen.flash_rect.color.a)
		check(most > 0.1 and most <= 0.405, "a flash of %.2f is seen but never blinds (%.2f)" % [strength, most])
		check(not screen.flash_rect.visible, "and it is gone within a second")
	var wide: float = screen.screen_size().x
	for x: float in [0.0, wide]:
		var word: Label = screen.slam("SUPER!", Color.GOLD, Vector2(x, 300.0), 80)
		check(word.position.x >= 0.0 and word.position.x + word.size.x <= wide, "a word at %d is not cut off" % int(x))
	screen.queue_free()
	await process_frame


## Two numbers may be rising at once (the second gets another name): the next move sends both away.
func rising_words_all_go_when_hushed() -> void:
	await stage()
	var words: Array[Label3D] = [fx.rise(Vector3.ZERO, "12", Color.WHITE), fx.rise(Vector3.ONE, "Dodged!", Color.WHITE)]
	fx.advance(0.1)
	for word: Label3D in words:
		check(word.visible, "'%s' rises" % word.text)
	fx.hush()
	fx.advance(0.1)
	for word: Label3D in words:
		check(not is_instance_valid(word) or not word.visible, "hushed, it is gone and does not come back")
	fx.finish_all()
	fx.queue_free()
	await process_frame


## Children watch this: a light swells about twice a second, and never goes far down.
func a_pulse_is_slow_and_soft() -> void:
	var code: String = FileAccess.get_file_as_string(FxKit.DIR + "fx_ramp.gdshaderinc")
	var beat: float = float(code.get_slice("FX_BEAT = ", 1).get_slice(";", 0))
	check(beat > 0.0 and beat / TAU < 3.0, "a pulse swells less than three times a second (%.2f)" % (beat / TAU))
	var low: float = 9.0
	var high: float = 0.0
	var made := FightFx.new()
	for i: int in 120:
		made._clock = i / 60.0
		low = minf(low, made._beat())
		high = maxf(high, made._beat())
	check(low > 0.88 and high < 1.32, "from 0.9 to 1.3 of its light (%.2f to %.2f)" % [low, high])
	made.free()
	# A mote is round and gone before its card's edge: no square shows.
	var sheet: Image = FxKit.picture("fx_sheet").get_image()
	if sheet.is_compressed():
		sheet.decompress()
	var cell: int = sheet.get_width() / 4
	var from := Vector2i(FxKit.CELLS["mote"][0] % 4, FxKit.CELLS["mote"][0] / 4) * cell
	check(sheet.get_pixelv(from + Vector2i.ONE * (cell / 2)).a > 0.95, "a mote has a heart")
	var worst: float = 0.0
	for i: int in cell:
		for at: Vector2i in [Vector2i(i, 1), Vector2i(i, cell - 2), Vector2i(1, i), Vector2i(cell - 2, i)]:
			worst = maxf(worst, sheet.get_pixelv(from + at).a)
	check(worst < 0.02, "and nothing at its card's edge (%.3f)" % worst)


## What rides along with a move: purple dust for a dark titan, both halves' colours for a fused one, nothing for any other.
func a_dark_and_a_fused_titan_bring_their_own_light() -> void:
	await stage()
	var titans: GameTitans = GameTitans.of(root)
	same(fx._riders_of(titans.get_titan("cinderpup"), "fire"), [] as Array[String], "a plain titan brings nothing")
	same(fx._riders_of(titans.dark_of("cinderpup"), "fire"), ["nightglow"] as Array[String], "a dark one its dust")
	same(fx._riders_of(titans.get_titan("snolder"), "fire"), ["water"] as Array[String], "a fire and water one its water beside its fire")
	fx.charge(Vector3(-2.0, 0.8, 0.0), FightScreenFx.TYPE_COLOURS["fire"], 0.4, titans.dark_of("cinderpup"))
	var landed: Array[float] = [-1.0]
	var began: float = fx._clock
	fx.move("fire", Vector3(-2.0, 0.8, 0.0), Vector3(2.0, 0.8, 0.0), FightFx.MOVE_TIME, func() -> void: landed[0] = fx._clock - began)
	check(fx._riders.is_empty(), "they go with one move only")
	for i: int in 150:
		fx.advance(1.0 / 60.0)
	check(absf(landed[0] - FightFx.MOVE_TIME) < 0.02, "and the move lands on time (%.3f s)" % landed[0])
	check(not fx.busy(), "nothing of it stays")
	fx.queue_free()
	await process_frame


## The ball's halo is there while the ball is, golden for a caught one.
func the_ball_carries_its_light() -> void:
	var place := Node3D.new()
	root.add_child(place)
	var ball := BallThrow.new()
	ball.name = "BallThrow"
	place.add_child(ball)
	fx = FightFx.new()
	place.add_child(fx)
	fx.advance(0.1)
	check(fx.get_node_or_null("BallHalo") == null, "no light without a ball")
	ball.ball.visible = true
	ball.stage = "rocking"
	fx.advance(0.02)
	fx.advance(0.02)
	var halo: MeshInstance3D = fx.get_node_or_null("BallHalo") as MeshInstance3D
	check(halo != null and halo.visible, "a rocking ball glows")
	if halo == null:
		return
	var look: ShaderMaterial = halo.material_override
	var at_the_rock: float = look.get_shader_parameter(&"fade")
	check((look.get_shader_parameter(&"mid") as Color).b > 0.8, "blue at first")
	fx.advance(BallThrow.ROCK_EVERY * 0.8)
	check(float(look.get_shader_parameter(&"fade")) < at_the_rock - 0.15, "brightest as it rocks, softer while everyone waits")
	ball.stage = "caught"
	fx.advance(0.02)
	fx.advance(0.02)
	check((look.get_shader_parameter(&"mid") as Color).b < 0.5, "gold once the titan is ours")
	ball.finish(false)
	fx.advance(0.02)
	check(not halo.visible, "and gone with the ball")
	place.queue_free()
	await process_frame
