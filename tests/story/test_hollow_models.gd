extends GameTest
## Cinder Hollow's own models (assets/story/places/cinder-hollow/) load and keep
## their promises:
## - every prop, landmark, hat, sign, tree and prop scene loads, keeps its triangle budget
##   (blender/budgets.json) and stands on the ground (its lowest point at most 5 cm up:
##   nothing floats; the hanging ones and the hats, worn on the head, excepted);
## - each of the four building outsides keeps the building contract of the shared models: the same
##   footprint (x, z), door, room, blocks and spots in its building.json (only the height is its own, and the
##   model's top is within it; the gym's round chimney is the one part allowed above), the model inside its
##   footprint, a "Door" mesh with its origin on the hinge where building.json says, a hall behind it clear
##   for the door's swing, the doorway strip open from the hall to the footprint's front edge, a "Beam"
##   or "Glow" material, and its triangle budget;
## - the clock tower carries its own hands for the kit's "clock" (ClockHands): an hour and a minute
##   hand on each of the four faces, each turning round the tower's axis at the dials' height, out at
##   its own face and pointing at twelve, and the time turns them;
## - Cinder Hollow's fight stage (FightPlaces, "cinder-hollow") stands some of these models round its wild
##   field, each loading and clear of the ring (6 m round the middle).

const DIR: String = "res://assets/story/places/cinder-hollow/"
## The clock dials' middle above the ground (blender/build_landmarks.py, DIAL_Y).
const DIAL_Y: float = 5.05
const OLD_DIR: String = "res://assets/story/buildings/"
## The hall starts this far behind the hinge (as test_building_shop.gd).
const HALL_FROM: float = 0.045
## The doorway strip is checked from this height to head height (steps, mats and the porch deck lie lower).
const STRIP_FROM: float = 0.2
const HEAD: float = 1.8
## How high a ground model's lowest point may be (nothing floats).
const FLOAT_LIMIT: float = 0.05
## The gym's round chimney may rise above the footprint's height.
const GYM_CHIMNEY_TOP: float = 11.2
const BODIES: Dictionary = {"shop": "ShopOutside", "gym": "Gym", "home": "Cottage", "medical": "Body"}

var budgets: Dictionary = {}


func run() -> void:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(DIR + "blender/budgets.json"))
	check(parsed is Dictionary, "blender/budgets.json loads")
	if not parsed is Dictionary:
		return
	budgets = parsed
	var least: Dictionary = {"props": 40, "landmarks": 15, "hats": 7, "signs": 14, "trees": 7, "scenes": 14}
	for group: String in least:
		var names: Dictionary = budgets[group]
		check(names.size() >= int(least[group]), "%s: %d models listed" % [group, names.size()])
		for name: String in names:
			model_keeps_its_budget(group, name, int(names[name]))
	for name: String in BODIES:
		building_keeps_the_contract(name)
	clock_has_its_hands()
	fights_use_own_models()


func model_keeps_its_budget(group: String, name: String, budget: int) -> void:
	var path: String = DIR + group + "/" + name + ".glb"
	var scene: PackedScene = load(path) as PackedScene
	check(scene != null, "%s loads" % path)
	if scene == null:
		return
	var model: Node3D = scene.instantiate() as Node3D
	var stats: Dictionary = mesh_stats(model)
	check(stats.triangles > 0 and stats.triangles <= budget, "%s: %d triangles, budget %d" % [name, stats.triangles, budget])
	check(stats.materials.has("Plants" if group == "trees" else "Palette"), "%s: drawn with the vertex-coloured Palette material, a tree with the painted leaves" % name)
	if group != "hats" and not (budgets["hanging"] as Array).has(name):
		var low: float = (stats.bounds as AABB).position.y
		check(low <= FLOAT_LIMIT, "%s: stands on the ground (lowest point %.3f m)" % [name, low])
	model.free()


func building_keeps_the_contract(name: String) -> void:
	var info: Dictionary = read_json(DIR + "buildings/" + name + "/building.json")
	var old: Dictionary = read_json(OLD_DIR + name + "/building.json")
	check(not info.is_empty() and not old.is_empty(), "%s: both building.json files load" % name)
	if info.is_empty() or old.is_empty():
		return
	for key: String in ["door", "room", "blocks", "spots"]:
		check(info.get(key) == old.get(key), "%s: building.json keeps the old %s" % [name, key])
	var fp: Array = info.footprint
	check(fp[0] == old.footprint[0] and fp[2] == old.footprint[2], "%s: the footprint keeps its x and z (%s)" % [name, fp])
	var scene: PackedScene = load(DIR + "buildings/" + name + "/outside.glb") as PackedScene
	check(scene != null, "%s: outside.glb loads" % name)
	if scene == null:
		return
	var model: Node3D = scene.instantiate() as Node3D
	var stats: Dictionary = mesh_stats(model)
	var budget: int = int(budgets["buildings"][name])
	check(stats.triangles <= budget, "%s: %d triangles, budget %d" % [name, stats.triangles, budget])
	check(stats.materials.has("Beam") or stats.materials.has("Glow"), "%s: the windows light up (Beam or Glow)" % name)
	var box: AABB = stats.bounds
	check(maxf(-box.position.x, box.end.x) <= fp[0] / 2.0 + 0.002 and maxf(-box.position.z, box.end.z) <= fp[2] / 2.0 + 0.002,
		"%s: the model %s fits its footprint %s" % [name, box, fp])
	check(box.end.y <= (GYM_CHIMNEY_TOP if name == "gym" else fp[1] + 0.001), "%s: the model's top %.2f is within its height" % [name, box.end.y])
	check(box.position.y > -0.1 and box.position.y < 0.01, "%s: the origin is on the ground (lowest %.3f)" % [name, box.position.y])
	var body: MeshInstance3D = model.get_node_or_null(BODIES[name]) as MeshInstance3D
	var door: MeshInstance3D = model.get_node_or_null("Door") as MeshInstance3D
	check(body != null and door != null, "%s: has its %s body and a Door mesh" % [name, BODIES[name]])
	if body == null or door == null:
		model.free()
		return
	var leaf: AABB = door.mesh.get_aabb()
	check(absf(leaf.position.x) < 0.01 and absf(leaf.position.y) < 0.02 and absf(leaf.position.z) < 0.01,
		"%s: the door's origin is on its hinge (its leaf starts at %s)" % [name, leaf.position])
	var middle: float = door.position.x + leaf.size.x / 2.0
	check(absf(middle - float(info.door[0])) < 0.05 and absf(door.position.z - float(info.door[1])) < 0.15,
		"%s: the door (middle x %.2f, z %.2f) is where building.json says %s" % [name, middle, door.position.z, info.door])
	var points: PackedVector3Array = vertices_of(body, model)
	# The leaf swings HouseLife.OPEN_ANGLE degrees into the hall: nothing of the body may stand there.
	var swung: Transform3D = door.transform * Transform3D(Basis(Vector3.UP, deg_to_rad(HouseLife.OPEN_ANGLE)), Vector3.ZERO)
	var sweep: AABB = swung * AABB(leaf.position + Vector3(0.03, 0.05, 0.0), leaf.size - Vector3(0.06, 0.1, 0.0))
	sweep.size.z = (door.position.z - HALL_FROM) - sweep.position.z
	# The doorway strip the tamer walks through: the door's width, from the hall's back (TownLayout's
	# hall depth) to the footprint's front edge.
	var width: float = leaf.size.x
	var wall: float = float(info.door[1])
	var hall: float = minf(width + 0.05, wall + float(fp[2]) / 2.0 - 0.3)
	var strip := AABB(Vector3(float(info.door[0]) - width / 2.0 + 0.02, STRIP_FROM, wall - hall),
		Vector3(width - 0.04, HEAD - STRIP_FROM, float(fp[2]) / 2.0 - (wall - hall)))
	var in_swing: int = 0
	var in_strip: int = 0
	for p: Vector3 in points:
		if sweep.has_point(p):
			in_swing += 1
		if strip.has_point(p):
			in_strip += 1
	check(in_swing == 0, "%s: the hall is clear for the door's swing (%d points in the way)" % [name, in_swing])
	check(in_strip == 0, "%s: the doorway strip %s is open (%d points in it)" % [name, strip, in_strip])
	model.free()


func read_json(path: String) -> Dictionary:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	return parsed if parsed is Dictionary else {}

# ---------------------------------------------------------------- meshes (as test_building_shop.gd)
## Triangles, distinct material names and the bounds (in the model's own space) of every mesh.
func mesh_stats(model: Node3D) -> Dictionary:
	var triangles: int = 0
	var names: Array[String] = []
	var box: AABB
	var first: bool = true
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		for s: int in mi.mesh.get_surface_count():
			var arrays: Array = mi.mesh.surface_get_arrays(s)
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			triangles += (index.size() if not index.is_empty() else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
			var mat: Material = mi.mesh.surface_get_material(s)
			var name: String = mat.resource_name if mat != null else "<none>"
			if not names.has(name):
				names.append(name)
		var part: AABB = to_model(mi, model) * mi.mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return {"triangles": triangles, "materials": names, "bounds": box}


func to_model(node: Node3D, model: Node3D) -> Transform3D:
	var t: Transform3D = Transform3D.IDENTITY
	var n: Node = node
	while n != null and n != model:
		t = (n as Node3D).transform * t
		n = n.get_parent()
	return t


func vertices_of(mi: MeshInstance3D, model: Node3D) -> PackedVector3Array:
	var t: Transform3D = to_model(mi, model)
	var out := PackedVector3Array()
	for s: int in mi.mesh.get_surface_count():
		for p: Vector3 in mi.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
			out.append(t * p)
	return out


func clock_has_its_hands() -> void:
	var tower: Node3D = (load(DIR + "landmarks/clock-tower.glb") as PackedScene).instantiate()
	root.add_child(tower)
	var hands: ClockHands = ClockHands.of(tower)
	check(hands != null, "the clock tower has hands")
	if hands == null:
		tower.free()
		return
	for i: int in ClockHands.FACES:
		var out: Vector3 = Vector3.BACK.rotated(Vector3.UP, deg_to_rad(90.0 * i))
		for kind: String in ["HourHand", "MinuteHand"]:
			var hand: Node3D = tower.find_child("%s%d" % [kind, i], true, false) as Node3D
			check(hand != null, "face %d has its %s" % [i, kind])
			if hand == null:
				continue
			check(Vector2(hand.position.x, hand.position.z).length() < 0.01 and absf(hand.position.y - DIAL_Y) < 0.05,
					"%s%d turns round the tower's axis at the dials (%s)" % [kind, i, hand.position])
			var box: AABB = (hand.get_child(0) as MeshInstance3D).get_aabb() if hand is not MeshInstance3D else (hand as MeshInstance3D).get_aabb()
			var middle: Vector3 = box.get_center()
			check(middle.dot(out) > 0.7 and middle.y > 0.05, "%s%d stands out at its face, pointing at twelve (%s)" % [kind, i, middle])
	hands.show_time(0.25)
	var minute: Node3D = tower.find_child("MinuteHand0", true, false) as Node3D
	var hour: Node3D = tower.find_child("HourHand0", true, false) as Node3D
	check(hands.shown_minute() == 360 and hour.basis.is_equal_approx(Basis(Vector3.BACK, -PI)) and minute.basis.is_equal_approx(Basis.IDENTITY),
			"six o'clock turns the hour hand down and leaves the minute hand at twelve")
	tower.free()


func fights_use_own_models() -> void:
	var own: int = 0
	for prop: Array in FightPlaces.LOOKS["cinder-hollow"]["wild_props"]:
		if not str(prop[0]).begins_with(DIR):
			continue
		own += 1
		check(load(str(prop[0])) is PackedScene, "%s loads for the fight" % prop[0])
		check(Vector2(float(prop[1]), float(prop[2])).length() >= 6.0, "%s stands clear of the ring" % prop[0])
	check(own >= 3, "the fight stage stands Cinder Hollow's own models (%d)" % own)
