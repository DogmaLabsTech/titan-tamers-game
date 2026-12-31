extends WildTestKit
## The town's props and Story Mode's moving shaders: every town prop's blocking box holds all of the
## model the tamer could walk into (the sign's board too, so walking into it sideways stops the
## tamer); the water tank and the lamps fade one at a time when they stand in front of the tamer; and
## every moving shader repeats a whole number of times per hour, so Godot's hourly TIME restart
## never shows as a jump.

const SHADERS: String = "res://assets/story/shaders/"
const INCLUDE: String = SHADERS + "town_noise.gdshaderinc"
## The town wind's includes loop by their own rule, every speed a whole number of
## TOWN_WIND_HOUR (one turn an hour). This one defines it; every include that names it is checked.
const WIND_INCLUDE: String = "town_wind.gdshaderinc"
## Below this height a prop must stay inside its blocking box (the tamer is 1.6 m tall).
const HEAD: float = 1.7


func run() -> void:
	# Steers by the compass and checks what the high camera shows, so it opens with that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	prop_blocks_hold_their_models()
	shader_time_never_jumps()
	if not await open_story():
		return
	await sign_board_blocks_sideways()
	await tank_and_lamps_fade()


## Each town prop's model, below head height, stays inside its blocking box (seen from above).
func prop_blocks_hold_their_models() -> void:
	for model: String in TownLayout.PROP_BLOCKS:
		# A prop with no blocking box (the rose arch, walked through) has nothing to stay inside.
		if not TownLayout.prop_blocks(model):
			continue
		var mesh: Mesh = PropRows.prop_mesh(model)
		var block: Array = TownLayout.PROP_BLOCKS[model]
		var half: Vector3 = (block[0] as Vector3) / 2.0
		var middle: Vector3 = block[1]
		var reach := Vector2.ZERO
		for point: Vector3 in mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			if point.y > HEAD:
				continue
			reach.x = maxf(reach.x, absf(point.x - middle.x))
			reach.y = maxf(reach.y, absf(point.z - middle.z))
		check(reach.x <= half.x + 0.03 and reach.y <= half.z + 0.03, "below head height the %s stays inside its blocking box (reaches %.2f x %.2f m, box %.2f x %.2f)" % [model, reach.x, reach.y, half.x, half.z])


## Walks into the start-side sign's board from the east, at board height: it stops the tamer.
func sign_board_blocks_sideways() -> void:
	var sign_spot: Array = []
	for spot: Array in TownLayout.prop_spots():
		if spot[0] == "sign":
			sign_spot = spot
			break
	var box: AABB = TownLayout.prop_box(sign_spot[0], sign_spot[1], sign_spot[2])
	var board_z: float = (sign_spot[1] as Vector3).z + 0.08
	await place(box.end.x + 1.0, board_z)
	await walk(Vector2.LEFT, STEPS_PER_SECOND)
	var at: Vector3 = tamer().global_position
	check(at.x >= box.end.x + TAMER_RADIUS - 0.05, "walking west into the sign's board the tamer stops at it (x %.2f, board ends at %.2f)" % [at.x, box.end.x])


## The tamer stands just north of the water tank, then of a lamp: that one fades (drawn by its own
## see-through copy while its copy in the row is hidden), the others stay solid; walking away
## brings it back.
func tank_and_lamps_fade() -> void:
	var fader: SeeThrough = screen().see_through()
	var props: PropRows = world().get_node("Props") as PropRows
	# Hearthfield's water tank: a big prop that fades.
	var tries: Array[Array] = [["water-tank", 0, Vector2(0.0, -1.55)], [TownLayout.LAMP_MODEL, 1, Vector2(0.0, -0.7)]]
	for one: Array in tries:
		var model: String = one[0]
		var index: int = one[1]
		var foot: Vector3 = props.transform_of(model, index).origin
		var stand: Vector2 = Vector2(foot.x, foot.z) + (one[2] as Vector2)
		await place(stand.x, stand.y)
		await steps(STEPS_PER_SECOND / 2)
		var faded: float = fader.fade_of_prop(model, index, props)
		check(faded > 0.5, "the %s in front of the tamer fades (%.2f)" % [model, faded])
		var ghost: MeshInstance3D = props.ghost_of(model, index)
		check(ghost != null and ghost.visible, "a see-through copy of the %s is drawn" % model)
		if ghost != null:
			# A lamp's copy keeps its glow (the see-through twin of the glow shader); any other prop's
			# keeps the rows' toon shading and its light for the time of day (look_toon_faded).
			var look: ShaderMaterial = ghost.material_override as ShaderMaterial
			var want: String = PropRows.GLOW_FADED_SHADER if model in PropRows.GLOWS[PropRows.TOWN] else PropRows.TOON_FADED_SHADER
			var alpha: float = float(look.get_shader_parameter("alpha")) if look != null else 1.0
			check(look != null and look.shader.resource_path == want and alpha < 0.5, "the %s's copy is see-through (%s, alpha %.2f)" % [model, look.shader.resource_path.get_file() if look != null else "none", alpha])
			if look != null and want == PropRows.TOON_FADED_SHADER:
				for key: StringName in PropRows.TOON_LIGHT:
					check(look.get_shader_parameter(key) == PropRows.toon_material().get_shader_parameter(key), "the %s's copy has the rows' %s" % [model, key])
				# While it stays faded, the time of day moves on: the copy's light follows the rows'.
				var day: DayCycle = world().get_node("DayCycle") as DayCycle
				var was: float = day.time
				day.time = 0.8
				day.apply()
				var rows_shade: Variant = PropRows.toon_material().get_shader_parameter(&"shade_light")
				check(look.get_shader_parameter(&"shade_light") == rows_shade and rows_shade != Vector3.ONE,
					"the %s's copy follows the dusk's shade light (%s)" % [model, look.get_shader_parameter(&"shade_light")])
				day.time = was
				day.apply()
		for other: int in props.count_of(model):
			if other != index:
				check(fader.fade_of_prop(model, other, props) == 0.0, "the %s number %d, not in the way, stays solid" % [model, other])
		await place(stand.x, stand.y + 4.0)
		await steps(STEPS_PER_SECOND / 2)
		check(fader.fade_of_prop(model, index, props) == 0.0, "the %s is solid again once the tamer is clear" % model)
		check(ghost == null or not ghost.visible, "its see-through copy is gone again")


## The shared include loops with Godot's TIME restart; every Story Mode shader uses TIME only
## through the include's looping helpers, or through the town wind's piece_sway, whose speeds are
## all whole turns an hour, or the grass's gusts (town_waves only) or water_at, whose pictures slide a whole number
## of tiles an hour (the pattern below takes only whole numbers), or the weather's rings and drops, checked here too.
func shader_time_never_jumps() -> void:
	var rollover: float = float(ProjectSettings.get_setting("rendering/limits/time/time_rollover_secs", 3600.0))
	var include: String = FileAccess.get_file_as_string(INCLUDE)
	var loop: float = _constant(include, "TOWN_LOOP")
	var cloud: float = _constant(include, "TOWN_CLOUD_CYCLE")
	check(loop == rollover, "the shaders' loop (%.0f s) is Godot's TIME restart (%.0f s)" % [loop, rollover])
	check(cloud > 0.0 and is_zero_approx(fmod(loop, cloud)), "the clouds' drift cycle (%.0f s) fits a whole number of times in the loop" % cloud)
	check(include.contains("round(speed * TOWN_LOOP / TOWN_TAU)"), "waves are rounded to whole turns per loop")
	var gust: String = include.substr(include.find("float town_grass_gust("))
	gust = gust.left(gust.find("\n}"))
	check(gust.count("time") == 1 + gust.count("town_wave(time,") and gust.contains("town_wave(time,"), "the grass's gusts move only by town_wave")
	var water: String = FileAccess.get_file_as_string(SHADERS + "water_paint.gdshaderinc")
	check(water.contains("fract(tiles * time / TOWN_LOOP)"), "the water's pictures slide by tiles an hour")
	var weather: String = FileAccess.get_file_as_string(SHADERS + "weather_ground.gdshaderinc")
	var drops: float = float(RegEx.create_from_string("RING_RATE = ([\\d.]+) / 3600.0;").search(weather).get_string(1))
	check(is_zero_approx(fmod(drops, _constant(weather, "RING_SPOTS"))), "the rain's rings take whole rounds an hour (%.0f drops)" % drops)
	check(FileAccess.get_file_as_string(SHADERS + "rain.gdshader").contains("fract(round(way * TOWN_LOOP / box) * (time / TOWN_LOOP))"), "the drops slide through their box whole times an hour")
	var checked: int = 0
	for file: String in DirAccess.get_files_at(SHADERS):
		if not file.ends_with(".gdshader"):
			continue
		var text: String = _without_comments(FileAccess.get_file_as_string(SHADERS + file))
		var looped := RegEx.create_from_string("town_wave\\(TIME,|town_cloud_shade\\([^;]*?, TIME\\)|TIME \\* town_loop_rate\\(|piece_sway\\([^;]*?, TIME\\)|town_grass_gust\\([^;]*?, TIME\\)|weather_rings\\([^;]*?, TIME\\)|rain_slide\\([^;]*?, TIME\\)|water_at\\([^;]*?, vec2\\(-?\\d+\\.0, -?\\d+\\.0\\), TIME\\)")
		var raw: String = looped.sub(text, "", true)
		check(not raw.contains("TIME"), "%s uses TIME only through the looping helpers" % file)
		checked += 1
	check(checked >= 8, "every Story Mode shader was read (%d)" % checked)
	_wind_loops(rollover)


## The wind's includes: one turn an hour is TAU / the rollover, and every place `time` turns
## something it is `time * TOWN_WIND_HOUR * <whole number>` (nothing multiplied on after it), and
## `time` goes into no other function (a sin, mod or fract of raw time would jump).
func _wind_loops(rollover: float) -> void:
	var wind: String = _without_comments(FileAccess.get_file_as_string(SHADERS + WIND_INCLUDE))
	var hour: RegExMatch = RegEx.create_from_string("const float TOWN_WIND_HOUR = ([0-9.]+) / ([0-9.]+);").search(wind)
	check(hour != null and is_equal_approx(float(hour.get_string(1)), TAU) and float(hour.get_string(2)) == rollover, "the wind's hour is one turn per TIME restart")
	var speed := RegEx.create_from_string("time \\* TOWN_WIND_HOUR \\* ([0-9]+(?:\\.0*)?)(?!\\s*[*/.0-9])")
	var raw := RegEx.create_from_string("[a-z_]+\\(\\s*time\\b(?!\\s*\\*)")
	var read: int = 0
	for file: String in DirAccess.get_files_at(SHADERS):
		if not file.ends_with(".gdshaderinc"):
			continue
		var text: String = _without_comments(FileAccess.get_file_as_string(SHADERS + file))
		if not text.contains("TOWN_WIND_HOUR"):
			continue
		read += 1
		var turns: int = speed.search_all(text).size()
		var bare: int = RegEx.create_from_string("time \\*").search_all(text).size()
		check(bare == turns, "%s turns things with time only at whole turns an hour (%d of %d)" % [file, turns, bare])
		for found: RegExMatch in raw.search_all(text):
			check(found.get_string().begins_with("town_gust("), "%s: raw time goes into %s" % [file, found.get_string()])
	check(read >= 1, "the wind's include was read (%d)" % read)


func _constant(text: String, name: String) -> float:
	var found: RegExMatch = RegEx.create_from_string("const float %s = ([0-9.]+);" % name).search(text)
	return float(found.get_string(1)) if found != null else -1.0


func _without_comments(text: String) -> String:
	return RegEx.create_from_string("//[^\\n]*").sub(text, "", true)
