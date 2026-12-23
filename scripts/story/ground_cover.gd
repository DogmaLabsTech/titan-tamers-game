class_name GroundCover
extends Node3D
## Grass tufts and little wild flowers scattered over the grass, so it is not one flat colour.
## Placed by a fixed random seed (the same every time), never on a path, in a house, a prop, a
## tree trunk or the hedge, and never north of the hedge (the wild area has its own, WildCover).
## Drawn as MultiMeshes, one for the tufts and one for the flowers of each patch of ground.
## They sway in the wind (assets/story/shaders/grass_tuft.gdshader), part round the tamer's feet and
## the bike's wheels (GrassPush) and cast no shadow.

const SHADER: String = "res://assets/story/shaders/grass_tuft.gdshader"
const SEED: int = 20261128
## Scattered over this square round the middle (past the hedge, as far as the camera sees).
const AREA_HALF: float = 34.0
## At most one tuft per grid cell this big, moved about inside its cell; drift() says how many cells have one.
const SPACING: float = 0.75
## Share of the tufts that also get a flower.
const FLOWER_SHARE: float = 0.12
## Kept this far from the edge of a path, a house, a prop or the hedge.
const CLEARANCE: float = 0.35
const TRUNK_CLEARANCE: float = 0.45
## Petal tints (screen colours; turned linear where they are used).
## The style's flower colours (docs/art-style.md, "Palette"): pink and white twice as often as yellow.
const PETALS: Array[Color] = [
	Color(0.97, 0.96, 0.9), Color(1.0, 0.84, 0.25), Color(0.96, 0.42, 0.68), Color(0.96, 0.42, 0.68), Color(0.97, 0.96, 0.9),
]

## The ground is cut into square patches this wide, each drawn on its own, so patches off the
## screen are skipped (one MultiMesh is culled as a whole).
const PATCH: float = 17.0

var _material: ShaderMaterial
var _push: GrassPush


func _ready() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED + 1
	# Per patch: [tuft spots, tuft tints, flower spots, flower tints].
	var patches: Dictionary[Vector2i, Array] = {}
	for spot: Transform3D in scatter():
		var key := Vector2i(floori((spot.origin.x + AREA_HALF) / PATCH), floori((spot.origin.z + AREA_HALF) / PATCH))
		if not patches.has(key):
			patches[key] = [[] as Array[Transform3D], [] as Array[Color], [] as Array[Transform3D], [] as Array[Color]]
		var lists: Array = patches[key]
		var light: float = rng.randf_range(0.82, 1.15)
		lists[0].append(spot)
		lists[1].append(Color(light * rng.randf_range(0.95, 1.08), light, light * rng.randf_range(0.85, 1.0)))
		if rng.randf() < FLOWER_SHARE:
			lists[2].append(spot.translated_local(Vector3(0.06, 0.0, 0.04)))
			lists[3].append(PETALS[rng.randi() % PETALS.size()].srgb_to_linear())
	_push = GrassPush.new(get_parent().get_node_or_null("Tamer") as Tamer)
	# After the tamer's own _process, which places the drawn bike: the wheels push where they are drawn.
	process_priority = 1
	var material := ShaderMaterial.new()
	_material = material
	material.shader = load(SHADER) as Shader
	var tuft: ArrayMesh = tuft_mesh()
	var flower: ArrayMesh = flower_mesh()
	for key: Vector2i in patches:
		var lists: Array = patches[key]
		add_child(tinted_multimesh("Tufts%d_%d" % [key.x, key.y], tuft, lists[0], lists[1], material))
		if not (lists[2] as Array).is_empty():
			add_child(tinted_multimesh("Flowers%d_%d" % [key.x, key.y], flower, lists[2], lists[3], material))


func _process(delta: float) -> void:
	_push.step(delta)
	_push.apply(_material)


## The tufts' shared material and what pushes them (tests read both).
func material() -> ShaderMaterial:
	return _material


func push() -> GrassPush:
	return _push


## The scatter, worked out once per game run (about 40 ms on a PC; Story Mode may open often).
static var _scattered: Array[Transform3D] = []


## Where the tufts stand (the same list every time).
static func scatter() -> Array[Transform3D]:
	if _scattered.is_empty():
		_scattered = _work_out_scatter()
	return _scattered


static func _work_out_scatter() -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED
	var blocked: Array[Rect2] = _blocked_rects()
	var trunks: Array[Vector3] = TownLayout.TREES.duplicate()
	trunks.append_array(TownLayout.OUTER_TREES)
	var out: Array[Transform3D] = []
	var cells: int = int(AREA_HALF * 2.0 / SPACING)
	for row: int in cells:
		for col: int in cells:
			var x: float = -AREA_HALF + (col + rng.randf()) * SPACING
			var z: float = -AREA_HALF + (row + rng.randf()) * SPACING
			var turn: float = rng.randf() * TAU
			var size: float = rng.randf_range(0.7, 1.35)
			var thick: float = drift(Vector2(x, z))
			if rng.randf() > thick:
				continue
			size *= lerpf(0.85, 1.15, thick)
			# Not on the cobbles' wandering edge either (it reaches past the blocked rectangles).
			if z >= TownLayout.GROUND_NORTH and is_free(Vector2(x, z), blocked, trunks) and not PathEdge.near_stones(Vector2(x, z)):
				out.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size), Vector3(x, 0.0, z)))
	return out


## True when a tuft may stand at `at` (x, z).
static func is_free(at: Vector2, blocked: Array[Rect2], trunks: Array[Vector3]) -> bool:
	for rect: Rect2 in blocked:
		if rect.has_point(at):
			return false
	for trunk: Vector3 in trunks:
		if at.distance_to(Vector2(trunk.x, trunk.z)) < TRUNK_CLEARANCE:
			return false
	return true


## Ground the tufts keep off, as rectangles on the ground (x, z), each grown by CLEARANCE.
static func _blocked_rects() -> Array[Rect2]:
	var out: Array[Rect2] = []
	for path: Array in TownLayout.all_paths():
		var size: Vector2 = path[1]
		var middle: Vector3 = path[0]
		out.append(Rect2(Vector2(middle.x, middle.z) - size / 2.0, size).grow(CLEARANCE + TownLayout.KERB_WIDTH))
	for i: int in TownLayout.HOUSES.size():
		out.append(_ground_rect(TownLayout.house_box(i)))
	for spot: Array in TownLayout.prop_spots():
		out.append(_ground_rect(TownLayout.prop_box(spot[0], spot[1], spot[2])))
	for hedge: Array in TownLayout.hedges():
		var size: Vector3 = hedge[1]
		out.append(_ground_rect(AABB((hedge[0] as Vector3) - size / 2.0, size)))
	var gate := AABB(TownLayout.GATE_POSITION - TownLayout.GATE_SIZE / 2.0, TownLayout.GATE_SIZE)
	out.append(_ground_rect(gate))
	# Hearthfield's rail bank, creek and pool.
	out.append_array(HearthScenery.ground_rects())
	return out


static func _ground_rect(box: AABB) -> Rect2:
	return Rect2(Vector2(box.position.x, box.position.z), Vector2(box.size.x, box.size.z)).grow(CLEARANCE)


## One MultiMesh of `mesh` at `spots`, each tinted (INSTANCE_CUSTOM), casting no shadow.
static func tinted_multimesh(node_name: String, mesh: Mesh, spots: Array[Transform3D], tints: Array[Color], material: Material) -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	# White instance colours: the Compatibility renderer (opengl3) reads the vertex colour as black
	# when custom data is on and instance colours are off, and the grass goes black.
	multi.use_colors = true
	multi.mesh = mesh
	multi.instance_count = spots.size()
	for i: int in spots.size():
		multi.set_instance_transform(i, spots[i])
		multi.set_instance_color(i, Color.WHITE)
		multi.set_instance_custom_data(i, tints[i])
	var node := MultiMeshInstance3D.new()
	node.name = node_name
	node.multimesh = multi
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## Adds one triangle. Colour alpha is how far up the blade the point is (the wind moves the tip);
## uv.x is how much the instance's tint applies (1 for grass and petals, 0 for a flower's middle).
## Colours are linear (the shader reads vertex colours as light, not screen, values).
static func _triangle(tool: SurfaceTool, points: Array[Vector3], colors: Array[Color], tinted: float) -> void:
	for i: int in 3:
		tool.set_color(colors[i])
		tool.set_uv(Vector2(tinted, 0.0))
		tool.set_normal(Vector3.UP)
		tool.add_vertex(points[i])


static func _new_tool() -> SurfaceTool:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	return tool


## Five leaf-shaped blades arching out of one root, each a slim kite folded across its widest part: cool and deep
## at the root like the painted ground round it, warm and light at the tip (docs/art-style.md "Palette").
static func tuft_mesh() -> ArrayMesh:
	var tool: SurfaceTool = _new_tool()
	var root := Color(0.17, 0.36, 0.07).srgb_to_linear()
	root.a = 0.0
	var middle := Color(0.36, 0.58, 0.11).srgb_to_linear()
	middle.a = 0.5
	var tip := Color(0.6, 0.78, 0.2).srgb_to_linear()
	for i: int in 5:
		var angle: float = TAU * i / 5.0 + 0.6 * sin(i * 2.3)
		var out := Vector3(cos(angle), 0.0, sin(angle))
		var side := Vector3(-out.z, 0.0, out.x) * (0.032 + 0.007 * sin(i * 1.3))
		var height: float = 0.27 + 0.09 * sin(i * 1.7 + 1.0)
		var foot: Vector3 = out * 0.02
		var bend: Vector3 = out * 0.06 + Vector3(0.0, height * 0.6, 0.0)
		var top: Vector3 = out * (0.17 + 0.07 * sin(i * 2.9)) + Vector3(0.0, height, 0.0)
		_triangle(tool, [foot, bend + side, bend - side], [root, middle, middle], 1.0)
		_triangle(tool, [bend - side, bend + side, top], [middle, middle, tip], 1.0)
	return tool.commit()


## A small flower facing the sky: five round petals (tinted per flower, deeper towards the heart) in a shallow cup
## round a domed yellow heart, on a stem.
static func flower_mesh() -> ArrayMesh:
	var tool: SurfaceTool = _new_tool()
	var stem := Color(0.25, 0.5, 0.15).srgb_to_linear()
	stem.a = 0.0
	var stem_top := Color(0.3, 0.55, 0.18).srgb_to_linear()
	var inner := Color(0.6, 0.56, 0.62, 1.0)
	var petal := Color(0.94, 0.93, 0.94, 1.0)
	var edge := Color(1.0, 1.0, 1.0, 1.0)
	var middle := Color(1.0, 0.8, 0.2).srgb_to_linear()
	var middle_low := Color(0.86, 0.55, 0.1).srgb_to_linear()
	var head := Vector3(0.0, 0.27, 0.0)
	_triangle(tool, [Vector3(-0.012, 0.0, 0.0), Vector3(0.012, 0.0, 0.0), head], [stem, stem, stem_top], 0.0)
	for i: int in 5:
		var angle: float = TAU * i / 5.0
		var out := Vector3(cos(angle), 0.0, sin(angle))
		var side := Vector3(-out.z, 0.0, out.x) * 0.043
		var wide: Vector3 = head + out * 0.068 + Vector3(0.0, 0.012, 0.0)
		var tip: Vector3 = head + out * 0.108 + Vector3(0.0, 0.02, 0.0)
		_triangle(tool, [head, wide + side, wide - side], [inner, petal, petal], 1.0)
		_triangle(tool, [wide - side, wide + side, tip], [petal, petal, edge], 1.0)
	var top: Vector3 = head + Vector3(0.0, 0.032, 0.0)
	for i: int in 4:
		var a := Vector3(cos(TAU * i / 4.0), 0.4, sin(TAU * i / 4.0)) * 0.03
		var b := Vector3(cos(TAU * (i + 1) / 4.0), 0.4, sin(TAU * (i + 1) / 4.0)) * 0.03
		_triangle(tool, [top, head + b, head + a], [middle, middle_low, middle_low], 0.0)
	return tool.commit()


## How thick the tufts grow at `at` (x, z), 0 none to 1: they stand in drifts some metres across with open lawn
## between, as grass seeds itself, not spread evenly.
static func drift(at: Vector2) -> float:
	var slow: float = sin(at.x * 0.83 + 1.7 * sin(at.y * 0.37)) * cos(at.y * 0.71 + 1.3 * sin(at.x * 0.29))
	var quick: float = sin(at.x * 2.1 + at.y * 1.3 + 0.9) * sin(at.y * 2.6 - at.x * 0.8)
	return smoothstep(-0.5, 0.45, slow + 0.45 * quick)
