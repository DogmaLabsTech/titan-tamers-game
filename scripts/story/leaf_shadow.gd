@tool
extends RefCounted
## Picks, when a plant is imported, the leaf cards that make its shadow. A crown is many cut-out cards over one another, and
## drawing them all cost Starfall Summit a third of its frame in the sun's shadow pass alone; far fewer already cover what the
## sun meets. Cards are taken largest first, each only if enough of it is not covered yet, seen from a few of the sun's sides.
## The others get UV2.x 1, and look_leaves.gdshaderinc leaves them out of that pass. Loaded by plant_import.gd (no class_name:
## import scripts read no game class).

## The covering is counted in squares of this size (m), and a card casts if this share of its squares is still free.
const CELL: float = 0.2
## (0.5 cost Cinder Hollow twice as much for a shadow that looks the same.)
const FRESH: float = 0.8
## A low bush's shadow is mostly under it, so a few cards do; there are many bushes.
const LOW: float = 2.6
const LOW_FRESH: float = 0.85
## Where the sun looks from.
const WAYS: Array[Vector3] = [Vector3(0.45, 0.8, 0.4), Vector3(-0.6, 0.65, 0.45), Vector3(0.1, 0.6, -0.8)]


## `mesh` with its surfaces of material `named` marked, its far copies made again.
static func thinned(mesh: Mesh, named: String) -> Mesh:
	var made := ImporterMesh.new()
	var any: bool = false
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var material: Material = mesh.surface_get_material(s)
		if material != null and material.resource_name.begins_with(named):
			any = true
			arrays[Mesh.ARRAY_TEX_UV2] = _marks(arrays)
		made.add_surface(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, material, mesh.surface_get_name(s) if mesh is ArrayMesh else "")
	if not any:
		return mesh
	made.generate_lods(60.0, 60.0, [])
	var out: ArrayMesh = made.get_mesh()
	out.resource_name = mesh.resource_name
	return out


static func _marks(arrays: Array) -> PackedVector2Array:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var root := PackedInt32Array(range(points.size()))
	for f: int in index.size() / 3:
		_join(root, index[f * 3], index[f * 3 + 1])
		_join(root, index[f * 3], index[f * 3 + 2])
	var faces: Dictionary[int, PackedInt32Array] = {}
	var wide: Dictionary[int, float] = {}
	for f: int in index.size() / 3:
		var card: int = _root(root, index[f * 3])
		var a: Vector3 = points[index[f * 3]]
		if not faces.has(card):
			faces[card] = PackedInt32Array()
			wide[card] = 0.0
		faces[card].append(f)
		wide[card] += (points[index[f * 3 + 1]] - a).cross(points[index[f * 3 + 2]] - a).length()
	var cards: Array = faces.keys()
	cards.sort_custom(func(a: int, b: int) -> bool: return wide[a] > wide[b] or (wide[a] == wide[b] and a < b))
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	var out := PackedVector2Array()
	out.resize(points.size())
	for corner: int in _behind(cards, faces, points, index, WAYS, LOW_FRESH if box.size.y < LOW else FRESH):
		out[corner].x = 1.0
	return out


## The corners of the `cards` that lie behind larger ones, seen from `ways`.
static func _behind(cards: Array, faces: Dictionary[int, PackedInt32Array], points: PackedVector3Array, index: PackedInt32Array, ways: Array[Vector3], least: float) -> PackedInt32Array:
	var covered: Dictionary[Vector3i, bool] = {}
	var out := PackedInt32Array()
	for card: int in cards:
		var cells: Dictionary[Vector3i, bool] = {}
		for f: int in faces[card]:
			_cells(points[index[f * 3]], points[index[f * 3 + 1]], points[index[f * 3 + 2]], ways, cells)
		var fresh: int = 0
		for cell: Vector3i in cells:
			fresh += 0 if covered.has(cell) else 1
		if fresh >= cells.size() * least:
			covered.merge(cells)
		else:
			for f: int in faces[card]:
				for k: int in 3:
					out.append(index[f * 3 + k])
	return out


## Adds the squares that the triangle covers from each of `ways` to `cells` (x: which way).
static func _cells(a: Vector3, b: Vector3, c: Vector3, ways: Array[Vector3], cells: Dictionary[Vector3i, bool]) -> void:
	var steps: int = clampi(ceili(maxf(a.distance_to(b), maxf(b.distance_to(c), c.distance_to(a))) / CELL), 1, 24)
	for way: int in ways.size():
		var right: Vector3 = ways[way].cross(Vector3(0.05, 1.0, 0.02)).normalized()
		var up: Vector3 = right.cross(ways[way]).normalized()
		for i: int in steps + 1:
			for j: int in steps + 1 - i:
				var p: Vector3 = a + (b - a) * (float(i) / steps) + (c - a) * (float(j) / steps)
				cells[Vector3i(way, floori(p.dot(right) / CELL), floori(p.dot(up) / CELL))] = true


static func _root(root: PackedInt32Array, i: int) -> int:
	while root[i] != i:
		root[i] = root[root[i]]
		i = root[i]
	return i


static func _join(root: PackedInt32Array, a: int, b: int) -> void:
	var ra: int = _root(root, a)
	var rb: int = _root(root, b)
	if ra != rb:
		root[maxi(ra, rb)] = mini(ra, rb)
