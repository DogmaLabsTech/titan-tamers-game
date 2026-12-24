class_name LampPools
extends MultiMeshInstance3D
## Pools of lamplight on the ground at night, so that night does not look like a dim day: a soft round glow
## in the lamp's own glow colour under every lamp of the place the tamer is in and a small halo round its
## glass, all in one MultiMesh (assets/story/shaders/lamp_pool.gdshader: added to the ground, unlit, no
## light per lamp), so all of them cost one draw call, on the iPad too. A lamp is a glowing surface no
## bigger than LAMP_SIZE: the shared lamp posts' glass (PropRows.GLOWS), a small "Glow" surface of a
## place's own models (ModelRows) or of a landmark; a house's windows are one bigger surface and get none.
## DayCycle adds it under World, finds the lamps (gather) on each trip and sets the strength (set_night);
## hidden by day, so the day costs nothing.

const SHADER: String = "res://assets/story/shaders/lamp_pool.gdshader"
## The pool's radius (m), how high it floats over the lamp's foot (enough for ground sloping up to
## about 1 in 20 within the pool: its faded rim hides the rest), and how strong it is at full night.
const RADIUS: float = 3.0
const LIFT: float = 0.15
const STRENGTH: float = 0.6
## The highest lamp glass over its foot (m) the halo is drawn for without being culled early.
const HALO_TOP: float = 8.0
## A glowing surface this small across (m, its widest side) counts as a lamp.
const LAMP_SIZE: float = 1.3
## The pool under a shared lamp post (its glass glows prop_glow.gdshaderinc's glow_colour): warm.
const LAMP_COLOUR: Color = Color(1.0, 0.74, 0.4)

## Mesh -> its lamp surfaces ([[middle, colour]]), and a lamp post's glass middle (worked out once a visit to Story
## Mode: they hold on to the meshes, which are new ones the next time).
static var _lamps_of: Dictionary[Mesh, Array] = {}
static var _glass_of: Dictionary[Mesh, Vector3] = {}

var _material: ShaderMaterial
## [foot point in the world, colour, the glass's height in the world] per pool (tests read them).
var pools: Array[Array] = []


func _init() -> void:
	name = "LampPools"
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_material = ShaderMaterial.new()
	_material.shader = load(SHADER) as Shader
	material_override = _material
	visible = false


func _exit_tree() -> void:
	_lamps_of.clear()
	_glass_of.clear()


## Puts a pool under every lamp under `roots` (nodes in the tree).
func gather(roots: Array[Node]) -> void:
	pools.clear()
	for root: Node in roots:
		if is_instance_valid(root):
			pools.append_array(lamps_in(root))
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.use_custom_data = true
	multi.mesh = _light_mesh()
	multi.instance_count = pools.size()
	var to_local: Transform3D = global_transform.affine_inverse() if is_inside_tree() else Transform3D.IDENTITY
	for i: int in pools.size():
		multi.set_instance_transform(i, Transform3D(Basis(), to_local * ((pools[i][0] as Vector3) + Vector3(0.0, LIFT, 0.0))))
		multi.set_instance_color(i, pools[i][1])
		multi.set_instance_custom_data(i, Color(float(pools[i][2]) - (pools[i][0] as Vector3).y - LIFT, 0.0, 0.0))
	multimesh = multi


## One lamp's light: the pool's flat square (UV2.x 0) and the halo's (UV2.x 1), which the shader turns to the camera
## round the glass. The halo's points reach HALO_TOP up only to keep the whole light in the culling box.
static func _light_mesh() -> ArrayMesh:
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var kinds := PackedVector2Array()
	for halo: int in 2:
		for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			var flat: Vector2 = (corner * 2.0 - Vector2.ONE) * RADIUS
			points.append(Vector3(flat.x, HALO_TOP * corner.y if halo == 1 else 0.0, flat.y))
			uvs.append(corner)
			kinds.append(Vector2(halo, 0.0))
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_TEX_UV2] = kinds
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## The pools' strength: 0 by day (hidden), 1 at full night.
func set_night(night: float) -> void:
	visible = night > 0.01 and not pools.is_empty()
	_material.set_shader_parameter(&"strength", STRENGTH * night)


## Every lamp under `root`: [foot point in the world (the lamp's xz, its model's ground), colour, the glass's height
## in the world].
static func lamps_in(root: Node) -> Array[Array]:
	var found: Array[Array] = []
	var nodes: Array[Node] = [root]
	nodes.append_array(root.find_children("*", "Node3D", true, false))
	for node: Node in nodes:
		if node is PropRows:
			found.append_array(_prop_lamps(node as PropRows))
		elif node is ModelRows:
			found.append_array(_row_lamps(node as ModelRows))
		elif node is MeshInstance3D and not _drawn_by_rows(node) and not _shadow_only(node as MeshInstance3D):
			var shape := node as MeshInstance3D
			var foot: Node3D = _model_root(shape)
			for lamp: Array in lamps_of(shape.mesh):
				var pool: Array = _pool(shape.global_transform, lamp)
				var at: Vector3 = pool[0]
				at.y = foot.global_position.y
				found.append([at, pool[1], pool[2]])
	return found


## True for a copy drawn only for its shadow (BuildingList's cheap shadows): its lamps are the
## building's own, counted once already.
static func _shadow_only(shape: MeshInstance3D) -> bool:
	return shape.name == BuildingList.SHADOW_NODE or shape.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY


## The middles (in the mesh's space) and glow colours of mesh `mesh`'s lamp surfaces: [[Vector3, Color]].
static func lamps_of(mesh: Mesh) -> Array:
	if mesh == null:
		return []
	if not _lamps_of.has(mesh):
		_lamps_of[mesh] = _find_lamps(mesh)
	return _lamps_of[mesh]


static func _find_lamps(mesh: Mesh) -> Array:
	var found: Array = []
	for i: int in mesh.get_surface_count():
		var material: Material = mesh.surface_get_material(i)
		if not DayCycle.is_glow(material):
			continue
		var box: AABB = _box(mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX])
		if maxf(box.size.x, maxf(box.size.y, box.size.z)) <= LAMP_SIZE:
			DayCycle.glow_materials_of(mesh)
			found.append([box.get_center(), (material as BaseMaterial3D).emission])
	return found


## A pool under lamp `lamp` ([middle, colour]) of a model placed at `at` (its origin on the ground).
static func _pool(at: Transform3D, lamp: Array) -> Array:
	var middle: Vector3 = at * (lamp[0] as Vector3)
	return [Vector3(middle.x, at.origin.y, middle.z), lamp[1], middle.y]


static func _prop_lamps(props: PropRows) -> Array[Array]:
	var found: Array[Array] = []
	for model: String in PropRows.GLOWS[props.layout]:
		var middle: Vector3 = _glass_middle(props.model_mesh(model))
		for k: int in props.count_of(model):
			found.append(_pool(props.global_transform * props.transform_of(model, k), [middle, LAMP_COLOUR]))
	return found


static func _row_lamps(rows: ModelRows) -> Array[Array]:
	var found: Array[Array] = []
	for copy: Array in rows.copies:
		var at: Transform3D = rows.global_transform * (copy[1] as Transform3D)
		var parts: Array = ModelRows.parts_of(copy[0])
		for p: int in parts.size():
			var part: Array = parts[p]
			# The mesh as the row draws it (tinted, toon; ModelRows keeps one per model, part and look),
			# so a tinted lamp's pool takes its glow colour.
			for lamp: Array in lamps_of(rows._look(str(copy[0]), p, part[0], copy[2])):
				var middle: Vector3 = (part[1] as Transform3D) * (lamp[0] as Vector3)
				found.append(_pool(at, [middle, lamp[1]]))
	return found


## The model `shape` is part of (the nearest node made from a scene file, standing on the ground),
## or `shape` itself.
static func _model_root(shape: Node3D) -> Node3D:
	var up: Node = shape
	while up is Node3D:
		if not (up as Node3D).scene_file_path.is_empty():
			return up as Node3D
		up = up.get_parent()
	return shape


## True for a mesh node inside a PropRows or ModelRows (their own lamps are found from their data).
static func _drawn_by_rows(node: Node) -> bool:
	var up: Node = node.get_parent()
	while up != null:
		if up is PropRows or up is ModelRows:
			return true
		up = up.get_parent()
	return false


## The middle of a shared lamp post's warm glass (PropRows.is_glass), or the mesh's top middle.
static func _glass_middle(mesh: Mesh) -> Vector3:
	if mesh == null:
		return Vector3.ZERO
	if _glass_of.has(mesh):
		return _glass_of[mesh]
	var sum := Vector3.ZERO
	var count: int = 0
	var top: AABB = AABB()
	for i: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(i)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		top = top.merge(_box(points)) if i > 0 else _box(points)
		var colours: Variant = arrays[Mesh.ARRAY_COLOR]
		if colours is PackedColorArray and (colours as PackedColorArray).size() == points.size():
			for k: int in points.size():
				if PropRows.is_glass((colours as PackedColorArray)[k]):
					sum += points[k]
					count += 1
	var middle: Vector3 = sum / count if count > 0 else Vector3(top.get_center().x, top.end.y, top.get_center().z)
	_glass_of[mesh] = middle
	return middle


static func _box(points: PackedVector3Array) -> AABB:
	if points.is_empty():
		return AABB()
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	return box
