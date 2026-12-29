extends GameTest
## What the five towns share: the grass
## paint has no stretched strokes (they read as a motion blur), MultiMesh grass keeps its vertex
## colour in the Compatibility renderer (white instance colours: else it draws black; the headless
## server keeps no instance data, so only the switch is checked here, the colour in the stills), and the
## "Story Mode" title stays off the view: hidden without a story, a small goal line that fades out
## while the tamer walks and shows again when it stands still or the goal changes. And the night:
## each "Glow" surface glows its own colour (strong bright colours) or the warm window light, "Beam"
## surfaces are light shafts that only show at night, pools of lamplight lie under the lamps at
## night (one draw call), and bright things bloom at night only. Shellport, Cinder Hollow and Galecrest
## play tunes of their own in town, wild area and rooms (StoryMusic.PLACE_TUNES). A fight's stage
## shows the place's own landmarks behind the field, the nearest to where it started first.
## A made-up save of its own, never the player's.

const GRASS_PAINT: String = "res://assets/story/shaders/grass_paint.gdshaderinc"
const WILD_GROUND: String = "res://assets/story/shaders/wild_ground.gdshader"
const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": ["first"]}'

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/fx-common-save.json" % checkout
	grass_has_no_strokes()
	grass_keeps_its_colour()
	await title_hidden_without_story()
	await goal_line_fades()
	glow_takes_its_surface_colour()
	glow_and_beam_names()
	beams_are_light_shafts()
	tinted_beams_keep_their_tint()
	await night_has_pools_and_bloom()
	each_place_has_its_tunes()
	fights_show_their_landmarks()
	clear()


func grass_has_no_strokes() -> void:
	var paint: String = FileAccess.get_file_as_string(GRASS_PAINT)
	check(paint.contains("uniform sampler2D grass_paint : repeat_enable, filter_linear_mipmap;"), "the grass picture is read through its smaller copies, so it cannot shimmer far off")
	var grass: String = paint.substr(paint.find("vec3 town_grass_at("))
	grass = grass.substr(0, grass.find("\n}\n"))
	check(not grass.is_empty(), "town_grass_at() is in the grass paint include")
	check(paint.count("texture(grass_paint") == 0, "every read of the grass picture is told how much ground a pixel covers (grass_read())")
	check(not grass.contains("comb"), "the grass paint has no combed strokes (one way, stretched 4:1: a smear)")
	var wild: String = FileAccess.get_file_as_string(WILD_GROUND)
	check(not wild.contains("stroke"), "the wild path's ragged edge has no strokes in it")
	# town_grass() asks the neighbouring pixels how much ground one covers, so it must run before any branch or discard.
	# town_grass_at() is handed that size: it may run in a branch, as long as the size (`px`) was worked out before one.
	for path: String in ["res://assets/story/shaders/grass_ground.gdshader", "res://assets/story/shaders/place_ground.gdshader", "res://assets/story/shaders/earth_path.gdshader", WILD_GROUND]:
		var code: String = FileAccess.get_file_as_string(path)
		var body: String = code.substr(code.find("void fragment()"))
		var handed: bool = code.contains("town_grass_at(")
		var call: int = body.find("float px = max(length(") if handed else body.find("town_grass(")
		check(call > 0, "%s paints town grass" % path.get_file())
		var before: String = body.substr(0, call)
		check(not before.contains("if (") and not before.contains("discard;"), "%s %s before any branch or discard" % [path.get_file(), "measures a pixel" if handed else "runs it"])


func grass_keeps_its_colour() -> void:
	var spots: Array[Transform3D] = [Transform3D(), Transform3D(Basis(), Vector3(1.0, 0.0, 0.0))]
	var tints: Array[Color] = [Color(0.9, 1.0, 0.8), Color(1.1, 1.0, 0.9)]
	var node: MultiMeshInstance3D = GroundCover.tinted_multimesh("Tufts", TallGrass.clump_mesh(), spots, tints, StandardMaterial3D.new())
	var multi: MultiMesh = node.multimesh
	check(multi.use_colors, "the tufts carry instance colours (opengl3 reads the vertex colour as black without)")
	check(multi.use_custom_data, "each tuft keeps its own tint (custom data)")
	node.free()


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


func title() -> Label:
	return current_scene.get_node("Title") as Label


func title_hidden_without_story() -> void:
	write(SAVE)
	await router.go("story")
	await settle()
	check(not title().visible, "without a story the screen's name is not drawn over the view")
	var grass: Node = current_scene.get_node("World").find_child("TallGrass", true, false)
	check(grass != null and grass.get_child_count() > 0, "the town's wild area has tall grass")
	if grass != null:
		for patch: Node in grass.get_children():
			var multi: MultiMesh = (patch as MultiMeshInstance3D).multimesh
			check(multi.use_colors, "%s carries instance colours" % patch.name)
	var tinted: Array[Node] = current_scene.get_node("World").find_children("Crowns*", "MultiMeshInstance3D", true, false)
	check(not tinted.is_empty(), "Hearthfield has its coloured tree crowns")
	for row: Node in tinted:
		check((row as MultiMeshInstance3D).multimesh.use_colors, "%s carries instance colours" % row.name)
	await router.go("menu")
	await settle()


func goal_line_fades() -> void:
	StoryLife.in_scripts = true
	write(SAVE)
	await router.go("story")
	await settle()
	var story: StoryLife = current_scene.get_node_or_null("StoryLife") as StoryLife
	check(story != null, "Story Mode has its story side")
	if story == null:
		StoryLife.in_scripts = false
		return
	check(title().visible and title().text == story.goal(), "with a story the title is the goal line")
	check(title().get_theme_font_size("font_size") <= 30, "the goal line is small")
	story.show_goal()
	check(is_equal_approx(title().modulate.a, 1.0), "a new goal shows in full")
	var tick: float = 1.0 / 60.0
	for k: int in int((StoryLife.GOAL_SHOW + StoryLife.GOAL_FADE) / tick) + 4:
		story._fade_goal(0.05, tick)
	check(is_zero_approx(title().modulate.a), "walking on, the goal line fades out (alpha %.2f)" % title().modulate.a)
	for k: int in int(StoryLife.GOAL_IDLE / tick) - 2:
		story._fade_goal(0.0, tick)
	check(title().modulate.a < 0.1, "a short stop does not bring it back (alpha %.2f)" % title().modulate.a)
	for k: int in int(StoryLife.GOAL_FADE / tick) + 4:
		story._fade_goal(0.0, tick)
	check(is_equal_approx(title().modulate.a, 1.0), "standing still, it shows again (alpha %.2f)" % title().modulate.a)
	for k: int in int((StoryLife.GOAL_SHOW + StoryLife.GOAL_FADE) / tick) + 4:
		story._fade_goal(0.05, tick)
	story.show_goal()
	check(is_equal_approx(title().modulate.a, 1.0), "a changed goal shows at once")
	StoryLife.in_scripts = false
	await router.go("menu")
	await settle()


func glow_takes_its_surface_colour() -> void:
	var import: Script = load("res://scripts/story/piece_import.gd") as Script
	check(import.get_script_constant_map()["GLOW_COLOUR"] == DayCycle.GLOW_WARM, "the warm glow is the import's")
	var cyan: Color = DayCycle.glow_colour_of(Color("5fe2fb"))
	check(cyan.b > 0.95 and cyan.g > 0.85 and cyan.r < 0.5, "cyan neon glows cyan (%s)" % cyan.to_html(false))
	var pink: Color = DayCycle.glow_colour_of(Color("ff5fc8"))
	check(pink.r > 0.95 and pink.b > 0.7 and pink.g < 0.5, "pink neon glows pink (%s)" % pink.to_html(false))
	var ember: Color = DayCycle.glow_colour_of(Color("f08a2c"))
	check(ember.r > 0.95 and ember.g > 0.45 and ember.g < 0.65 and ember.b < 0.25, "ember orange stays orange (%s)" % ember.to_html(false))
	for glass: String in ["3b5870", "ccd1ca", "4a6171"]:
		check(DayCycle.glow_colour_of(Color(glass)).is_equal_approx(DayCycle.GLOW_WARM), "dark or grey glass %s keeps the warm light" % glass)
	var window: Color = DayCycle.glow_colour_of(Color("ffcc77"))
	check(absf(window.g - DayCycle.GLOW_WARM.g) < 0.06 and absf(window.b - DayCycle.GLOW_WARM.b) < 0.1, "a warm yellow window still glows warm (%s)" % window.to_html(false))
	# A real surface: a quad in pink vertex colours glows pink once looked up.
	var mesh: ArrayMesh = _quad(Color("ff5fc8"), "Glow.pink")
	var found: Array[BaseMaterial3D] = DayCycle.glow_materials_of(mesh)
	check(found.size() == 1 and found[0].emission_enabled, "a \"Glow.pink\" surface glows")
	if found.size() == 1:
		check(found[0].emission.r > 0.95 and found[0].emission.g < 0.5, "it glows its own pink (%s)" % found[0].emission.to_html(false))


func glow_and_beam_names() -> void:
	var import: Script = load("res://scripts/story/piece_import.gd") as Script
	var named: Callable = Callable(import, "_named")
	for name: String in ["Glow", "Glow.001", "Glow-pink", "Glow_cyan", "Glowing", "Palette", "Beam-flood", "Beamer"]:
		var m := StandardMaterial3D.new()
		m.resource_name = name
		check(named.call(m, "Glow") == DayCycle.is_glow(m), "the import and DayCycle agree on glow for %s" % name)
		check(named.call(m, "Beam") == DayCycle.is_beam(m), "the import and DayCycle agree on beam for %s" % name)
	for name: String in ["Glow", "Glow.001", "Glow-pink", "Glow_cyan"]:
		var m := StandardMaterial3D.new()
		m.resource_name = name
		check(DayCycle.is_glow(m), "%s glows" % name)
	for name: String in ["Glowing", "Palette", "Beam"]:
		var m := StandardMaterial3D.new()
		m.resource_name = name
		check(not DayCycle.is_glow(m), "%s is not a glow" % name)
	for name: String in ["Beam", "Beam.001", "Beam-flood"]:
		var m := StandardMaterial3D.new()
		m.resource_name = name
		check(DayCycle.is_beam(m), "%s is a light shaft" % name)
	var beamer := StandardMaterial3D.new()
	beamer.resource_name = "Beamer"
	check(not DayCycle.is_beam(beamer), "Beamer is not a light shaft")


func beams_are_light_shafts() -> void:
	var mesh: ArrayMesh = _quad(Color(1.0, 0.95, 0.8), "Beam")
	var found: Array[BaseMaterial3D] = DayCycle.beam_materials_of(mesh)
	check(found.size() == 1, "the Beam surface is found")
	if found.size() != 1:
		return
	var beam: BaseMaterial3D = found[0]
	check(beam.shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED and beam.blend_mode == BaseMaterial3D.BLEND_MODE_ADD, "a beam is unlit and added")
	check(beam.depth_draw_mode == BaseMaterial3D.DEPTH_DRAW_DISABLED and beam.cull_mode == BaseMaterial3D.CULL_DISABLED, "a beam writes no depth and is two-sided")
	check(is_zero_approx(beam.albedo_color.a), "a beam is not there by day")
	var rows := ModelRows.new()
	rows.toon = true
	var toon_look: Material = rows._material(beam, Color(0.5, 0.5, 1.0))
	check(DayCycle.is_beam(toon_look) and toon_look is BaseMaterial3D, "a beam keeps its own material in toon rows")
	rows.free()


func _quad(colour: Color, material_name: String) -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for p: Vector3 in [Vector3.ZERO, Vector3(0.3, 0.0, 0.0), Vector3(0.0, 0.3, 0.0)]:
		tool.set_color(colour)
		tool.add_vertex(p)
	var material := StandardMaterial3D.new()
	material.resource_name = material_name
	material.vertex_color_use_as_albedo = true
	tool.set_material(material)
	return tool.commit()


func night_has_pools_and_bloom() -> void:
	write(SAVE)
	await router.go("story")
	await settle()
	var day: DayCycle = current_scene.get_node("World/DayCycle") as DayCycle
	day.held = true
	var pools: LampPools = day.lamp_pools()
	check(pools != null and pools.is_inside_tree(), "the pools of lamplight are in the world")
	if pools == null:
		return
	check(pools.pools.size() >= 3, "Hearthfield's lamps each have a pool (%d)" % pools.pools.size())
	check(pools.multimesh != null and pools.multimesh.instance_count == pools.pools.size(), "all pools are one MultiMesh (one draw call)")
	var env: Environment = (current_scene.get_node("World/WorldEnvironment") as WorldEnvironment).environment
	day.time = 0.5
	day.apply()
	check(not pools.visible, "no pools by day")
	check(not env.glow_enabled, "no bloom by day (it costs the day nothing)")
	day.time = 0.92
	day.apply()
	check(pools.visible, "pools at night")
	check(env.glow_enabled and env.glow_strength > 0.9, "bloom at night")
	check(DayCycle.ground_light(0.92) < 0.32 * DayCycle.ground_light(0.5), "night is darker than a dim day (%.0f%% of noon)" % (100.0 * DayCycle.ground_light(0.92) / DayCycle.ground_light(0.5)))
	day.indoors = true
	day.apply()
	check(not env.glow_enabled and not pools.visible, "indoors (noon's light) neither")
	day.indoors = false
	var travel: PlaceTravel = current_scene.get_node("PlaceTravel") as PlaceTravel
	for place: String in ["shellport", "cinder-hollow", "galecrest", "starfall-summit"]:
		travel.go_now(place)
		await wait_frames(3)
		check(pools.pools.size() >= 3, "%s's lamps have pools (%d)" % [place, pools.pools.size()])
	await router.go("menu")
	await settle()


func each_place_has_its_tunes() -> void:
	var tunes: Dictionary = {
		"shellport": ["river", "river_wild", "river_room"], "cinder-hollow": ["forge", "forge_wild", "forge_room"],
		"galecrest": ["thunder", "thunder_wild", "thunder_room"],
	}
	var heard: Array[String] = []
	for place: String in tunes:
		var kinds: Array[String] = ["town", "wild", "room"]
		for i: int in kinds.size():
			var piece: String = StoryMusic.piece_for(place, kinds[i])
			check(piece == tunes[place][i], "%s's %s plays %s (%s)" % [place, kinds[i], tunes[place][i], piece])
			check(ResourceLoader.exists(GameAudio.FILES % piece), "%s has its file" % piece)
			heard.append(piece)
	check(StoryMusic.piece_for(GamePlaces.HEARTHFIELD, "town") == "town", "Hearthfield keeps the town tune")
	check(StoryMusic.piece_for(GamePlaces.HEARTHFIELD, "wild") == "wild", "and its wild tune")
	check(StoryMusic.piece_for("starfall-summit", "town") == "title", "Starfall Summit keeps the tune it chose")
	for piece: String in heard:
		check(GameAudio.LOOPS.has(piece), "%s is a loop the player knows" % piece)
	var stream: AudioStreamOggVorbis = GameAudio.of(root).stream("thunder") as AudioStreamOggVorbis
	check(stream != null and stream.loop, "a town's own tune loops")


func fights_show_their_landmarks() -> void:
	for place: String in GamePlaces.ORDER:
		for wild: bool in [true, false]:
			var models: Array[String] = FightPlaces.backdrop_of(place, null, wild)
			check(models.size() >= 2 and models.size() <= FightPlaces.BACKDROP_MOST, "%s (%s): 2 to 3 landmarks behind the fight (%d)" % [place, "wild" if wild else "town", models.size()])
			var triangles: int = 0
			for model: String in models:
				for part: String in FightPlaces.parts_of(place, model):
					triangles += ModelRows.triangles_of(part)
				check(FightPlaces.landmarks_of(place).any(func(m: Array) -> bool: return m[0] == model), "%s is %s's own landmark" % [model.get_file(), place])
			check(triangles <= FightPlaces.BACKDROP_TRIANGLES, "%s's backdrop keeps the fight's triangle budget (%d)" % [place, triangles])
	# A landmark marked "backdrop": false (ground laid over the wild path, hills) is never picked.
	var marks_of: Array = PlaceMaps.of("cinder-hollow")["landmarks"]
	var kept: Dictionary = (marks_of[0] as Dictionary).duplicate()
	var left_out: Dictionary = (marks_of[0] as Dictionary).duplicate()
	left_out["backdrop"] = false
	PlaceMaps.add_test_place("fx-backdrop", {"origin": Vector3(9000.0, 0.0, 9000.0), "landmarks": [kept, left_out]})
	check(FightPlaces.landmarks_of("fx-backdrop").size() == 1, "a landmark with \"backdrop\": false is left out (%d)" % FightPlaces.landmarks_of("fx-backdrop").size())
	PlaceMaps.remove_test_place("fx-backdrop")
	check(PlaceKit.INNER_KEYS["landmarks"].has("backdrop"), "place files may say \"backdrop\"")
	var typo: Dictionary = PlaceMaps.of("cinder-hollow").duplicate()
	var typo_marks: Array = [kept.duplicate()]
	typo_marks[0]["backdrop"] = 0
	typo["landmarks"] = typo_marks
	check(" ".join(PlaceKit.problems(typo)).contains("\"backdrop\""), "\"backdrop\": 0 is a problem, not a silent yes")
	check(ModelRows.triangles_of(str(kept["model"])) > 0, "a landmark's triangles are counted")
	# A building's shadow-only copy (BuildingList's cheap shadows) adds no second pool under its lamp.
	var lamp_glow := StandardMaterial3D.new()
	lamp_glow.resource_name = "Glow"
	var lamp_quad := ArrayMesh.new()
	var small := QuadMesh.new()
	small.size = Vector2(0.4, 0.4)
	lamp_quad.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, small.get_mesh_arrays())
	lamp_quad.surface_set_material(0, lamp_glow)
	var house := Node3D.new()
	var door_lamp := MeshInstance3D.new()
	door_lamp.mesh = lamp_quad
	house.add_child(door_lamp)
	var shadow_copy := MeshInstance3D.new()
	shadow_copy.name = BuildingList.SHADOW_NODE
	shadow_copy.mesh = lamp_quad
	shadow_copy.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	house.add_child(shadow_copy)
	root.add_child(house)
	check(LampPools.lamps_in(house).size() == 1, "a door lamp has one pool, not one more for its shadow copy (%d)" % LampPools.lamps_in(house).size())
	house.queue_free()
	# A Beam material on a fight stage stays unseen on a copy of its own, whatever Story Mode set.
	var shaft := MeshInstance3D.new()
	var quad := QuadMesh.new()
	var beam := StandardMaterial3D.new()
	beam.resource_name = "Beam"
	DayCycle.make_beam(beam)
	DayCycle.set_beam(beam, 0.5)
	DayCycle.make_beam(beam)
	check(beam.albedo_color.a == 0.5, "making a shaft twice keeps its strength (a row built at night)")
	quad.material = beam
	var array_mesh := ArrayMesh.new()
	array_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, quad.get_mesh_arrays())
	array_mesh.surface_set_material(0, beam)
	shaft.mesh = array_mesh
	var holder := Node3D.new()
	holder.add_child(shaft)
	shaft.owner = holder
	var scene := PackedScene.new()
	scene.pack(holder)
	holder.free()
	var scene_path: String = "user://fx-beam-test.tscn"
	ResourceSaver.save(scene, scene_path)
	var stage_node := FightStage.new()
	var parent := Node3D.new()
	root.add_child(parent)
	# The material Story Mode's copies share (the loaded scene's, cached by path).
	var shared: Node3D = (load(scene_path) as PackedScene).instantiate() as Node3D
	var shared_beam: BaseMaterial3D = (shared.get_child(0) as MeshInstance3D).mesh.surface_get_material(0) as BaseMaterial3D
	var built: Node3D = stage_node._model(scene_path, parent, Vector3.ZERO, 0.0, 1.0)
	var on_stage: MeshInstance3D = built.get_child(0) as MeshInstance3D if built != null else null
	var own: BaseMaterial3D = on_stage.get_surface_override_material(0) as BaseMaterial3D if on_stage != null else null
	check(own != null and own.albedo_color.a == 0.0, "a fight stage's light shaft is unseen")
	check(shared_beam.albedo_color.a == 0.5 and own != shared_beam, "and Story Mode's shared material keeps its strength")
	shared.free()
	parent.queue_free()

	DirAccess.remove_absolute(ProjectSettings.globalize_path(scene_path))
	# The nearest landmark to where the fight started comes first.
	var marks: Array[Array] = FightPlaces.landmarks_of("cinder-hollow")
	var pool: Array[String] = FightPlaces.backdrop_of("cinder-hollow", null, false)
	var town_marks: Array[Array] = marks.filter(func(m: Array) -> bool: return pool.find(m[0]) > 0)
	var near: Array = town_marks[town_marks.size() - 1]
	var first: Array[String] = FightPlaces.backdrop_of("cinder-hollow", (near[1] as Vector3) + Vector3(0.3, 0.0, 0.3), false)
	check(not first.is_empty() and first[0] == near[0], "the landmark beside the tamer stands in the middle (%s)" % (first[0].get_file() if not first.is_empty() else "none"))
	var w: Dictionary = FightPlaces.where("galecrest", false, "", false, Vector3(1.0, 0.0, 2.0))
	check(w.get("at") == Vector3(1.0, 0.0, 2.0), "where a fight started is kept")
	check(FightPlaces.where("galecrest", false).get("at") == null, "and unknown when not given")
	# Built: the stage holds them, far behind and casting no shadow (they are solid, for the camera checks).
	var stage := Node3D.new()
	root.add_child(stage)
	FightStage.add_to(stage, [Vector3(-1.7, 0.0, 1.1), Vector3(1.7, 0.0, -0.9)], BattleScreen.PAD_TOP, [], 40.0, FightPlaces.where("galecrest", true))
	var backdrop: Node3D = stage.get_node_or_null("Backdrop") as Node3D
	check(backdrop != null and backdrop.get_child_count() >= 2, "the built stage has its landmarks")
	if backdrop != null:
		for shape: Node in backdrop.find_children("*", "GeometryInstance3D", true, false):
			check((shape as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow" % shape.name)
		for mark: Node in backdrop.get_children():
			check(absf((mark as Node3D).position.z) > 10.0, "%s stands far from the fight" % mark.name)
	stage.queue_free()
	# In a town the shop and the home stand either side of the landmark; by the gym, the gym has its place.
	for gym: String in ["", "ember"]:
		var town_stage := Node3D.new()
		root.add_child(town_stage)
		FightStage.add_to(town_stage, [Vector3(-1.7, 0.0, 1.1), Vector3(1.7, 0.0, -0.9)], BattleScreen.PAD_TOP, [], 40.0, FightPlaces.where("cinder-hollow", false, gym))
		var town_backdrop: Node3D = town_stage.find_child("Backdrop", true, false) as Node3D
		check(town_backdrop != null and town_backdrop.get_child_count() == pool.size() - (0 if gym.is_empty() else 1), "the %s fight has its landmarks" % ("town" if gym.is_empty() else "gym"))
		for kind: String in ["Shop", "Home"]:
			check((town_stage.find_child("Building" + kind, true, false) != null) == gym.is_empty(), "the %s stands at the side of a town fight only" % kind)
		town_stage.queue_free()
	# Hearthfield's pieces the tamer walks on are no scenery.
	for mark: Array in FightPlaces.landmarks_of(GamePlaces.HEARTHFIELD):
		for low: String in HearthTown.LOW:
			check(mark[0] != HearthTown.model(low), "Hearthfield's %s is not a fight backdrop" % low)


## A tinted prop's light shaft keeps its tint when it is made one, whether or not an untinted copy was set up first.
func tinted_beams_keep_their_tint() -> void:
	var beam := StandardMaterial3D.new()
	beam.resource_name = DayCycle.BEAM_NAME
	var rows := ModelRows.new()
	for turn: String in ["first", "again"]:
		var lit: BaseMaterial3D = rows._material(beam, Color(1.0, 0.2, 0.2)) as BaseMaterial3D
		DayCycle.make_beam(lit)
		check(lit.albedo_color.is_equal_approx(Color(1.0, 0.2, 0.2, 0.0)), "a tinted light shaft keeps its tint, set up %s (%s)" % [turn, lit.albedo_color])
	rows.free()
