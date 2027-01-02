extends GameTest
## Story Mode's waters mirror the hour's sky (WaterSky, water_sky.gdshaderinc; docs/art-style.md, "Water"): the project
## holds every global the shaders read, each hour hands over its own sky, every kind of water reads it and draws no second
## shine of the engine's over it, puddles are water, and a fight's creek takes its own place's sky.

const SHADERS: Dictionary[String, String] = {
	"the pond": "res://assets/story/shaders/pond_water.gdshader", "the river": "res://assets/story/shaders/river_water.gdshader",
	"a puddle": "res://assets/story/shaders/water_mark.gdshader", "the brook": "res://assets/story/places/shellport/brook.gdshader",
	"the cove's sea": "res://assets/story/places/moonwater-cove/tide.gdshader",
}
const INCLUDE: String = "res://assets/story/shaders/water_sky.gdshaderinc"
const GROUND: String = "res://assets/titans/look/look_ground.gdshader"
const MARKED: Dictionary[String, int] = {"shellport": 5, "cinder-hollow": 3}


func run() -> void:
	the_project_holds_every_global()
	each_hour_has_its_own_sky()
	every_water_reads_it()
	puddles_are_water()
	await a_fights_creek_has_its_places_sky()


func the_project_holds_every_global() -> void:
	var names: Array[StringName] = []
	for found: RegExMatch in RegEx.create_from_string("global uniform vec3 ([a-z_]+);").search_all(FileAccess.get_file_as_string(INCLUDE)):
		names.append(StringName(found.get_string(1)))
	check(names.size() == 5, "the waters read five globals (%d)" % names.size())
	var noon: Dictionary[StringName, Vector3] = WaterSky.colours_of(DayCycle.values_at(0.5))
	for name: StringName in names:
		var held: Variant = ProjectSettings.get_setting("shader_globals/" + name)
		check(held is Dictionary and (held as Dictionary).get("type") == "vec3", "project.godot has %s" % name)
		check(name == &"water_sun_way" or noon.has(name), "WaterSky hands %s over" % name)
		if held is Dictionary and noon.has(name):
			check(((held as Dictionary)["value"] as Vector3).distance_to(noon[name]) < 0.05, "and it starts as noon's (%s, %s)" % [(held as Dictionary)["value"], noon[name]])


func each_hour_has_its_own_sky() -> void:
	var noon: Dictionary[StringName, Vector3] = WaterSky.colours_of(DayCycle.values_at(0.5))
	var sunset: Dictionary[StringName, Vector3] = WaterSky.colours_of(DayCycle.values_at(0.725))
	var night: Dictionary[StringName, Vector3] = WaterSky.colours_of(DayCycle.values_at(0.92))
	check(noon[&"water_sky_horizon"].z > noon[&"water_sky_horizon"].x, "noon's horizon is blue on the water")
	check(sunset[&"water_sky_horizon"].x > sunset[&"water_sky_horizon"].z * 2.0, "sunset's is warm")
	check(night[&"water_sky_horizon"].length() < noon[&"water_sky_horizon"].length() * 0.3, "night's is dark")
	check(night[&"water_sun"].length() > 0.2 and night[&"water_sun"].length() < noon[&"water_sun"].length(), "the moon sparkles, less than the sun")
	# The light swaps from sun to moon at sunrise and sunset: no sparkle then, so it never jumps across the water.
	for at: float in [0.25, 0.75]:
		check(WaterSky.colours_of(DayCycle.values_at(at))[&"water_sun"].length() < 0.02, "no sparkle as the light changes sides (%.2f)" % at)


func every_water_reads_it() -> void:
	for what: String in SHADERS:
		var code: String = FileAccess.get_file_as_string(SHADERS[what])
		check(code.contains("water_sky.gdshaderinc") and code.contains("LOOK_OUT("), "%s mirrors the hour's sky, in every renderer" % what)
		check(code.contains("specular_disabled") and code.contains("SPECULAR = 0.0;"), "%s has no second shine over it" % what)
	check(FileAccess.get_file_as_string("res://assets/story/shaders/grass_ground.gdshader").contains("weather_mirror(")
			and FileAccess.get_file_as_string("res://assets/story/shaders/weather_ground.gdshaderinc").contains("water_mirror("), "the town's puddles mirror it too")


func puddles_are_water() -> void:
	for id: String in MARKED:
		var place: PlaceArea = PlaceArea.make(id, null, null)
		var wet: int = 0
		var marks: Node3D = PlaceKit.marks(place)
		for found: Node in marks.get_children():
			var look: ShaderMaterial = ((found as MeshInstance3D).mesh as PlaneMesh).material as ShaderMaterial
			# (A mark painted as earth or stone has a shader of its own: test_ground_paint.gd.)
			if look == null or look.shader.resource_path == GroundPaint.MARK_SHADER:
				continue
			wet += 1
			check(look.shader.resource_path == PlaceKit.WATER_MARK_SHADER and look.get_shader_parameter(&"picture") is Texture2D
					and look.get_shader_parameter(&"water_paint") is Texture2D and look.render_priority == -1, "%s: %s has its pictures" % [id, found.name])
		check(wet == MARKED[id], "%s has its %d puddles and shallows (%d)" % [id, MARKED[id], wet])
		marks.free()
		place.free()


func a_fights_creek_has_its_places_sky() -> void:
	var pads: Array[Vector3] = [Vector3(-2.0, 0.0, 0.0), Vector3(2.0, 0.0, 0.0)]
	var seen: Array[Vector3] = []
	for night: bool in [false, true]:
		var fight := Node3D.new()
		root.add_child(fight)
		FightStage.add_to(fight, pads, 0.1, [], 40.0, FightPlaces.where("shellport", true, "", false, null, night))
		await process_frame
		var creek: ShaderMaterial = null
		for found: Node in fight.find_children("*", "MeshInstance3D", true, false):
			var look: ShaderMaterial = (found as MeshInstance3D).get_active_material(0) as ShaderMaterial
			if look != null and look.shader.resource_path == GROUND:
				creek = look
		check(creek != null, "the fight stands on its ground")
		if creek != null:
			var horizon: Vector3 = creek.get_shader_parameter(&"mirror_horizon")
			var sky: ShaderMaterial = (fight.get_node("LookEnvironment") as WorldEnvironment).environment.sky.sky_material as ShaderMaterial
			check(horizon.is_equal_approx(WaterSky.linear(sky.get_shader_parameter(&"horizon_colour"))), "its creek mirrors its own sky")
			check((creek.get_shader_parameter(&"mirror_sun_way") as Vector3).is_equal_approx((fight.get_node("Sun") as Node3D).global_basis.z), "and sparkles towards its own sun")
			seen.append(horizon)
		fight.free()
	check(seen.size() == 2 and seen[1].length() < seen[0].length() * 0.6, "a night fight's creek is dark (%s)" % [seen])
