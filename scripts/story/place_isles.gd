class_name PlaceIsles
extends RefCounted
## Islands in the air ("isles" key of a place behind a star gate: [{at, half, seed}, ...]): the place's ground is only
## there, painted as any place's ("ground"), with nothing between them to walk on (WindStones carry the tamer over;
## StarTrail lays a road of starlight from each to the next). Each isle's rim is a round of its own (rim()); its cliffs are a model made to the same line (rim() is written out
## again in scripts/story/blender/isle_kit.py, which reads the place's own table). Every isle's top is level with height 0.

## Corners of a rim, and of the unseen wall that keeps the tamer on it: how far inside the rim it stands (m), its size.
const CORNERS: int = 48
const WALLS: int = 24
const INSET: float = 0.3
const WALL: Vector2 = Vector2(3.0, 0.4)
## Points round a rim where the exact spot counts; half a road's width (m), and what the wall across its end is called.
const FINE: int = 360
const ROAD_HALF: float = 1.15
const DOOR: String = "Door%d_%d"
## Their name: the camera looks past them, as past a pond's edge (ShoulderRig._is_water).
const WALL_NAME: String = "PondIsle%d"


## Isle `isle`'s rim, `count` corners round it (from the place's middle), `less` m inside it.
static func rim(isle: Dictionary, count: int = CORNERS, less: float = 0.0) -> PackedVector2Array:
	var out: PackedVector2Array = []
	var half: Vector2 = (isle["half"] as Vector2) - Vector2(less, less)
	for k: int in count:
		out.append((isle["at"] as Vector2) + half * _reach(TAU * k / count, float(isle["seed"])))
	return out


static func _reach(a: float, own: float) -> Vector2:
	return Vector2(cos(a), sin(a)) * (1.0 + 0.055 * sin(3.0 * a + own) + 0.035 * sin(5.0 * a + 2.3 * own))


## The isle of place data `data` that holds `spot` (from the place's middle), `less` m inside its rim; -1: none.
static func isle_at(data: Dictionary, spot: Vector2, less: float = 0.0) -> int:
	var isles: Array = data.get("isles", [])
	for i: int in isles.size():
		if Geometry2D.is_point_in_polygon(spot, rim(isles[i], CORNERS, less)):
			return i
	return -1


## The tops of all isles as one mesh, in the world.
static func tops(id: String, isles: Array) -> ArrayMesh:
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	made.set_normal(Vector3.UP)
	for isle: Dictionary in isles:
		var line: PackedVector2Array = rim(isle)
		var middle: Vector3 = PlaceMaps.world(id, isle["at"])
		for k: int in line.size():
			for spot: Vector3 in [middle, PlaceMaps.world(id, line[k]), PlaceMaps.world(id, line[(k + 1) % line.size()])]:
				made.set_uv(Vector2(spot.x, spot.z) * 0.1)
				made.add_vertex(spot)
	return made.commit()


## The cliffs under each isle: model `path` % its number (the place's "isle_model"). Nothing lies under them for their shadows.
static func cliffs(id: String, isles: Array, path: String) -> Node3D:
	var node := Node3D.new()
	node.name = "Cliffs"
	for i: int in isles.size():
		var model: Node3D = (load(path % i) as PackedScene).instantiate() as Node3D
		model.name = "Isle%d" % i
		model.position = PlaceMaps.world(id, isles[i]["at"])
		for mesh: Node in model.find_children("*", "MeshInstance3D", true, false):
			(mesh as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(model)
	return node


## The road from isle `index` to the next one: where it leaves the one and reaches the other, on the line of their walls.
static func road(isles: Array, index: int) -> Array[Vector2]:
	var a: Vector2 = isles[index]["at"]
	var b: Vector2 = isles[index + 1]["at"]
	return [_out_to(isles[index], b), _out_to(isles[index + 1], a)]


## Where the straight way from `isle`'s middle to `to` crosses the line of its wall.
static func _out_to(isle: Dictionary, to: Vector2) -> Vector2:
	var line: PackedVector2Array = rim(isle, FINE, INSET)
	for k: int in line.size():
		var hit: Variant = Geometry2D.segment_intersects_segment(isle["at"], to, line[k], line[(k + 1) % line.size()])
		if hit != null:
			return hit
	return isle["at"]


## True when `spot` (from the place's middle) is on a road between two isles ("stars"), `less` m inside its sides.
static func on_road(data: Dictionary, spot: Vector2, less: float = 0.0) -> bool:
	var isles: Array = data.get("isles", [])
	if not data.has("stars"):
		return false
	for i: int in isles.size() - 1:
		var ends: Array[Vector2] = road(isles, i)
		if Geometry2D.get_closest_point_to_segment(spot, ends[0], ends[1]).distance_to(spot) <= ROAD_HALF - less:
			return true
	return false


## The unseen walls that keep the tamer (and the wild titans) on each isle. `roads`: where a road leaves an isle for the
## next one, the piece of wall across it is a shape of its own, named DOOR % [the road's number, 0 its start or 1 its end].
static func walls(id: String, isles: Array, roads: bool = false) -> Node3D:
	var node := Node3D.new()
	node.name = "IsleEdges"
	for i: int in isles.size():
		var body := StaticBody3D.new()
		body.name = WALL_NAME % i
		var line: PackedVector2Array = rim(isles[i], WALLS, INSET)
		var doors: Dictionary[int, String] = {}
		if roads:
			line = _with_doors(isles, i, doors)
		for k: int in line.size():
			var a: Vector3 = PlaceMaps.world(id, line[k])
			var b: Vector3 = PlaceMaps.world(id, line[(k + 1) % line.size()])
			var out: Vector3 = (b - a).cross(Vector3.UP).normalized()
			if out.dot((a + b) / 2.0 - PlaceMaps.world(id, isles[i]["at"])) < 0.0:
				out = -out
			var shape: CollisionShape3D = PlaceKit.box_shape(Vector3(a.distance_to(b) + WALL.y, WALL.x, WALL.y), (a + b) / 2.0 + out * WALL.y / 2.0 + Vector3.UP * WALL.x / 2.0)
			shape.name = doors.get(k, "Shape%d" % k)
			shape.rotation.y = atan2(-(b.z - a.z), b.x - a.x)
			body.add_child(shape)
		node.add_child(body)
	return node


## Isle `index`'s wall line with a straight piece as wide as the road at each of its roads' ends; `doors` gets the numbers
## of those pieces and their names.
static func _with_doors(isles: Array, index: int, doors: Dictionary[int, String]) -> PackedVector2Array:
	var line: PackedVector2Array = rim(isles[index], FINE, INSET)
	var named: Array[String] = []
	named.resize(line.size())
	named.fill("")
	for end: int in 2:
		var number: int = index - end
		if number < 0 or number >= isles.size() - 1:
			continue
		var ends: Array[Vector2] = road(isles, number)
		for k: int in line.size():
			if Geometry2D.get_closest_point_to_segment(line[k], ends[0], ends[1]).distance_to(line[k]) < ROAD_HALF:
				named[k] = DOOR % [number, end]
	# From a point that is in no door, so no door is cut in two by the line's start.
	var start: int = named.find("")
	var out: PackedVector2Array = []
	var since: int = 0
	for s: int in line.size():
		var k: int = (start + s) % line.size()
		var before: String = named[(k - 1 + line.size()) % line.size()]
		if s == 0 or named[k] != before or (named[k].is_empty() and since >= FINE / WALLS):
			if not named[k].is_empty():
				doors[out.size()] = named[k]
			out.append(line[k])
			since = 0
		since += 1
	return out
