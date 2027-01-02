extends GameTest
## The time of day (scripts/story/day_cycle.gd): through a whole day the sun's direction, its colour
## and strength, the ambient light, the haze, the exposure and the sky's colours change smoothly
## (never a step bigger than a frame's limit), the shadows turn with the sun, and one day ends
## exactly where it began. Noon is blue, the evening warm, the night calm and dark blue but never
## too dark to play (NIGHT_FLOOR). The house windows and the lamp posts glow at dusk and night and
## are back to their day glow at noon, and a house that fades at night keeps its night glow. The hour is
## kept over a visit to another screen, and starts over with the game (phase 2: a new run of it).

const STEPS_PER_SECOND: int = 60
## The biggest change allowed from one frame to the next at the real speed (a 720 s day at 60
## frames a second): a colour channel or a strength may move 0.002 (half of the smallest step a
## screen shows), the light's direction 0.05 degrees.
const MOST_STEP: float = 0.002
const MOST_TURN_DEG: float = 0.05
## How much faster the real node's day runs in the speed-up part (its steps may be that much bigger).
const SPEED_UP: float = 10.0
const NOON: float = 0.5
const EVENING: float = 0.72
const DUSK: float = 0.8
const MIDNIGHT: float = 0.0
const MORNING: float = 0.34

var router: GameRouter


func run() -> void:
	router = GameRouter.of(root)
	# Opens with the high camera: what it checks is that camera's, or it walks by its fixed north.
	FollowCamera.opens_with = FollowCamera.HIGH
	await router.go("story")
	await steps(3)
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	opens_in_the_morning_with_one_shadow_light()
	if phase() == 2:
		return
	every_value_changes_smoothly_all_day()
	the_real_day_runs_smoothly_and_loops()
	the_sky_has_its_times_of_day()
	night_is_never_too_dark()
	the_lamp_glass_is_what_glows()
	the_glow_shader_and_code_agree()
	the_import_and_the_day_agree_on_the_glow()
	await a_held_day_keeps_the_night_light_over_the_tamer()
	await windows_and_lamps_light_up_at_dusk()
	await a_house_faded_at_night_keeps_its_night_glow()
	await the_hour_is_kept_over_a_visit_elsewhere()
	next_phase()


## The Titan-dex (or the packs) opened at night: it is still that night on coming back, and the clock tower does not
## chime for it (HearthSounds rings only when an hour passes).
func the_hour_is_kept_over_a_visit_elsewhere() -> void:
	var night: float = 0.9
	set_time(night)
	await router.go("dex")
	await settle()
	await router.go("story")
	await settle()
	check(absf(day().time - night) < 0.02, "back from the Titan-dex it is still night (%.2f, was %.2f)" % [day().time, night])
	var sounds: HearthSounds = screen().get_node("World/HearthSounds") as HearthSounds
	check(sounds.chimes == 0, "and the clock tower does not chime for it (%d)" % sounds.chimes)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func day() -> DayCycle:
	return screen().get_node("World/DayCycle") as DayCycle


func sun() -> DirectionalLight3D:
	return screen().get_node("World/Sun") as DirectionalLight3D


func environment() -> Environment:
	return (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment


func sky() -> ShaderMaterial:
	return environment().sky.sky_material as ShaderMaterial


func props() -> PropRows:
	return screen().get_node("World/Props") as PropRows


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## Lets one whole drawn frame pass: a busy computer runs several physics steps inside one, and what follows the
## tamer or the day once per drawn frame (the night light, a faded house's windows) has not moved after steps() alone.
func a_drawn_frame() -> void:
	await wait_frames(2)


func set_time(at: float) -> void:
	day().time = at
	day().apply()


func opens_in_the_morning_with_one_shadow_light() -> void:
	check(absf(day().time - DayCycle.START_TIME) < 0.01, "the day opens at its start time (%.3f)" % day().time)
	check(is_equal_approx(day().day_length, DayCycle.DAY_LENGTH), "a whole day lasts %.0f s of play" % DayCycle.DAY_LENGTH)
	check(DayCycle.DAY_LENGTH >= 600.0 and DayCycle.DAY_LENGTH <= 840.0, "a day takes about 12 minutes (%.0f s)" % DayCycle.DAY_LENGTH)
	var shadow_lights: int = 0
	for light: Node in screen().find_children("*", "Light3D", true, false):
		if (light as Light3D).shadow_enabled:
			shadow_lights += 1
	check(shadow_lights == 1, "only the sun casts shadows, also at night (%d shadow lights)" % shadow_lights)
	var lamp_lights: int = props().find_children("*", "Light3D", true, false).size()
	check(lamp_lights == 0, "the lamp posts glow without lights of their own (%d)" % lamp_lights)


## Every value, frame by frame through a whole day at the real speed.
func every_value_changes_smoothly_all_day() -> void:
	var frames: int = int(DayCycle.DAY_LENGTH * STEPS_PER_SECOND)
	var before: Dictionary = DayCycle.values_at(0.0)
	var light_before: Vector3 = DayCycle.light_direction(0.0)
	var sun_before: Vector3 = DayCycle.sun_direction(0.0)
	var worst: float = 0.0
	var worst_key: String = ""
	var worst_turn: float = 0.0
	var worst_sun: float = 0.0
	for i: int in range(1, frames + 1):
		var at: float = float(i) / frames
		var now: Dictionary = DayCycle.values_at(at)
		for key: Variant in now:
			var change: float = value_change(before[key], now[key])
			if change > worst:
				worst = change
				worst_key = "%s at %.4f" % [key, at]
		var light: Vector3 = DayCycle.light_direction(at)
		# The light swaps from sun to moon at sunrise and sunset, only while it is off.
		if minf(float(before.energy), float(now.energy)) > 0.01:
			worst_turn = maxf(worst_turn, rad_to_deg(light.angle_to(light_before)))
		worst_sun = maxf(worst_sun, rad_to_deg(DayCycle.sun_direction(at).angle_to(sun_before)))
		before = now
		light_before = light
		sun_before = DayCycle.sun_direction(at)
	check(worst <= MOST_STEP, "every colour and strength changes at most %.3f a frame all day (worst %.4f: %s)" % [MOST_STEP, worst, worst_key])
	check(worst_turn <= MOST_TURN_DEG, "the light turns at most %.2f degrees a frame while it shines (worst %.4f)" % [MOST_TURN_DEG, worst_turn])
	check(worst_sun <= MOST_TURN_DEG, "the sun moves at most %.2f degrees a frame (worst %.4f)" % [MOST_TURN_DEG, worst_sun])
	var start: Dictionary = DayCycle.values_at(0.0)
	var end: Dictionary = DayCycle.values_at(1.0)
	var off: float = 0.0
	for key: Variant in start:
		off = maxf(off, value_change(start[key], end[key]))
	check(off < 0.00001, "the end of the day is exactly its start (%.6f off)" % off)
	check(DayCycle.sun_direction(1.0).distance_to(DayCycle.sun_direction(0.0)) < 0.00001, "the sun is back where it began after one day")


## The biggest change in any channel between two values (colours or numbers).
func value_change(a: Variant, b: Variant) -> float:
	if a is Color:
		var ca: Color = a
		var cb: Color = b
		return maxf(maxf(absf(ca.r - cb.r), absf(ca.g - cb.g)), absf(ca.b - cb.b))
	return absf(float(a) - float(b))


## The real node on a day sped up SPEED_UP times: the sun, the light and the environment change
## smoothly frame by frame, the sky in its small steps, the shadows turn with the sun, and after one whole day everything
## is back where it started.
func the_real_day_runs_smoothly_and_loops() -> void:
	var cycle: DayCycle = day()
	cycle.set_process(false)
	cycle.day_length = DayCycle.DAY_LENGTH / SPEED_UP
	var start: float = cycle.time
	var first: Array = drawn_now()
	var before: Array = first
	var sky_first: Array = sky_now()
	var sky_before: Array = sky_first
	var sky_changes: int = 0
	var sky_worst: float = 0.0
	var sky_worst_turn: float = 0.0
	var worst: float = 0.0
	var worst_turn: float = 0.0
	var shadow_turned: float = 0.0
	var frames: int = int(cycle.day_length * STEPS_PER_SECOND)
	for i: int in frames:
		cycle.advance(1.0 / STEPS_PER_SECOND)
		var now: Array = drawn_now()
		for k: int in range(1, now.size()):
			worst = maxf(worst, value_change(before[k], now[k]))
		var turned: float = rad_to_deg((now[0] as Vector3).angle_to(before[0] as Vector3))
		if minf(float(before[2]), float(now[2])) > 0.01:
			worst_turn = maxf(worst_turn, turned)
		shadow_turned = maxf(shadow_turned, rad_to_deg((now[0] as Vector3).angle_to(first[0] as Vector3)))
		check(sun().shadow_enabled, "the sun keeps casting shadows all day")
		before = now
		var sky_then: Array = sky_now()
		if sky_then != sky_before:
			sky_changes += 1
			for k: int in range(1, 5):
				sky_worst = maxf(sky_worst, value_change(sky_before[k], sky_then[k]))
			if minf(float(sky_before[5]), float(sky_then[5])) > 0.01:
				sky_worst_turn = maxf(sky_worst_turn, rad_to_deg((sky_then[0] as Vector3).angle_to(sky_before[0] as Vector3)))
		sky_before = sky_then
	check(worst <= MOST_STEP * SPEED_UP, "sped up %.0fx, the drawn light, haze and sky change at most %.3f a frame (worst %.4f)" % [SPEED_UP, MOST_STEP * SPEED_UP, worst])
	check(worst_turn <= MOST_TURN_DEG * SPEED_UP, "sped up, the shadows turn smoothly (worst %.3f degrees a frame)" % worst_turn)
	check(shadow_turned > 60.0, "the shadows turn with the sun through the day (%.0f degrees at most from the start)" % shadow_turned)
	check(absf(cycle.time - start) < 0.0001, "after one whole day the clock is back at the start (%.5f, started %.5f)" % [cycle.time, start])
	var back: float = 0.0
	for k: int in range(1, first.size()):
		back = maxf(back, value_change(first[k], before[k]))
	back = maxf(back, (first[0] as Vector3).distance_to(before[0] as Vector3))
	check(back < 0.001, "after one whole day the light is what it was (%.5f off)" % back)
	# The sky (never on screen itself, see DayCycle.SKY_STEPS) changes in small steps, once a second.
	check(sky_changes == DayCycle.SKY_STEPS, "the sky is redrawn %d times a day, not every frame (%d)" % [DayCycle.SKY_STEPS, sky_changes])
	check(sky_worst <= 0.04, "each sky step changes its colours a little (worst %.4f)" % sky_worst)
	check(sky_worst_turn <= 360.0 / DayCycle.SKY_STEPS + 0.1, "the sky's sun moves a little each step (worst %.2f degrees)" % sky_worst_turn)
	var sky_back: float = (sky_first[0] as Vector3).distance_to(sky_before[0] as Vector3)
	for k: int in range(1, sky_first.size()):
		sky_back = maxf(sky_back, value_change(sky_first[k], sky_before[k]))
	check(sky_back < 0.001, "after one whole day the sky is what it was (%.5f off)" % sky_back)
	var shader: String = (sky().shader as Shader).code
	check(not shader.contains("LIGHT0") and not shader.contains("TIME"), "the sky shader reads neither the light nor the time, so Godot redraws its light only when DayCycle steps it")
	cycle.day_length = DayCycle.DAY_LENGTH
	cycle.set_process(true)


## What is drawn now: [the light's way, its colour, its strength, ambient colour, ambient strength,
## haze colour, exposure, saturation].
func drawn_now() -> Array:
	var env: Environment = environment()
	return [
		-sun().global_basis.z, sun().light_color, sun().light_energy, env.ambient_light_color, env.ambient_light_energy,
		env.fog_light_color, env.tonemap_exposure, env.adjustment_saturation,
	]


## The sky's settings now: [its sun's way, top, horizon, clouds, sun colour, sun strength].
func sky_now() -> Array:
	return [
		sky().get_shader_parameter("sun_direction"), sky().get_shader_parameter("top_color"),
		sky().get_shader_parameter("horizon_color"), sky().get_shader_parameter("cloud_color"),
		sky().get_shader_parameter("sun_color"), sky().get_shader_parameter("sun_energy"),
	]


func the_sky_has_its_times_of_day() -> void:
	set_time(NOON)
	var noon_top: Color = sky().get_shader_parameter("top_color")
	var noon_light: float = sun().light_energy
	check(noon_top.b > noon_top.r + 0.4, "noon's sky is blue (%s)" % noon_top)
	check(sun().global_basis.z.y > 0.75, "at noon the sun stands high (the light points down %.2f)" % sun().global_basis.z.y)
	set_time(EVENING)
	var evening: Color = sky().get_shader_parameter("horizon_color")
	check(evening.r > evening.b + 0.3 and sun().light_color.r > sun().light_color.b + 0.4, "the evening is warm gold (horizon %s, sun %s)" % [evening, sun().light_color])
	set_time(DUSK)
	var dusk: Color = sky().get_shader_parameter("top_color")
	check(dusk.get_luminance() < noon_top.get_luminance() * 0.5, "dusk's sky is soft and darker (%s)" % dusk)
	set_time(MIDNIGHT)
	var night: Color = sky().get_shader_parameter("top_color")
	check(night.b > night.r and night.get_luminance() < dusk.get_luminance(), "the night sky is a calm dark blue (%s)" % night)
	check(sun().light_color.b > sun().light_color.r and sun().light_energy < noon_light * 0.5, "at night the light is a soft cool moon (%s, %.2f)" % [sun().light_color, sun().light_energy])
	check(-sun().global_basis.z.y < -0.5, "the moon shines from above too, so the night has shadows (%.2f)" % -sun().global_basis.z.y)
	set_time(0.25)
	var dawn: Color = sky().get_shader_parameter("horizon_color")
	check(dawn.r > dawn.b + 0.3, "dawn's horizon is warm (%s)" % dawn)
	set_time(DayCycle.START_TIME)


## The light on a flat path (ambient plus sun or moon, after exposure) never falls below NIGHT_FLOOR
## of noon's, and the night light over the tamer comes on at night.
func night_is_never_too_dark() -> void:
	var noon: float = DayCycle.ground_light(NOON)
	var darkest: float = INF
	var darkest_at: float = 0.0
	for i: int in 1000:
		var light: float = DayCycle.ground_light(i / 1000.0)
		if light < darkest:
			darkest = light
			darkest_at = i / 1000.0
	print("ground light: noon %.3f, darkest %.3f at %.3f (%.0f%%)" % [noon, darkest, darkest_at, 100.0 * darkest / noon])
	check(darkest >= DayCycle.NIGHT_FLOOR * noon, "the darkest moment is at least %.0f%% of noon's light (%.0f%% at %.3f)" % [100.0 * DayCycle.NIGHT_FLOOR, 100.0 * darkest / noon, darkest_at])
	var lamp: OmniLight3D = day().get_node("NightLight") as OmniLight3D
	set_time(MIDNIGHT)
	check(lamp.visible and lamp.light_energy > 0.5 and not lamp.shadow_enabled, "at night a small light with no shadow shines over the tamer (%.2f)" % lamp.light_energy)
	var over: Vector3 = lamp.global_position - screen().tamer().drawn_position()
	check(Vector2(over.x, over.z).length() < 0.05 and over.y > 1.6 and over.y < lamp.omni_range * 0.6, "the night light is right over the tamer (%s)" % over)
	set_time(NOON)
	check(not lamp.visible, "by day the night light is off")
	set_time(DayCycle.START_TIME)


## Only the street lamp's glass (TownLayout.LAMP_MODEL) is lit by the glow shader: its warm vertices, up in the lantern.
func the_lamp_glass_is_what_glows() -> void:
	var mesh: Mesh = PropRows.prop_mesh(TownLayout.LAMP_MODEL)
	var glass: int = 0
	var low_glass: int = 0
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var colours: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		for i: int in colours.size():
			if PropRows.is_glass(colours[i]):
				glass += 1
				if points[i].y < 2.4:
					low_glass += 1
	check(glass >= 8, "the lamp's glass is found by its colour (%d points)" % glass)
	check(low_glass == 0, "nothing below the lantern glows (%d points)" % low_glass)
	var row: MultiMeshInstance3D = props().get_node(PropRows.row_name(TownLayout.LAMP_MODEL)) as MultiMeshInstance3D
	var look: ShaderMaterial = row.material_override as ShaderMaterial
	check(look != null and look.shader.resource_path == PropRows.GLOW_SHADER, "the lamp row draws with the glow material")


func the_glow_shader_and_code_agree() -> void:
	var include: String = FileAccess.get_file_as_string("res://assets/story/shaders/prop_glow.gdshaderinc")
	check(include.contains("step(0.9, c.r) * step(0.7, c.g) * step(c.b, 0.6)"), "the glow shader finds the glass by the same rule as PropRows.is_glass")


## piece_import.gd may read no game class (it runs while Godot imports), so DayCycle keeps copies
## of its glow name and day strength: they must match.
func the_import_and_the_day_agree_on_the_glow() -> void:
	var import: Dictionary = (load("res://scripts/story/piece_import.gd") as GDScript).get_script_constant_map()
	check(import.get("GLOW_NAME") == DayCycle.GLOW_NAME, "DayCycle's glow name is the import's (%s)" % import.get("GLOW_NAME"))
	check(is_equal_approx(float(import.get("DAY_GLOW", -1.0)), DayCycle.DAY_GLOW), "DayCycle's day glow is the import's (%s)" % import.get("DAY_GLOW"))


## Held at night (screenshots, profiles), the night light still follows the tamer as it walks; it
## stays off through the evening and comes on at dusk.
func a_held_day_keeps_the_night_light_over_the_tamer() -> void:
	var lamp: OmniLight3D = day().get_node("NightLight") as OmniLight3D
	set_time(EVENING)
	check(not lamp.visible, "in the gold evening the night light is still off (night %.2f)" % day().night())
	set_time(DUSK)
	check(lamp.visible and lamp.light_energy > 0.0, "at dusk the night light is on (%.2f)" % lamp.light_energy)
	day().held = true
	set_time(MIDNIGHT)
	var walker: Tamer = screen().tamer()
	walker.place_at(Vector3(6.0, 0.0, -1.0))
	await steps(5)
	await a_drawn_frame()
	var over: Vector3 = lamp.global_position - walker.drawn_position()
	check(Vector2(over.x, over.z).length() < 0.05, "held at night, the light follows the tamer (%s off)" % over)
	check(absf(day().time - MIDNIGHT) < 0.00001, "held, the day stands still (%.5f)" % day().time)
	day().held = false
	set_time(DayCycle.START_TIME)


func lamp_glow_drawn() -> float:
	var row: MultiMeshInstance3D = props().get_node(PropRows.row_name(TownLayout.LAMP_MODEL)) as MultiMeshInstance3D
	return float((row.material_override as ShaderMaterial).get_shader_parameter("glow"))


## How brightly each house's windows glow as drawn now.
## Each house's window material (its "Glow" surface; a painted house has more that follow the day: its lamplit walls, its leaves).
func windows() -> Array[BaseMaterial3D]:
	var out: Array[BaseMaterial3D] = []
	for house: Node in screen().get_node("World/Houses").get_children():
		for material: BaseMaterial3D in DayCycle.glow_materials(house):
			if DayCycle.is_glow(material):
				out.append(material)
				break
	return out


func window_glows() -> Array[float]:
	var out: Array[float] = []
	for material: BaseMaterial3D in windows():
		out.append(material.emission_energy_multiplier)
	return out


func windows_and_lamps_light_up_at_dusk() -> void:
	var houses: int = screen().get_node("World/Houses").get_child_count()
	set_time(NOON)
	await steps(1)
	for window: BaseMaterial3D in windows():
		var glow: float = window.emission_energy_multiplier
		check(is_equal_approx(glow, DayCycle.glow_by_day(window)) and glow <= DayCycle.DAY_GLOW, "at noon the windows have their day glow (%.2f)" % glow)
	# The lamplight painted on a wall is there at midnight and gone at noon.
	for house: Node in screen().get_node("World/Houses").get_children():
		for material: BaseMaterial3D in DayCycle.glow_materials(house):
			if material.resource_name == "Palette":
				check(material.emission_energy_multiplier == 0.0, "at noon no lamplight lies on the walls (%.2f)" % material.emission_energy_multiplier)
	check(lamp_glow_drawn() == 0.0, "at noon the lamps are off (%.2f)" % lamp_glow_drawn())
	check(window_glows().size() == houses, "every house's windows are found (%d)" % window_glows().size())
	for at: float in [DUSK, MIDNIGHT]:
		set_time(at)
		await steps(1)
		for glow: float in window_glows():
			check(glow >= DayCycle.NIGHT_GLOW * 0.95, "at %.2f the windows glow warm (%.2f)" % [at, glow])
		check(lamp_glow_drawn() >= DayCycle.LAMP_GLOW * 0.95, "at %.2f the lamps are lit (%.2f)" % [at, lamp_glow_drawn()])
	var sound: StorySound = screen().get_node("World/Sound") as StorySound
	set_time(MIDNIGHT)
	var midnight_birds: float = sound.daylight
	set_time(NOON)
	check(midnight_birds < 0.1 and sound.daylight > 0.9, "the birds follow the day: daylight %.2f at midnight, %.2f at noon" % [midnight_birds, sound.daylight])
	set_time(MORNING)
	await steps(1)
	for glow: float in window_glows():
		check(glow < DayCycle.DAY_GLOW + 0.05, "after dawn the windows are back to their day glow (%.2f)" % glow)
	check(lamp_glow_drawn() < 0.05, "after dawn the lamps go off (%.2f)" % lamp_glow_drawn())
	set_time(DayCycle.START_TIME)


## The windows' glow as drawn on house `index` now (its see-through copy while it fades).
func drawn_window_glow(index: int) -> float:
	var house: Node = screen().get_node("World/Houses").get_child(index)
	for found: Node in house.find_children("*", "MeshInstance3D", true, false):
		var shape: MeshInstance3D = found as MeshInstance3D
		for s: int in shape.mesh.get_surface_count():
			var own: BaseMaterial3D = shape.mesh.surface_get_material(s) as BaseMaterial3D
			var drawn: Material = shape.get_active_material(s)
			if own != null and own.resource_name == DayCycle.GLOW_NAME and drawn != null:
				if drawn is ShaderMaterial:
					return float((drawn as ShaderMaterial).get_shader_parameter(&"emission_energy"))
				return (drawn as BaseMaterial3D).emission_energy_multiplier
	return -1.0


## A house that fades while it is night keeps the night's glow in the walls that stay, follows
## the day as it turns to morning while still faded, and a faded lamp at night still glows.
func a_house_faded_at_night_keeps_its_night_glow() -> void:
	var fader: SeeThrough = screen().see_through()
	var walker: Tamer = screen().tamer()
	var house: Vector3 = TownLayout.HOUSES[0][1]
	set_time(MIDNIGHT)
	day().set_process(false)
	walker.place_at(Vector3(house.x - 0.5, 0.0, TownLayout.house_box(0).position.z - 0.5))
	screen().camera().snap()
	await steps(STEPS_PER_SECOND)
	var fade: float = fader.fade_of(screen().get_node("World/Houses").get_child(0))
	check(fade > 0.5, "the house in front of the tamer fades (%.2f)" % fade)
	var night_glow: float = drawn_window_glow(0)
	check(absf(night_glow - DayCycle.NIGHT_GLOW) < 0.05, "faded at night, the windows in the walls that stay keep the night glow (%.2f, wanted %.2f)" % [night_glow, DayCycle.NIGHT_GLOW])
	set_time(NOON)
	await steps(3)
	await a_drawn_frame()
	var noon_glow: float = drawn_window_glow(0)
	var by_day: float = DayCycle.glow_by_day(windows()[0])
	check(absf(noon_glow - by_day) < 0.05, "still faded at noon, its windows follow the day (%.2f, wanted %.2f)" % [noon_glow, by_day])
	walker.place_at(Vector3(house.x - 0.5, 0.0, TownLayout.house_box(0).end.z + 1.5))
	await steps(STEPS_PER_SECOND)
	check(is_equal_approx(drawn_window_glow(0), by_day), "solid again, it has its own glow (%.2f)" % drawn_window_glow(0))
	# A faded lamp's see-through copy glows like the row.
	set_time(MIDNIGHT)
	props().set_faded(TownLayout.LAMP_MODEL, 0, 0.7)
	var ghost: MeshInstance3D = props().ghost_of(TownLayout.LAMP_MODEL, 0)
	var ghost_look: ShaderMaterial = ghost.material_override as ShaderMaterial if ghost != null else null
	check(ghost_look != null and float(ghost_look.get_shader_parameter("glow")) >= DayCycle.LAMP_GLOW * 0.95, "a faded lamp still glows at night")
	set_time(NOON)
	check(ghost_look != null and float(ghost_look.get_shader_parameter("glow")) == 0.0, "a faded lamp is off at noon")
	props().set_faded(TownLayout.LAMP_MODEL, 0, 0.0)
	day().set_process(true)
	set_time(DayCycle.START_TIME)
