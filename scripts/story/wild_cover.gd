class_name WildCover
extends Node3D
## Short grass tufts and little wild flowers over the wild area's rolling ground, like GroundCover
## does in town (the same meshes and shader), standing on WildLayout.height(). Never on the path,
## in the pond, in the tall grass's dense middle (they grow into its frayed edge), under a prop, by
## a tree trunk, in a hedge or the cliff. They part round the tamer's feet and the bike's wheels
## like the town's (GrassPush). One MultiMesh for the tufts and one for the flowers of each
## PATCH-wide square, so squares off the screen are skipped. None in the river or on its banks, nor under the bridge.

const SEED: int = 20261130
## Kept this far from the path, props, hedges and the cliff.
const CLEARANCE: float = 0.35
## Scattered over this much ground (x either side, z from the town's hedge north to here).
const HALF_WIDTH: float = 38.0
const NORTH: float = WildLayout.NORTH + CLEARANCE
const SPACING: float = 0.66
const FLOWER_SHARE: float = 0.12
const PATCH: float = 17.0

static var _scattered: Array[Transform3D] = []

var _material: ShaderMaterial
var _push: GrassPush


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED + 1
	var patches: Dictionary[Vector2i, Array] = {}
	for spot: Transform3D in scatter():
		var key := Vector2i(floori((spot.origin.x + HALF_WIDTH) / PATCH), floori((WildLayout.SOUTH - spot.origin.z) / PATCH))
		if not patches.has(key):
			patches[key] = [[] as Array[Transform3D], [] as Array[Color], [] as Array[Transform3D], [] as Array[Color]]
		var lists: Array = patches[key]
		var light: float = rng.randf_range(0.82, 1.15)
		lists[0].append(spot)
		lists[1].append(Color(light * rng.randf_range(0.95, 1.08), light, light * rng.randf_range(0.85, 1.0)))
		if rng.randf() < FLOWER_SHARE:
			lists[2].append(spot.translated_local(Vector3(0.06, 0.0, 0.04)))
			lists[3].append(GroundCover.PETALS[rng.randi() % GroundCover.PETALS.size()].srgb_to_linear())
	_push = GrassPush.new(get_parent().get_node_or_null("Tamer") as Tamer)
	# After the tamer's own _process, which places the drawn bike: the wheels push where they are drawn.
	process_priority = 1
	var material := ShaderMaterial.new()
	_material = material
	material.shader = load(GroundCover.SHADER) as Shader
	var tuft: ArrayMesh = GroundCover.tuft_mesh()
	var flower: ArrayMesh = GroundCover.flower_mesh()
	for key: Vector2i in patches:
		var lists: Array = patches[key]
		add_child(GroundCover.tinted_multimesh("Tufts%d_%d" % [key.x, key.y], tuft, lists[0], lists[1], material))
		if not (lists[2] as Array).is_empty():
			add_child(GroundCover.tinted_multimesh("Flowers%d_%d" % [key.x, key.y], flower, lists[2], lists[3], material))


func _process(delta: float) -> void:
	_push.step(delta)
	_push.apply(_material)


## The tufts' shared material and what pushes them (tests read both).
func material() -> ShaderMaterial:
	return _material


func push() -> GrassPush:
	return _push


## Where the tufts stand (the same list every time; worked out once per game run).
static func scatter() -> Array[Transform3D]:
	if _scattered.is_empty():
		_scattered = _work_out_scatter()
	return _scattered


static func _work_out_scatter() -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED
	var blocked: Array[Rect2] = _blocked_rects()
	var trunks: Array[Vector3] = WildLayout.tree_feet()
	trunks.append_array(WildLayout.forest_feet())
	var out: Array[Transform3D] = []
	var columns: int = int(HALF_WIDTH * 2.0 / SPACING)
	var rows: int = int((WildLayout.SOUTH - NORTH) / SPACING)
	for row: int in rows:
		for col: int in columns:
			var x: float = -HALF_WIDTH + (col + rng.randf()) * SPACING
			var z: float = WildLayout.SOUTH - (row + rng.randf()) * SPACING
			var turn: float = rng.randf() * TAU
			var size: float = rng.randf_range(0.7, 1.35)
			var thick: float = GroundCover.drift(Vector2(x, z))
			if rng.randf() > thick:
				continue
			size *= lerpf(0.85, 1.15, thick)
			if is_free(Vector2(x, z), blocked, trunks):
				out.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size), WildLayout.ground_at(x, z)))
	return out


## True when a tuft may stand at `at` (x, z).
static func is_free(at: Vector2, blocked: Array[Rect2], trunks: Array[Vector3]) -> bool:
	if WildLayout.path_distance(at) < WildLayout.PATH_WIDTH / 2.0 + CLEARANCE:
		return false
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	if at.distance_to(pond) < WildGround.SHORE_RADIUS + 0.5:
		return false
	# Off the whole bank slope (painted earth to about RIVER_OUTER in wild_ground.gdshader).
	if WildLayout.river_at(at).x < WildLayout.RIVER_OUTER - 0.3 or WildLayout.bridge_pad(at) >= 1.0:
		return false
	for rect: Rect2 in blocked:
		if rect.has_point(at):
			return false
	# Off the tall grass, but into its soft outline's frayed edge, so its rounded corners and thinned
	# edge are not left bare (TallGrass.patch_spots thins its clumps over the same fray_at()).
	for i: int in WildLayout.TALL_GRASS.size():
		var patch: Array = WildLayout.TALL_GRASS[i]
		var outside: float = TallGrass.outline_distance(at, patch[0], (patch[1] as Vector2) / 2.0)
		# The fray is always more than 0: outside the outline needs no fray_at().
		if outside < 0.0 and outside < -TallGrass.fray_at(at, i):
			return false
	for trunk: Vector3 in trunks:
		if at.distance_to(Vector2(trunk.x, trunk.z)) < GroundCover.TRUNK_CLEARANCE:
			return false
	return true


## Ground the tufts keep off, as rectangles (x, z): props (their whole turned box) and the hedges,
## each grown by CLEARANCE (the tall grass is kept off by its outline, is_free()).
static func _blocked_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	# The town's north hedge and the gate reach a little north of the wild area's south edge.
	var gate := AABB(TownLayout.GATE_POSITION - TownLayout.GATE_SIZE / 2.0, TownLayout.GATE_SIZE)
	out.append(Rect2(gate.position.x, gate.position.z, gate.size.x, gate.size.z).grow(CLEARANCE))
	for hedge: Array in TownLayout.hedges():
		var size: Vector3 = hedge[1]
		var middle: Vector3 = hedge[0]
		out.append(Rect2(Vector2(middle.x - size.x / 2.0, middle.z - size.z / 2.0), Vector2(size.x, size.z)).grow(CLEARANCE))
	for spot: Array in WildLayout.prop_spots():
		# A blocking prop: its box (prop_reach()). Any other: never closer than 0.6 of its size
		# (reeds and flowers reach less than that), further for the big undergrowth and treeline.
		var reach: float = WildLayout.prop_reach(spot)
		if WildLayout.blocks_of(spot[0]).is_empty():
			var size: float = float(spot[3]) if spot.size() > 3 else 1.0
			reach = maxf(reach, 0.6 * size)
		var foot: Vector3 = spot[1]
		out.append(Rect2(Vector2(foot.x, foot.z) - Vector2.ONE * reach, Vector2.ONE * reach * 2.0))
	for hedge: Array in WildLayout.hedges():
		var size: Vector3 = hedge[1]
		var middle: Vector3 = hedge[0]
		out.append(Rect2(Vector2(middle.x - size.x / 2.0, middle.z - size.z / 2.0), Vector2(size.x, size.z)).grow(CLEARANCE))
	return out

