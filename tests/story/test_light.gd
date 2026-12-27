extends GameTest
## The light, the sky and the grade (docs/art-style.md, "Light and shadow"): the shade is never black and the light
## never harsh at any hour (the grade's curve, LookLight.graded), Story Mode's curve and sky light follow the day and
## stay out of the rooms, the skies read no clock, a fight's sky takes its place's air, and every shader that works in
## linear light hands its colours over as the renderer wants them (look_space.gdshaderinc: without it the tree crowns
## are near black at night on opengl3).

const SPACE: String = "look_space.gdshaderinc"
## The shaders that multiply colours in linear light, or draw vertex colours that are linear.
const LINEAR_SHADERS: Array[String] = ["res://assets/titans/look/look_toon.gdshaderinc", "res://assets/titans/look/look_toon_flame.gdshader",
	"res://assets/titans/look/look_leaves.gdshaderinc", "res://assets/story/shaders/piece_wind.gdshader",
	"res://assets/story/shaders/piece_wind_faded.gdshader", "res://assets/story/shaders/prop_glow.gdshaderinc",
	"res://assets/story/shaders/grass_tuft.gdshader", "res://assets/story/shaders/tall_grass.gdshader"]
const NOON: float = 0.5
const NIGHT: float = 0.92


func run() -> void:
	the_curve_lifts_the_shade_and_keeps_the_order()
	every_hour_has_every_value()
	linear_shaders_hand_their_colours_over()
	a_fight_sky_takes_its_places_air()
	await a_titan_stands_on_the_ground()
	await the_story_light_follows_the_day()


## The grade's curve: black becomes the lift, white the tint, and brighter stays brighter, at every hour.
func the_curve_lifts_the_shade_and_keeps_the_order() -> void:
	for i: int in 96:
		var now: Dictionary = DayCycle.values_at(i / 96.0)
		var lift: Color = now.lift
		var tint: Color = now.tint
		var black: Color = LookLight.graded(0.0, lift, tint)
		if black.b < 0.08 or black.b <= black.r or black.get_luminance() > 0.09:
			check(false, "at %.2f the deepest shade is a dark soft blue, not black or grey (%s)" % [i / 96.0, black])
		if minf(tint.r, minf(tint.g, tint.b)) < 0.88:
			check(false, "at %.2f white stays near white (%s)" % [i / 96.0, tint])
		var before: Color = black
		for k: int in range(1, 33):
			var c: Color = LookLight.graded(k / 32.0, lift, tint)
			if c.r <= before.r or c.g <= before.g or c.b < before.b:
				check(false, "at %.2f brighter stays brighter in the curve (%.2f)" % [i / 96.0, k / 32.0])
				break
			before = c
	check(true, "the curve holds all day")
	var curve: GradientTexture1D = LookLight.grade_curve(LookLight.SHADE_LIFT, LookLight.LIGHT_TINT)
	check(curve.gradient.get_point_count() == LookLight.CURVE_POINTS, "the curve has its points (%d)" % curve.gradient.get_point_count())
	check(curve.gradient.sample(0.0).is_equal_approx(LookLight.graded(0.0, LookLight.SHADE_LIFT, LookLight.LIGHT_TINT)), "and starts at the lift")


## A value missing from one key would stop the blend there (values_at reads every key's values from the one before).
func every_hour_has_every_value() -> void:
	var names: Array = (DayCycle.KEYS[0][1] as Dictionary).keys()
	for key: Array in DayCycle.KEYS:
		check((key[1] as Dictionary).keys() == names, "the key at %.2f has every value" % float(key[0]))
	check((DayCycle.KEYS[0][1] as Dictionary) == (DayCycle.KEYS[-1][1] as Dictionary), "the night is one night: the last key is the first")


func linear_shaders_hand_their_colours_over() -> void:
	for path: String in LINEAR_SHADERS:
		var code: String = FileAccess.get_file_as_string(path)
		check(code.contains(SPACE) and code.contains("LOOK_OUT("), "%s hands its colours over with LOOK_OUT" % path.get_file())
	for path: String in ["res://assets/story/shaders/town_sky.gdshader", "res://assets/titans/look/look_clouds.gdshaderinc"]:
		var code: String = FileAccess.get_file_as_string(path)
		check(not code.contains("TIME") and not code.contains("LIGHT0"), "%s reads no clock and no light" % path.get_file())


## A fight's sky is its place's: the haze below the horizon, and a warm evening where the sun is low and red.
func a_fight_sky_takes_its_places_air() -> void:
	var cool: Environment = LookLight.make_environment()
	var warm: Environment = LookLight.make_environment()
	LookLight.paint_sky(cool, Color(0.76, 0.78, 0.94), Color(0.92, 0.95, 1.06))
	LookLight.paint_sky(warm, Color(0.72, 0.5, 0.4), Color(1.0, 0.62, 0.36))
	var cool_sky: ShaderMaterial = cool.sky.sky_material as ShaderMaterial
	var warm_sky: ShaderMaterial = warm.sky.sky_material as ShaderMaterial
	check(cool_sky.get_shader_parameter(&"haze_colour") == Color(0.76, 0.78, 0.94), "the sky fades into the place's haze")
	var cold: Color = cool_sky.get_shader_parameter(&"horizon_colour")
	var ember: Color = warm_sky.get_shader_parameter(&"horizon_colour")
	check(cold.b > cold.r and ember.r > ember.b + 0.15, "a cold high sun keeps a blue horizon, a low red one a warm one (%s, %s)" % [cold, ember])
	var plain := Environment.new()
	LookLight.paint_sky(plain, Color.WHITE, Color.WHITE)
	check(plain.sky == null, "an environment with no painted sky is left alone")


## A titan has a soft dark patch under its feet; in a fight it throws the sun's shadow too, in the wild it does not
## (its triangles would be drawn again for every shadow split).
func a_titan_stands_on_the_ground() -> void:
	var species: GameTitans.Titan = GameTitans.of(root).get_titan("bubbo")
	for casts: bool in [true, false]:
		var figure: TitanFigure = TitanFigure.make(species, 1.5)
		figure.stand_on_ground(casts)
		figure.stand_on_ground(casts)
		check(figure.find_children("Contact*", "MeshInstance3D", false, false).size() == 1, "one patch under the feet, however often it is asked for")
		var size: Vector2 = (figure.contact.mesh as QuadMesh).size
		check(size.x > 0.5 and size.x < 5.0 and size.y > 0.5 and size.y < 5.0, "the patch is about as big as the body (%s)" % size)
		var wanted: int = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if figure.model != null:
			for found: Node in figure.model.find_children("*", "MeshInstance3D", true, false):
				check((found as MeshInstance3D).cast_shadow == wanted, "a titan told %s throws the sun's shadow only then" % casts)
		root.add_child(figure)
		figure.position = Vector3(0.0, 2.0, 0.0)
		figure.ground_y = 2.0
		check(is_equal_approx(figure.contact.global_position.y, 2.0 + TitanFigure.CONTACT_LIFT) and figure.contact.visible, "it lies on the ground")
		figure.position.y = 2.6
		await process_frame
		check(is_equal_approx(figure.contact.global_position.y, 2.0 + TitanFigure.CONTACT_LIFT), "and stays there when the titan leaps (%.2f)" % figure.contact.global_position.y)
		var strength: float = (figure.contact.material_override as ShaderMaterial).get_shader_parameter(&"strength")
		check(strength < TitanFigure.CONTACT_STRENGTH * 0.6, "fainter the higher it is (%.2f)" % strength)
		figure.position.y = 11.0
		await process_frame
		check(not figure.contact.visible, "gone under a titan dropping in from high up")
		figure.free()
	# Long tails and wings make no giant patch; a fighter's look is its own, so the wild ones still take shadows.
	for id: String in ["abyssa", "thornbeast", "gustling"]:
		var wild: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(id), 2.0)
		wild.stand_on_ground(false)
		for look: ShaderMaterial in _toon_looks(wild):
			look.set_shader_parameter(&"shade_light", Vector3(0.3, 0.4, 0.5))
			look.set_shader_parameter(&"back_light", Vector3(0.2, 0.2, 0.2))
		var fighter: TitanFigure = TitanFigure.make(GameTitans.of(root).get_titan(id), 2.0)
		fighter.stand_on_ground(true)
		var size: Vector2 = (fighter.contact.mesh as QuadMesh).size
		check(maxf(size.x, size.y) <= TitanFigure.CONTACT_MOST, "%s's patch keeps to its pad (%s)" % [id, size])
		var looks: Array = _toon_looks(wild)
		check(not looks.is_empty() and looks.all(func(m: ShaderMaterial) -> bool: return m.get_shader_parameter(&"cast_share") != 0.0), "a wild %s takes cast shadows" % id)
		check(_toon_looks(fighter).all(func(m: ShaderMaterial) -> bool: return m.get_shader_parameter(&"cast_share") == 0.0), "a fighting %s does not" % id)
		check(_toon_looks(fighter).all(func(m: ShaderMaterial) -> bool: return m.get_shader_parameter(&"shade_light") == Vector3.ONE and m.get_shader_parameter(&"back_light") == Vector3.ZERO), "a fighting %s keeps the story's hour out" % id)
		for look: ShaderMaterial in _toon_looks(wild):
			look.set_shader_parameter(&"shade_light", Vector3.ONE)
			look.set_shader_parameter(&"back_light", Vector3.ZERO)
		wild.free()
		fighter.free()


func _toon_looks(figure: TitanFigure) -> Array:
	var found: Array = []
	for node: Node in figure.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for s: int in mesh.get_surface_override_material_count():
			if mesh.get_surface_override_material(s) is ShaderMaterial:
				found.append(mesh.get_surface_override_material(s))
	return found


## A kind of titan that comes into the wild at night (out of the grass, or after a fight) stands in the night's light.
func _a_newcomer_has_the_hours_light(screen: StoryScreen, day: DayCycle) -> void:
	var wild: WildLife = (screen.get_node("BattleLife") as BattleLife).wild
	var here: Array = wild.wanderers.map(func(w: Dictionary) -> String: return w["species"])
	var id: String = ["abyssa", "thornbeast", "gustling", "bubbo"].filter(func(one: String) -> bool: return not here.has(one))[0]
	var figure: TitanFigure = wild.place_wanderer(id, Vector2(-4.0, -24.5))["node"]
	var night: Vector3 = DayCycle.shade_light(NIGHT)
	var looks: Array = _toon_looks(figure)
	check(night.x < 0.9 and not looks.is_empty(), "the night's shade is not noon's, and %s is toon-shaded" % id)
	check(looks.all(func(m: ShaderMaterial) -> bool: return (m.get_shader_parameter(&"shade_light") as Vector3).distance_to(night) < 0.02),
			"a %s that comes at night has the night's shade" % id)
	check(looks.all(func(m: ShaderMaterial) -> bool: return day.shaded_materials().has(m)), "and follows the day from then on")


func the_story_light_follows_the_day() -> void:
	var router: GameRouter = GameRouter.of(root)
	await router.go("story")
	await physics_frame
	var screen: StoryScreen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var env: Environment = (screen.get_node("World/WorldEnvironment") as WorldEnvironment).environment
	var sky: ShaderMaterial = env.sky.sky_material as ShaderMaterial
	day.held = true
	var curves: Array[Color] = []
	for at: float in [NOON, NIGHT]:
		day.time = at
		day.apply()
		var now: Dictionary = DayCycle.values_at(at)
		var curve: GradientTexture1D = env.adjustment_color_correction as GradientTexture1D
		check(curve != null, "the grade has its curve")
		curves.append(curve.gradient.sample(0.0))
		check(curves[-1].is_equal_approx(LookLight.graded(0.0, now.lift, now.tint)), "at %.2f the curve is the hour's (%s)" % [at, curves[-1]])
		var shade: Color = sky.get_shader_parameter(&"shade_color")
		var flat: Color = env.ambient_light_color.srgb_to_linear() * env.ambient_light_energy
		check(absf(shade.srgb_to_linear().get_luminance() - flat.get_luminance()) < 0.01,
				"at %.2f the sky's shade is as strong as the flat ambient light (%s, %s)" % [at, shade.srgb_to_linear(), flat])
	_a_newcomer_has_the_hours_light(screen, day)
	var sun: DirectionalLight3D = screen.get_node("World/Sun") as DirectionalLight3D
	check(is_equal_approx(sun.shadow_opacity, DayCycle.SHADOW_NIGHT), "a moon shadow is soft, not a black slab (%.2f)" % sun.shadow_opacity)
	var pools: LampPools = day.lamp_pools()
	for i: int in pools.pools.size():
		var up: float = float(pools.pools[i][2]) - (pools.pools[i][0] as Vector3).y
		check(up > 0.0 and up < LampPools.HALO_TOP, "a lamp's halo sits round its glass, over its pool (%.2f m)" % up)
	check(curves[1].b > curves[0].b, "the night's shade is the deeper blue (%s, noon %s)" % [curves[1], curves[0]])
	check(sky.get_shader_parameter(&"land_noise_map") == LookLand.noise_map(), "the clouds have their noise picture")
	check(is_equal_approx(env.ambient_light_sky_contribution, DayCycle.SKY_SHADE), "outdoors the shade is lit by the sky (%.2f)" % env.ambient_light_sky_contribution)
	check(env.sky.radiance_size == DayCycle.SKY_LIGHT_SIZE, "the sky's light picture is small")
	day.indoors = true
	day.apply()
	check(env.ambient_light_sky_contribution == 0.0, "in a room it is the room's flat light")
	check(is_equal_approx(env.ambient_light_energy, DayCycle.ROOM_AMBIENT) and is_equal_approx(env.tonemap_exposure, DayCycle.ROOM_EXPOSURE),
			"with its own softer strength (%.2f, %.2f)" % [env.ambient_light_energy, env.tonemap_exposure])
	check((env.adjustment_color_correction as GradientTexture1D).gradient.sample(0.0).is_equal_approx(LookLight.graded(0.0, LookLight.SHADE_LIFT, LookLight.LIGHT_TINT)), "and noon's curve, whatever the hour")
	day.indoors = false
	day.held = false
