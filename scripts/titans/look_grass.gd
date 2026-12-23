class_name LookGrass
extends RefCounted
## The look test's grass (docs/art-style.md, "Grass and ground"): a dense, soft field of thin blades
## in clumps, standing on the land and coloured by the same light and dark patches as the ground
## (LookLand), so the field reads as one surface. Two MultiMeshes, one draw call each:
## the near field (out to NEAR_RADIUS, full clumps) and the far field (out to FAR_RADIUS, lighter
## clumps that shrink to nothing towards its edge, so the grass fades into the painted ground with
## no line where it stops). Planted from a fixed seed, so every run, screenshot and test sees the
## same field. Each clump's root is on the drawn ground (LookGround.surface_height) and carries the field's tint
## there. Grass keeps off the spots in `clear` (feet, a tail) and thins out towards the bare earth
## and a creek (LookLand.bare_reach), so the edge between them is soft and broken.

const SHADER: String = "res://assets/titans/look/look_grass.gdshader"
## Near clumps: blades each, a blade's height range and root width (m), and how many are planted.
const NEAR_BLADES: int = 9
const NEAR_CLUMPS: int = 3400
const NEAR_RADIUS: float = 9.0
## Far clumps: fewer, simpler blades; from just inside the near field's edge out to FAR_RADIUS, and
## shrinking from FADE_FROM to nothing at FAR_RADIUS.
const FAR_BLADES: int = 5
const FAR_CLUMPS: int = 4200
const FAR_RADIUS: float = 26.0
const FADE_FROM: float = 15.0
const HEIGHT_MIN: float = 0.16
const HEIGHT_MAX: float = 0.38
const WIDTH: float = 0.026
## How wide a clump's roots spread (m).
const SPREAD: float = 0.12
## No clump within CLEAR metres of a spot in `clear`, none closer than EARTH_GAP to the bare earth,
## and they thin out (and shrink) over the EARTH_SOFT metres past that.
const CLEAR: float = 0.45
const EARTH_GAP: float = 0.05
const EARTH_SOFT: float = 0.8

## Each clump's root sits this far into the land, so no blade floats where the land curves.
const ROOT_SINK: float = 0.02


## A Node3D named "Grass" holding the two fields ("Near" and "Far", each a MultiMeshInstance3D).
static func plant(seed_value: int, clear: Array[Vector2]) -> Node3D:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var near_mesh: ArrayMesh = clump_mesh(rng, NEAR_BLADES, true)
	var far_mesh: ArrayMesh = clump_mesh(rng, FAR_BLADES, false)
	var near: Dictionary = _lay_out(rng, clear, NEAR_CLUMPS, 0.0, NEAR_RADIUS)
	var far: Dictionary = _lay_out(rng, clear, FAR_CLUMPS, NEAR_RADIUS - 0.5, FAR_RADIUS)
	var material := ShaderMaterial.new()
	material.shader = load(SHADER) as Shader
	var grass := Node3D.new()
	grass.name = "Grass"
	grass.add_child(_field("Near", near_mesh, near, material))
	grass.add_child(_field("Far", far_mesh, far, material))
	return grass


## Where plant(seed_value, clear) puts each clump, near then far. The same seed gives the same
## field; tests read it here because the headless renderer keeps no MultiMesh transforms.
static func spots_of(seed_value: int, clear: Array[Vector2]) -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	clump_mesh(rng, NEAR_BLADES, true)  # plant() draws the clumps' shapes from the same stream first
	clump_mesh(rng, FAR_BLADES, false)
	var spots: Array[Transform3D] = _lay_out(rng, clear, NEAR_CLUMPS, 0.0, NEAR_RADIUS).spots
	spots.append_array(_lay_out(rng, clear, FAR_CLUMPS, NEAR_RADIUS - 0.5, FAR_RADIUS).spots)
	return spots


static func _field(field_name: String, mesh: ArrayMesh, field: Dictionary, material: ShaderMaterial) -> MultiMeshInstance3D:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_custom_data = true
	multimesh.mesh = mesh
	var spots: Array[Transform3D] = field.spots
	var custom: Array[Color] = field.custom
	multimesh.instance_count = spots.size()
	for i: int in spots.size():
		multimesh.set_instance_transform(i, spots[i])
		multimesh.set_instance_custom_data(i, custom[i])
	var node := MultiMeshInstance3D.new()
	node.name = field_name
	node.multimesh = multimesh
	node.material_override = material
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# The blades sway in the wind (their roots are placed on the land here, not in the shader): give
	# culling room for the sway.
	node.extra_cull_margin = 2.0
	return node


## {spots: Array[Transform3D], custom: Array[Color]}: `count` clumps spread evenly between radii
## `inner` and `outer`, kept off `clear` and the earth, thinning and shrinking near the earth and
## towards FAR_RADIUS.
static func _lay_out(rng: RandomNumberGenerator, clear: Array[Vector2], count: int, inner: float, outer: float) -> Dictionary:
	var spots: Array[Transform3D] = []
	var custom: Array[Color] = []
	while spots.size() < count:
		var r: float = sqrt(lerpf(inner * inner, outer * outer, rng.randf()))
		var a: float = rng.randf() * TAU
		var at := Vector2(cos(a), sin(a)) * r
		var keep: float = rng.randf()
		var reach: float = LookLand.bare_reach(at)
		var near_earth: float = smoothstep(EARTH_GAP, EARTH_GAP + EARTH_SOFT, reach)
		if reach < EARTH_GAP or keep > 0.25 + 0.75 * near_earth or _too_close(at, clear):
			continue
		var size: float = rng.randf_range(0.8, 1.2) * lerpf(0.55, 1.0, near_earth)
		size *= 1.0 - smoothstep(FADE_FROM, FAR_RADIUS, r) * 0.92
		var basis := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * size)
		spots.append(Transform3D(basis, Vector3(at.x, LookGround.surface_height(at) - ROOT_SINK, at.y)))
		custom.append(Color(clampf(rng.randf() * 1.6 - 0.6, 0.0, 1.0), rng.randf(), 0.0, LookLand.field_tint(at)))
	return {"spots": spots, "custom": custom}


static func _too_close(at: Vector2, clear: Array[Vector2]) -> bool:
	for spot: Vector2 in clear:
		if at.distance_to(spot) < CLEAR:
			return true
	return false


## One clump: `blades` thin blades rooted round its middle, leaning out and arcing more towards the
## tip. A full blade is a narrowing quad and a pointed tip (3 triangles); a light one (far) is a
## single pointed triangle. UV.y is the share of the way up the blade (the shader bends and colours by it).
static func clump_mesh(rng: RandomNumberGenerator, blades: int, full: bool) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var heights: Array[float] = [0.0, 0.5, 1.0]
	if not full:
		heights = [0.0, 1.0]
	for b: int in blades:
		var turn: float = TAU * (b + rng.randf() * 0.8) / blades
		var out := Vector3(cos(turn), 0.0, sin(turn))
		# Each blade faces a little off the line out from the middle, so the clump is not a star.
		var face_turn: float = turn + rng.randf_range(-0.7, 0.7)
		var across := Vector3(-sin(face_turn), 0.0, cos(face_turn))
		var height: float = rng.randf_range(HEIGHT_MIN, HEIGHT_MAX) * (1.0 if full else 1.15)
		var lean: float = rng.randf_range(0.15, 0.6)
		var root := out * (SPREAD * sqrt(rng.randf()))
		var width: float = WIDTH * rng.randf_range(0.75, 1.15) * (1.0 if full else 1.6)
		var rows: Array[PackedVector3Array] = []
		for t: float in heights:
			var centre: Vector3 = root + out * (lean * height * t * t) + Vector3.UP * (height * t * (1.0 - 0.25 * lean * t))
			var half: float = width * 0.5 * (1.0 - t) * (1.0 + 0.3 * t)
			rows.append(PackedVector3Array([centre - across * half, centre + across * half]))
		for s: int in heights.size() - 1:
			var t0: float = heights[s]
			var t1: float = heights[s + 1]
			var corners: Array = []
			if s < heights.size() - 2:
				corners = [[rows[s][0], 0.0, t0], [rows[s][1], 1.0, t0], [rows[s + 1][1], 1.0, t1],
					[rows[s][0], 0.0, t0], [rows[s + 1][1], 1.0, t1], [rows[s + 1][0], 0.0, t1]]
			else:
				var tip: Vector3 = (rows[s + 1][0] + rows[s + 1][1]) * 0.5
				corners = [[rows[s][0], 0.0, t0], [rows[s][1], 1.0, t0], [tip, 0.5, t1]]
			for corner: Array in corners:
				st.set_normal(out)
				st.set_uv(Vector2(corner[1], corner[2]))
				st.add_vertex(corner[0])
	# Blades share their corners between triangles: far fewer points for the shader to move.
	st.index()
	return st.commit()
