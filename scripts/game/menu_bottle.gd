class_name MenuBottle
extends RefCounted
## Takes a potion's model apart, so the menu can pour it out: the liquid (with a flat top at any height) and
## the cork become parts of their own; the glass, the label and the rest stay. The models come as one mesh
## (scripts/items/blender/build_items.py), so the parts are found by their shape: each closed piece by itself,
## the liquid as the biggest one round the middle, the cork as what stands at the very top. While it is poured
## the liquid is another mesh, the whole inside of the glass (its outline a little smaller), drawn up to the
## height where what is left lies level: tip the bottle and call lie_level().

const LIQUID_SHADER: String = "res://assets/game/menu/gem.gdshader"
## Points nearer than this (metres) are one point.
const WELD: float = 0.00002
enum Part { REST, LIQUID, CORK }
## The inside of the glass: this much of its outline above the liquid's own, turned in SIDES steps.
const INSIDE: float = 0.86
const SIDES: int = 36
## Points spread evenly through the inside, to find how high a share of it lies.
const GRAINS: int = 420

## What a bottle's mesh came apart into, so each kind is taken apart once.
static var _apart: Dictionary[Mesh, Kit] = {}

var liquid: MeshInstance3D
var cork: MeshInstance3D
## The inside of the glass, shown instead of `liquid` while it is poured.
var pool: MeshInstance3D
## How much of the inside is full at the start (0 to 1).
var full: float:
	get:
		return _kit.full
var _glass: MeshInstance3D
var _look: ShaderMaterial
var _kit: Kit


## The meshes by Part, the inside, the height of the open mouth (the mesh's own metres) and the grains.
class Kit:
	var parts: Array[ArrayMesh] = [ArrayMesh.new(), ArrayMesh.new(), ArrayMesh.new()]
	var inside: ArrayMesh
	var mouth: float = 0.0
	var full: float = 0.0
	var grains: PackedVector3Array = []


## One closed piece of the mesh.
class Piece:
	var surface: int
	var corners: PackedInt32Array = []
	var box: AABB
	## How near the middle line it comes, and how far from it.
	var near: float = INF
	var far: float = 0.0


## Takes the bottle under `model` apart (in place). Null when it is no bottle this can read.
static func open_up(model: Node3D) -> MenuBottle:
	var found: Array[Node] = model.find_children("*", "MeshInstance3D", true, false)
	if found.is_empty():
		return null
	var whole := found[0] as MeshInstance3D
	var mesh: Mesh = whole.mesh
	if not _apart.has(mesh):
		_apart[mesh] = _take_apart(whole)
	var kit: Kit = _apart[mesh]
	if kit == null:
		return null
	var made := MenuBottle.new()
	made._kit = kit
	made._glass = whole
	whole.mesh = kit.parts[Part.REST]
	for s: int in whole.get_surface_override_material_count():
		whole.set_surface_override_material(s, null)
	made.liquid = _beside(whole, kit.parts[Part.LIQUID], "Liquid")
	made.cork = _beside(whole, kit.parts[Part.CORK], "Cork")
	made.pool = _beside(whole, kit.inside, "Pool")
	made.pool.visible = false
	made._look = (made.liquid.mesh.surface_get_material(0) as ShaderMaterial).duplicate() as ShaderMaterial
	for s: int in made.liquid.mesh.get_surface_count():
		MenuIcon.wear(made.liquid, s, made._look)
	MenuIcon.wear(made.pool, -1, made._look)
	return made


## The middle of its open mouth, in the picture's own space.
func mouth() -> Vector3:
	return _glass.global_transform * Vector3(0.0, _kit.mouth, 0.0)


## Being poured (the liquid lies level however it is tipped) or standing as the model has it.
func pouring(on: bool) -> void:
	pool.visible = on
	liquid.visible = not on


## Draws `share` of the inside full, its top level, for the way the bottle is tipped now.
func lie_level(share: float) -> void:
	if share <= 0.0:
		fill_up_to(-100.0)
		return
	var heights := PackedFloat32Array()
	var here: Transform3D = _glass.global_transform
	for grain: Vector3 in _kit.grains:
		heights.append((here * grain).y)
	heights.sort()
	fill_up_to(heights[clampi(roundi(share * heights.size()), 0, heights.size() - 1)])


## Draws the liquid only up to this height (metres, in the picture's own space).
func fill_up_to(high: float) -> void:
	_look.set_shader_parameter(&"level", high)


static func _beside(whole: MeshInstance3D, mesh: ArrayMesh, part_name: String) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.name = part_name
	part.mesh = mesh
	part.transform = whole.transform
	whole.add_sibling(part)
	return part


## Null when it is no bottle.
static func _take_apart(whole: MeshInstance3D) -> Kit:
	var mesh: Mesh = whole.mesh
	# Read once: every look at a mesh's points is slow.
	var surfaces: Array[Array] = []
	var pieces: Array[Piece] = []
	for s: int in mesh.get_surface_count():
		surfaces.append(mesh.surface_get_arrays(s))
		pieces.append_array(_pieces_of(surfaces[s], s))
	var tall: float = mesh.get_aabb().end.y
	# The liquid: matte paint in the bottle's own colour, round the middle line, the biggest such piece.
	var pool: Piece = null
	for p: Piece in pieces:
		var own: Material = mesh.surface_get_material(p.surface)
		if own != null and own.resource_name == ItemModel.PAINT_MATERIAL and p.near < 0.001 and p.box.end.y < tall * 0.85 \
				and (pool == null or p.box.get_volume() > pool.box.get_volume()):
			pool = p
	if pool == null:
		return null
	var rings: Array[Vector2] = _outline(surfaces[pool.surface][Mesh.ARRAY_VERTEX], pool)
	var cork_low: float = tall
	for p: Piece in pieces:
		if p.box.end.y > tall * 0.9:
			cork_low = minf(cork_low, p.box.position.y)
	var kit := Kit.new()
	var body: Piece = null
	for s: int in mesh.get_surface_count():
		var own: Material = mesh.surface_get_material(s)
		var glass: bool = own != null and own.resource_name == "M_Glass"
		var points: PackedVector3Array = surfaces[s][Mesh.ARRAY_VERTEX]
		var corners: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
		for p: Piece in pieces:
			if p.surface != s:
				continue
			var part: Part = Part.REST
			var middle: Vector3 = p.box.get_center()
			var aside: bool = Vector2(middle.x, middle.z).length() > 0.004
			if not glass and p.box.end.y > tall * 0.9:
				part = Part.CORK
			elif not glass and aside and middle.y > cork_low + (tall - cork_low) * 0.12:
				part = Part.CORK  # Drips of wax down the cork's side.
			elif not glass and (p == pool or _is_rim(p, pool, aside) or _is_inside(points, p, rings)):
				part = Part.LIQUID
			elif glass and (body == null or p.box.get_volume() > body.box.get_volume()):
				body = p
			corners[part].append_array(p.corners)
		var arrays: Array = surfaces[s].duplicate()
		for part: int in Part.values():
			if corners[part].is_empty():
				continue
			arrays[Mesh.ARRAY_INDEX] = corners[part]
			var into: ArrayMesh = kit.parts[part]
			into.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			into.surface_set_material(into.get_surface_count() - 1,
					_liquid_look(own as BaseMaterial3D) if part == Part.LIQUID else whole.get_active_material(s))
	if kit.parts[Part.CORK].get_surface_count() == 0 or body == null:
		return null
	kit.mouth = body.box.end.y
	_make_inside(kit, rings, _outline(surfaces[body.surface][Mesh.ARRAY_VERTEX], body), _paint_up(surfaces[pool.surface], pool, rings))
	return kit


## Where the liquid's own paint is for each of its rings, up its front (it is lighter towards its top).
static func _paint_up(arrays: Array, pool: Piece, rings: Array[Vector2]) -> PackedVector2Array:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var ring_at: Dictionary[int, int] = {}
	for r: int in rings.size():
		ring_at[roundi(rings[r].x * 5000.0)] = r
	var front: Array[int] = []
	front.resize(rings.size())
	front.fill(pool.corners[0])
	for i: int in pool.corners:
		var r: int = ring_at.get(roundi(points[i].y * 5000.0), -1)
		if r >= 0 and (points[i].z > points[front[r]].z or roundi(points[front[r]].y * 5000.0) != roundi(points[i].y * 5000.0)):
			front[r] = i
	var uvs: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
	return PackedVector2Array(front.map(func(i: int) -> Vector2: return uvs[i]))


## The inside of the glass as one closed shape: the liquid's own outline, and above it the glass's. paint: where
## each of `rings` has its colour; above them it goes on in the last one's.
static func _make_inside(kit: Kit, rings: Array[Vector2], glass: Array[Vector2], paint: PackedVector2Array) -> void:
	var line: Array[Vector2] = [Vector2(rings[0].x, 0.0)]
	line.append_array(rings.filter(func(r: Vector2) -> bool: return r.y > 0.001))
	var brim: float = line[-1].x
	for ring: Vector2 in glass:
		if ring.x > brim + 0.002 and ring.y > 0.001:
			line.append(Vector2(minf(ring.x, kit.mouth - 0.002), ring.y * INSIDE))
	line.append(Vector2(line[-1].x, 0.0))
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for r: int in line.size():
		var along: Vector2 = line[mini(r + 1, line.size() - 1)] - line[maxi(r - 1, 0)]
		var out := Vector2(along.x, -along.y).normalized()  # Outwards (x) and up (y).
		var near: int = 0
		for k: int in rings.size():
			if absf(rings[k].x - line[r].x) < absf(rings[near].x - line[r].x) and rings[k].y > 0.001:
				near = k
		var colour: Vector2 = paint[near]
		for s: int in SIDES + 1:
			var way := Vector3(cos(TAU * s / SIDES), 0.0, sin(TAU * s / SIDES))
			tool.set_uv(colour)
			tool.set_normal(way * out.x + Vector3(0.0, out.y, 0.0))
			tool.add_vertex(way * line[r].y + Vector3(0.0, line[r].x, 0.0))
	for r: int in line.size() - 1:
		for s: int in SIDES:
			var a: int = r * (SIDES + 1) + s
			for corner: int in [a, a + 1, a + SIDES + 1, a + 1, a + SIDES + 2, a + SIDES + 1]:
				tool.add_index(corner)
	kit.inside = tool.commit()
	var dice := RandomNumberGenerator.new()
	dice.seed = 1
	var wide: float = line.reduce(func(most: float, r: Vector2) -> float: return maxf(most, r.y), 0.0)
	var under: int = 0
	while kit.grains.size() < GRAINS:
		var at := Vector3(dice.randf_range(-wide, wide), dice.randf_range(line[0].x, line[-1].x), dice.randf_range(-wide, wide))
		if Vector2(at.x, at.z).length() < _reach(line, at.y):
			kit.grains.append(at)
			under += int(at.y < brim)
	kit.full = under / float(GRAINS)


## How far from the middle an outline reaches at a height.
static func _reach(line: Array[Vector2], high: float) -> float:
	for r: int in range(1, line.size()):
		if high <= line[r].x:
			return lerpf(line[r - 1].y, line[r].y, clampf(inverse_lerp(line[r - 1].x, line[r].x, high), 0.0, 1.0)) if line[r].x > line[r - 1].x else line[r].y
	return 0.0


## True for the bright ring where the liquid's top meets the glass: round the middle, at the liquid's top.
static func _is_rim(p: Piece, pool: Piece, aside: bool) -> bool:
	return not aside and p.near > 0.004 and p.far <= pool.far + 0.001 and p.box.size.y < 0.008 \
			and absf(p.box.get_center().y - pool.box.end.y) < 0.004


static func _liquid_look(own: BaseMaterial3D) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(LIQUID_SHADER) as Shader
	look.set_shader_parameter(&"paint", own.albedo_texture if own != null else null)
	return look


## The closed pieces of one surface.
static func _pieces_of(arrays: Array, s: int) -> Array[Piece]:
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
	if index.is_empty():
		index = PackedInt32Array(range(points.size()))
	# Points at one place are one point, then every triangle ties its three together.
	var first_at: Dictionary[Vector3i, int] = {}
	var up: Array[int] = []
	up.resize(points.size())
	for i: int in points.size():
		var cell := Vector3i((points[i] / WELD).round())
		if not first_at.has(cell):
			first_at[cell] = i
		up[i] = first_at[cell]
	for t: int in range(0, index.size(), 3):
		var a: int = _root(up, index[t])
		for k: int in [1, 2]:
			up[_root(up, index[t + k])] = a
	var by_root: Dictionary[int, Piece] = {}
	var out: Array[Piece] = []
	for t: int in range(0, index.size(), 3):
		var root: int = _root(up, index[t])
		var piece: Piece = by_root.get(root)
		if piece == null:
			piece = Piece.new()
			piece.surface = s
			piece.box = AABB(points[index[t]], Vector3.ZERO)
			by_root[root] = piece
			out.append(piece)
		for k: int in 3:
			var at: Vector3 = points[index[t + k]]
			piece.corners.append(index[t + k])
			piece.box = piece.box.expand(at)
			var off: float = Vector2(at.x, at.z).length()
			piece.near = minf(piece.near, off)
			piece.far = maxf(piece.far, off)
	return out


static func _root(up: Array[int], i: int) -> int:
	while up[i] != i:
		up[i] = up[up[i]]  # Shorter every time it is walked.
		i = up[i]
	return i


## The liquid's outline: how far from the middle it reaches at each height (x: height, y: radius), low to high.
static func _outline(points: PackedVector3Array, pool: Piece) -> Array[Vector2]:
	var widest: Dictionary[int, float] = {}
	for i: int in pool.corners:
		var high: int = roundi(points[i].y * 5000.0)
		widest[high] = maxf(widest.get(high, 0.0), Vector2(points[i].x, points[i].z).length())
	var heights: Array = widest.keys()
	heights.sort()
	var out: Array[Vector2] = []
	for high: int in heights:
		out.append(Vector2(high / 5000.0, widest[high]))
	return out


## True for a bubble: a small piece that comes within the liquid's own outline.
static func _is_inside(points: PackedVector3Array, p: Piece, rings: Array[Vector2]) -> bool:
	for i: int in p.corners:
		var at: Vector3 = points[i]
		if at.y > rings[-1].x + 0.002 or at.y < rings[0].x:
			return false
		for r: int in range(1, rings.size()):
			if at.y <= rings[r].x or r == rings.size() - 1:
				var share: float = clampf(inverse_lerp(rings[r - 1].x, rings[r].x, at.y), 0.0, 1.0) if rings[r].x > rings[r - 1].x else 1.0
				if Vector2(at.x, at.z).length() < lerpf(rings[r - 1].y, rings[r].y, share) + 0.0006:
					return true
				break
	return false
