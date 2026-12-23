extends GameTest
## Benny's Card Shop keeps the building contract (scripts/story/blender/build_shop.py):
## both models and building.json load; the outside fits its footprint and
## the 6.5 x 4.5 m limit, stands on the ground, has its "Door" mesh with the origin on the hinge in
## front of an empty hall it can swing into, and a "Glow" window; the inside is the 9 x 7 m room with
## 3 m walls, no front wall and a door gap, with every node the game fills (Card1..CardN,
## TitanSpot1..TitanSpotN, Npc, Counter) where building.json says; the blocks cover all the
## furniture, keep off the spots and leave a way from the door to the counter; and both models keep
## their triangle and material budgets.

const DIR: String = "res://assets/story/buildings/shop/"
const FOOTPRINT_LIMIT: Vector2 = Vector2(6.5, 4.5)
const OUTSIDE_TRIANGLES: int = 12000
const INSIDE_TRIANGLES: int = 30000
const MATERIALS: int = 6
const ROOM: Vector2 = Vector2(9.0, 7.0)
const WALL_HEIGHT: float = 3.0
## The hall starts this far behind the hinge (the hinge stands in the front wall, 4 cm from its back).
const HALL_FROM: float = 0.045
## The tamer's half width (m): blocks grow by this much when a path is walked.
const TAMER_RADIUS: float = 0.25
## Furniture is any vertex of the room this high or higher (the floor lights and the mat are lower).
const FURNITURE_FROM: float = 0.25
## How far a piece of furniture may stand past its block (bevels, a pot's lip).
const BLOCK_SLACK: float = 0.12
## The walls' edge band where wall trim, signs and cards hang: not furniture.
const WALL_BAND: float = 0.35

var info: Dictionary = {}


func run() -> void:
	info = read_info()
	check(not info.is_empty(), "building.json loads as a dictionary")
	if info.is_empty():
		return
	info_has_the_contract_keys()
	var outside: Node3D = load_model("outside.glb")
	var inside: Node3D = load_model("inside.glb")
	if outside != null:
		outside_keeps_the_contract(outside)
		outside.free()
	if inside != null:
		inside_keeps_the_contract(inside)
		inside.free()


func read_info() -> Dictionary:
	var text: String = FileAccess.get_file_as_string(DIR + "building.json")
	var parsed: Variant = JSON.parse_string(text)
	return parsed if parsed is Dictionary else {}


func load_model(file: String) -> Node3D:
	var scene: PackedScene = load(DIR + file) as PackedScene
	check(scene != null, "%s loads" % file)
	return scene.instantiate() as Node3D if scene != null else null


func info_has_the_contract_keys() -> void:
	var keys: Array = info.keys()
	keys.sort()
	check(keys == ["blocks", "door", "footprint", "room", "spots"], "building.json has exactly footprint, door, room, blocks and spots (got %s)" % [keys])
	var fp: Array = info.get("footprint", [])
	check(fp.size() == 3, "footprint is [x, height, z] (got %s)" % [fp])
	if fp.size() == 3:
		check(fp[0] <= FOOTPRINT_LIMIT.x + 0.001 and fp[2] <= FOOTPRINT_LIMIT.y + 0.001,
			"the footprint %s x %s is within the shop's %s x %s" % [fp[0], fp[2], FOOTPRINT_LIMIT.x, FOOTPRINT_LIMIT.y])
	check(info.get("room", []) == [ROOM.x, ROOM.y], "the room is 9 x 7 (got %s)" % [info.get("room")])
	check((info.get("door", []) as Array).size() == 2, "door is [x, z]")
	var spots: Dictionary = info.get("spots", {})
	check(spots.has("npc") and spots.has("counter"), "spots has npc and counter (got %s)" % [spots.keys()])
	for block: Variant in info.get("blocks", []):
		var sized: bool = block is Array and ((block as Array).size() == 4 or (block as Array).size() == 5) and block[2] > 0.0 and block[3] > 0.0
		check(sized and ((block as Array).size() == 4 or (float(block[4]) >= 0.0 and float(block[4]) <= minf(block[2], block[3]) / 2.0)),
			"a block is [cx, cz, w, d] (or [cx, cz, w, d, corner radius]) with a size (got %s)" % [block])


# ---------------------------------------------------------------- outside
func outside_keeps_the_contract(model: Node3D) -> void:
	var stats: Dictionary = mesh_stats(model)
	check(stats.triangles <= OUTSIDE_TRIANGLES, "outside: %d triangles, at most %d" % [stats.triangles, OUTSIDE_TRIANGLES])
	check(stats.materials.size() <= MATERIALS, "outside: %d materials %s, at most %d" % [stats.materials.size(), stats.materials, MATERIALS])
	check(stats.materials.has("Glow"), "outside: the window glass is on the Glow material (DayCycle lights it)")
	var box: AABB = stats.bounds
	var fp: Array = info.footprint
	check(maxf(-box.position.x, box.end.x) <= fp[0] / 2.0 + 0.001 and maxf(-box.position.z, box.end.z) <= fp[2] / 2.0 + 0.001,
		"outside: the model (%s) fits the footprint %s round its origin" % [box, fp])
	check(box.end.y <= fp[1] + 0.001, "outside: the model's top %.2f is within the footprint's height %s" % [box.end.y, fp[1]])
	check(box.position.y > -0.1 and box.position.y < 0.01, "outside: the origin is on the ground (lowest point %.3f)" % box.position.y)
	check(absf(box.position.x + box.end.x) < 0.05 and absf(box.position.z + box.end.z) < 0.05,
		"outside: the origin is in the middle of the footprint (model %s)" % box)
	pictures_load(model, ["Pack"])
	var door: MeshInstance3D = model.get_node_or_null("Door") as MeshInstance3D
	check(door != null, "outside: has a Door mesh")
	if door == null:
		return
	var leaf: AABB = door.mesh.get_aabb()
	check(absf(leaf.position.x) < 0.01 and absf(leaf.position.y) < 0.02 and absf(leaf.position.z) < 0.01,
		"outside: the door's origin is on its hinge (its leaf starts at %s)" % leaf.position)
	var middle: float = door.position.x + leaf.size.x / 2.0
	check(absf(middle - info.door[0]) < 0.05 and absf(door.position.z - info.door[1]) < 0.15,
		"outside: the door (middle x %.2f, z %.2f) is where building.json says %s" % [middle, door.position.z, info.door])
	check(door.position.z > 0.0, "outside: the door is on the south (+z) side")
	# The leaf swings HouseLife.OPEN_ANGLE degrees about its hinge into the hall: nothing of the house may stand
	# where the open leaf's box is, behind the front wall (the doorway it fits through shut; its
	# round top clears the arch, which a box test would not see).
	var swung: Transform3D = door.transform * Transform3D(Basis(Vector3.UP, deg_to_rad(HouseLife.OPEN_ANGLE)), Vector3.ZERO)
	var sweep: AABB = swung * AABB(leaf.position + Vector3(0.03, 0.05, 0.0), leaf.size - Vector3(0.06, 0.1, 0.0))
	sweep.size.z = (door.position.z - HALL_FROM) - sweep.position.z
	var body: MeshInstance3D = model.get_node_or_null("ShopOutside") as MeshInstance3D
	var in_the_way: int = 0
	if body != null:
		for p: Vector3 in vertices_of(body, model):
			if sweep.has_point(p):
				in_the_way += 1
	check(body != null and in_the_way == 0, "outside: the hall behind the door is clear for its swing (%d points in the way)" % in_the_way)


# ---------------------------------------------------------------- inside
func inside_keeps_the_contract(model: Node3D) -> void:
	var stats: Dictionary = mesh_stats(model)
	check(stats.triangles <= INSIDE_TRIANGLES, "inside: %d triangles, at most %d" % [stats.triangles, INSIDE_TRIANGLES])
	check(stats.materials.size() <= MATERIALS, "inside: %d materials %s, at most %d" % [stats.materials.size(), stats.materials, MATERIALS])
	var box: AABB = stats.bounds
	check(box.position.x <= -ROOM.x / 2.0 and box.end.x >= ROOM.x / 2.0 and box.position.z <= -ROOM.y / 2.0,
		"inside: the room spans 9 x 7 m round its origin (%s)" % box)
	check(box.end.y >= WALL_HEIGHT and box.end.y < WALL_HEIGHT + 0.5, "inside: the walls are 3 m (top %.2f)" % box.end.y)
	nodes_are_named(model)
	pictures_load(model, ["Pack", "CardBack"])
	var body: MeshInstance3D = model.get_node_or_null("ShopInside") as MeshInstance3D
	check(body != null, "inside: has the ShopInside mesh")
	if body == null:
		return
	var points: PackedVector3Array = vertices_of(body, model)
	var front_wall: int = 0
	var in_gap: int = 0
	for p: Vector3 in points:
		if p.z > ROOM.y / 2.0 - 0.2 and p.y > 0.4 and absf(p.x) < ROOM.x / 2.0 - 0.1:
			front_wall += 1
		if absf(p.x) < 0.9 and p.z > ROOM.y / 2.0 - 0.3 and p.y > 0.05:
			in_gap += 1
	check(front_wall == 0, "inside: no front wall (%d points above 0.4 m along the front, between the side walls)" % front_wall)
	check(in_gap == 0, "inside: the door gap in the front's middle is open (%d points in it)" % in_gap)
	blocks_cover_the_furniture(points)
	spots_are_free_and_reachable(model)


func nodes_are_named(model: Node3D) -> void:
	for name: String in ["Npc", "Counter", "Card1", "TitanSpot1"]:
		check(model.has_node(name), "inside: has the %s node" % name)
	var cards: int = count_numbered(model, "Card")
	var titans: int = count_numbered(model, "TitanSpot")
	var expected: int = cards + titans + 2 + 1
	check(model.get_child_count() == expected,
		"inside: only ShopInside, Npc, Counter, Card1..Card%d and TitanSpot1..TitanSpot%d at the top (got %s)" % [
			cards, titans, model.get_children().map(func(n: Node) -> String: return n.name)])
	var npc: Node3D = model.get_node_or_null("Npc") as Node3D
	var counter: Node3D = model.get_node_or_null("Counter") as Node3D
	if npc != null:
		check(npc.get_child_count() == 0 and not npc is MeshInstance3D, "inside: Npc is left empty")
		check(on_spot(npc, info.spots.npc), "inside: Npc stands at building.json's npc spot %s (is at %s)" % [info.spots.npc, npc.position])
	if counter != null:
		check(on_spot(counter, info.spots.counter), "inside: Counter is at building.json's counter spot %s (is at %s)" % [info.spots.counter, counter.position])
	for i: int in range(1, cards + 1):
		var card: Node3D = model.get_node("Card%d" % i) as Node3D
		check(card.position.z < -ROOM.y / 2.0 + 0.1 and card.position.y > 1.0 and card.basis.z.dot(Vector3.BACK) > 0.99,
			"inside: Card%d hangs on the back wall facing the room (at %s)" % [i, card.position])


## The picture materials found their pictures (the GLBs link to assets/pack/ instead of holding
## copies, so a moved or renamed picture would leave them blank).
func pictures_load(model: Node3D, names: Array[String]) -> void:
	var found: Dictionary = {}
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var mat := mesh.surface_get_material(s) as BaseMaterial3D
			if mat != null and mat.resource_name in names:
				found[mat.resource_name] = mat.albedo_texture != null
	for name: String in names:
		check(found.get(name, false), "%s: the %s material shows its picture" % [model.name, name])


## How many of base1, base2, ... there are, in a row from 1.
func count_numbered(model: Node3D, base: String) -> int:
	var n: int = 0
	while model.has_node("%s%d" % [base, n + 1]):
		n += 1
	return n


func on_spot(node: Node3D, spot: Array) -> bool:
	return absf(node.position.x - spot[0]) < 0.01 and absf(node.position.z - spot[1]) < 0.01 and absf(node.position.y) < 0.01


func blocks() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for b: Array in info.blocks:
		out.append(Rect2(b[0] - b[2] / 2.0, b[1] - b[3] / 2.0, b[2], b[3]))
	return out


## Every piece of furniture in the room stands inside a block, and every block holds furniture.
func blocks_cover_the_furniture(points: PackedVector3Array) -> void:
	var rects: Array[Rect2] = blocks()
	var used: Array[bool] = []
	used.resize(rects.size())
	var loose: Array[Vector3] = []
	for p: Vector3 in points:
		if p.y < FURNITURE_FROM:
			continue
		var at := Vector2(p.x, p.z)
		var inside_any: bool = false
		for i: int in rects.size():
			if rects[i].grow(BLOCK_SLACK).has_point(at):
				inside_any = true
				used[i] = true
		var by_wall: bool = absf(p.x) > ROOM.x / 2.0 - WALL_BAND or p.z < -ROOM.y / 2.0 + WALL_BAND
		if not inside_any and not by_wall and loose.size() < 5:
			loose.append(p)
	check(loose.is_empty(), "inside: all furniture stands in a block (outside every block: %s)" % [loose])
	for i: int in rects.size():
		check(used[i], "inside: block %s holds furniture" % [info.blocks[i]])


## The spots are not in a block, the counter stands between the player's spot and Benny's, and
## the tamer can walk from the door gap to the counter spot and to every titan spot, but not round
## to the npc spot behind the counter.
func spots_are_free_and_reachable(model: Node3D) -> void:
	var rects: Array[Rect2] = blocks()
	var npc := Vector2(info.spots.npc[0], info.spots.npc[1])
	var counter := Vector2(info.spots.counter[0], info.spots.counter[1])
	for spot: Vector2 in [npc, counter]:
		for r: Rect2 in rects:
			check(not r.grow(TAMER_RADIUS * 0.5).has_point(spot), "inside: spot %s is clear of block %s" % [spot, r])
	var between: bool = false
	for r: Rect2 in rects:
		for k: int in range(1, 20):
			if r.has_point(counter.lerp(npc, k / 20.0)):
				between = true
	check(between, "inside: a block (the counter) stands between the counter spot and the npc spot")
	var reach: Dictionary = walkable_from(Vector2(0.0, ROOM.y / 2.0 - 0.1), rects)
	check(reach.has(cell_of(counter)), "inside: the tamer can walk from the door gap to the counter spot %s" % counter)
	check(not reach.has(cell_of(npc)), "inside: the tamer cannot walk round to Benny's npc spot %s behind the counter" % npc)
	check(not reach.is_empty(), "inside: the door gap is walkable")
	for i: int in range(1, count_numbered(model, "TitanSpot") + 1):
		var spot: Node3D = model.get_node("TitanSpot%d" % i) as Node3D
		var at := Vector2(spot.position.x, spot.position.z)
		check(reach.has(cell_of(at)), "inside: TitanSpot%d %s is on open floor the tamer can reach" % [i, at])


const CELL: float = 0.1


func cell_of(p: Vector2) -> Vector2i:
	return Vector2i(roundi(p.x / CELL), roundi(p.y / CELL))


## The floor cells the tamer can reach from `start` (blocks grown by TAMER_RADIUS, walls kept).
func walkable_from(start: Vector2, rects: Array[Rect2]) -> Dictionary:
	var lo := Vector2(-ROOM.x / 2.0 + TAMER_RADIUS, -ROOM.y / 2.0 + TAMER_RADIUS)
	var hi := Vector2(ROOM.x / 2.0 - TAMER_RADIUS, ROOM.y / 2.0)
	var free := func(c: Vector2i) -> bool:
		var p := Vector2(c) * CELL
		if p.x < lo.x or p.y < lo.y or p.x > hi.x or p.y > hi.y:
			return false
		for r: Rect2 in rects:
			if r.grow(TAMER_RADIUS).has_point(p):
				return false
		return true
	var seen: Dictionary = {}
	var first: Vector2i = cell_of(start)
	if not free.call(first):
		return seen
	var queue: Array[Vector2i] = [first]
	seen[first] = true
	while not queue.is_empty():
		var c: Vector2i = queue.pop_back()
		for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			var n: Vector2i = c + d
			if not seen.has(n) and free.call(n):
				seen[n] = true
				queue.append(n)
	return seen


# ---------------------------------------------------------------- meshes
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
