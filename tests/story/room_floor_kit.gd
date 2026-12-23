class_name RoomFloorKit
extends RefCounted
## A building room's floor seen from above, on a grid (CELL): where the tamer's middle can stand
## (the room's real collision shapes, its "Walls" and "Blocks" bodies, kept the tamer's radius away),
## how far each spot is from the nearest wall or block (the gap), the widest way from one spot to
## another, and where the room's model shows furniture (its triangles between FURNITURE_LOW and
## FURNITURE_HIGH, drawn onto the grid). Used by room_walk_kit.gd (the test_room_walk_<name>.gd tests)
## and capture_room_walls.gd.
## Everything is in metres from the room's middle, on the floor: x east, y south (the world's z).

const CELL: float = 0.05
## The tamer's capsule round its middle (BuildingDoors.TAMER_RADIUS).
const RADIUS: float = BuildingDoors.TAMER_RADIUS
## A triangle is furniture when it reaches above FURNITURE_LOW (rugs, mats and the floor lie lower)
## and starts below FURNITURE_HIGH (lamps and shelves overhead, above the tamer's 1.6 m).
const FURNITURE_LOW: float = 0.1
const FURNITURE_HIGH: float = 1.6
## The grid reaches this far out of the door gap, so a way out can be found.
const OUT_PAST: float = 0.6
## The floor this deep inside the door gap is where the player comes in.
const DOOR_DEPTH: float = 1.0
## A walkway is open when it is at least WALKWAY across: its middle WAY_GAP from either side.
const WALKWAY: float = 0.9
const WAY_GAP: float = WALKWAY / 2.0
## What the player wants to reach in each room: [what, the near edge of it on the floor]. Read from
## the builders (scripts/story/blender/build_<name>.py): each room's counter spot, and the furniture
## the player walks up to.
const TARGETS: Dictionary[String, Array] = {
	"home": [
		["counter spot", Vector2(0.3, 0.65)], ["ladder", Vector2(-0.9, -0.55)],
		["titan bed", Vector2(2.15, 0.9)], ["backpack", Vector2(4.04, -1.2)],
		["card wall", Vector2(3.0, -3.22)], ["crate", Vector2(-3.6, 1.6)],
	],
	"shop": [
		["counter spot", Vector2(0.0, -1.05)], ["card wall west", Vector2(-2.7, -3.5)],
		["card wall east", Vector2(2.7, -3.5)], ["supply shelf", Vector2(-3.6, -0.6)],
		["case north", Vector2(3.28, -0.6)], ["case middle", Vector2(3.28, 0.9)],
		["case south", Vector2(3.28, 2.2)], ["pack table", Vector2(1.18, 0.5)],
	],
	"medical": [
		["counter spot", Vector2(-3.4, 1.75)], ["titan bed 1", Vector2(-3.3, -1.3)],
		["titan bed 2", Vector2(-1.1, -1.3)], ["titan bed 3", Vector2(1.1, -1.3)],
		["titan bed 4", Vector2(3.3, -1.3)], ["healer's desk", Vector2(3.4, 1.0)],
	],
	"gym": [
		["counter spot", Vector2(0.0, -4.2)], ["badge board", Vector2(2.9, -6.0)],
		["first member's mat", Vector2(0.0, 2.6)], ["second member's mat", Vector2(0.0, -0.75)],
	],
}

var name: String
var half: Vector2
## The collision shapes on the floor: [Vector2 middle, Vector2 half size] for a box, [Vector2
## middle, float radius] for a cylinder; and which of them are walls.
var shapes: Array[Array] = []
var is_wall: Array[bool] = []
## Which shapes are a whole square-cornered block (BuildingList: a rounded block is several shapes).
var is_box_block: Array[bool] = []
var cols: int
var rows: int
## Per cell: the gap to the nearest collision shape (negative inside one).
var gap: PackedFloat32Array
## Per cell: true where the model shows furniture, and how far each cell is from the nearest such.
var shown: PackedByteArray
var shown_gap: PackedFloat32Array
## reachable() from each spot asked (stand_spot asks for the same one again and again).
var _reach_from: Dictionary[Vector2, Dictionary] = {}


func _init(room: Node3D, building: String) -> void:
	name = building
	half = BuildingList.room_size(building) / 2.0
	cols = int(ceil(half.x * 2.0 / CELL)) + 1
	rows = int(ceil((half.y * 2.0 + OUT_PAST) / CELL)) + 1
	_read_shapes(room.get_node("Walls"), true)
	_read_shapes(room.get_node("Blocks"), false)
	gap.resize(cols * rows)
	for i: int in cols * rows:
		gap[i] = gap_at(spot_of(i))
	_draw_furniture(room)


func _read_shapes(body: Node, wall: bool) -> void:
	for child: Node in body.get_children():
		var shape: CollisionShape3D = child as CollisionShape3D
		if shape == null or shape.disabled:
			continue
		var middle := Vector2(shape.position.x, shape.position.z)
		if shape.shape is BoxShape3D:
			var size: Vector3 = (shape.shape as BoxShape3D).size
			shapes.append([middle, Vector2(size.x, size.z) / 2.0])
		elif shape.shape is CylinderShape3D:
			shapes.append([middle, (shape.shape as CylinderShape3D).radius])
		else:
			push_error("RoomFloorKit: %s has a shape it cannot read (%s)" % [shape.get_path(), shape.shape])
			continue
		is_wall.append(wall)
		is_box_block.append(not wall and shape.shape is BoxShape3D and not str(shape.name).contains("Part"))


## The distance from `p` to collision shape `s` (negative inside).
static func shape_gap(s: Array, p: Vector2) -> float:
	var d: Vector2 = p - (s[0] as Vector2)
	if s[1] is float:
		return d.length() - float(s[1])
	var q: Vector2 = d.abs() - (s[1] as Vector2)
	return Vector2(maxf(q.x, 0.0), maxf(q.y, 0.0)).length() + minf(maxf(q.x, q.y), 0.0)


func gap_at(p: Vector2) -> float:
	var best: float = INF
	for s: Array in shapes:
		best = minf(best, shape_gap(s, p))
	return best


func index_of(p: Vector2) -> int:
	var c: int = clampi(roundi((p.x + half.x) / CELL), 0, cols - 1)
	var r: int = clampi(roundi((p.y + half.y) / CELL), 0, rows - 1)
	return r * cols + c


func spot_of(i: int) -> Vector2:
	return Vector2(-half.x + (i % cols) * CELL, -half.y + (i / cols) * CELL)


## True where the cell's spot is on the room's floor (not out of the door gap).
func on_floor(i: int) -> bool:
	return spot_of(i).y <= half.y


## True where the tamer's middle can stand (its capsule touches nothing).
func can_stand(i: int) -> bool:
	return gap[i] >= RADIUS


func _neighbours(i: int) -> Array[int]:
	var out: Array[int] = []
	var c: int = i % cols
	var r: int = i / cols
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var cc: int = c + d.x
		var rr: int = r + d.y
		if cc >= 0 and cc < cols and rr >= 0 and rr < rows:
			out.append(rr * cols + cc)
	return out


## Every cell the tamer's middle can reach from `from` (cell -> true).
func reachable(from: Vector2) -> Dictionary[int, bool]:
	var seen: Dictionary[int, bool] = {}
	var start: int = index_of(from)
	if not can_stand(start):
		return seen
	var queue: Array[int] = [start]
	seen[start] = true
	while not queue.is_empty():
		var i: int = queue.pop_back()
		for n: int in _neighbours(i):
			if not seen.has(n) and can_stand(n):
				seen[n] = true
				queue.append(n)
	return seen


## A path search over the cells with at least `least` gap (Godot's own A*, so it is quick).
func _grid(least: float) -> AStarGrid2D:
	var grid := AStarGrid2D.new()
	grid.region = Rect2i(0, 0, cols, rows)
	grid.cell_size = Vector2(CELL, CELL)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	grid.update()
	for i: int in cols * rows:
		if gap[i] < least:
			grid.set_point_solid(Vector2i(i % cols, i / cols))
	return grid


func _cell(i: int) -> Vector2i:
	return Vector2i(i % cols, i / cols)


## The widest way from `from` to `to`: [the narrowest gap on it (the way is twice that wide), the
## spots along it, the spot where it is narrowest]; [-1.0, []] when there is no way. Halves the
## list of the cells' own gaps (each a width a way can have) until the widest that still joins the
## two ends is found, so the answer is exact on the grid.
func widest_way(from: Vector2, to: Vector2) -> Array:
	var start: Vector2i = _cell(index_of(from))
	var goal: Vector2i = _cell(index_of(to))
	var top: float = minf(gap[index_of(from)], gap[index_of(to)])
	var widths: Array[float] = []
	for g: float in gap:
		if g >= RADIUS and g <= top:
			widths.append(g)
	widths.sort()
	if widths.is_empty():
		return [-1.0, []]
	var found: PackedVector2Array = _grid(widths[0]).get_point_path(start, goal)
	if found.is_empty():
		return [-1.0, []]
	# widths[low] joins the ends; widths[high] (past the end: none) does not.
	var low: int = 0
	var high: int = widths.size()
	while high - low > 1:
		var mid: int = (low + high) / 2
		var path: PackedVector2Array = _grid(widths[mid]).get_point_path(start, goal)
		if path.is_empty():
			high = mid
		else:
			low = mid
			found = path
	var spots: Array[Vector2] = []
	for p: Vector2 in found:
		spots.append(p - half)
	var narrowest: float = INF
	var pinch: Vector2 = spots[0]
	for p: Vector2 in spots:
		if gap[index_of(p)] < narrowest:
			narrowest = gap[index_of(p)]
			pinch = p
	return [narrowest, spots, pinch]


## The free cell nearest `near` with at least `least` gap, that can be reached from `from`; or `near`
## itself back when there is none (the caller's check then fails on it).
func stand_spot(near: Vector2, from: Vector2, least: float) -> Vector2:
	if not _reach_from.has(from):
		_reach_from[from] = reachable(from)
	var reach: Dictionary[int, bool] = _reach_from[from]
	var best: Vector2 = near
	var best_d: float = INF
	for i: int in reach:
		if gap[i] < least or not on_floor(i):
			continue
		var d: float = spot_of(i).distance_to(near)
		if d < best_d:
			best_d = d
			best = spot_of(i)
	return best


## Draws the model's furniture triangles onto the grid (`shown`) and measures each cell's distance
## to the nearest of them (`shown_gap`); outside the floor (the room's walls) counts as furniture,
## except out through the door gap.
func _draw_furniture(room: Node3D) -> void:
	shown.resize(cols * rows)
	shown.fill(0)
	for i: int in cols * rows:
		var p: Vector2 = spot_of(i)
		if absf(p.x) > half.x - CELL * 0.5 or p.y < -half.y + CELL * 0.5 or (p.y > half.y + CELL * 0.5 and absf(p.x) > BuildingList.DOOR_GAP / 2.0):
			shown[i] = 1
	var model: Node = room.get_node_or_null("Model")
	if model == null:
		model = room.get_node_or_null("Placeholder")
	if model == null:
		push_error("RoomFloorKit: the %s room has no Model or Placeholder to read its furniture from" % name)
		shown_gap = _distances(shown)
		return
	var to_room: Transform3D = room.global_transform.affine_inverse()
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mi: MeshInstance3D = found as MeshInstance3D
		if mi.mesh == null or mi.name == BuildingList.SHADOW_NODE:
			continue
		var t: Transform3D = to_room * mi.global_transform
		for surface: int in mi.mesh.get_surface_count():
			var arrays: Array = mi.mesh.surface_get_arrays(surface)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var order: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			var count: int = order.size() if not order.is_empty() else points.size()
			for k: int in range(0, count, 3):
				var a: Vector3 = t * points[order[k] if not order.is_empty() else k]
				var b: Vector3 = t * points[order[k + 1] if not order.is_empty() else k + 1]
				var c: Vector3 = t * points[order[k + 2] if not order.is_empty() else k + 2]
				if maxf(a.y, maxf(b.y, c.y)) < FURNITURE_LOW or minf(a.y, minf(b.y, c.y)) > FURNITURE_HIGH:
					continue
				_fill_triangle(Vector2(a.x, a.z), Vector2(b.x, b.z), Vector2(c.x, c.z))
	shown_gap = _distances(shown)


## Marks every cell whose middle is in the flat triangle a, b, c, and the cells along its edges (a
## standing face is only its edges seen from above).
func _fill_triangle(a: Vector2, b: Vector2, c: Vector2) -> void:
	for edge: Array in [[a, b], [b, c], [c, a]]:
		var from: Vector2 = edge[0]
		var to: Vector2 = edge[1]
		var n: int = maxi(1, ceili(from.distance_to(to) / (CELL * 0.5)))
		for s: int in n + 1:
			_mark(from.lerp(to, float(s) / n))
	var area: float = (b - a).cross(c - a)
	if absf(area) < 0.0001:
		return
	var lo: Vector2 = Vector2(minf(a.x, minf(b.x, c.x)), minf(a.y, minf(b.y, c.y)))
	var hi: Vector2 = Vector2(maxf(a.x, maxf(b.x, c.x)), maxf(a.y, maxf(b.y, c.y)))
	var x: float = ceilf(lo.x / CELL) * CELL
	while x <= hi.x:
		var y: float = ceilf(lo.y / CELL) * CELL
		while y <= hi.y:
			var p := Vector2(x, y)
			var w0: float = (b - a).cross(p - a) / area
			var w1: float = (c - b).cross(p - b) / area
			var w2: float = (a - c).cross(p - c) / area
			if w0 >= 0.0 and w1 >= 0.0 and w2 >= 0.0:
				_mark(p)
			y += CELL
		x += CELL


func _mark(p: Vector2) -> void:
	var c: int = roundi((p.x + half.x) / CELL)
	var r: int = roundi((p.y + half.y) / CELL)
	if c >= 0 and c < cols and r >= 0 and r < rows:
		shown[r * cols + c] = 1


## Each cell's distance (metres) to the nearest marked cell: the exact two-pass distance transform
## (Felzenszwalb and Huttenlocher) on the grid.
func _distances(marked: PackedByteArray) -> PackedFloat32Array:
	var big: float = 1.0e9
	var sq := PackedFloat32Array()
	sq.resize(cols * rows)
	for i: int in cols * rows:
		sq[i] = 0.0 if marked[i] == 1 else big
	var line := PackedFloat32Array()
	for c: int in cols:
		line.resize(rows)
		for r: int in rows:
			line[r] = sq[r * cols + c]
		var out: PackedFloat32Array = _line_distances(line)
		for r: int in rows:
			sq[r * cols + c] = out[r]
	for r: int in rows:
		line.resize(cols)
		for c: int in cols:
			line[c] = sq[r * cols + c]
		var out: PackedFloat32Array = _line_distances(line)
		for c: int in cols:
			sq[r * cols + c] = out[c]
	for i: int in cols * rows:
		sq[i] = sqrt(sq[i]) * CELL
	return sq


static func _line_distances(f: PackedFloat32Array) -> PackedFloat32Array:
	var n: int = f.size()
	var d := PackedFloat32Array()
	d.resize(n)
	var v := PackedInt32Array()
	v.resize(n)
	var z := PackedFloat32Array()
	z.resize(n + 1)
	var k: int = 0
	v[0] = 0
	z[0] = -INF
	z[1] = INF
	for q: int in range(1, n):
		var s: float = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2.0 * q - 2.0 * v[k])
		while s <= z[k]:
			k -= 1
			s = ((f[q] + q * q) - (f[v[k]] + v[k] * v[k])) / (2.0 * q - 2.0 * v[k])
		k += 1
		v[k] = q
		z[k] = s
		z[k + 1] = INF
	k = 0
	for q: int in n:
		while z[k + 1] < q:
			k += 1
		d[q] = (q - v[k]) * (q - v[k]) + f[v[k]]
	return d


## How far block shape `s` reaches past the furniture the model shows: the largest distance from a
## cell inside the shape (on the floor) to the nearest furniture cell.
func overhang(s: Array) -> float:
	var worst: float = 0.0
	for i: int in cols * rows:
		if on_floor(i) and shape_gap(s, spot_of(i)) < -CELL * 0.5:
			worst = maxf(worst, shown_gap[i])
	return worst


## The whole square-cornered blocks (their corners are the ones the tamer could catch on).
func box_blocks() -> Array[Array]:
	var out: Array[Array] = []
	for k: int in shapes.size():
		if is_box_block[k]:
			out.append(shapes[k])
	return out


## The block shapes (not the walls).
func blocks() -> Array[Array]:
	var out: Array[Array] = []
	for k: int in shapes.size():
		if not is_wall[k]:
			out.append(shapes[k])
	return out


## Where the picture shows open floor with room for the tamer to walk (WIDE across: at least half
## of it to the nearest furniture), joined to the door (the floor just inside its gap): cell -> true.
func open_in_picture(wide: float) -> Dictionary[int, bool]:
	var seen: Dictionary[int, bool] = {}
	var queue: Array[int] = []
	for i: int in cols * rows:
		var p: Vector2 = spot_of(i)
		if on_floor(i) and p.y >= half.y - DOOR_DEPTH and absf(p.x) < BuildingList.DOOR_GAP / 2.0 and shown_gap[i] >= wide / 2.0:
			seen[i] = true
			queue.append(i)
	while not queue.is_empty():
		var i: int = queue.pop_back()
		for n: int in _neighbours(i):
			if not seen.has(n) and shown_gap[n] >= wide / 2.0 and on_floor(n):
				seen[n] = true
				queue.append(n)
	return seen
