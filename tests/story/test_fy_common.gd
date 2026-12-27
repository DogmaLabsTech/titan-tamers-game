extends GameTest
## What the towns and the fight stages share. What stands between the
## camera and the tamer fades as a cutaway: pixels left out, never a see-through sheet with its inside
## faces showing (SeeThrough, see_through.gdshaderinc). A made-up save of its own, never the player's.

const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first", "tide", "ember", "gale", "star"]}'
const FADED_SHADERS: Array[String] = [SeeThrough.FADED_SHADER, SeeThrough.TWO_SIDED_SHADER, SeeThrough.WIND_FADED_SHADER,
		PropRows.TOON_FADED_SHADER, PropRows.GLOW_FADED_SHADER]

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/fy-common-save.json" % checkout
	faded_twins_look_like_their_own()
	fading_never_blends()
	await roofs_are_cut_away()
	await merged_shadows_are_cut_too()
	glow_keeps_its_colour()
	clear()
	the_budget_tool_finds_the_worst()
	fight_ground_has_no_strokes()
	fights_have_their_own_layout()
	nothing_stands_on_the_path()
	a_rail_across_the_path_is_caught()
	await landmarks_stand_clear_of_the_bars()


func write(text: String) -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(text)
	out.close()
	GameSave.of(root).use_file(file)


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func faded_twins_look_like_their_own() -> void:
	var own := StandardMaterial3D.new()
	own.albedo_color = Color(0.2, 0.5, 0.9)
	own.vertex_color_use_as_albedo = true
	own.roughness = 0.4
	var twin: ShaderMaterial = SeeThrough._faded_twin(own) as ShaderMaterial
	check(twin != null and twin.shader.resource_path == SeeThrough.FADED_SHADER, "a solid wall gets the cutaway shader")
	check(twin.get_shader_parameter(&"albedo_colour") == own.albedo_color and twin.get_shader_parameter(&"use_vertex_colour") == true \
			and is_equal_approx(float(twin.get_shader_parameter(&"roughness")), 0.4), "with the wall's own colours and roughness")
	own.cull_mode = BaseMaterial3D.CULL_DISABLED
	check((SeeThrough._faded_twin(own) as ShaderMaterial).shader.resource_path == SeeThrough.TWO_SIDED_SHADER, "a two-sided one stays two-sided")
	own.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	check((SeeThrough._faded_twin(own) as ShaderMaterial).shader.resource_path == SeeThrough.GLASS_SHADER, "glass stays glass")
	own.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	check(SeeThrough._faded_twin(own) is BaseMaterial3D, "an added light shaft keeps its own kind (it dims whole)")


func fading_never_blends() -> void:
	for path: String in FADED_SHADERS:
		var code: String = FileAccess.get_file_as_string(path)
		check(not code.contains("ALPHA =") and not code.contains("blend_mix"), "%s leaves pixels out, it does not blend" % path.get_file())
	var cut: String = FileAccess.get_file_as_string("res://assets/story/shaders/see_through.gdshaderinc")
	check(cut.contains("lod_shadow_pass(projection)"), "what is cut away throws no shadow on the tamer")


## Behind Shellport's shop: every surface of it is drawn by its faded twin, which knows where the tamer
## stands now (its hole follows the tamer), and its own materials come back after.
func roofs_are_cut_away() -> void:
	write(SAVE)
	# Opens with the high camera: what it checks is that camera's, or it walks by its fixed north.
	FollowCamera.opens_with = FollowCamera.HIGH
	await router.go("story")
	await settle()
	var screen: StoryScreen = current_scene as StoryScreen
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	travel.go_now("shellport")
	await wait_frames(3)
	var houses: HouseLife = travel.place.houses
	var shop: Node3D = houses.get_child(houses.buildings.find("shop")) as Node3D
	var size: Vector3 = houses.shapes[houses.buildings.find("shop")]["size"]
	screen.tamer().place_at(shop.global_position - Vector3(0.0, 0.0, size.z / 2.0 + 0.6))
	screen.camera().snap()
	await steps(40)
	check(screen.see_through().fade_of(shop) > 0.6, "the shop fades with the tamer behind it")
	var twins: int = 0
	var shadows: int = 0
	for found: Node in shop.find_children("*", "MeshInstance3D", true, false):
		var shape := found as MeshInstance3D
		for i: int in shape.mesh.get_surface_count():
			var twin: ShaderMaterial = shape.get_surface_override_material(i) as ShaderMaterial
			if twin == null:
				continue
			twins += 1
			shadows += 1 if shape.name == BuildingList.SHADOW_NODE else 0
			check(is_equal_approx(float(twin.get_shader_parameter(&"fade")), 1.0), "%s is fully cut away" % shape.name)
			check((twin.get_shader_parameter(&"tamer_at") as Vector3).distance_to(screen.tamer().drawn_position()) < 0.3, "%s's hole is round the tamer" % shape.name)
	check(twins > 0 and shadows > 0, "the shop and its shadow copy are drawn by their twins (%d, %d)" % [twins, shadows])
	screen.tamer().place_at(PlaceMaps.start("shellport"))
	screen.camera().snap()
	await steps(40)
	for found: Node in shop.find_children("*", "MeshInstance3D", true, false):
		for i: int in (found as MeshInstance3D).mesh.get_surface_count():
			check((found as MeshInstance3D).get_surface_override_material(i) == null, "%s has its own material back" % found.name)
	await door_words_go_too(screen)
	await router.go("menu")
	await settle()


## Behind Galecrest's gym: the words over its door go with the wall they hang on, and come back after.
func door_words_go_too(screen: StoryScreen) -> void:
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	travel.go_now("galecrest")
	await wait_frames(3)
	var houses: HouseLife = travel.place.houses
	var index: int = houses.buildings.find("gym")
	var gym: Node3D = houses.get_child(index) as Node3D
	var words: Label3D = gym.get_node_or_null("DoorSign") as Label3D
	check(words != null and words.layers == 1, "Galecrest's gym has words over its door")
	if words == null:
		return
	screen.tamer().place_at(gym.global_position - Vector3(0.0, 0.0, (houses.shapes[index]["size"] as Vector3).z / 2.0 + 0.6))
	screen.camera().snap()
	await steps(40)
	check(screen.see_through().fade_of(gym) > 0.6 and words.layers == 0, "they go when the gym is cut away")
	screen.tamer().place_at(PlaceMaps.start("galecrest"))
	screen.camera().snap()
	await steps(40)
	check(words.layers == 1, "and are back after")


## Hearthfield's shadows are merged into a few meshes: behind its shop, the shop's share over the cut is
## left out of them (the ground under the shop only), and they are drawn plain again after.
func merged_shadows_are_cut_too() -> void:
	write(SAVE)
	await router.go("story")
	await settle()
	var screen: StoryScreen = current_scene as StoryScreen
	var world: Node = screen.see_through().camera.get_parent()
	while world != null and world.get_node_or_null("HearthScenery") == null:
		world = world.get_parent()
	check(world != null, "the town has its scenery")
	if world == null:
		return
	var shadows: Array[MeshInstance3D] = []
	for child: Node in world.get_node("HearthScenery").get_children():
		if String(child.name).begins_with("TownShadows"):
			shadows.append(child as MeshInstance3D)
	check(shadows.size() > 0 and shadows.all(func(one: MeshInstance3D) -> bool: return one.material_override == null), "with nothing faded the merged shadows are plain")
	var house: Node3D = null
	for one: Node in world.get_node("Houses").get_children():
		var box: AABB = SeeThrough.model_box(one)
		screen.tamer().place_at(Vector3(box.get_center().x, 0.0, box.position.z - 0.8))
		screen.camera().snap()
		await steps(40)
		if screen.see_through().fade_of(one) > 0.6:
			house = one as Node3D
			break
	check(house != null, "a house fades with the tamer behind it")
	if house == null:
		return
	var foot: Vector3 = SeeThrough.model_box(house).get_center()
	for one: MeshInstance3D in shadows:
		var look: ShaderMaterial = one.material_override as ShaderMaterial
		check(look != null and look.shader.resource_path == SeeThrough.SHADOW_SHADER, "%s leaves the cut roof out" % one.name)
		if look == null:
			continue
		var ground: PackedVector4Array = look.get_shader_parameter(&"cut_ground")
		var share: PackedFloat32Array = look.get_shader_parameter(&"cut_share")
		check(ground.size() == SeeThrough.SHADOW_CUTS and share.size() == SeeThrough.SHADOW_CUTS, "as many places as the shader has")
		var covers: bool = false
		for i: int in ground.size():
			covers = covers or (share[i] > 0.99 and foot.x > ground[i].x and foot.x < ground[i].z and foot.z > ground[i].y and foot.z < ground[i].w)
		check(covers, "%s: the whole roof over the house's own ground" % one.name)
		check((look.get_shader_parameter(&"tamer_at") as Vector3).distance_to(screen.tamer().drawn_position()) < 0.3, "cut over the tamer's height")
	screen.tamer().place_at(TownLayout.START)
	screen.camera().snap()
	await steps(40)
	check(shadows.all(func(one: MeshInstance3D) -> bool: return one.material_override == null), "and they are whole again after")
	# The gate throws its own shadow: cut away, it takes no place in the cut (there are only SHADOW_CUTS).
	var gate: Node3D = world.get_node("Gate") as Node3D
	screen.tamer().place_at(gate.global_position - Vector3(0.0, 0.0, 0.8))
	screen.camera().snap()
	await steps(40)
	check(screen.see_through().fade_of(gate) > 0.6, "the gate is cut away with the tamer behind it")
	check(shadows.all(func(one: MeshInstance3D) -> bool: return one.material_override == null), "the gate takes no place in the shadow cut")
	var code: String = FileAccess.get_file_as_string(SeeThrough.SHADOW_SHADER)
	check(code.contains("cut_ground[%d]" % SeeThrough.SHADOW_CUTS) and code.contains("cut_share[%d]" % SeeThrough.SHADOW_CUTS), "the shader's arrays are as long")
	await router.go("menu")
	await settle()


## A glow's light is deep and not too strong, so the tonemap cannot wash it white (else pink and
## cyan neon read white and windows are white blocks).
func glow_keeps_its_colour() -> void:
	for name: String in ["ff5fc8", "5fe2fb", "d84408", "f08a2c", "ffcc77", "60ff70"]:
		var seen: Color = DayCycle.glow_colour_of(Color(name))
		var light: Color = DayCycle.glow_light_of(seen)
		var linear: Color = light.srgb_to_linear()
		var strength: float = (linear.r * 0.2126 + linear.g * 0.7152 + linear.b * 0.0722) * DayCycle.NIGHT_GLOW
		check(strength <= 0.42, "%s is not too bright for the tonemap (%.2f)" % [name, strength])
		check(light.s >= minf(seen.s + 0.1, 0.95), "%s glows deeper than it looks (%.2f, %.2f)" % [name, light.s, seen.s])
		check(absf(light.h - seen.h) < 0.06, "%s keeps its hue (%.2f, %.2f)" % [name, light.h, seen.h])
	check(DayCycle.BLOOM_THRESHOLD < 0.6 and DayCycle.BLOOM_THRESHOLD_DUSK >= 1.0, "a coloured halo at night, none off the sunlit ground at dusk")
	check(float(DayCycle.values_at(0.0)["saturation"]) > 0.8, "the night does not grey the neon")


## The budget's profile (capture_place.gd --profile) goes through noon, dusk and night at both sizes and
## keeps the worst of each number with where it was; over either cap is over.
func the_budget_tool_finds_the_worst() -> void:
	var tool: GDScript = load("res://tests/story/capture_place.gd")
	check(tool.PROFILE_TIMES == ["noon", "dusk", "night"] and tool.PROFILE_SIZES == ["1366x1024", "1920x1080"], "three times of day, two sizes")
	var w: Array = [0, "", 0, ""]
	for seen: Array in [[200, 90000, "noon small"], [240, 80000, "dusk big"], [100, 131000, "night big"]]:
		w = tool.worse(w, seen[0], seen[1], seen[2])
	check(w == [240, "dusk big", 131000, "night big"], "the worst of each number, from different moments (%s)" % [w])
	check(not tool.is_over(245, 132000) and tool.is_over(246, 10) and tool.is_over(10, 132001), "over either cap is over")


## The fight ground's noise is never drawn stretched (4:1 strokes read as a motion blur), and its grain
## goes before a speck is a pixel.
func fight_ground_has_no_strokes() -> void:
	var code: String = FileAccess.get_file_as_string("res://assets/titans/look/look_ground.gdshader")
	var body: String = code.substr(code.find("void fragment()"), code.find("vec3 painted") - code.find("void fragment()"))
	check(not body.to_lower().contains("stroke") and not body.contains("* 9.0, "), "no strokes in the ground's paint")
	check(body.contains("grain_fade(") and code.contains("fwidth"), "the grain fades with the pixel's size")


## The path (or road, or creek), the trees and the square differ from place to place.
func fights_have_their_own_layout() -> void:
	var seen: Dictionary = {}
	for place: String in GamePlaces.ORDER:
		var look: Dictionary = FightPlaces.look(place)
		var square: Dictionary = FightPlaces.town(place)
		for part: Array in [["path", look.get("path")], ["trees", look.get("tree_spots")], ["paving", [square["paving"], square["colours"]]],
				["landmark", FightPlaces.backdrop_of(place, null, true)[0]], ["town landmark", FightPlaces.backdrop_of(place, null, false)[0]]]:
			var key: String = "%s %s" % [part[0], var_to_str(part[1])]
			check(part[1] != null and not seen.has(key), "%s has its own %s" % [place, part[0]])
			seen[key] = true
		check(LookLand.PATH_KINDS.has(str((look["path"] as Dictionary).get("kind", "earth"))) and FightPlaces.PAVING_KINDS.has(str(square["paving"])),
			"%s's path and paving are kinds the shaders know" % place)
		for key: String in look["path"]:
			check(LookLand.PATH.has(key) or key in ["colours", "line"], "%s's path key \"%s\" is known" % [place, key])
		for key: String in look.get("town", {}):
			check(FightPlaces.TOWN_SQUARE.has(key) or key in ["path", "water"], "%s's town key \"%s\" is known" % [place, key])
	check((FightPlaces.look("shellport")).has("water") and FightPlaces.look("galecrest")["path"]["kind"] == "asphalt", "water at Shellport, a road at Galecrest")
	# Named landmarks no nearer than each other keep their listed order, wherever the fight started.
	var names: Array = ["res://zorblax-a.glb", "res://zorblax-b.glb", "res://zorblax-c.glb"]
	FightPlaces.add_test_look("zorblax", {"backdrop": names})
	check(FightPlaces.backdrop_of("zorblax", Vector3(3.0, 0.0, 4.0), true) == names, "named landmarks keep their order")
	FightPlaces.remove_test_look("zorblax")
	# A place's shape is gone after its stage is built, and grass keeps out of a creek.
	LookLand.set_shape({}, {"turn": 90.0, "shift": 7.0, "bend": 0.0, "half": 1.0})
	check(is_equal_approx(LookLand.water_reach(Vector2(3.0, -7.0)), -1.0) and LookLand.bare_reach(Vector2(3.0, -7.0)) < 0.0, "a creek across the back, bare of grass")
	LookLand.set_shape()
	var stage := Node3D.new()
	root.add_child(stage)
	FightStage.add_to(stage, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], BattleScreen.PAD_TOP, [], 40.0, FightPlaces.where("shellport", true))
	check(LookLand.water_reach(Vector2(0.0, -7.6)) == INF, "the next stage starts from the plain land")
	stage.free()


## How far apart a model's surface is measured (m).
const SPACING: float = 0.25
## What may stand in a place's creek.
const IN_WATER: Array[String] = ["reeds", "river-rocks.glb", "mossy-boulder.glb"]


## Nothing of a place's stage stands on its path or road, or by mistake in its creek: the wild field's props
## and trees, and the town's lamps, props and trees on the lawn round the paving. Measured on each model's own
## surface near the ground, so a leg of an arch, the end of a log or a rail across the path counts.
func nothing_stands_on_the_path() -> void:
	for place: String in GamePlaces.ORDER:
		var look: Dictionary = FightPlaces.look(place)
		LookLand.set_shape(look.get("path", {}), look.get("water", {}))
		for item: Array in look.get("wild_props", []):
			var model: String = str(item[0])
			_stands_clear(place + " wild", model if FightPlaces.is_own_model(model) else "res://assets/story/wild/%s.glb" % model, item)
		for tree: Vector4 in FightPlaces.trees_of(look):
			_trunk_clear(place + " wild", Vector2(tree.x, tree.y))
		var square: Dictionary = FightPlaces.town(place)
		LookLand.set_shape((look.get("path", {}) as Dictionary).merged(square.get("path", {}), true), square.get("water", {}))
		for lamp: Vector2 in square["lamps"]:
			_stands_clear(place + " town", "res://assets/story/props/lamp-post.glb", ["lamp", lamp.x, lamp.y, 0.0, 1.0])
		for item: Array in square["props"]:
			_stands_clear(place + " town", "res://assets/story/props/%s.glb" % item[0], [item[0], item[1], item[2], item[3], 1.0])
		for tree: Vector3 in square["trees"]:
			_trunk_clear(place + " town", Vector2(tree.x, tree.y))
	LookLand.set_shape()


func _trunk_clear(where: String, at: Vector2) -> void:
	check(minf(LookLand.earth_reach(at), LookLand.water_reach(at)) > 0.3, "%s: the tree at %s is off the path and creek" % [where, at])


## Model `path` as `item` ([name, x, z, turned, size]) places it.
func _stands_clear(where: String, path: String, item: Array) -> void:
	var stands := Transform3D(Basis(Vector3.UP, deg_to_rad(float(item[3]))).scaled(Vector3.ONE * float(item[4])), Vector3(float(item[1]), 0.0, float(item[2])))
	var path_reach: float = INF
	var water_reach: float = INF
	var points: int = 0
	for part: Array in ModelRows.parts_of(path):
		var mesh: Mesh = part[0]
		for i: int in mesh.get_surface_count():
			for p: Vector3 in surface_points(mesh, i, stands * (part[1] as Transform3D)):
				if p.y > 1.0:
					continue
				points += 1
				var flat := Vector2(p.x, p.z)
				# The town's paving lies over the path.
				if where.ends_with("town") and flat.length() < FightPlaces.SQUARE_RADIUS:
					continue
				path_reach = minf(path_reach, LookLand.earth_reach(flat))
				water_reach = minf(water_reach, LookLand.water_reach(flat))
	var name: String = "%s: %s at (%s, %s)" % [where, path.get_file(), item[1], item[2]]
	check(points > 0 and path_reach > -0.05, "%s keeps off the path (%.2f m)" % [name, path_reach])
	check(IN_WATER.has(str(item[0]).get_file()) or water_reach > -0.05, "%s keeps out of the creek (%.2f m)" % [name, water_reach])


## Points on surface `i` of `mesh`, moved by `by`, at most SPACING apart: a long rail has corners only at its ends.
func surface_points(mesh: Mesh, i: int, by: Transform3D) -> PackedVector3Array:
	var arrays: Array = mesh.surface_get_arrays(i)
	var corners: PackedVector3Array = by * (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)
	var out: PackedVector3Array = corners
	var order: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(corners.size()))
	for k: int in range(0, order.size() - 2, 3):
		var a: Vector3 = corners[order[k]]
		var ab: Vector3 = corners[order[k + 1]] - a
		var ac: Vector3 = corners[order[k + 2]] - a
		var cuts: int = ceili(maxf(maxf(ab.length(), ac.length()), (ac - ab).length()) / SPACING)
		if cuts < 2 or minf(a.y, minf(a.y + ab.y, a.y + ac.y)) > 1.0:
			continue
		for u: int in cuts + 1:
			for v: int in cuts + 1 - u:
				out.append(a + ab * u / cuts + ac * v / cuts)
	return out


## A rail that crosses the path with both ends clear of it is caught.
func a_rail_across_the_path_is_caught() -> void:
	var rail := BoxMesh.new()
	rail.size = Vector3(8.0, 0.1, 0.1)
	LookLand.set_shape({"turn": 0.0, "shift": 0.0, "slope": 0.0, "bend": 0.0, "half": 0.6})
	var ends: float = INF
	for p: Vector3 in rail.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
		ends = minf(ends, LookLand.earth_reach(Vector2(p.x, p.z - 8.0)))
	var all: float = INF
	for p: Vector3 in surface_points(rail, 0, Transform3D(Basis.IDENTITY, Vector3(0.0, 0.4, -8.0))):
		all = minf(all, LookLand.earth_reach(Vector2(p.x, p.z)))
	LookLand.set_shape()
	check(ends > 1.0 and all < -0.4, "a rail across the path is on it, though its ends are clear (%.2f, %.2f)" % [ends, all])


## In the fight's own view the landmark behind the foe is whole: on the screen, and under neither HP bar,
## on an iPad (1366x1024) and a wide screen (1920x1080).
func landmarks_stand_clear_of_the_bars() -> void:
	for size: Vector2 in [Vector2(1366.0, 1024.0), Vector2(1820.0, 1024.0)]:
		# The plates as FightHud pins them, with the lean of their panel and the icon.
		var lean: float = absf(FightHud.SKEW) * FightHud.PLATE_SIZE.y / 2.0
		var bars: Array[Rect2] = [Rect2(Vector2(FightHud.MARGIN - 10.0, FightHud.MARGIN), FightHud.PLATE_SIZE).grow_side(SIDE_RIGHT, lean),
			Rect2(Vector2(size.x - FightHud.PLATE_SIZE.x - FightHud.MARGIN + 10.0, FightHud.MARGIN), FightHud.PLATE_SIZE).grow_side(SIDE_LEFT, lean)]
		for place: String in GamePlaces.ORDER:
			for wild: bool in [true, false]:
				var stage := Node3D.new()
				root.add_child(stage)
				FightStage.add_to(stage, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], BattleScreen.PAD_TOP, [], 40.0, FightPlaces.where(place, wild))
				var mark: Node3D = stage.get_node("Backdrop").get_child(0) as Node3D
				var box: Rect2 = on_screen(mark, size)
				var name: String = "%s %s: %s at %dx%d" % [place, "wild" if wild else "town", mark.name, size.x, size.y]
				check(box.position.y >= 0.0 and box.size.y > size.y * 0.1, "%s is whole and big enough to know (%s)" % [name, box])
				for bar: Rect2 in bars:
					check(not box.intersects(bar), "%s is clear of the bar %s (%s)" % [name, bar, box])
				stage.free()
	await process_frame


## The rectangle `node`'s meshes fill on a screen of `size` px, from the fight's wide camera.
func on_screen(node: Node3D, size: Vector2) -> Rect2:
	var view: Transform3D = Transform3D(Basis(), FightCamera.WIDE_EYE).looking_at(FightCamera.WIDE_LOOK, Vector3.UP).affine_inverse()
	var tall: float = tan(deg_to_rad(40.0) / 2.0)
	var out := Rect2()
	var first: bool = true
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var shape := found as MeshInstance3D
		for i: int in 8:
			var p: Vector3 = view * (shape.global_transform * shape.get_aabb().get_endpoint(i))
			var at := Vector2(p.x / -p.z / tall / size.aspect(), -p.y / -p.z / tall)
			at = (at * 0.5 + Vector2(0.5, 0.5)) * size
			out = Rect2(at, Vector2.ZERO) if first else out.expand(at)
			first = false
	return out


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame
