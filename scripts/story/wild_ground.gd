class_name WildGround
extends StaticBody3D
## The wild area's rolling ground: a grid lifted to WildLayout.height(), drawn in square pieces, with
## the same triangles as its collision, so the tamer walks exactly on what is drawn. Made once per
## game run when Story Mode first opens (about 6,000 points) rather than stored in the scene file. The dirt path, the muddy
## pond shore, the river's banks, the forest floor and the grass are painted by
## assets/story/shaders/wild_ground.gdshader; each point carries the river's distance and water
## height (UV2) for it. The pond's water is a disc at WildLayout.WATER_LEVEL
## (assets/story/shaders/pond_water.gdshader); the river's water is RiverWater's.

const GROUND_SHADER: String = "res://assets/story/shaders/wild_ground.gdshader"
const WATER_SHADER: String = "res://assets/story/shaders/pond_water.gdshader"
## The water disc reaches under the shore this far past the water's edge, so no gap shows.
const WATER_OVERLAP: float = 0.9
## Where the shore meets the water, from the pond's middle (the shader's foam line).
const SHORE_RADIUS: float = WildLayout.POND_RADIUS + 0.1
## The most path points and tall grass patches wild_ground.gdshader holds (its uniform arrays).
const SHADER_PATH_POINTS: int = 16
const SHADER_GRASS_PATCHES: int = 4

## A point this far or further from the river is "far" for the shader (UV2: no bank, never wet).
const RIVER_FAR: float = 20.0
const DRY: float = -10.0

## The ground is drawn in square pieces this many grid cells wide, so pieces off the screen are
## skipped (a mesh is culled as a whole; one big ground mesh would always be drawn in full).
const CHUNK_CELLS: int = 16

## The whole ground's collision shape and the drawn pieces, made once per game run.
static var _shape: ConcavePolygonShape3D
static var _chunks: Array[ArrayMesh] = []
## Every grid point's place, up direction and river mark, row by row: worked out once (it is most of the work),
## then shared by the pieces and the collision (_work_out).
static var _points: PackedVector3Array = []
static var _normals: PackedVector3Array = []
static var _river: PackedVector2Array = []


func _ready() -> void:
	var look: ShaderMaterial = ground_material()
	var pieces: Array[ArrayMesh] = chunk_meshes()
	for i: int in pieces.size():
		var drawn := MeshInstance3D.new()
		drawn.name = "Grass%d" % i
		drawn.mesh = pieces[i]
		drawn.material_override = look
		drawn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(drawn)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	shape.shape = collision_shape()
	add_child(shape)
	add_child(_water())


static func ground_material() -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(GROUND_SHADER) as Shader
	GroundPaint.grass(m)
	if WildLayout.PATH.size() > SHADER_PATH_POINTS or WildLayout.TALL_GRASS.size() > SHADER_GRASS_PATCHES:
		push_error("WildGround: wild_ground.gdshader holds %d path points and %d tall grass patches; WildLayout has %d and %d (grow the shader's arrays)" % [SHADER_PATH_POINTS, SHADER_GRASS_PATCHES, WildLayout.PATH.size(), WildLayout.TALL_GRASS.size()])
	var points := PackedVector2Array(WildLayout.PATH)
	m.set_shader_parameter("path_points", points)
	m.set_shader_parameter("path_count", mini(points.size(), SHADER_PATH_POINTS))
	m.set_shader_parameter("path_half_width", WildLayout.PATH_WIDTH / 2.0)
	var patches: Array[Vector4] = []
	for patch: Array in WildLayout.TALL_GRASS:
		var middle: Vector2 = patch[0]
		var half: Vector2 = (patch[1] as Vector2) / 2.0
		patches.append(Vector4(middle.x, middle.y, half.x, half.y))
	m.set_shader_parameter("tall_grass", patches)
	m.set_shader_parameter("tall_grass_count", mini(patches.size(), SHADER_GRASS_PATCHES))
	m.set_shader_parameter("pond_middle", Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z))
	m.set_shader_parameter("shore_radius", SHORE_RADIUS)
	m.set_shader_parameter("water_level", WildLayout.WATER_LEVEL)
	m.set_shader_parameter("river_half", WildLayout.RIVER_HALF)
	m.set_shader_parameter("river_outer", WildLayout.RIVER_OUTER)
	m.set_shader_parameter("forest_side", WildLayout.SIDE)
	m.set_shader_parameter("forest_north", WildLayout.NORTH)
	return m


## The grid's size in points: across (x) and from the town's north hedge north (z).
static func grid_size() -> Vector2i:
	var step: float = WildLayout.GROUND_STEP
	var columns: int = int(roundf(WildLayout.GROUND_HALF_WIDTH * 2.0 / step)) + 1
	var rows: int = int(roundf((WildLayout.SOUTH - WildLayout.GROUND_NORTH) / step)) + 1
	return Vector2i(columns, rows)


## The whole ground's triangles as one collision shape.
static func collision_shape() -> ConcavePolygonShape3D:
	if _shape == null:
		_work_out()
		var size: Vector2i = grid_size()
		var faces := PackedVector3Array()
		for i: int in _triangles(size - Vector2i.ONE):
			faces.append(_points[i])
		_shape = ConcavePolygonShape3D.new()
		_shape.set_faces(faces)
	return _shape


## The drawn pieces, CHUNK_CELLS square each (smaller at the far edges); neighbours share their
## border points, so no seam shows.
static func chunk_meshes() -> Array[ArrayMesh]:
	if _chunks.is_empty():
		var size: Vector2i = grid_size()
		for row: int in range(0, size.y - 1, CHUNK_CELLS):
			for col: int in range(0, size.x - 1, CHUNK_CELLS):
				var cells := Vector2i(mini(CHUNK_CELLS, size.x - 1 - col), mini(CHUNK_CELLS, size.y - 1 - row))
				_chunks.append(grid_mesh(Rect2i(Vector2i(col, row), cells)))
	return _chunks


## Fills the whole grid's points, once per game run: from the north hedge's west end, GROUND_STEP apart.
static func _work_out() -> void:
	if not _points.is_empty():
		return
	var step: float = WildLayout.GROUND_STEP
	var size: Vector2i = grid_size()
	for row: int in size.y:
		var z: float = WildLayout.SOUTH - row * step
		for col: int in size.x:
			var x: float = -WildLayout.GROUND_HALF_WIDTH + col * step
			_points.append(WildLayout.ground_at(x, z))
			_normals.append(normal_at(x, z))
			_river.append(river_mark(x, z))


## The triangles of a grid of `cells`, as places in its points (row by row).
static func _triangles(cells: Vector2i) -> PackedInt32Array:
	var columns: int = cells.x + 1
	var indices := PackedInt32Array()
	for row: int in cells.y:
		for col: int in cells.x:
			var a: int = row * columns + col
			var b: int = a + 1
			var c: int = a + columns
			var d: int = c + 1
			# Clockwise seen from above (Godot's front faces; the collision is one-sided too).
			indices.append_array([a, c, b, b, c, d])
	return indices


## The piece of the ground over `cells` (first point and cell count, in grid points), each point at the ground's
## height, lit by the slope.
static func grid_mesh(cells: Rect2i) -> ArrayMesh:
	_work_out()
	var across: int = grid_size().x
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var river := PackedVector2Array()
	for row: int in cells.size.y + 1:
		var from: int = (cells.position.y + row) * across + cells.position.x
		var to: int = from + cells.size.x + 1
		points.append_array(_points.slice(from, to))
		normals.append_array(_normals.slice(from, to))
		river.append_array(_river.slice(from, to))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV2] = river
	arrays[Mesh.ARRAY_INDEX] = _triangles(cells.size)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## What a ground point tells the shader about the river (its UV2): its distance from the river's
## middle line and the water's height there; far off, RIVER_FAR and DRY.
static func river_mark(x: float, z: float) -> Vector2:
	var river: Vector3 = WildLayout.river_at(Vector2(x, z))
	if river.x >= RIVER_FAR:
		return Vector2(RIVER_FAR, DRY)
	return Vector2(river.x, river.z)


## The ground's up direction at (x, z), from its slope.
static func normal_at(x: float, z: float) -> Vector3:
	var e: float = 0.25
	var dx: float = WildLayout.height(x + e, z) - WildLayout.height(x - e, z)
	var dz: float = WildLayout.height(x, z + e) - WildLayout.height(x, z - e)
	return Vector3(-dx, 2.0 * e, -dz).normalized()


func _water() -> MeshInstance3D:
	var water := MeshInstance3D.new()
	water.name = "Water"
	var disc := CylinderMesh.new()
	disc.top_radius = WildLayout.POND_RADIUS + WATER_OVERLAP
	disc.bottom_radius = WildLayout.POND_RADIUS + WATER_OVERLAP
	disc.height = 0.02
	disc.radial_segments = 48
	disc.rings = 1
	disc.cap_bottom = false
	var look := ShaderMaterial.new()
	look.shader = load(WATER_SHADER) as Shader
	GroundPaint.water(look)
	look.set_shader_parameter("pond_middle", Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z))
	look.set_shader_parameter("shore_radius", SHORE_RADIUS)
	look.set_shader_parameter("river_mouth", river_mouth())
	disc.material = look
	water.mesh = disc
	water.position = Vector3(WildLayout.POND_MIDDLE.x, WildLayout.WATER_LEVEL - 0.01, WildLayout.POND_MIDDLE.z)
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return water


## Where the river crosses the pond's shore: the way there from the pond's middle (x, z), and the river's half width.
static func river_mouth() -> Vector3:
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	var way: Vector2 = (WildLayout.river_point(river_mouth_along()) - pond).normalized()
	return Vector3(way.x, way.y, WildLayout.RIVER_HALF)


## How far along the river (m from its west end) it crosses the pond's shore.
static func river_mouth_along() -> float:
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	var along: float = WildLayout.river_length()
	while along > 0.0 and WildLayout.river_point(along).distance_to(pond) < SHORE_RADIUS:
		along -= 0.25
	return along


## The pond's water (tests read its material).
func water() -> MeshInstance3D:
	return get_node("Water") as MeshInstance3D
