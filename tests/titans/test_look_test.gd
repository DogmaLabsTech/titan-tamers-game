extends GameTest
## The look test (scenes/titans/look_test.tscn) holds the style's light, the tamer and Diamondknite
## on the style's land and grass under a painted sky; the grass is the same field every run, stands
## on the land and keeps off the two's feet and the bare earth.

const SCENE: String = "res://scenes/titans/look_test.tscn"
const LOD_KIT: GDScript = preload("res://tests/titans/look_lod_kit.gd")


func run() -> void:
	var look: LookTest = (load(SCENE) as PackedScene).instantiate() as LookTest
	root.add_child(look)
	await process_frame
	_check_light(look)
	check(look.titan().titan_id == "diamondknite" and look.titan().get_child_count() > 0,
		"Diamondknite's model is loaded")
	var tamer: AnimationPlayer = look.tamer_player()
	check(tamer != null and tamer.current_animation == "idle", "the tamer plays idle")
	check(look.play_tamer(&"run") and tamer.current_animation == "run", "the tamer can play another move")
	check(not look.play_tamer(&"backflip"), "a move the tamer does not have is refused")
	_check_toon(look)
	_check_grass(look)
	_check_props(look)
	_check_land(look)
	look.set_orbit(90.0)
	check(is_equal_approx((look.get_node("CameraPivot") as Node3D).rotation_degrees.y, 90.0),
		"the camera turns round the two")
	look.free()


func _check_light(look: LookTest) -> void:
	var env: Environment = (look.get_node("LookEnvironment") as WorldEnvironment).environment
	var sky_material: ShaderMaterial = env.sky.sky_material as ShaderMaterial if env.sky != null else null
	check(env.background_mode == Environment.BG_SKY and sky_material != null
		and sky_material.shader.resource_path == LookLight.SKY_SHADER
		and sky_material.get_shader_parameter(&"land_noise_map") == LookLand.noise_map(),
		"the look test has the painted sky, with its noise picture")
	check(env.tonemap_mode == Environment.TONE_MAPPER_AGX and env.fog_enabled, "AgX tonemap and haze are on")
	var sun: DirectionalLight3D = look.get_node("Sun") as DirectionalLight3D
	check(sun.shadow_enabled and sun.rotation_degrees.is_equal_approx(LookLight.SUN_ROTATION),
		"the sun casts shadows from the style's angle")
	var rim: DirectionalLight3D = look.get_node("RimLight") as DirectionalLight3D
	# A light shines along its -z: from behind the two (far side, -z) towards the camera (+z).
	check(not rim.shadow_enabled and -rim.global_basis.z.z > 0.5, "the rim light shines from behind, without shadows")
	check(rim.sky_mode == DirectionalLight3D.SKY_MODE_LIGHT_ONLY and sun.sky_mode != DirectionalLight3D.SKY_MODE_LIGHT_ONLY,
		"the sky's glow follows the sun, never the rim light")


## Every surface of the tamer and the titan is drawn with the toon shader, keeping its painted
## texture (and normal map where it had one); shiny parts get a highlight, skin and cloth none.
func _check_toon(look: LookTest) -> void:
	for model: Node in [look.get_node("Tamer"), look.titan()]:
		var shader: String = LookToon.TITAN_SHADER if model == look.titan() else LookToon.HERO_SHADER
		var surfaces: int = 0
		var toon: int = 0
		var textured: int = 0
		var mapped: int = 0
		for node: Node in model.find_children("*", "MeshInstance3D", true, false):
			var mesh_node := node as MeshInstance3D
			for s: int in mesh_node.mesh.get_surface_count():
				surfaces += 1
				var own := mesh_node.mesh.surface_get_material(s) as BaseMaterial3D
				var drawn := mesh_node.get_active_material(s) as ShaderMaterial
				if drawn == null or drawn.shader.resource_path != shader:
					continue
				toon += 1
				if own.albedo_texture == null or drawn.get_shader_parameter(&"albedo_texture") == own.albedo_texture:
					textured += 1
				if not own.normal_enabled or drawn.get_shader_parameter(&"normal_texture") == own.normal_texture:
					mapped += 1
		check(surfaces > 0 and toon == surfaces and textured == surfaces and mapped == surfaces,
			"%s: every surface uses the toon shader with its own texture and normal map (%d of %d toon)" % [model.name, toon, surfaces])
	var skin: ShaderMaterial = (look.get_node("Tamer").find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D).get_active_material(0) as ShaderMaterial
	check(skin != null and float(skin.get_shader_parameter(&"shine")) == 0.0, "the tamer's matte paint gets no highlight")
	var gold := StandardMaterial3D.new()
	gold.roughness = 0.3
	gold.metallic = 1.0
	check(float(LookToon.toon_of(gold).get_shader_parameter(&"shine")) > 0.4, "metal gets a highlight")
	var painted := StandardMaterial3D.new()
	painted.vertex_color_use_as_albedo = true
	painted.vertex_color_is_srgb = true
	painted.uv1_scale = Vector3(3.0, 2.0, 1.0)
	painted.uv1_offset = Vector3(0.25, 0.5, 0.0)
	var painted_toon: ShaderMaterial = LookToon.toon_of(painted)
	check(painted_toon.get_shader_parameter(&"use_vertex_colour") == true
		and painted_toon.get_shader_parameter(&"vertex_colour_srgb") == true,
		"sRGB vertex colours (the town pieces') stay sRGB in the toon shading")
	check(painted_toon.get_shader_parameter(&"uv_scale") == painted.uv1_scale
		and painted_toon.get_shader_parameter(&"uv_offset") == painted.uv1_offset,
		"a tiled texture keeps its tiling in the toon shading")
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var holder := MeshInstance3D.new()
	holder.mesh = BoxMesh.new()
	holder.material_override = glass
	check(LookToon.apply(holder) == 0 and holder.get_active_material(0) == glass, "a see-through material keeps its own")
	holder.free()


## Trees, rocks, flowers and tall clumps: rocks and clumps one draw call a kind, trees and flowers
## with their level of detail (a cheap far tree, fewer far flowers), all of them planted, the same
## field every run, nothing on the bare earth or at the models' feet, and the flowers swaying in the
## grass's own wind.
func _check_props(look: LookTest) -> void:
	var counts: Dictionary[String, int] = {"BigRocks": LookProps.BIG_ROCKS.size(), "SmallRocks": LookProps.SMALL_ROCKS.size()}
	var clear: Array[Vector2] = look.clear_spots()
	var planted: Dictionary = LookProps.plants(LookTest.GRASS_SEED, clear)
	var flower_count: int = (planted.flowers as Array).size()
	counts["TallGrass"] = (planted.tall as Array).size()
	var props: Node = look.get_node("Props")
	check(props.get_child_count() == counts.size() + 2, "the props are trees, flowers and %d MultiMeshes" % counts.size())
	var tree_issues: PackedStringArray = LOD_KIT.tree_issues(props.get_node("Trees"), LookProps.spot_transforms(LookProps.TREES))
	check(tree_issues.is_empty(), "every tree is drawn near as the full tree and far as the cheap far tree: %s" % ", ".join(tree_issues))
	# The far tree alone with no shadow rows (LookProps.trees without near or crown_shadows): its
	# trunk casts the shadow, so such trees never float.
	var far_only: Node3D = LookProps.trees("FarOnly", LookProps.spot_transforms(LookProps.TREES), false, false, Vector2.ZERO, false)
	var far_issues: PackedStringArray = LOD_KIT.tree_issues(far_only, LookProps.spot_transforms(LookProps.TREES), Vector2.ZERO, false)
	check(far_issues.is_empty(), "the far tree alone casts its trunk's shadow: %s" % ", ".join(far_issues))
	far_only.free()
	var kept: int = 0
	for custom: Color in planted.flower_colours:
		if custom.a < LookLod.FLOWER_KEEP:
			kept += 1
	var flower_issues: PackedStringArray = LOD_KIT.flower_issues(props.get_node("Flowers"), flower_count, kept)
	check(flower_issues.is_empty() and kept < flower_count / 2, "far off only %d of the %d flowers are drawn: %s"
		% [kept, flower_count, ", ".join(flower_issues)])
	for kind: String in counts:
		var field: MultiMeshInstance3D = props.get_node_or_null(kind) as MultiMeshInstance3D
		check(field != null and field.multimesh.instance_count == counts[kind] and field.multimesh.mesh != null,
			"%s: all %d planted" % [kind, counts[kind]])
	check(flower_count > 1500 and counts.TallGrass > 80, "the field has flower patches (%d) and tall clumps (%d)"
		% [flower_count, counts.TallGrass])
	check(planted == LookProps.plants(LookTest.GRASS_SEED, clear), "the same seed plants the same flowers and clumps")
	var pink: int = 0
	for colour: Color in planted.flower_colours:
		if colour.r > 0.7 and colour.g < 0.3:
			pink += 1
	check(pink > 300 and pink < flower_count - 300, "flowers come in more than one colour (%d pink)" % pink)
	var worst_earth: float = INF
	var nearest_foot: float = INF
	for spot: Transform3D in (planted.flowers as Array[Transform3D]) + (planted.tall as Array[Transform3D]):
		var at := Vector2(spot.origin.x, spot.origin.z)
		worst_earth = minf(worst_earth, LookLand.earth_reach(at))
		for foot: Vector2 in clear:
			nearest_foot = minf(nearest_foot, at.distance_to(foot))
	check(worst_earth >= LookProps.EARTH_GAP and nearest_foot >= LookProps.CLEAR,
		"no flower or clump on the bare earth (closest %.2f m) or at a foot (closest %.2f m)" % [worst_earth, nearest_foot])
	var models: Array[Vector2] = []
	for model: Node3D in [look.get_node("Tamer") as Node3D, look.titan()]:
		models.append(Vector2(model.position.x, model.position.z))
	var crowded: float = INF
	for spot: Vector4 in LookProps.TREES + LookProps.BIG_ROCKS + LookProps.SMALL_ROCKS:
		for model: Vector2 in models:
			crowded = minf(crowded, Vector2(spot.x, spot.y).distance_to(model))
		check(LookLand.earth_reach(Vector2(spot.x, spot.y)) > 0.3, "the tree or rock at (%.1f, %.1f) stands off the path" % [spot.x, spot.y])
	check(crowded > 2.0, "trees and rocks keep 2 m from the two models (closest %.2f m)" % crowded)
	var inside: float = INF
	for spot: Transform3D in (planted.flowers as Array[Transform3D]) + (planted.tall as Array[Transform3D]):
		for foot: Vector3 in LookProps.footprints():
			inside = minf(inside, Vector2(spot.origin.x, spot.origin.z).distance_to(Vector2(foot.x, foot.y)) - foot.z)
	check(inside >= 0.0, "no flower or clump grows inside a tree's or rock's foot (closest %.2f m outside)" % inside)
	for path: String in [LookGrass.SHADER, LookProps.FLOWERS_SHADER]:
		check((load(path) as Shader).code.contains(LookProps.WIND_INCLUDE), "%s sways in the shared wind" % path.get_file())
	# One wind setting reaches the grass, the tall clumps and the flowers alike.
	var swaying: int = LookProps.set_wind(look, &"gust", 0.3)
	var gusts: Array = []
	for path: String in ["Grass/Near", "Grass/Far", "Props/TallGrass", "Props/Flowers/Near0", "Props/Flowers/Far0"]:
		gusts.append(((look.get_node(path) as GeometryInstance3D).material_override as ShaderMaterial).get_shader_parameter(&"gust"))
	check(swaying == 4 and gusts == [0.3, 0.3, 0.3, 0.3, 0.3], "a gust set once reaches grass, clumps and flowers (%d materials: %s)"
		% [swaying, gusts])
	LookProps.set_wind(look, &"gust", null)


func _check_grass(look: LookTest) -> void:
	var near: MultiMeshInstance3D = look.get_node("Grass/Near") as MultiMeshInstance3D
	var far: MultiMeshInstance3D = look.get_node("Grass/Far") as MultiMeshInstance3D
	check(near.multimesh.instance_count == LookGrass.NEAR_CLUMPS and far.multimesh.instance_count == LookGrass.FAR_CLUMPS,
		"all clumps are planted, near %d and far %d (got %d, %d)" % [LookGrass.NEAR_CLUMPS, LookGrass.FAR_CLUMPS,
			near.multimesh.instance_count, far.multimesh.instance_count])
	var clear: Array[Vector2] = look.clear_spots()
	var spots: Array[Transform3D] = LookGrass.spots_of(LookTest.GRASS_SEED, clear)
	check(spots.size() == LookGrass.NEAR_CLUMPS + LookGrass.FAR_CLUMPS and spots == LookGrass.spots_of(LookTest.GRASS_SEED, clear),
		"the same seed plants the same field")
	var nearest_foot: float = INF
	var nearest_earth: float = INF
	var off_land: float = 0.0
	# The ground as drawn: roots are checked against its triangles, not the smooth land under them.
	var ground: MeshInstance3D = LookGround.make()
	var drawn: TriangleMesh = ground.mesh.generate_triangle_mesh()
	ground.free()
	var counted: int = 0
	var farthest: float = 0.0
	var smallest_far: float = INF
	for spot: Transform3D in spots:
		var at := Vector2(spot.origin.x, spot.origin.z)
		for foot: Vector2 in clear:
			nearest_foot = minf(nearest_foot, at.distance_to(foot))
		nearest_earth = minf(nearest_earth, LookLand.earth_reach(at))
		counted += 1
		if counted % 20 == 0:
			var hit: Dictionary = drawn.intersect_ray(Vector3(at.x, 100.0, at.y), Vector3.DOWN)
			var ground_y: float = (hit.position as Vector3).y if not hit.is_empty() else INF
			off_land = maxf(off_land, absf(spot.origin.y + LookGrass.ROOT_SINK - ground_y))
		farthest = maxf(farthest, at.length())
		if at.length() > LookGrass.FAR_RADIUS - 1.0:
			smallest_far = minf(smallest_far, spot.basis.get_scale().x)
	check(nearest_foot >= LookGrass.CLEAR, "no clump grows on a foot or the tail (nearest %.2f m)" % nearest_foot)
	check(nearest_earth >= LookGrass.EARTH_GAP, "no clump grows on the bare earth (nearest %.2f m from it)" % nearest_earth)
	check(off_land < 0.001, "every clump's root is on the drawn ground, near and far (worst %.4f m off, every 20th clump)" % off_land)
	check(farthest <= LookGrass.FAR_RADIUS and smallest_far < 0.2,
		"the grass ends at %.1f m, shrunk to almost nothing there (smallest %.2f)" % [farthest, smallest_far])


## The ground is LookGround's disc on the land; the shaders' copy of the land's numbers (the bare
## earth, the path, and the field's light and dark patches) matches LookLand's, and the noise picture in the repo is the one LookLand makes.
func _check_land(look: LookTest) -> void:
	var ground: MeshInstance3D = look.get_node("Ground") as MeshInstance3D
	var points: PackedVector3Array = ground.mesh.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	var off: float = 0.0
	for i: int in range(0, points.size(), 97):
		var p: Vector3 = points[i]
		off = maxf(off, absf(p.y - LookLand.height(Vector2(p.x, p.z))))
	check(off < 0.001, "the ground's points are on the land (worst %.4f m off)" % off)
	var flat: float = 0.0
	for foot: Vector2 in look.clear_spots():
		flat = maxf(flat, absf(LookLand.height(foot)))
	check(flat < 0.001, "the land is flat where the models stand (%.4f m)" % flat)
	var code: String = FileAccess.get_file_as_string("res://assets/titans/look/look_land.gdshaderinc")
	check(_vec2_const(code, "PATCH_CENTRE").is_equal_approx(LookLand.PATCH_CENTRE)
		and _vec2_const(code, "PATCH_HALF").is_equal_approx(LookLand.PATCH_HALF)
		and is_equal_approx(_float_const(code, "PATH_HALF_WIDTH"), LookLand.PATH_HALF_WIDTH)
		and is_equal_approx(_float_const(code, "PATH_FROM_Z"), LookLand.PATH_FROM_Z),
		"the shaders paint the bare earth where LookLand keeps the grass off it")
	check(code.contains("path_line = vec4(%s, %s, %s, %s)" % [LookLand.PATH["shift"], LookLand.PATH["slope"], LookLand.PATH["bend"], LookLand.PATH["wave"]])
		and code.contains("return q.x - (line.x + line.y * q.y + line.z * sin(q.y * line.w));"),
		"the shaders and LookLand bend the path the same way")
	# The look test's own path, worked out by hand: at z -10 its middle is here.
	var middle := Vector2(-0.5 + 0.22 * -10.0 + 1.1 * sin(-10.0 * 0.16), -10.0)
	check(is_equal_approx(LookLand.earth_reach(middle), -LookLand.PATH_HALF_WIDTH) and LookLand.water_reach(middle) == INF,
		"the look test keeps its path, and has no creek (%.3f)" % LookLand.earth_reach(middle))
	var script: String = FileAccess.get_file_as_string("res://scripts/titans/look_land.gd")
	for pair: Array in [["float land_soft(", "static func soft("], ["float field_tint(", "static func field_tint("]]:
		var in_shader: Array[float] = _numbers(_body(code, pair[0]))
		var in_script: Array[float] = _numbers(_body(script, pair[1]))
		check(not in_shader.is_empty() and in_shader == in_script,
			"the shaders and LookLand make the field's patches with the same numbers (%s: %s against %s)"
			% [pair[1], in_shader, in_script])
	var kept: Image = LookLand.noise_map().get_image()
	kept.decompress()
	kept.clear_mipmaps()
	kept.convert(Image.FORMAT_L8)
	check(kept.get_data() == LookLand.make_image().get_data(), "the noise picture in the repo is the one LookLand makes")


## The text of the function that starts at `head` in `code`, up to the next blank line.
func _body(code: String, head: String) -> String:
	var from: int = code.find(head)
	if from < 0:
		return ""
	var to: int = code.find("\n\n", from)
	return code.substr(from, (to if to >= 0 else code.length()) - from)


## The different numbers (with a decimal point) in `text`, sorted.
func _numbers(text: String) -> Array[float]:
	var out: Array[float] = []
	for found: RegExMatch in RegEx.create_from_string("-?[0-9]+\\.[0-9]+").search_all(text):
		var n: float = found.get_string().to_float()
		if not out.has(n):
			out.append(n)
	out.sort()
	return out


func _vec2_const(code: String, const_name: String) -> Vector2:
	var found: RegExMatch = RegEx.create_from_string("const vec2 %s = vec2\\(([-0-9.]+), ([-0-9.]+)\\);" % const_name).search(code)
	check(found != null, "look_land.gdshaderinc has %s" % const_name)
	return Vector2(found.get_string(1).to_float(), found.get_string(2).to_float()) if found != null else Vector2.INF


func _float_const(code: String, const_name: String) -> float:
	var found: RegExMatch = RegEx.create_from_string("const float %s = ([-0-9.]+);" % const_name).search(code)
	check(found != null, "look_land.gdshaderinc has %s" % const_name)
	return found.get_string(1).to_float() if found != null else INF
