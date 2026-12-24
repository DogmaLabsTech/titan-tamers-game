class_name LookGround
extends RefCounted
## The look test's ground (docs/art-style.md, "Grass and ground"): a flat disc of rings, fine near
## the middle (where the grass stands and the land rolls gently) and coarser far out (the distant
## hills), lifted into the land (LookLand.height, worked out once here) and painted by
## look_ground.gdshader. One draw call.

const SHADER: String = "res://assets/titans/look/look_ground.gdshader"
## Out to RADIUS metres; SEGMENTS points round each ring; rings STEP metres apart near the middle,
## then each GROWTH times further out than the one before (never closer together than the near step,
## so about 22 m apart at the rim).
const RADIUS: float = 320.0
const SEGMENTS: int = 112
const STEP: float = 0.35
const GROWTH: float = 1.07


## The ring radii from the middle out (the first is 0, the middle point).
static func ring_radii() -> PackedFloat32Array:
	var radii := PackedFloat32Array([0.0])
	while radii[-1] < RADIUS:
		radii.append(minf(RADIUS, radii[-1] + maxf(STEP, radii[-1] * (GROWTH - 1.0))))
	return radii


static var _radii: PackedFloat32Array


## The drawn ground's height at p (world x, z): the land's height where the mesh has a point, and a
## straight line between them (the triangle p lies on), so a grass root put here sits on the ground
## you see, even where far points are metres apart over a curving roll.
static func surface_height(p: Vector2) -> float:
	if _radii.is_empty():
		_radii = ring_radii()
	var r: float = p.length()
	var i: int = clampi(_radii.bsearch(r, false) - 1, 0, _radii.size() - 2)
	var step: float = TAU / SEGMENTS
	var k: int = floori(fposmod(atan2(p.y, p.x), TAU) / step) % SEGMENTS
	var k1: int = (k + 1) % SEGMENTS
	var a: Vector3 = _corner(i, k)
	var b: Vector3 = _corner(i + 1, k)
	var c: Vector3 = _corner(i + 1, k1)
	if i == 0:
		return _on_triangle(p, a, b, c)
	var d: Vector3 = _corner(i, k1)
	# The same two triangles make() draws for this patch: (inner k, outer k1, inner k1) and
	# (inner k, outer k, outer k1).
	var first: Vector3 = _weights(p, a, c, d)
	if first.x >= -1e-4 and first.y >= -1e-4 and first.z >= -1e-4:
		return first.x * a.y + first.y * c.y + first.z * d.y
	return _on_triangle(p, a, b, c)


## A mesh point: ring i (0 is the middle), point k round it.
static func _corner(i: int, k: int) -> Vector3:
	if i == 0:
		return Vector3(0.0, LookLand.height(Vector2.ZERO), 0.0)
	var angle: float = TAU * k / SEGMENTS
	var at := Vector2(cos(angle), sin(angle)) * _radii[i]
	return Vector3(at.x, LookLand.height(at), at.y)


static func _on_triangle(p: Vector2, a: Vector3, b: Vector3, c: Vector3) -> float:
	var w: Vector3 = _weights(p, a, b, c)
	return w.x * a.y + w.y * b.y + w.z * c.y


## p's barycentric weights in the triangle a, b, c (seen from above).
static func _weights(p: Vector2, a: Vector3, b: Vector3, c: Vector3) -> Vector3:
	var v0 := Vector2(b.x - a.x, b.z - a.z)
	var v1 := Vector2(c.x - a.x, c.z - a.z)
	var v2 := Vector2(p.x - a.x, p.y - a.z)
	var den: float = v0.x * v1.y - v1.x * v0.y
	var wb: float = (v2.x * v1.y - v1.x * v2.y) / den
	var wc: float = (v0.x * v2.y - v2.x * v0.y) / den
	return Vector3(1.0 - wb - wc, wb, wc)


## A MeshInstance3D named "Ground": the disc with the ground shader.
static func make() -> MeshInstance3D:
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, LandCache.get_or_make(["ground"], _arrays))
	var material := ShaderMaterial.new()
	material.shader = load(SHADER) as Shader
	mesh.surface_set_material(0, LookLand.paint_shape(LookLand.paint(material)))
	var ground := MeshInstance3D.new()
	ground.name = "Ground"
	ground.mesh = mesh
	ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return ground


## The disc's points, normals and triangles, as ArrayMesh takes them.
static func _arrays() -> Array:
	var radii: PackedFloat32Array = ring_radii()
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var indices := PackedInt32Array()
	points.append(Vector3(0.0, LookLand.height(Vector2.ZERO), 0.0))
	normals.append(LookLand.normal(Vector2.ZERO))
	for i: int in range(1, radii.size()):
		for k: int in SEGMENTS:
			var a: float = TAU * k / SEGMENTS
			var at := Vector2(cos(a), sin(a)) * radii[i]
			points.append(Vector3(at.x, LookLand.height(at), at.y))
			# Far out the points are metres apart: read the slope over a matching width.
			normals.append(LookLand.normal(at, maxf(0.3, radii[i] * 0.03)))
	for k: int in SEGMENTS:
		indices.append_array([0, 1 + k, 1 + (k + 1) % SEGMENTS])
	for i: int in range(1, radii.size() - 1):
		var inner: int = 1 + (i - 1) * SEGMENTS
		var outer: int = inner + SEGMENTS
		for k: int in SEGMENTS:
			var k1: int = (k + 1) % SEGMENTS
			indices.append_array([inner + k, outer + k1, inner + k1, inner + k, outer + k, outer + k1])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	return arrays
