extends PlacesKit
## Cinder Hollow by firelight, its valley and its drawing cost, on its data and models:
## - no window is a "Glow" block (a "Glow" surface glows one colour all over, so big panes are
##   light shafts, "Beam", which keep their painted orange): no "Glow" surface without a picture of its own is a sheet bigger
##   than GLOW_AREA;
## - the fires' models carry "Beam" light: mill, gym, braziers, the campfire, the river's and the ground's light,
##   strong enough to see at night and no white block (place.gd's light "beams"), buildings' and props' alike;
## - the lights, clock hands, hills and flat ground cast no shadow (blender/no_shadows.py): a surface costs a
##   draw call in each shadow split;
## - effects/fire_air.tscn stands at the place's middle with a spark at every brazier and the camp's fire, its
##   smoke rises from the models' own tops, and it burns brighter by night, with the drift only then;
## - Wolf Watch is a prop (never fades to a glass box round the tamer), and still blocks;
## - the river's bends are the ones its banks and lights were built along, and it bends;
## - ridges stand west, north and east, over the ground's edge, outside the river too.

const ID: String = "cinder-hollow"
const DIR: String = "res://assets/story/places/cinder-hollow/"
const LANDMARKS: String = "res://assets/story/places/cinder-hollow/blender/build_landmarks.py"
const AIR: String = "res://assets/story/places/cinder-hollow/effects/fire_air.tscn"
const AIR_BUILDER: GDScript = preload("res://assets/story/places/cinder-hollow/effects/build_fire_air.gd")
const AIR_SCRIPT: GDScript = preload("res://assets/story/places/cinder-hollow/effects/fire_air.gd")
## The most lit surface (square metres) one "Glow" triangle may have: a lamp's or a flame's, not a pane's.
const GLOW_AREA: float = 0.12
const LIT: Array[String] = ["landmarks/mill.glb", "landmarks/clock-tower.glb", "landmarks/river-lights.glb",
	"landmarks/forge-lights.glb", "buildings/gym/outside.glb", "buildings/shop/outside.glb", "buildings/home/outside.glb",
	"buildings/medical/outside.glb", "props/brazier.glb", "props/fire-ring.glb", "props/double-lamp.glb", "scenes/camp.glb"]
const SHADOWLESS: Array[String] = ["trail", "hill-long", "hill-ridge", "hill-round", "river-lights", "forge-lights", "rails"]

var data: Dictionary = {}


func run() -> void:
	data = PlaceMaps.of(ID)
	windows_are_not_blocks()
	needless_shadows_are_off()
	fire_in_the_air()
	wolf_watch_never_fades()
	river_bends()
	valley_of_hills()
	ground_light_by_its_fires()
	firelight_shows_at_night()


func meshes(path: String) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	var scene: PackedScene = load(path) as PackedScene
	check(scene != null, "%s loads" % path)
	if scene == null:
		return out
	var model: Node = scene.instantiate()
	root.add_child(model)
	model.queue_free()
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		out.append(found as MeshInstance3D)
	return out


func windows_are_not_blocks() -> void:
	for path: String in LIT:
		var beams: int = 0
		var biggest: float = 0.0
		for item: MeshInstance3D in meshes(DIR + path):
			for i: int in item.mesh.get_surface_count():
				var material: Material = item.mesh.surface_get_material(i)
				if DayCycle.is_beam(material):
					beams += 1
				# A painted pane (house_import.gd) shines through its own picture of a lit room, so it is no block of one colour.
				elif DayCycle.is_glow(material) and (material as BaseMaterial3D).emission_texture == null:
					biggest = maxf(biggest, biggest_triangle(item.mesh, i))
		check(beams > 0, "%s has firelight (a Beam surface)" % path)
		check(biggest <= GLOW_AREA, "%s: no Glow pane (the biggest glowing triangle is %.3f m2, %.2f at most)" % [path, biggest, GLOW_AREA])


func biggest_triangle(mesh: Mesh, surface: int) -> float:
	var arrays: Array = mesh.surface_get_arrays(surface)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var order: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var out: float = 0.0
	for i: int in range(0, order.size() - 2, 3):
		var a: Vector3 = points[order[i]]
		out = maxf(out, (points[order[i + 1]] - a).cross(points[order[i + 2]] - a).length() / 2.0)
	return out


func needless_shadows_are_off() -> void:
	var off: int = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for model: String in SHADOWLESS:
		for item: MeshInstance3D in meshes("%slandmarks/%s.glb" % [DIR, model]):
			check(item.cast_shadow == off, "%s's %s casts no shadow (else run blender/no_shadows.py and --import)" % [model, item.name])
	var hands: int = 0
	for item: MeshInstance3D in meshes(DIR + "landmarks/clock-tower.glb"):
		if str(item.name).contains("Hand"):
			hands += 1
			check(item.cast_shadow == off, "the clock's %s casts no shadow (else run blender/no_shadows.py and --import)" % item.name)
		elif not str(item.name).ends_with("-light"):
			check(item.cast_shadow != off, "the clock tower itself still casts one")
	check(hands == 8, "all eight clock hands are there (%d)" % hands)
	for path: String in LIT:
		if not path.begins_with("landmarks") and not path.begins_with("buildings"):
			continue
		var lights: int = 0
		for item: MeshInstance3D in meshes(DIR + path):
			if str(item.name).ends_with("-light"):
				lights += 1
				check(item.cast_shadow == off, "%s's %s casts no shadow (else run blender/no_shadows.py and --import)" % [path, item.name])
		check(lights > 0 or path.contains("-lights"), "%s keeps its lights in their own node" % path)


func fire_in_the_air() -> void:
	var marks: Array = (data["landmarks"] as Array).filter(func(m: Dictionary) -> bool: return m["model"] == AIR)
	check(marks.size() == 1 and (marks[0]["at"] as Vector2) == Vector2.ZERO and not marks[0].get("backdrop", true),
			"the fires' air stands once, at the place's middle, out of the fights' backdrop")
	var air: Node3D = (load(AIR) as PackedScene).instantiate() as Node3D
	root.add_child(air)
	var fires: PackedVector3Array = air.get(&"fires")
	check(fires.size() >= 6 and fires == AIR_BUILDER.low_fires(),
			"a spark at every brazier and the camp's fire (%d; else run effects/build_fire_air.gd again)" % fires.size())
	var tops: PackedVector3Array = air.get(&"stacks")
	check(tops.size() == 3 and tops == AIR_BUILDER.smoking_tops(), "smoke over the mill's two stacks and the gym's chimney (%s)" % tops)
	check((load(AIR) as PackedScene).get_state().get_node_count() == 1 and air.get_script() == AIR_SCRIPT, "and the scene holds nothing the builder does not make")
	tops_on_the_models("landmarks/mill.glb", AIR_BUILDER.MILL_TOPS)
	tops_on_the_models("buildings/gym/outside.glb", [AIR_BUILDER.GYM_TOP])
	var sparks := air.get_node("Sparks") as CPUParticles3D
	var drift := air.get_node("Drift") as CPUParticles3D
	var by_day: float = strength(sparks)
	for part: CPUParticles3D in [sparks, drift, air.get_node("Smoke") as CPUParticles3D]:
		check(((part.mesh as QuadMesh).material as StandardMaterial3D).billboard_keep_scale, "%s keeps its puffs' own sizes" % part.name)
	check(by_day > 0.0 and not drift.visible, "by day the fires spark faintly and nothing drifts")
	air.call(&"show_night", 1.0)
	var share: float = by_day / strength(sparks)
	check(absf(share - float(AIR_SCRIPT.get_script_constant_map()["DAY_SPARKS"])) < 0.01, "by day the sparks have DAY_SPARKS of the night's light, dimmed once (%.3f)" % share)
	check(drift.visible, "by night embers drift")
	for part: CPUParticles3D in [sparks, drift, air.get_node("Smoke") as CPUParticles3D]:
		check(part.emitting and part.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s runs and casts no shadow" % part.name)
	air.call(&"show_night", 0.0)
	check(is_equal_approx(strength(sparks), by_day) and not drift.visible, "and the day puts them back")
	air.queue_free()


## Each of `tops` (in `path`'s own space) lies on a glowing lip of the model: within 15 cm up, over its middle.
func tops_on_the_models(path: String, tops: Array[Vector3]) -> void:
	for top: Vector3 in tops:
		var lip := AABB()
		for item: MeshInstance3D in meshes(DIR + path):
			for i: int in item.mesh.get_surface_count():
				if str(item.mesh.surface_get_material(i).resource_name) != "Glow-ember":
					continue
				for point: Vector3 in item.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
					var at: Vector3 = item.global_transform * point
					if Vector2(at.x - top.x, at.z - top.z).length() < 0.5 and absf(at.y - top.y) < 0.2:
						lip = lip.expand(at) if lip.has_volume() or lip.size != Vector3.ZERO or lip.position != Vector3.ZERO else AABB(at, Vector3.ZERO)
		var middle: Vector3 = lip.get_center()
		check(lip.size.x > 0.6 and Vector2(middle.x - top.x, middle.z - top.z).length() < 0.12, "%s smokes from its lip at %s (%s)" % [path, top, lip])


func strength(part: CPUParticles3D) -> float:
	var colour: Color = ((part.mesh as QuadMesh).material as StandardMaterial3D).albedo_color
	return colour.r * colour.a


func wolf_watch_never_fades() -> void:
	var ends: Callable = func(entry: Variant) -> bool:
		return entry is Dictionary and str((entry as Dictionary)["model"]).ends_with("/wolf-watch.glb")
	check((data["landmarks"] as Array).filter(ends).is_empty(), "Wolf Watch is no landmark, so it never fades to a glass box")
	var props: Array = (data["props"] as Array).filter(ends)
	check(props.size() == 1 and (props[0] as Dictionary).has("block"), "it stands among the props, and still blocks")


func river_bends() -> void:
	var river: Dictionary = {}
	for water: Dictionary in (data["terrain"] as Dictionary)["rivers"]:
		if float(water["width"]) > 5.0:
			river = water
	check(not river.is_empty(), "the Ember River flows")
	if river.is_empty():
		return
	var points: Array = river["points"]
	var text: String = FileAccess.get_file_as_string(LANDMARKS)
	var built: String = text.get_slice("RIVER_POINTS = ", 1).get_slice("\n\n", 0)
	var number := RegEx.create_from_string("\\((-?[\\d.]+), (-?[\\d.]+)\\)")
	var from_builder: Array = []
	for found: RegExMatch in number.search_all(built.get_slice("RIVER_WIDTH", 0)):
		from_builder.append(Vector2(float(found.get_string(1)), float(found.get_string(2))))
	check(from_builder == points, "its banks and lights were built along its bends (%d, %d points)" % [from_builder.size(), points.size()])
	var turns: int = 0
	for i: int in range(1, points.size() - 1):
		var before: float = (points[i] as Vector2).x - (points[i - 1] as Vector2).x
		var after: float = (points[i + 1] as Vector2).x - (points[i] as Vector2).x
		if before * after < 0.0:
			turns += 1
	check(turns >= 3, "it swings from side to side, no canal (%d turns)" % turns)


func valley_of_hills() -> void:
	var sides: Dictionary = {"west": 0, "north": 0, "east": 0}
	var kinds: Dictionary = {}
	for mark: Dictionary in data["landmarks"]:
		if not str(mark["model"]).get_file().begins_with("hill-"):
			continue
		kinds[mark["model"]] = true
		check(not mark.has("block"), "%s never blocks or fades" % mark["model"])
		var at: Vector2 = mark["at"]
		var side: String = "west" if at.x < -24.0 else ("east" if at.x > 30.0 else "north")
		sides[side] = int(sides[side]) + 1
		check(in_the_river(mark) == 0, "%s at %s keeps its feet out of the Ember River (%d points in it)" % [mark["model"], at, in_the_river(mark)])
	for at: Variant in [null, PlaceMaps.world(ID, Vector2(0.3, 0.3)), PlaceMaps.world(ID, Vector2(0.0, -20.0))]:
		for wild: bool in [true, false]:
			for path: String in FightPlaces.backdrop_of(ID, at, wild):
				var model: String = path.get_file().get_basename()
				check(not SHADOWLESS.has(model) and path != AIR, "a fight at %s never stands %s up behind it" % [at, model])
	check(kinds.size() >= 3, "three shapes of hill (%d)" % kinds.size())
	for side: String in sides:
		check(int(sides[side]) >= 2, "a ridge of hills %s (%d)" % [side, sides[side]])


## How many of hill `mark`'s points above the ground lie over the river's water.
func in_the_river(mark: Dictionary) -> int:
	var count: int = 0
	var river: Dictionary = (data["terrain"] as Dictionary)["rivers"][0]
	for item: MeshInstance3D in meshes(str(mark["model"])):
		for i: int in item.mesh.get_surface_count():
			for point: Vector3 in item.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
				var at: Vector3 = AIR_BUILDER.on_entry(mark, item.global_transform * point)
				for k: int in (river["points"] as Array).size() - 1:
					var near: Vector2 = Geometry2D.get_closest_point_to_segment(Vector2(at.x, at.z), river["points"][k], river["points"][k + 1])
					if near.distance_to(Vector2(at.x, at.z)) < float(river["width"]) / 2.0:
						count += 1
						break
	return count


## forge-lights.glb is built at fixed spots: the gym, the mill and the carousel still stand where it was built for.
func ground_light_by_its_fires() -> void:
	for house: Array in data["houses"]:
		if house[0] == "gym":
			check(house[1] == Vector2(8.6, -9.5), "the gym stands by its light on the ground (else move forge_lights in build_landmarks.py)")
	var spots: Dictionary = {"mill.glb": Vector2(13.6, -21.0), "carousel.glb": Vector2(-9.6, -12.3)}
	for mark: Dictionary in data["landmarks"]:
		var model: String = str(mark["model"]).get_file()
		if spots.has(model):
			check(mark["at"] == spots[model], "%s stands by its light on the ground (else move forge_lights in build_landmarks.py)" % model)


## Cinder Hollow's own "beams" lifts its panes and pools over the shared light shafts' faint strength, and DayCycle
## lights both a building's Beam and a prop row's with it; by day they are gone.
func firelight_shows_at_night() -> void:
	var light: Dictionary = data["light"]
	var world := Node3D.new()
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	world.add_child(sun)
	var air := WorldEnvironment.new()
	air.name = "WorldEnvironment"
	air.environment = Environment.new()
	world.add_child(air)
	var place := Node3D.new()
	place.add_child((load(DIR + "buildings/gym/outside.glb") as PackedScene).instantiate())
	var rows := ModelRows.new()
	rows.copies.append([DIR + "props/brazier.glb", Transform3D.IDENTITY, Color.WHITE])
	place.add_child(rows)
	var day := DayCycle.new()
	world.add_child(day)
	root.add_child(world)
	root.add_child(place)
	day.watch_place(null, place)
	day.set_mood(data.get("sky", {}), light)
	var lit: Array[BaseMaterial3D] = DayCycle.beam_materials(place)
	lit.append_array(rows.beam_materials())
	check(lit.size() >= 2 and not rows.beam_materials().is_empty(), "the gym and the braziers have firelight (%d)" % lit.size())
	day.time = 0.0
	day.apply()
	for material: BaseMaterial3D in lit:
		var seen: float = material.albedo_color.a
		check(seen > 0.3 and seen < 0.7, "Cinder Hollow's firelight shows at night and is no white block (%.2f)" % seen)
	day.time = 0.5
	day.apply()
	for material: BaseMaterial3D in lit:
		check(material.albedo_color.a == 0.0, "and is gone at noon (%.2f)" % material.albedo_color.a)
	world.free()
	place.free()
