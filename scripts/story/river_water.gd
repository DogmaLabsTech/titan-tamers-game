class_name RiverWater
extends MeshInstance3D
## The river's water: a ribbon along WildLayout's river line at the water's height (falling towards
## the pond), reaching a little under the banks so no gap shows, drawn by
## assets/story/shaders/river_water.gdshader: flowing streaks, ripples and foam flecks that drift
## downstream, foam along the edges, the sky's light at a slant. Opaque and one mesh (one draw call).
## The flow slides the pattern FLOW_SPEED metres a second downstream; it starts over every
## FLOW_CYCLE metres behind a second copy half a cycle on (the cloud drift's trick), and its rate is
## a whole number of turns an hour (town_loop_rate), so neither the restart nor Godot's hourly TIME
## restart shows. flow_offsets() mirrors the shader's slide for tests.
## Built by scenes/story/build_story.gd (World/River); makes its mesh when Story Mode opens.

const SHADER: String = "res://assets/story/shaders/river_water.gdshader"
## How fast the water's pattern drifts downstream (metres a second) and how far it slides before
## starting over.
const FLOW_SPEED: float = 0.7
const FLOW_CYCLE: float = 6.0
## Rounding to whole turns an hour, as town_noise.gdshaderinc's TOWN_LOOP (keep both the same).
const LOOP: float = 3600.0
## The ribbon reaches this far under the banks past the water's edge, and has a cross-section about
## every STEP metres along the river.
const OVERLAP: float = 0.8
const STEP: float = 0.5
## The ribbon lies SINK under the water's height; over the pond's disc (whose top is WATER_LEVEL)
## ABOVE_POND over it, and inside the pond's shore UNDER_POND under it.
const SINK: float = 0.01
const UNDER_POND: float = 0.03
const ABOVE_POND: float = 0.006


func _ready() -> void:
	mesh = ribbon_mesh()
	var look: ShaderMaterial = material()
	# Only this river runs into the pond (Hearthfield's creek has the same water).
	look.set_shader_parameter("mouth_at", WildGround.river_mouth_along())
	material_override = look
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The shader's settings, from the numbers here and WildLayout's.
static func material() -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	GroundPaint.water(look)
	look.set_shader_parameter("half_width", WildLayout.RIVER_HALF)
	look.set_shader_parameter("flow_cycle", FLOW_CYCLE)
	look.set_shader_parameter("flow_rate", flow_rate())
	return look


## The radians a second the flow's slide turns at (one turn slides FLOW_CYCLE metres).
static func flow_rate() -> float:
	return TAU * FLOW_SPEED / FLOW_CYCLE


## town_loop_rate(): a speed rounded to a whole number of turns an hour.
static func loop_rate(speed: float) -> float:
	return maxf(roundf(speed * LOOP / TAU), 1.0) * TAU / LOOP


## How far the shader has slid its two copies of the pattern downstream at `time` (metres, x and
## y) and how much the first one shows (z; the second shows the rest). Mirrors river_water.gdshader.
static func flow_offsets(time: float) -> Vector3:
	var phase: float = fposmod(time * loop_rate(flow_rate()) / TAU, 1.0)
	var other: float = fposmod(phase + 0.5, 1.0)
	return Vector3(phase * FLOW_CYCLE, other * FLOW_CYCLE, 1.0 - absf(phase * 2.0 - 1.0))


## The ribbon: three points across at each cross-section (both edges and the middle), UV in metres
## (x across from the middle line, y along the river from its west end), the way the water flows
## in the vertex colour (x, z as 0..1), and every triangle facing up.
static func ribbon_mesh() -> ArrayMesh:
	var points := PackedVector3Array()
	var uvs := PackedVector2Array()
	var flows := PackedColorArray()
	var normals := PackedVector3Array()
	var length: float = WildLayout.river_length()
	var sections: int = ceili(length / STEP)
	var reach: float = WildLayout.RIVER_HALF + OVERLAP
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	for k: int in sections + 1:
		var along: float = minf(k * STEP, length)
		var middle: Vector2 = WildLayout.river_point(along)
		var flow: Vector2 = (WildLayout.river_point(minf(along + STEP, length)) - WildLayout.river_point(maxf(along - STEP, 0.0))).normalized()
		var across := Vector2(-flow.y, flow.x)
		for side: float in [-1.0, 0.0, 1.0]:
			var at: Vector2 = middle + across * side * reach
			# Over the pond's disc's outer ring (past its shore) the river lies just above the pond's
			# water; inside the shore it sinks under it (the pond draws there, with its foam line).
			var y: float = maxf(WildLayout.river_water(along) - SINK, WildLayout.WATER_LEVEL + ABOVE_POND)
			var into_pond: float = 1.0 - smoothstep(WildGround.SHORE_RADIUS - 0.5, WildGround.SHORE_RADIUS, at.distance_to(pond))
			y = lerpf(y, WildLayout.WATER_LEVEL - UNDER_POND, into_pond)
			points.append(Vector3(at.x, y, at.y))
			uvs.append(Vector2(side * reach, along))
			flows.append(Color(flow.x * 0.5 + 0.5, flow.y * 0.5 + 0.5, 0.0, 1.0))
			normals.append(Vector3.UP)
	var indices := PackedInt32Array()
	for k: int in sections:
		for col: int in 2:
			var a: int = k * 3 + col
			var b: int = a + 1
			var c: int = a + 3
			var d: int = c + 1
			_add_up_facing(indices, points, a, b, c)
			_add_up_facing(indices, points, b, d, c)
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_COLOR] = flows
	arrays[Mesh.ARRAY_INDEX] = indices
	var ribbon := ArrayMesh.new()
	ribbon.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return ribbon


## Adds triangle (a, b, c) turned so it faces up (Godot's front faces wind clockwise seen from the
## front, which here is a cross product pointing down).
static func _add_up_facing(indices: PackedInt32Array, points: PackedVector3Array, a: int, b: int, c: int) -> void:
	if (points[b] - points[a]).cross(points[c] - points[a]).y < 0.0:
		indices.append_array([a, b, c])
	else:
		indices.append_array([a, c, b])
