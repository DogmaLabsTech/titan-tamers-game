class_name HearthTown
extends RefCounted
## Hearthfield's own buildings and landmarks: the four enterable
## buildings' outsides and the big non-enterable pieces (the depot, the caboose, the clock tower, the
## mural wall, the footbridge, the deer arch, and in Whisper Meadow the dock, the picnic shelter, the
## deer lookout, the cloud deer statue and the fossil dig). Hearthfield is the story scene itself: build_story.gd
## places these from here and the tests read the same numbers (metres, TownLayout's axes: x right,
## -z north). The models are made by scripts/story/blender/build_hearth_houses.py,
## build_hearth_station.py (the depot and the clock tower) and build_hearth_landmarks.py into MODELS.
##
## The other places keep the shared building models (BuildingList); only Hearthfield's houses use
## OUTSIDE. Each of these keeps its building's contract (footprint, door spot, doorway width), so the
## doors, the rooms and old saves work with either.

const MODELS: String = "res://assets/story/places/hearth/%s.glb"

## Building (BuildingList name) -> its Hearthfield outside model.
const OUTSIDE: Dictionary[String, String] = {
	"shop": "depot-store",
	"gym": "greenhouse",
	"home": "porch-house",
	"medical": "mountain-clinic",
}

## The model drawn for Hearthfield's gate (the deer arch, with the same skeleton and door bones as
## the plain gate of build_gate.py: scripts/story/gate.gd swings it, its posts block the same).
const GATE_MODEL: String = "deer-arch"

## The depot platform's top (props standing on it stand this high: the bench and the cart).
const PLATFORM_TOP: float = 0.3
## The rails' top (HearthScenery's rails: ballast to 0.3, ties to 0.35, steel to 0.45), their middle
## and their gauge: the caboose's wheels stand on them.
const RAIL_TOP: float = 0.45
const RAIL_Z: float = 16.6
const RAIL_GAUGE: float = 1.0

## The landmarks in the town: [model, middle on the ground, turned (degrees; 0: its front faces south,
## +z), the boxes it blocks: each [size (x, height, z), middle from the model's foot, unturned]].
## Turned 0, 90, 180 or 270 only, so the boxes stay square to the paths.
const TOWN: Array[Array] = [
	# The depot: the ticket office and its platform under a long canopy (x -13 to -4).
	["depot", Vector3(-8.5, 0.0, 14.4), 0.0, [
		[Vector3(9.0, PLATFORM_TOP, 2.5), Vector3(0.0, PLATFORM_TOP / 2.0, 0.0)],
		[Vector3(4.0, 3.6, 2.3), Vector3(-1.5, 1.8, 0.0)],
	]],
	# The caboose on the rails, its long side to the town (the model runs along x), the lantern at its
	# west end.
	["caboose", Vector3(8.75, 0.0, RAIL_Z), 0.0, [
		# Its box stops at the south hedge's face (z 17.5); the model's far side brushes the hedge.
		[Vector3(5.5, 4.1, 2.1), Vector3(0.0, 2.05, -0.15)],
	]],
	# The clock tower in the north-east corner.
	["clock-tower", Vector3(15.2, 0.0, -7.5), 0.0, [
		[Vector3(2.2, 9.5, 2.2), Vector3(0.0, 4.75, 0.0)],
	]],
	# The mural wall along the west edge, painted face to the east.
	["mural-wall", Vector3(-17.3, 0.0, -3.0), 90.0, [
		# Its box stops at the west hedge's face (x -17.5).
		[Vector3(10.0, 2.4, 0.5), Vector3(0.0, 1.2, 0.05)],
	]],
	# Garden Park: the stone footbridge over the creek (its deck walkable, its parapets block) and
	# the culvert arch where the creek comes in under the west hedge.
	["footbridge", Vector3(-10.0, 0.0, -14.5), 0.0, [
		[Vector3(0.36, 0.8, 3.9), Vector3(-0.95, 0.4, 0.0)],
		[Vector3(0.36, 0.8, 3.9), Vector3(0.95, 0.4, 0.0)],
	]],
	["culvert", Vector3(-17.3, 0.0, -14.5), 90.0, []],
]

## The landmarks in Whisper Meadow, as TOWN, their middle given on the ground (x, z): each stands at
## WildLayout.height() there.
const WILD: Array[Array] = [
	# The fishing dock reaching west over the lake from the path's side: its shore end is walkable,
	# the pond's own edge (WildLayout.POND_BLOCK) stops the tamer part way along it.
	["dock", Vector2(11.0, -38.0), 0.0, []],
	# The picnic shelter with its two tables, open on every side (its four posts and tables block).
	["picnic-shelter", Vector2(9.5, -21.5), 0.0, [
		[Vector3(0.3, 3.0, 0.3), Vector3(-1.85, 1.5, -1.35)],
		[Vector3(0.3, 3.0, 0.3), Vector3(1.85, 1.5, -1.35)],
		[Vector3(0.3, 3.0, 0.3), Vector3(-1.85, 1.5, 1.35)],
		[Vector3(0.3, 3.0, 0.3), Vector3(1.85, 1.5, 1.35)],
		[Vector3(1.7, 0.8, 1.5), Vector3(-0.9, 0.4, 0.0)],
		[Vector3(1.7, 0.8, 1.5), Vector3(0.9, 0.4, 0.0)],
	]],
	# The deer lookout: a wooden platform on legs with a ladder, looking west over the meadow.
	["deer-lookout", Vector2(15.8, -32.5), 270.0, [
		[Vector3(2.0, 3.0, 2.0), Vector3(0.0, 1.5, 0.0)],
	]],
	# The park's statue, the bronze deer with gold wings leaping off its rock, where the paths part by the lake (clear
	# of where the story's trainers stand).
	["cloud-deer", Vector2(3.6, -30.9), 0.0, [
		[Vector3(2.1, 3.0, 2.1), Vector3(0.0, 1.5, 0.0)],
	]],
	# The fossil dig against the fossil bank: the pit in its string grid, the sieve table, the bones
	# on a tarp, the flags; the mastodon's skull in the bank behind; the white tent to the east.
	["fossil-dig", Vector2(11.0, -51.5), 0.0, [
		[Vector3(5.4, 1.0, 4.4), Vector3(0.0, 0.5, 0.0)],
		[Vector3(1.4, 1.0, 0.8), Vector3(-2.8, 0.5, 2.7)],
		[Vector3(2.5, 2.4, 2.5), Vector3(4.4, 1.2, 1.0)],
	]],
]

## Landmarks the tamer walks on, all low: SeeThrough never fades them (the tamer's own feet would stand
## inside their box and fade them while it crosses).
const LOW: Array[String] = ["footbridge", "culvert", "dock"]

## Triangle budget per model: a building 2,000-6,000 (a little room for
## its door), one built from house_kit.py's painted parts up to 14,000 (Godot thins it with distance), a landmark its planned count with 25 % room.
const BUDGETS: Dictionary[String, Vector2i] = {
	"depot-store": Vector2i(3000, 14000), "greenhouse": Vector2i(3000, 14000),
	"porch-house": Vector2i(3000, 14000), "mountain-clinic": Vector2i(3000, 14000),
	"depot": Vector2i(3000, 12000), "caboose": Vector2i(1000, 3800), "clock-tower": Vector2i(3000, 11000),
	"mural-wall": Vector2i(300, 2000), "footbridge": Vector2i(200, 1600), "culvert": Vector2i(100, 900),
	"deer-arch": Vector2i(800, 3200), "dock": Vector2i(300, 1500), "picnic-shelter": Vector2i(800, 3200),
	"deer-lookout": Vector2i(200, 1200), "fossil-dig": Vector2i(1500, 5000), "cloud-deer": Vector2i(800, 2000),
	"train": Vector2i(2000, 5000),
}


## The model path of `name` (a building's outside, a landmark or the arch).
static func model(name: String) -> String:
	return MODELS % name


## Building `building`'s Hearthfield outside, or "" when it has none or its model is not made.
static func outside(building: String) -> String:
	if not OUTSIDE.has(building):
		return ""
	var path: String = model(OUTSIDE[building])
	return path if ResourceLoader.exists(path) else ""


## A landmark's middle in the world: TOWN's as given, WILD's on Whisper Meadow's ground.
static func middle(entry: Array) -> Vector3:
	var at: Variant = entry[1]
	if at is Vector2:
		var spot: Vector2 = at
		return Vector3(spot.x, WildLayout.height(spot.x, spot.y), spot.y)
	return at


## Every landmark (TOWN then WILD).
static func all() -> Array[Array]:
	var out: Array[Array] = TOWN.duplicate()
	out.append_array(WILD)
	return out


## The boxes landmark `entry` blocks, as AABBs in the world.
## Where block `index` of `entry` sits, from the landmark's middle and unturned: in the wild area each
## block stands on the rolling ground at its own spot (as the landmark's loose parts do, LandmarkLife).
static func block_offset(entry: Array, index: int) -> Vector3:
	var offset: Vector3 = entry[3][index][1]
	if entry[1] is Vector2:
		var at: Vector3 = middle(entry)
		var flat: Vector3 = at + offset.rotated(Vector3.UP, deg_to_rad(float(entry[2])))
		offset.y += WildLayout.height(flat.x, flat.z) - at.y
	return offset

static func boxes(entry: Array) -> Array[AABB]:
	var out: Array[AABB] = []
	var at: Vector3 = middle(entry)
	var turned: float = float(entry[2])
	for i: int in (entry[3] as Array).size():
		var size: Vector3 = entry[3][i][0]
		var centre: Vector3 = at + block_offset(entry, i).rotated(Vector3.UP, deg_to_rad(turned))
		if is_equal_approx(fposmod(turned, 180.0), 90.0):
			size = Vector3(size.z, size.y, size.x)
		out.append(AABB(centre - size / 2.0, size))
	return out


## [mesh, keep] -> its shadow copy.
static var _shadow_meshes: Dictionary[Array, ArrayMesh] = {}


## `mesh`'s opaque surfaces as one surface (positions only), from each surface's lowest detail (its
## import LODs; the full detail where it has none) that keeps at least `keep` of its triangles: a shadow copy needs no materials, and the shadow pass
## draws each surface on its own. Transparent surfaces (the greenhouse's glass) cast no shadow.
## Made once per mesh (HearthScenery merges the town's still shadows from these).
static func shadow_mesh(mesh: Mesh, keep: float = 0.0) -> ArrayMesh:
	var key: Array = [mesh, keep]
	if _shadow_meshes.has(key):
		return _shadow_meshes[key]
	var points := PackedVector3Array()
	var order := PackedInt32Array()
	for i: int in mesh.get_surface_count():
		var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
		if material != null and material.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
			continue
		var arrays: Array = mesh.surface_get_arrays(i)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = lowest_detail(mesh, i, keep)
		if indices.is_empty():
			indices = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(vertices.size()))
		var start: int = points.size()
		points.append_array(vertices)
		for index: int in indices:
			order.append(start + index)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_INDEX] = order
	var merged := ArrayMesh.new()
	if not points.is_empty():
		merged.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_shadow_meshes[key] = merged
	return merged


## The indices of surface `surface`'s lowest-detail LOD with at least `keep` of its triangles ([] when it has none).
static func lowest_detail(mesh: Mesh, surface: int, keep: float = 0.0) -> PackedInt32Array:
	var found := PackedInt32Array()
	var data: Dictionary = RenderingServer.mesh_get_surface(mesh.get_rid(), surface)
	var lods: Array = data.get("lods", [])
	var count: int = int(data.get("index_count", 0))
	var full: PackedByteArray = data.get("index_data", PackedByteArray())
	if lods.is_empty() or count == 0:
		return found
	# The index buffer is 16 or 32 bits a number (the same for its LODs).
	var width: int = full.size() / count
	var bytes := PackedByteArray()
	# The LODs come from fine to coarse.
	for lod: Dictionary in lods:
		var coarser: PackedByteArray = lod.get("index_data", PackedByteArray())
		if coarser.size() >= full.size() * keep:
			bytes = coarser
	var n: int = bytes.size() / width
	found.resize(n)
	for k: int in n:
		found[k] = bytes.decode_u16(k * 2) if width == 2 else bytes.decode_u32(k * 4)
	return found

