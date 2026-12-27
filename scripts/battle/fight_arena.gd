class_name FightArena
extends RefCounted
## What makes the ground of a fight an arena (FightStage builds with it):
## - the two spots the titans stand on (pad): worn bare earth with a ragged rim in a field, a low round of fitted
##   stones with an inlaid ring in a town and a gym;
## - a gym's own arena (gym): its floor (GYM_FLOORS, gym_floor.gdshader), and round it its own posts, rails, two
##   showpieces beside the way to the door and its crests (assets/battle/arena/gym-<id>.glb, one kit a gym);
## - a field's old battle ring (field): the place's own low stones and two taller ones, laid loosely round the titans
##   as if tamers of long ago had marked the spot (assets/battle/arena/field-<place>.glb), and small things of the
##   ground by the titans' feet.
## The models: scripts/battle/blender/build_gym_arenas.py and build_field_marks.py; their painting: arena_paint.gdshader.

const FOLDER: String = "res://assets/battle/arena/"
const PAINT: String = FOLDER + "arena_paint.gdshader"
const GLOW: String = FOLDER + "arena_glow.gdshader"
const PAD: String = FOLDER + "fight_pad.gdshader"
const EARTH: String = FOLDER + "fight_earth.gdshader"
const GYM_FLOOR: String = FOLDER + "gym_floor.gdshader"
const GLOW_NAME: String = "ArenaGlow"

## Each gym's floor and sign: "kind" (gym_floor.gdshader and arena_signs.gdshaderinc: 0 garden, 1 tide, 2 ember,
## 3 gale, 4 star), its two stones, the joint, the border and its trim, what glows in the seams, and its flicker.
const GYM_FLOORS: Dictionary[String, Dictionary] = {
	"first": {"kind": 0, "one": Color(0.87, 0.81, 0.68), "two": Color(0.76, 0.69, 0.56), "joint": Color(0.33, 0.5, 0.2),
			"band": Color(0.25, 0.45, 0.25), "trim": Color(0.95, 0.91, 0.79), "seam": Color(0, 0, 0)},
	"tide": {"kind": 1, "one": Color(0.36, 0.55, 0.62), "two": Color(0.46, 0.63, 0.67), "joint": Color(0.24, 0.38, 0.44),
			"band": Color(0.13, 0.33, 0.5), "trim": Color(0.88, 0.94, 0.92), "seam": Color(0, 0, 0)},
	"ember": {"kind": 2, "one": Color(0.29, 0.25, 0.26), "two": Color(0.4, 0.34, 0.33), "joint": Color(0.16, 0.09, 0.08),
			"band": Color(0.47, 0.17, 0.12), "trim": Color(0.88, 0.6, 0.36), "seam": Color(1.0, 0.42, 0.1)},
	"gale": {"kind": 3, "one": Color(0.31, 0.33, 0.39), "two": Color(0.42, 0.44, 0.5), "joint": Color(0.2, 0.22, 0.27),
			"band": Color(0.97, 0.78, 0.2), "trim": Color(0.92, 0.92, 0.88), "seam": Color(0, 0, 0)},
	"star": {"kind": 4, "one": Color(0.27, 0.3, 0.47), "two": Color(0.37, 0.4, 0.58), "joint": Color(0.17, 0.18, 0.32),
			"band": Color(0.2, 0.17, 0.4), "trim": Color(0.95, 0.82, 0.5), "seam": Color(0.9, 0.78, 1.0)},
}

## Round a gym's floor (degrees from the way to the door, + to the right; each on both sides). Nothing stands in the
## way in, and the front is left open for the fight's camera.
const EDGE: float = 8.05
## The first posts stand where the leader's close-up does not have one growing out of their head.
const RAIL_AT: Array[float] = [24.0, 52.0, 69.0]
const POST_AT: Array[float] = [38.5, 90.0, 139.0]
const FEATURE_AT: Vector2 = Vector2(4.6, -9.7)
const CREST_AT: float = 9.6
const CREST_HIGH: float = 0.74
## The post's crown (m): where a gym's spotlights and its flags hang.
const POST_CROWN: float = 2.75
const FLAG_HIGH: float = 2.35

## A field's ring: [piece, degrees from straight behind (+ to the right), metres from the middle, size]. The tall one on the left stands
## beside our tamer in the picture, not right behind their head.
const FIELD_RING: Array[Array] = [["MarkB", -90.0, 6.1, 1.0], ["MarkA", -74.0, 6.0, 1.05], ["Tall", -42.0, 7.0, 1.0],
	["MarkC", -57.0, 6.2, 0.95], ["MarkA", -17.0, 6.5, 0.85], ["MarkB", 12.0, 6.4, 0.9], ["MarkA", 30.0, 6.4, 0.95],
	["MarkC", 46.0, 6.0, 1.0], ["Tall", 62.0, 6.9, 1.0], ["MarkA", 79.0, 6.0, 1.1], ["MarkC", 96.0, 6.1, 1.0],
	["MarkB", 124.0, 6.2, 1.0], ["MarkA", -126.0, 6.2, 1.0], ["MarkC", -152.0, 6.5, 0.9]]
## The small things on the ground: [beside which titan, degrees, metres from it, size].
const FIELD_SCATTER: Array[Array] = [[0, 205.0, 1.75, 1.0], [0, 330.0, 1.8, 0.9], [1, 20.0, 1.8, 1.0], [1, 150.0, 1.75, 0.9],
	[1, 265.0, 1.9, 0.8]]
## Where else a stone may go when its own place is taken: [degrees on, metres out].
const ASIDE: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(8.0, 0.2), Vector2(-8.0, 0.2), Vector2(0.0, 0.9), Vector2(12.0, 0.9), Vector2(-12.0, 0.9)]
## A marker keeps this far from the bare earth of the path and the creek (m).
const OFF_PATH: float = 0.45
## How far a piece's foot goes into the ground (m).
const SUNK: float = 0.06

static var _kits: Dictionary[String, Dictionary] = {}


## The gym floor's look for gym `gym` ({} for one without).
static func floor_of(gym: String) -> Dictionary:
	return GYM_FLOORS.get(gym, {})


static func gym_floor(gym: String, radius: float) -> ShaderMaterial:
	var look: Dictionary = floor_of(gym)
	var m := ShaderMaterial.new()
	m.shader = load(GYM_FLOOR) as Shader
	m.set_shader_parameter(&"land_noise_map", LookLand.noise_map())
	m.set_shader_parameter(&"radius", radius)
	m.set_shader_parameter(&"kind", int(look["kind"]))
	for pair: Array in [[&"base_one", "one"], [&"base_two", "two"], [&"joint", "joint"], [&"band", "band"], [&"trim", "trim"], [&"seam_glow", "seam"]]:
		m.set_shader_parameter(pair[0], look[pair[1]])
	return m


# ---- the titans' spots ----

## The round a titan stands on at `at`, its top `top` high: `stone` a made one, else worn earth; `colours` [top, rim],
## `inlay` the made one's ring. A mound sunk into the land by `sink`, so no edge floats.
static func pad(at: Vector3, top: float, radius: float, sink: float, node_name: String, colours: Array[Color], stone: bool,
		inlay: Color, lies_on_land: bool = false) -> MeshInstance3D:
	# [share of the radius, share of the way from the top (0) down to the ground (1)]; the last ring goes under it.
	var rings: Array[Vector2] = [Vector2(0.4, 0.0), Vector2(0.72, 0.0), Vector2(0.95, 0.45), Vector2(1.12, 0.85), Vector2(1.26, 1.0), Vector2(1.45, 1.0), Vector2(1.7, 1.0)]
	if stone:
		rings = [Vector2(0.4, 0.0), Vector2(0.75, 0.0), Vector2(0.98, 0.0), Vector2(1.02, 0.35), Vector2(1.035, 1.0)]
	var around: int = 40
	var points := PackedVector3Array([Vector3(0.0, top, 0.0)])
	for ring: Vector2 in rings:
		for k: int in around:
			var a: float = TAU * k / around
			var p := Vector2(cos(a), sin(a)) * radius * ring.x
			var ground: float = LookGround.surface_height(Vector2(at.x + p.x, at.z + p.y)) + 0.016
			points.append(Vector3(p.x, ground if lies_on_land else minf(lerpf(top, ground, smoothstep(0.0, 1.0, ring.y)), top), p.y))
	for k: int in around:
		var a: float = TAU * k / around
		var p := Vector2(cos(a), sin(a)) * radius * (rings.back() as Vector2).x * 1.01
		points.append(Vector3(p.x, -sink, p.y))
	var indices := PackedInt32Array()
	for k: int in around:
		indices.append_array([0, 1 + k, 1 + (k + 1) % around])
	for i: int in rings.size():
		var inner: int = 1 + i * around
		for k: int in around:
			var k1: int = (k + 1) % around
			indices.append_array([inner + k, inner + around + k1, inner + k1, inner + k, inner + around + k, inner + around + k1])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_INDEX] = indices
	var rough := ArrayMesh.new()
	rough.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var st := SurfaceTool.new()
	st.create_from(rough, 0)
	st.generate_normals()
	var node := MeshInstance3D.new()
	node.name = node_name
	node.mesh = st.commit()
	node.position = Vector3(at.x, at.y, at.z)
	var m := ShaderMaterial.new()
	m.shader = load(PAD if stone else EARTH) as Shader
	if not stone:
		# It thins out into the turf: drawn before the ring's line and the titans' dark patches, which lie on it.
		# (The wide patch between them, which follows the land, before the two spots.)
		m.render_priority = -5 if lies_on_land else -4
	m.set_shader_parameter(&"land_noise_map", LookLand.noise_map())
	m.set_shader_parameter(&"top_colour", colours[0])
	m.set_shader_parameter(&"rim_colour", colours[1])
	if stone:
		m.set_shader_parameter(&"inlay", inlay)
	m.set_shader_parameter(&"radius", radius)
	m.set_shader_parameter(&"seed", fposmod(at.x * 3.7 + at.z * 1.9, 5.0))
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


# ---- the kits ----

## The pieces of kit `file` (a .glb's name without its ending): {name: Mesh}; {} when it is not there.
static func kit(file: String) -> Dictionary:
	if _kits.has(file):
		return _kits[file]
	var pieces: Dictionary = {}
	var path: String = FOLDER + file + ".glb"
	if ResourceLoader.exists(path):
		var scene: Node = (load(path) as PackedScene).instantiate()
		for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
			pieces[String(found.name)] = (found as MeshInstance3D).mesh
		scene.free()
	else:
		push_warning("FightArena: no arena kit at %s" % path)
	_kits[file] = pieces
	return pieces


## The materials of a kit's meshes on one stage: the painted one and the glowing one (`fire`: it flickers).
static func paints(fire: bool = false) -> Array[ShaderMaterial]:
	var paint := ShaderMaterial.new()
	paint.shader = load(PAINT) as Shader
	paint.set_shader_parameter(&"land_noise_map", LookLand.noise_map())
	var glow := ShaderMaterial.new()
	glow.shader = load(GLOW) as Shader
	if fire:
		glow.set_shader_parameter(&"flicker", 0.24)
		glow.set_shader_parameter(&"speed", 4.2)
	return [paint, glow]


## `mesh` at every one of `spots`, in one go a surface.
static func row(node_name: String, mesh: Mesh, spots: Array[Transform3D], looks: Array[ShaderMaterial], shadow: bool) -> Node3D:
	var node: GeometryInstance3D
	if spots.size() == 1:
		var one := MeshInstance3D.new()
		one.mesh = mesh
		one.transform = spots[0]
		for s: int in mesh.get_surface_count():
			one.set_surface_override_material(s, looks[1] if _is_glow(mesh, s) else looks[0])
		node = one
	else:
		var many := MultiMesh.new()
		many.transform_format = MultiMesh.TRANSFORM_3D
		many.mesh = _dressed(mesh, looks)
		many.instance_count = spots.size()
		for i: int in spots.size():
			many.set_instance_transform(i, spots[i])
		var rows := MultiMeshInstance3D.new()
		rows.multimesh = many
		node = rows
	node.name = node_name
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


static func _is_glow(mesh: Mesh, surface: int) -> bool:
	var m: Material = mesh.surface_get_material(surface)
	return m != null and m.resource_name.begins_with(GLOW_NAME)


## A copy of `mesh` wearing `looks` (a MultiMesh has no material of its own per surface).
static func _dressed(mesh: Mesh, looks: Array[ShaderMaterial]) -> Mesh:
	var own: Mesh = mesh.duplicate() as Mesh
	for s: int in own.get_surface_count():
		own.surface_set_material(s, looks[1] if _is_glow(mesh, s) else looks[0])
	return own


## Where something stands on the edge of a gym's floor, `degrees` from the way to the door, facing the middle.
static func on_edge(degrees: float, far: float = EDGE) -> Transform3D:
	var a: float = deg_to_rad(degrees)
	var at := Vector2(sin(a), -cos(a)) * far
	var ground: float = LookGround.surface_height(at)
	return Transform3D(Basis(Vector3.UP, -a), Vector3(at.x, ground - SUNK, at.y))


## Builds gym `gym`'s arena under `parent`; the boxes of its pieces (stage space) go into `solids`.
static func gym(gym_id: String, parent: Node3D, solids: Array[AABB]) -> void:
	var pieces: Dictionary = kit("gym-" + gym_id)
	if pieces.is_empty():
		return
	var arena := Node3D.new()
	arena.name = "Arena"
	parent.add_child(arena)
	var looks: Array[ShaderMaterial] = paints(gym_id == "ember")
	var rails: Array[Transform3D] = []
	var posts: Array[Transform3D] = []
	for side: float in [-1.0, 1.0]:
		for degrees: float in RAIL_AT:
			rails.append(on_edge(degrees * side))
		for degrees: float in POST_AT:
			posts.append(on_edge(degrees * side))
	# The two by the camera cast none: a shadow in the picture whose post is not would puzzle.
	var front: Array[Transform3D] = [posts.pop_at(posts.size() / 2 - 1), posts.pop_back()]
	var shows: Array[Transform3D] = []
	var crests: Array[Transform3D] = []
	for side: float in [-1.0, 1.0]:
		var at := Vector2(FEATURE_AT.x * side, FEATURE_AT.y)
		shows.append(Transform3D(Basis(Vector3.UP, -side * 0.42), Vector3(at.x, LookGround.surface_height(at) - SUNK, at.y)))
		var crest: Transform3D = on_edge(CREST_AT * side)
		crest.origin.y += CREST_HIGH
		crests.append(crest)
	for part: Array in [["Rail", rails], ["Post", posts], ["Post", front], ["Feature", shows], ["Crest", crests]]:
		var mesh: Mesh = pieces.get(part[0]) as Mesh
		if mesh == null:
			push_warning("FightArena: gym-%s has no %s" % [gym_id, part[0]])
			continue
		var spots: Array[Transform3D] = []
		spots.assign(part[1])
		arena.add_child(row(part[0], mesh, spots, looks, not is_same(part[1], front)))
		for spot: Transform3D in spots:
			var box: AABB = spot * mesh.get_aabb()
			if part[0] == "Post":
				# Round: as wide as it is, however it is turned.
				var size: Vector3 = mesh.get_aabb().size
				box = AABB(Vector3(spot.origin.x - size.x / 2.0, box.position.y, spot.origin.z - size.z / 2.0), size)
			solids.append(box)


## Builds place `place`'s old ring in its field under `parent`, round titans at `pads`; whatever would stand on the
## path, in the creek or within `solids` already there is left out.
static func field(place: String, parent: Node3D, pads: Array[Vector3], solids: Array[AABB]) -> void:
	if pads.size() < 2 or not ResourceLoader.exists(FOLDER + "field-%s.glb" % place):
		return
	var pieces: Dictionary = kit("field-" + place)
	var ring := Node3D.new()
	ring.name = "FieldRing"
	parent.add_child(ring)
	var looks: Array[ShaderMaterial] = paints(place == "cinder-hollow")
	var middle: Vector3 = (pads[0] + pads[1]) / 2.0
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(place)
	var spots: Dictionary[String, Array] = {}
	var taken: Array[AABB] = solids.duplicate()
	for item: Array in FIELD_RING:
		var mesh: Mesh = pieces.get(item[0]) as Mesh
		if mesh == null:
			continue
		var size: float = float(item[3]) * rng.randf_range(0.92, 1.08)
		var turn: float = rng.randf_range(-0.5, 0.5)
		var from: float = float(item[1]) + rng.randf_range(-4.0, 4.0)
		var out: float = float(item[2]) + rng.randf_range(-0.15, 0.3)
		# In its place, or a little beside or behind it when the path runs there.
		for step: Vector2 in ASIDE:
			var a: float = deg_to_rad(from + step.x)
			var at: Vector2 = Vector2(middle.x, middle.z) + Vector2(sin(a), -cos(a)) * (out + step.y)
			var spot := Transform3D(Basis(Vector3.UP, turn - a).scaled(Vector3.ONE * size), Vector3(at.x, LookGround.surface_height(at) - SUNK, at.y))
			var box: AABB = spot * mesh.get_aabb()
			var reach: float = maxf(box.size.x, box.size.z) / 2.0
			if LookLand.bare_reach(at) < OFF_PATH or FightStage.needs_room(Vector3(at.x, 0.0, at.y), reach, pads) or taken.any(func(other: AABB) -> bool: return other.intersects(box)):
				continue
			taken.append(box)
			solids.append(box)
			spots.get_or_add(item[0], []).append(spot)
			break
	var mesh_of_ground: Mesh = pieces.get("Scatter") as Mesh
	if mesh_of_ground != null:
		for item: Array in FIELD_SCATTER:
			var a: float = deg_to_rad(float(item[1]))
			var by: Vector3 = pads[int(item[0])]
			var at := Vector2(by.x + sin(a) * float(item[2]), by.z - cos(a) * float(item[2]))
			spots.get_or_add("Scatter", []).append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * float(item[3])),
				Vector3(at.x, LookGround.surface_height(at) - 0.01, at.y)))
	for piece: String in spots:
		var these: Array[Transform3D] = []
		these.assign(spots[piece])
		ring.add_child(row(piece, pieces[piece], these, looks, piece != "Scatter"))
