extends PlacesKit
## The world kit (docs/world-kit.md): a made-up place "zorblax" that uses every key the kit knows is
## built, walked and visited: its own building's door opens and leads in and out, a landmark, a hill,
## a bank, steps, a river and a pond block the tamer, own props and trees load (tinted), the ground
## is its own (planks underfoot, a painted mark), the sky and light change while there (and come back
## in Hearthfield), its ambient sounds play (the placed one louder near it), its own tune plays in the
## wild, and its people's look is worked out. Then each of the island's places, built from its
## PlaceMaps entry without its own file's keys, gives the node tree in PLAIN_HASHES
## (PlaceTreeHash), so the kit's keys change nothing in a place without them. When the plain build changes on
## purpose, take the new hashes from this test's failure message. Made-up saves only.

const ID: String = WorldKitDemo.ID
## The node-tree hashes of the island's places, built from PLACES alone.
const PLAIN_HASHES: Dictionary[String, String] = {
	"shellport": "44a42187b14e09fcdb8dbe13ade1375fa7d995bd1af673c905a8597df370a1b9",
	"cinder-hollow": "5a59d8b499b851e450493d0fb047e214766303dff92de05171c90ed76ffa5a62",
	"galecrest": "cc25f6e950100496d276e33d14fbadbb50205c1b925fe95dbad62eee1fd21e2f",
	"starfall-summit": "1a726ec7b91469ca63a4c24dcff338c152dd37d76d0f429c9c2720aab277e6e4",
}
const SHOP: String = WorldKitDemo.SHOP
const TINT: Color = WorldKitDemo.TINT


func run() -> void:
	var watch: ErrorWatch = ErrorWatch.start()
	await visit_the_kit()
	no_error_lines(watch)


func visit_the_kit() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/world-kit-save.json" % checkout
	write(SAVE)
	PlaceMaps.add_test_place(ID, WorldKitDemo.data())
	check(PlaceKit.problems(WorldKitDemo.data()).is_empty(), "the made-up place's keys are all known (%s)" % ", ".join(PlaceKit.problems(WorldKitDemo.data())))
	await router.go("story")
	await settle()
	await steps(4)
	var noon_ambient: Color = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment.ambient_light_color
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	travel().go_now(ID)
	await steps(3)
	check(travel().area == ID and travel().place != null, "the made-up place is built (%s)" % travel().area)
	if travel().place != null:
		await pieces_are_built()
		await sky_and_light(day, noon_ambient)
		await blockers_block()
		await sounds_and_music()
		await doors_lead_in_and_out(ID)
		people_look()
		travel().go_now(GamePlaces.HEARTHFIELD)
		await steps(2)
		check(day.moody({"a": 1}, 0.5, {}, {}) == {"a": 1}, "no sky or light keys change nothing")
		var env: Environment = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment
		# Back home the haze is the day's own again: its valley mist at this time (DayCycle's mist key).
		var home_haze: Vector2 = DayCycle.haze_of(float(DayCycle.values_at(day.time).mist))
		check(is_equal_approx(env.fog_density, home_haze.x) and is_equal_approx(env.fog_depth_begin, home_haze.y), "back in Hearthfield the haze is its own (%.3f)" % env.fog_density)
	materials_and_buildings()
	PlaceMaps.remove_test_place(ID)
	await plain_places_build_plain()
	clear()


func spot(at: Vector2) -> Vector3:
	return PlaceMaps.world(ID, at)


func pieces_are_built() -> void:
	var place: PlaceArea = travel().place
	var gym: int = place.houses.buildings.find("gym")
	var house: Node3D = place.houses.get_child(gym) as Node3D
	var model: Node3D = house.get_node("Model") as Node3D
	check(model.scene_file_path == SHOP and is_equal_approx(model.scale.x, 1.1), "the gym is the place's own model, sized (%s, %s)" % [model.scene_file_path, model.scale])
	check((house.get_node("DoorSign") as Label3D).text == "Zorblax Hall", "with its own words over the door")
	check(house.get_node_or_null("SignModel") != null, "and its own sign model")
	check(place.landmarks != null and place.landmarks.get_child(0).get_node_or_null("Model") != null, "the landmark's model is there")
	check(place.own_props != null and place.own_props.row_count() >= 2, "own props are drawn in rows (%d)" % (place.own_props.row_count() if place.own_props else 0))
	var tinted: bool = false
	for row: Node in place.own_props.get_children() if place.own_props else []:
		var mesh: Mesh = (row as MultiMeshInstance3D).multimesh.mesh
		var look: ShaderMaterial = mesh.surface_get_material(0) as ShaderMaterial
		if look != null and (look.get_shader_parameter(&"albedo_colour") as Color).is_equal_approx(LookToon.toon_of(PropRows.prop_material()).get_shader_parameter(&"albedo_colour") * TINT):
			tinted = true
	check(tinted, "an own prop is tinted in the toon shading")
	check(place.own_trees != null and place.own_trees.row_count() >= 3, "three own kinds of tree are drawn")
	rows_keep_to_their_side(place)
	var dark: Dictionary[bool, int] = {}
	for row: Node in place.own_props.get_children():
		var casts: bool = (row as MultiMeshInstance3D).cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		check(casts != String(row.name).begins_with("Well"), "only what \"no_shadow\" names casts none (%s: %s)" % [row.name, casts])
		dark[casts] = dark.get(casts, 0) + 1
	check(dark.size() == 2, "the made-up place has props of both kinds (%s)" % dark)
	check(place.tree_count() == (PlaceMaps.PLACES["shellport"]["trees"] as Array).size() + 1, "style trees keep their rows (%d)" % place.tree_count())
	check(place.get_node("OwnTreeTrunks").get_child_count() == 2, "own trees block at their trunks, the bush does not")
	var ground: ShaderMaterial = (place.get_node("Ground/Grass") as MeshInstance3D).mesh.surface_get_material(0) as ShaderMaterial
	check(ground.shader.resource_path == PlaceKit.GROUND_SHADER and int(ground.get_shader_parameter("path_kind")) == 2, "the ground is the place's own, its paths planks")
	check(place.get_node_or_null("Marks/Mark0") != null, "the painted mark lies on the ground")
	check(GroundKind.at(spot(Vector2(0.0, 10.0))) == GroundKind.WOOD, "planks sound as wood underfoot")
	check(GroundKind.at(spot(Vector2(-17.5, -37.5))) == GroundKind.WATER, "the river is water")
	check(GroundKind.at(spot(Vector2(16.5, -26.0))) == GroundKind.WATER, "the pond is water")
	for part: String in ["Hill0", "Bank0", "Steps0", "River0", "Pond0"]:
		check(place.get_node_or_null("Terrain/" + part) != null, "the terrain has its %s" % part)
	var normals: PackedVector3Array = PlaceTerrain.mound_mesh(Vector2(5.0, 4.0), 1.2).surface_get_arrays(0)[Mesh.ARRAY_NORMAL]
	check(Array(normals).all(func(n: Vector3) -> bool: return n.y > 0.0), "the hill faces out (its front faces are seen)")
	await steps(1)


func sky_and_light(day: DayCycle, home_ambient: Color) -> void:
	var env: Environment = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment
	var sun: DirectionalLight3D = screen().get_node("World/Sun") as DirectionalLight3D
	day.apply()
	var plain: Dictionary = DayCycle.values_at(day.time)
	check(env.ambient_light_color.is_equal_approx((plain.ambient as Color) * Color(0.8, 0.9, 1.1)), "the place's ambient light is its own (%s)" % env.ambient_light_color)
	check(is_equal_approx(sun.light_energy, float(plain.energy) * 0.8), "the sun is dimmer there (%.2f)" % sun.light_energy)
	check(is_equal_approx(env.fog_density, 0.5), "the haze is thicker (%.2f)" % env.fog_density)
	day.indoors = true
	day.apply()
	check(is_equal_approx(env.fog_density, LookLight.HAZE_STRENGTH), "a room keeps the plain haze (%.3f)" % env.fog_density)
	day.indoors = false
	day.apply()
	check(is_equal_approx(env.fog_density, 0.5), "and the place's haze is back outside")
	var turned: Vector3 = DayCycle.light_direction(day.time).rotated(Vector3.UP, deg_to_rad(20.0))
	check(sun.global_basis.z.normalized().distance_to(turned) < 0.01, "the sun's path is turned")
	var noon: Dictionary = DayCycle.moody(DayCycle.values_at(0.5), 0.5, travel().place.data["sky"], {})
	check((noon.top as Color).is_equal_approx((DayCycle.values_at(0.5).top as Color) * Color(0.8, 0.85, 1.2)), "the sky's noon tint is its own")
	check(DayCycle.sky_tint(travel().place.data["sky"]["tint"], 0.0).is_equal_approx(Color(0.7, 0.6, 1.0)), "and its night tint")
	check(not home_ambient.is_equal_approx(env.ambient_light_color), "it differs from Hearthfield's")
	await steps(1)


## Pushes the tamer from `from` towards `to` for a while; true when it got within `near` of `to`.
func push(from: Vector2, to: Vector2, near: float = 0.5) -> bool:
	tamer().place_at(spot(from))
	await steps(2)
	var target: Vector3 = spot(to)
	for k: int in 240:
		var at: Vector3 = tamer().global_position
		var gap := Vector2(target.x - at.x, target.z - at.z)
		if gap.length() < near:
			break
		tamer().held = true
		tamer().held_push = gap.normalized()
		await physics_frame
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	var end: Vector3 = tamer().global_position
	return Vector2(target.x - end.x, target.z - end.z).length() < near


func blockers_block() -> void:
	check(not await push(Vector2(-10.0, -33.0), Vector2(-15.0, -33.0)), "the landmark blocks the tamer")
	check(not await push(Vector2(-17.5, -41.0), Vector2(-17.5, -37.5)), "the river blocks the tamer")
	check(not await push(Vector2(16.5, -23.0), Vector2(16.5, -26.0)), "the pond blocks the tamer")
	check(not await push(Vector2(-17.0, -15.5), Vector2(-17.0, -19.0)), "the hill blocks the tamer")
	check(not await push(Vector2(18.0, -35.0), Vector2(18.0, -40.0)), "the bank blocks the tamer")
	check(not await push(Vector2(5.5, 10.5), Vector2(5.5, 13.2)), "an own prop with a block blocks the tamer")
	check(not await push(Vector2(-17.5, -23.5), Vector2(-17.5, -27.0)), "an own tree's trunk blocks the tamer")
	check(await push(Vector2(17.5, -33.0), Vector2(17.5, -36.0)), "the bush that does not block lets the tamer through")
	var report: Dictionary = {"lowest": 0.0, "outside": false}
	tamer().place_at(PlaceMaps.start(ID))
	await steps(2)
	for corner: Vector2 in [Vector2(0.0, 10.0), Vector2(0.0, -1.0)] + (travel().place.data["wild_path"] as Array):
		if not await walk_to(spot(corner), ID, report):
			break
	check(not bool(report["outside"]) and float(report["lowest"]) > -0.2, "the place is walked from its start to the end of its wild path (%s)" % report)


func sounds_and_music() -> void:
	var sounds: PlaceSounds = travel().place.sounds
	check(sounds != null and sounds.count() == 2, "the place has its two sounds")
	if sounds == null:
		return
	tamer().place_at(spot(Vector2(-16.5, -40.0)))
	await steps(3)
	var near: float = sounds.gain_of(0)
	check((sounds.player(0) as AudioStreamPlayer3D).playing and near > 0.1, "the river plays near it (%.2f)" % near)
	check((sounds.player(1) as AudioStreamPlayer).playing and is_equal_approx(sounds.gain_of(1), 0.2), "the wind plays everywhere at its volume")
	tamer().indoors = true
	await steps(2)
	check(sounds.gain_of(1) > 0.1, "through a door they go softly (%.2f)" % sounds.gain_of(1))
	await steps(int(StorySound.DOOR_TIME * 60.0) + 10)
	check(sounds.gain_of(0) == 0.0 and sounds.gain_of(1) == 0.0, "a room hears neither (%.2f, %.2f)" % [sounds.gain_of(0), sounds.gain_of(1)])
	tamer().indoors = false
	var story_sound: StorySound = screen().get_node("World/Sound") as StorySound
	check(sounds.master == story_sound, "the place's sounds follow Story Mode's sound")
	story_sound.muted = true
	await steps(2)
	check(sounds.gain_of(1) == 0.0, "muting Story Mode mutes them")
	story_sound.muted = false
	var world: Node3D = screen().get_node("World") as Node3D
	world.visible = false  # As a fight hides it (BattleLife).
	await steps(2)
	check(sounds.gain_of(0) == 0.0 and sounds.gain_of(1) == 0.0, "nor are they heard under a fight (%.2f, %.2f)" % [sounds.gain_of(0), sounds.gain_of(1)])
	world.visible = true
	await steps(2)
	var music: StoryMusic = screen().get_node("StoryMusic") as StoryMusic
	check(music.piece_now() == "gym", "the place's own tune plays in its wild area (%s)" % music.piece_now())
	tamer().place_at(spot(Vector2(0.0, 8.0)))
	await steps(3)
	check(sounds.gain_of(0) < near, "the river is softer far from it (%.2f)" % sounds.gain_of(0))
	check(music.piece_now() == StoryMusic.PLACE_MUSIC["town"], "and the town's own tune in its town (%s)" % music.piece_now())


func people_look() -> void:
	var look: Dictionary = StoryLife.people_look(ID, "zorbie", "tamer")
	check(is_equal_approx(float(look["scale"]), 0.9) and str(look["hat"]).ends_with("sign.glb"), "one person's own look goes over the place's (%s)" % look)
	check((StoryLife.people_look(ID, "quix", "tamer")["tint"] as Color).is_equal_approx(Color(0.8, 0.9, 1.0)), "the others take the place's")
	check(StoryLife.people_look(ID, "quix", "titan:hackeen").is_empty(), "titans keep their own look")
	check(StoryLife.people_look("shellport", "quix", "tamer").is_empty(), "a place without the key changes nobody")
	var figure: StoryFigure = StoryFigure.make("zorbie", "tamer", Color.WHITE)
	figure.dress(1.3, "res://assets/story/props/sign.glb")
	check(is_equal_approx(figure.model.scale.y, 1.3 * PeopleLooks.size_of("zorbie", "tamer")) and figure.get_node_or_null("Hat") != null, "a person is sized and wears the hat")
	check(is_equal_approx(figure.mark.position.y, StoryFigure.HEIGHT * 1.3 + 0.6), "the quest mark rises with the head")
	figure.free()


## ModelRows keeps see-through materials as they are (as LookToon.apply); a building
## entry with only a sign keeps the shared building's shape.
func materials_and_buildings() -> void:
	var rows := ModelRows.new()
	var glass := StandardMaterial3D.new()
	glass.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	var leaves := StandardMaterial3D.new()
	leaves.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	check(rows._material(glass, Color.WHITE) == glass and rows._material(leaves, Color.WHITE) == leaves, "see-through materials (glass, cut-out leaves) keep their own look")
	check(rows._material(StandardMaterial3D.new(), Color.WHITE) is ShaderMaterial, "a plain one is toon-lit")
	rows.free()
	var signed: Dictionary = PlaceMaps.PLACES["shellport"].duplicate()
	signed["buildings"] = {"shop": {"sign": "Zorblax Goods"}}
	PlaceMaps.add_test_place("signed", signed)
	var shape: Dictionary = PlaceMaps.building_shape("signed", "shop")
	var shared: Dictionary = TownLayout.building_shape("shop")
	check(shape["sign"] == "Zorblax Goods" and shape["hall"] == shared["hall"] and shape["size"] == shared["size"], "a sign alone keeps the building's shape (%s)" % shape["hall"])
	PlaceMaps.remove_test_place("signed")


func plain_places_build_plain() -> void:
	for id: String in PLAIN_HASHES:
		PlaceMaps.add_test_place(id, PlaceMaps.PLACES[id])
		travel().go_now(id)
		await steps(2)
		var hash: String = PlaceTreeHash.of(travel().place)
		check(hash == PLAIN_HASHES[id], "%s without the kit's keys is built plain (hash %s)" % [id, hash])
		PlaceMaps.remove_test_place(id)
	travel().go_now(GamePlaces.HEARTHFIELD)
	await steps(2)


## A place's "cuts": no row of a model of its own whose copies add up (ModelRows.SPLIT_FROM) has copies on both
## sides of one, a light model keeps its one row, and no copy is lost.
func rows_keep_to_their_side(place: PlaceArea) -> void:
	var cut: float = place.at(Vector2(0.0, WorldKitDemo.CUT)).z
	var heavy: String = "res://assets/story/house-red.glb"
	var rows := ModelRows.new()
	rows.cuts = [cut]
	for z: float in [cut - 9.0, cut + 9.0, cut - 1.0, cut + 1.0]:
		for path: String in [heavy, WorldKitDemo.WALL]:
			rows.copies.append([path, Transform3D(Basis(), Vector3(0.0, 0.0, z)), Color.WHITE])
	check(ModelRows.triangles_of(heavy) * 4 >= ModelRows.SPLIT_FROM and ModelRows.triangles_of(WorldKitDemo.WALL) * 4 < ModelRows.SPLIT_FROM,
		"one heavy model and one light one (%d and %d triangles)" % [ModelRows.triangles_of(heavy), ModelRows.triangles_of(WorldKitDemo.WALL)])
	place.add_child(rows)
	var two_and_one: int = 2 * ModelRows.parts_of(heavy).size() + ModelRows.parts_of(WorldKitDemo.WALL).size()
	check(rows.row_count() == two_and_one, "the heavy model has a row on each side of the cut, the light one a single row (%d, wanted %d)" % [rows.row_count(), two_and_one])
	# The headless server keeps no copy's place, so count them: two copies stand on each side.
	for row: Node in rows.get_children():
		var wanted: int = 2 if String(row.name).begins_with("HouseRed") else 4
		var copies: int = (row as MultiMeshInstance3D).multimesh.instance_count
		check(copies == wanted, "%s draws %d copies (wanted %d)" % [row.name, copies, wanted])
	check(rows.stretch_of(cut - 1.0) == 0 and rows.stretch_of(cut + 1.0) == 1, "a cut parts what stands north of it from what stands south")
	check(place.own_props.cuts == rows.cuts and place.own_trees.cuts == rows.cuts, "the place's cuts reach its own props and trees")
	rows.free()
