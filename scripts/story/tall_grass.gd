class_name TallGrass
extends Node3D
## The wild area's tall grass patches (WildLayout.TALL_GRASS): dense clumps of blades taller than
## the tamer's knees, one MultiMesh per patch, swaying and bending away from the tamer as it walks
## through (assets/story/shaders/tall_grass.gdshader). The tamer is found by itself (the "Tamer"
## beside this node); every frame its drawn position goes to the shader. Nothing here blocks.

const SHADER: String = "res://assets/story/shaders/tall_grass.gdshader"
const SEED: int = 20261129
## One clump per cell this big, moved about inside its cell.
const SPACING: float = 0.32
## Within this distance of the tamer's feet (metres, on the ground) the grass bends; the closer, the more.
const BEND_RADIUS: float = 1.1
## How far a blade's top is pushed at the tamer's feet (metres).
const BEND_STRENGTH: float = 0.55
## A patch's outline (grass that fills its rectangle edge to edge reads as
## a hard-edged block): its corners rounded this much (metres, as
## wild_ground.gdshader's darker ground under it), and its edge frayed: the clumps thin out over the
## last FRAY metres (more or less round the patch, in a slow wave) to none at the outline.
const CORNER: float = 1.5
const FRAY: float = 0.6

var tamer: Tamer
var _material: ShaderMaterial


func _ready() -> void:
	tamer = get_parent().get_node_or_null("Tamer") as Tamer
	_material = ShaderMaterial.new()
	_material.shader = load(SHADER) as Shader
	_material.set_shader_parameter("bend_radius", BEND_RADIUS)
	_material.set_shader_parameter("bend_strength", BEND_STRENGTH)
	var clump: ArrayMesh = clump_mesh()
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED
	for i: int in WildLayout.TALL_GRASS.size():
		var spots: Array[Transform3D] = patch_spots(i)
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_custom_data = true
		# White instance colours: without them the Compatibility renderer (opengl3) reads the
		# blades' vertex colour as black when custom data is on (PlaceArea and GroundCover too).
		multi.use_colors = true
		multi.mesh = clump
		multi.instance_count = spots.size()
		for k: int in spots.size():
			multi.set_instance_transform(k, spots[k])
			multi.set_instance_color(k, Color.WHITE)
			var light: float = rng.randf_range(0.85, 1.12)
			multi.set_instance_custom_data(k, Color(light * rng.randf_range(0.95, 1.06), light, light * rng.randf_range(0.85, 1.0)))
		var node := MultiMeshInstance3D.new()
		node.name = "Patch%d" % i
		node.multimesh = multi
		node.material_override = _material
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)


func _process(_delta: float) -> void:
	if tamer != null:
		_material.set_shader_parameter("tamer_position", tamer.drawn_position())


## The material every patch shares (tests read tamer_position from it).
func material() -> ShaderMaterial:
	return _material


## How much a blade rooted at `root` bends with the tamer at `feet`: 1 at the feet, 0 from
## BEND_RADIUS out (the shader's "near" before the blade's height is applied).
static func bend_at(root: Vector3, feet: Vector3) -> float:
	var away: float = Vector2(root.x - feet.x, root.z - feet.z).length()
	var near: float = 1.0 - smoothstep(0.0, BEND_RADIUS, away)
	return near * (1.0 - smoothstep(0.5, 1.5, absf(root.y - feet.y)))


## Where the clumps of patch `index` stand (the same every time), on the ground.
static func patch_spots(index: int) -> Array[Transform3D]:
	var patch: Array = WildLayout.TALL_GRASS[index]
	var middle: Vector2 = patch[0]
	var size: Vector2 = patch[1]
	var rng := RandomNumberGenerator.new()
	rng.seed = SEED + index * 101
	var out: Array[Transform3D] = []
	# Cells as close to SPACING as fit the patch's rectangle exactly; the soft outline below thins
	# them out towards its edge and leaves its corners bare.
	var columns: int = maxi(roundi(size.x / SPACING), 1)
	var rows: int = maxi(roundi(size.y / SPACING), 1)
	var cell := Vector2(size.x / columns, size.y / rows)
	for row: int in rows:
		for col: int in columns:
			var x: float = middle.x - size.x / 2.0 + (col + rng.randf()) * cell.x
			var z: float = middle.y - size.y / 2.0 + (row + rng.randf()) * cell.y
			var turn: float = rng.randf() * TAU
			var size_of: float = rng.randf_range(0.8, 1.2)
			# A soft, ragged outline: round corners, thinning towards a wavy edge.
			var inside: float = -outline_distance(Vector2(x, z), middle, size / 2.0)
			if rng.randf() > smoothstep(0.0, fray_at(Vector2(x, z), index), inside):
				continue
			out.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size_of), WildLayout.ground_at(x, z)))
	return out


## How deep patch `index`'s frayed edge is at `at` (metres): FRAY, more or less round the patch in a
## slow wave. The clumps thin out over it; WildCover's short grass reaches in just as far.
static func fray_at(at: Vector2, index: int) -> float:
	var angle: float = (at - (WildLayout.TALL_GRASS[index][0] as Vector2)).angle()
	return FRAY * (1.0 + 0.45 * sin(angle * 3.0 + index * 1.7) + 0.25 * sin(angle * 7.0 + index * 0.9))


## How far `at` is outside a patch's rounded outline (negative inside), in metres: the rectangle
## `middle` +- `half` with its corners rounded by CORNER (wild_ground.gdshader's tall_grass_inside()
## is the same rule; keep both the same).
static func outline_distance(at: Vector2, middle: Vector2, half: Vector2) -> float:
	var r: float = minf(CORNER, minf(half.x, half.y))
	var d: Vector2 = (at - middle).abs() - (half - Vector2(r, r))
	return Vector2(maxf(d.x, 0.0), maxf(d.y, 0.0)).length() + minf(maxf(d.x, d.y), 0.0) - r


## Eight blades round one root, each in two curved segments so the bend and sway arch naturally;
## deep cool emerald at the root, lush meadow green in the body, warm sunlit tips with subtle
## per-blade variety. Colour alpha is how far up the blade a point is (0 to 1); UV.x is across the
## blade (0 left edge, 1 right edge) and UV.y is per-blade depth/warmth for shader shading.
static func clump_mesh() -> ArrayMesh:
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	var root := Color(0.055, 0.18, 0.05)
	var mid := Color(0.18, 0.41, 0.085)
	var tip := Color(0.46, 0.64, 0.16)
	var warm_tip := Color(0.58, 0.66, 0.2)
	for i: int in 8:
		var angle: float = TAU * i / 8.0 + 0.45 * sin(i * 2.7)
		var out := Vector3(cos(angle), 0.0, sin(angle))
		var side := Vector3(-out.z, 0.0, out.x)
		var inner: bool = i % 2 == 0
		var tall: float = (0.76 + 0.18 * sin(i * 1.9 + 0.3)) if inner else (0.58 + 0.16 * cos(i * 2.3 + 0.8))
		var arch: float = (0.24 + 0.06 * sin(i * 3.1)) if inner else (0.34 + 0.08 * cos(i * 1.7))
		var twist: float = 0.07 * sin(i * 4.3 + 0.5)
		var blade_tip: Color = warm_tip if i % 4 == 1 else tip
		var tone: float = 0.88 + 0.24 * fposmod(float(i) * 0.37 + 0.15, 1.0)
		var rings: Array[Vector3] = [
			out * (0.04 if inner else 0.07),
			out * (0.04 + arch * 0.46) + side * (twist * 0.45) + Vector3(0.0, tall * 0.56, 0.0),
			out * (0.04 + arch) + side * twist + Vector3(0.0, tall * (0.97 if inner else 0.91), 0.0),
		]
		var heights: Array[float] = [0.0, 0.54, 1.0]
		var widths: Array[float] = [0.068 if inner else 0.06, 0.042, 0.0]
		var shades: Array[Color] = [root, mid, blade_tip]
		var normals: Array[Vector3] = [
			(Vector3.UP * 0.82 + out * 0.57).normalized(),
			(Vector3.UP * 0.72 + out * 0.69).normalized(),
			(Vector3.UP * 0.55 + out * 0.83).normalized(),
		]
		for k: int in 2:
			var a: Vector3 = rings[k]
			var b: Vector3 = rings[k + 1]
			var low: Color = shades[k].srgb_to_linear()
			low.a = heights[k]
			var high: Color = shades[k + 1].srgb_to_linear()
			high.a = heights[k + 1]
			var u_top_l: float = 0.5 if k == 1 else 0.0
			var u_top_r: float = 0.5 if k == 1 else 1.0
			_vertex(tool, a - side * widths[k], low, normals[k], Vector2(0.0, tone))
			_vertex(tool, a + side * widths[k], low, normals[k], Vector2(1.0, tone))
			_vertex(tool, b + side * widths[k + 1], high, normals[k + 1], Vector2(u_top_r, tone))
			if k < 1:
				_vertex(tool, a - side * widths[k], low, normals[k], Vector2(0.0, tone))
				_vertex(tool, b + side * widths[k + 1], high, normals[k + 1], Vector2(u_top_r, tone))
				_vertex(tool, b - side * widths[k + 1], high, normals[k + 1], Vector2(u_top_l, tone))
	return tool.commit()


static func _vertex(tool: SurfaceTool, at: Vector3, colour: Color, normal: Vector3, uv: Vector2) -> void:
	tool.set_color(colour)
	tool.set_normal(normal)
	tool.set_uv(uv)
	tool.add_vertex(at)
