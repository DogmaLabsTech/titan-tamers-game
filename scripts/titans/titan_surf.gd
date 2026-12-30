class_name TitanSurf
extends MeshInstance3D
## The wave Tsunamaw stands in, as water that moves by itself. Its model has the wave as one stiff ring that tipped
## with the body like a plate; this takes that ring's place on every Tsunamaw (TitanModel) and is drawn by
## look_surf.gdshaderinc: crests run round it, lanes and rings of foam run down and out, the outer water hangs behind the titan and
## catches up, the lip sloshes, a whirl drags it round, a leap pulls it up into a column with its foot on the ground.
## Here only a few numbers are worked out each frame, from how the body moves: where it stood a moment ago, two waves
## that swing like springs, how stirred the water is. Nothing has to tell it: every move, old or new, stirs it.

const NODE: String = "Surf"
## The titans that stand in a wave, and what their model calls its materials (sheet, foam).
const TITANS: Array[String] = ["tsunamaw"]
const PARTS: Array[String] = ["M_Splash", "M_Foam"]
## What its own material is called (LookToon gives that one the shader it moves by).
const PAINT: String = "M_Surf"
## The mesh: columns round the ring, lines up the wave (look_surf.gdshaderinc: SURF_LINES), lumps of foam, drops.
const COLUMNS: int = 108
const LINES: int = 24
const LUMPS: int = 22
const DROPS: int = 28
enum { SHEET, LUMP, DROP }
## How long ago the shader hears where the titan stood (s), and how far back that may be (its own metres).
const AGO: Array[float] = [0.10, 0.20, 0.32]
const FURTHEST: float = 1.9
## Further than this in one frame (m) it was put somewhere else: the water is there at once.
const PUT: float = 2.5
## The body's foot, that the water stands round (the model's own metres).
const FOOT := Vector3(0.0, 0.12, 0.0)
## How high the column under a leap may stand (its own metres); over that its foot leaves the ground.
const HIGHEST: float = 1.15
## The lip's two waves: how fast each swings (radians a second), how soon it dies down, how hard a push swings it and how high at most (m).
const SWING: Vector2 = Vector2(8.0, 12.0)
const CALMS: Vector2 = Vector2(2.6, 3.6)
const PUSHED: Vector2 = Vector2(0.55, 0.22)
const MOST: Vector2 = Vector2(0.38, 0.16)
## How fast the lip and the outer water follow the body round (a share a second), and how far (radians) the outer water may be behind the lip.
const DRAGS: Vector2 = Vector2(16.0, 6.5)
const WOUND: float = 1.5
## How fast stirred water calms (a share a second).
const RESTS: float = 1.7
## A landing from over this high (m) splashes.
const SPLASHES: float = 0.12

static var _water: ArrayMesh
static var _bodies: Dictionary[String, ArrayMesh] = {}

var bones: Skeleton3D
var model: Node3D
## Where the foot was (world), the newest last, and when (this node's own clock, s).
var _path: PackedVector3Array = []
var _when: PackedFloat32Array = []
var _clock: float = 0.0
var _since: float = 0.0
var _speed := Vector3.ZERO
var _torso := Vector3.ZERO
var _torso_speed := Vector3.ZERO
var _chest: int = -1
var _once := Vector2.ZERO
var _once_speed := Vector2.ZERO
var _twice := Vector2.ZERO
var _twice_speed := Vector2.ZERO
var _yaw: float = 0.0
var _yaw_lip: float = 0.0
var _yaw_out: float = 0.0
var _lean := Vector2.ZERO
var _splash: float = 0.0
var _splash_age: float = 9.0
## How stirred the water is (0 still to 1), and how high (its own metres) the titan is over the ground.
var stir: float = 0.0
var lift: float = 0.0


static func is_surf(material: Material) -> bool:
	return material.resource_name == PAINT


## Gives `id`'s model (just loaded, under `of`) its moving wave in place of the stiff one. Null for a titan without one.
static func put_on(of: Node3D, id: String, loaded: Node3D, bones: Skeleton3D) -> TitanSurf:
	if not id in TITANS or bones == null:
		return null
	var paint: Material = null
	for node: Node in loaded.find_children("*", "MeshInstance3D", true, false):
		var body := node as MeshInstance3D
		var whole := body.mesh as ArrayMesh
		if whole == null:
			continue
		for s: int in whole.get_surface_count():
			var part: Material = whole.surface_get_material(s)
			if part != null and part.resource_name == PARTS[0]:
				paint = part
		if paint == null:
			continue
		if not _bodies.has(id):
			_bodies[id] = _without_wave(whole)
		body.mesh = _bodies[id]
		break
	if paint == null:
		return null
	get_ready()
	if _water.surface_get_material(0) == null:
		var own := paint.duplicate() as Material
		own.resource_name = PAINT
		_water.surface_set_material(0, own)
	var surf := TitanSurf.new()
	surf.name = NODE
	surf.mesh = _water
	surf.model = of
	surf.bones = bones
	surf._chest = bones.find_bone("chest")
	# It reaches further than its points lie: it trails, leaps and splashes.
	surf.custom_aabb = AABB(Vector3(-4.2, -0.2, -4.2), Vector3(8.4, 3.4, 8.4))
	loaded.add_child(surf)
	bones.skeleton_updated.connect(surf._flow)
	return surf


## Makes the water's mesh ahead (LookToon.apply does it at its first call, behind the loading screen), not when the first Tsunamaw comes near.
static func get_ready() -> void:
	if _water == null:
		_water = _make_mesh()


## The wave `of` (a TitanModel or a figure) stands in, or null.
static func of(node: Node) -> TitanSurf:
	return node.find_child(NODE, true, false) as TitanSurf if node != null else null


static func _without_wave(whole: ArrayMesh) -> ArrayMesh:
	var body := whole.duplicate() as ArrayMesh
	body.shadow_mesh = null
	for s: int in range(body.get_surface_count() - 1, -1, -1):
		var part: Material = body.surface_get_material(s)
		if part != null and part.resource_name in PARTS:
			body.surface_remove(s)
	return body


func _process(delta: float) -> void:
	_since += delta


## A splash runs out over the water (`strength` 0 to 1).
func splash(strength: float) -> void:
	if strength > _splash * exp(-3.2 * _splash_age):
		_splash = clampf(strength, 0.0, 1.0)
		_splash_age = 0.0
	stir = maxf(stir, minf(strength, 1.0))


## After every step of the body's bones, when all that moves the titan this frame has moved it.
func _flow() -> void:
	if not is_inside_tree() or not is_visible_in_tree():
		_path.clear()
		return
	var size: float = pow(absf(model.global_basis.determinant()), 1.0 / 3.0)
	if size < 0.001:
		_path.clear()
		return
	var body: Transform3D = bones.global_transform
	var foot: Vector3 = body * FOOT
	var figure: Node = model.get_parent()
	var ground: float = model.global_position.y
	if figure is Node3D and &"ground_y" in figure:
		ground = figure.get(&"ground_y")
		if is_nan(ground):
			ground = (figure as Node3D).global_position.y
	var high: float = maxf((foot.y - ground) / size - FOOT.y, 0.0)
	ground += maxf(high - HIGHEST, 0.0) * size
	high = minf(high, HIGHEST)
	var yaw: float = atan2(body.basis.z.x, body.basis.z.z)
	var torso: Vector3 = (bones.global_transform * bones.get_bone_global_pose(_chest).origin - foot) / size if _chest >= 0 else Vector3.ZERO
	var now := Vector3(foot.x / size, high, foot.z / size)
	if _path.is_empty() or (now - _path[-1]).length() * size > PUT:
		_still(now, yaw, torso)
	elif _since > 0.0:
		_step(minf(_since, 0.1), now, yaw, torso, body.basis.y.normalized())
	lift = high
	_since = 0.0
	global_transform = Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3(foot.x, ground, foot.z))
	var was: Array[Vector3] = []
	for ago: float in AGO:
		was.append(_where(ago, now))
	set_instance_shader_parameter(&"surf_was_1", Vector4(was[0].x, was[0].y, was[0].z, _yaw_lip))
	set_instance_shader_parameter(&"surf_was_2", Vector4(was[1].x, was[1].y, was[1].z, _yaw_out))
	set_instance_shader_parameter(&"surf_was_3", Vector4(was[2].x, was[2].y, was[2].z, _splash_age))
	set_instance_shader_parameter(&"surf_slosh", Vector4(_once.x, _once.y, _twice.x, _twice.y))
	set_instance_shader_parameter(&"surf_body", Vector4(_lean.x, _lean.y, high, stir))
	set_instance_shader_parameter(&"surf_splash", _splash)


## Calm water round a titan that has just come to stand here.
func _still(now: Vector3, yaw: float, torso: Vector3) -> void:
	_path = [now]
	_when = [_clock]
	_speed = Vector3.ZERO
	_torso = torso
	_torso_speed = Vector3.ZERO
	_once = Vector2.ZERO
	_once_speed = Vector2.ZERO
	_twice = Vector2.ZERO
	_twice_speed = Vector2.ZERO
	_yaw = yaw
	_yaw_lip = yaw
	_yaw_out = yaw
	_lean = Vector2.ZERO
	_splash = 0.0
	_splash_age = 9.0
	stir = 0.0
	lift = now.y


func _step(delta: float, now: Vector3, yaw: float, torso: Vector3, up: Vector3) -> void:
	_clock += delta
	var speed: Vector3 = (now - _path[-1]) / delta
	var torso_speed: Vector3 = _torso_speed.lerp((torso - _torso) / delta, 1.0 - exp(-30.0 * delta))
	# What pushes the water: the body starting and stopping, and its back and belly heaving in it.
	var push: Vector3 = (speed - _speed) + (torso_speed - _torso_speed) * 0.6
	_speed = speed
	_torso = torso
	_torso_speed = torso_speed
	_path.append(now)
	_when.append(_clock)
	while _when.size() > 2 and _when[1] < _clock - AGO[-1]:
		_path.remove_at(0)
		_when.remove_at(0)
	# Round with the body, the outer water last.
	var turned: float = angle_difference(_yaw, yaw)
	_yaw += turned
	_yaw_lip = lerpf(_yaw_lip, _yaw, 1.0 - exp(-DRAGS.x * delta))
	_yaw_out = clampf(lerpf(_yaw_out, _yaw_lip, 1.0 - exp(-DRAGS.y * delta)), _yaw_lip - WOUND, _yaw_lip + WOUND)
	if absf(_yaw) > 40.0:  # it never winds up: whole turns off all three
		var whole: float = snappedf(_yaw, TAU)
		_yaw -= whole
		_yaw_lip -= whole
		_yaw_out -= whole
	# The lip's two waves, pushed the other way than the body goes.
	var shove := Vector2(push.x, push.z)
	_once_speed -= shove * PUSHED.x
	var hard: float = shove.length()
	if hard > 0.01:
		var way: float = atan2(shove.x, shove.y) * 2.0
		_twice_speed += Vector2(sin(way), cos(way)) * hard * PUSHED.y
	_once_speed += (-_once * SWING.x * SWING.x - _once_speed * CALMS.x) * delta
	_twice_speed += (-_twice * SWING.y * SWING.y - _twice_speed * CALMS.y) * delta
	_once = (_once + _once_speed * delta).limit_length(MOST.x)
	_twice = (_twice + _twice_speed * delta).limit_length(MOST.y)
	_once_speed = _once_speed.limit_length(MOST.x * SWING.x * 1.2)
	_twice_speed = _twice_speed.limit_length(MOST.y * SWING.y * 1.2)
	var leans := Vector2(up.x, up.z) / maxf(up.y, 0.3)
	_lean = _lean.lerp(-leans.limit_length(0.8), 1.0 - exp(-22.0 * delta))
	# How stirred it is: at once, and slowly calm again.
	var stirs: float = speed.length() * 0.17 + absf(turned) / delta * 0.045 + torso_speed.length() * 0.22
	stir = maxf(stir * exp(-RESTS * delta), lerpf(stir, clampf(stirs, 0.0, 1.0), 1.0 - exp(-18.0 * delta)))
	_splash_age = minf(_splash_age + delta, 9.0)
	var before: float = _path[-2].y if _path.size() > 1 else now.y
	if before > 0.03 and now.y <= 0.03 and _highest() > SPLASHES:
		splash(clampf(0.35 + _highest(), 0.0, 1.0))


## The highest it was over the ground in the last moment.
func _highest() -> float:
	var most: float = 0.0
	for at: Vector3 in _path:
		most = maxf(most, at.y)
	return most


## Where the foot was `ago` seconds ago, from where it is now.
func _where(ago: float, now: Vector3) -> Vector3:
	var at: float = _clock - ago
	var k: int = _when.size() - 1
	while k > 0 and _when[k - 1] > at:
		k -= 1
	var was: Vector3 = _path[k]
	if k > 0:
		was = _path[k - 1].lerp(was, clampf((at - _when[k - 1]) / maxf(_when[k] - _when[k - 1], 0.0001), 0.0, 1.0))
	return (was - now).limit_length(FURTHEST)


# --- the mesh -----------------------------------------------------------------------------------

## Column, line and kind of every point (look_surf.gdshaderinc says where it goes). It lies as the calm wave, painted, so that
## it measures as the titan stood before and shows even without that shader.
static func _make_mesh() -> ArrayMesh:
	var points := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var owns := PackedVector2Array()
	var kinds := PackedFloat32Array()
	var tones := PackedColorArray()
	var index := PackedInt32Array()
	var add: Callable = func(at: Vector3, normal: Vector3, uv: Vector2, own: float, way: Vector3, kind: int, tone: Color) -> void:
		points.append(at)
		normals.append(normal)
		uvs.append(uv)
		owns.append(Vector2(own, 0.0))
		kinds.append_array([way.x, way.y, way.z, float(kind)])
		tones.append(tone)
	var calm: Array[PackedVector3Array] = []
	for i: int in COLUMNS:
		calm.append(_calm(TAU * i / COLUMNS))
	for i: int in COLUMNS + 1:
		var here: PackedVector3Array = calm[i % COLUMNS]
		var next: PackedVector3Array = calm[(i + 1) % COLUMNS]
		var last: PackedVector3Array = calm[(i - 1) % COLUMNS]
		for line: int in LINES + 1:
			var normal: Vector3 = (next[line] - last[line]).cross(here[mini(line + 1, LINES)] - here[maxi(line - 1, 0)]).normalized()
			add.call(here[line], normal, Vector2(float(i) / COLUMNS, float(line) / LINES), 0.0, Vector3.ZERO, SHEET,
				Color(0.74, 0.98, 0.96) if line in [1, 2, 17, 18, 19, 20] else Color(0.002, 0.178, 0.242))
			if i < COLUMNS and line < LINES:
				var k: int = i * (LINES + 1) + line
				index.append_array([k, k + 1, k + LINES + 1, k + LINES + 1, k + 1, k + LINES + 2])
	for n: int in LUMPS + DROPS:
		var lump: bool = n < LUMPS
		var a: float = TAU * (n + 0.35 * sin(n * 5.1)) / LUMPS
		var own: float = fposmod(n * 0.618, 1.0) if lump else (n - LUMPS + 0.5) / DROPS
		var edge: PackedVector3Array = calm[roundi(a / TAU * COLUMNS) % COLUMNS]
		var middle: Vector3 = edge[18].lerp(edge[19], 0.4)
		var rings: int = 5 if lump else 4
		var sides: int = 8 if lump else 6
		var first: int = points.size()
		for ring: int in rings + 1:
			for s: int in sides + 1:
				var down: float = PI * ring / rings
				var way := Vector3(sin(down) * sin(TAU * s / sides), cos(down), sin(down) * cos(TAU * s / sides))
				add.call(middle + way * (0.07 if lump else 0.0), way, Vector2(a / TAU, 18.0 / LINES), own, way, LUMP if lump else DROP, Color(0.74, 0.98, 0.96))
				if ring < rings and s < sides:
					var k: int = first + ring * (sides + 1) + s
					if ring > 0:
						index.append_array([k, k + 1, k + sides + 1])
					if ring < rings - 1:
						index.append_array([k + 1, k + sides + 2, k + sides + 1])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = points
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_TEX_UV2] = owns
	arrays[Mesh.ARRAY_COLOR] = tones
	arrays[Mesh.ARRAY_CUSTOM0] = kinds
	arrays[Mesh.ARRAY_INDEX] = index
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return made


## The calm wave, as build_tsunamaw.py's wave() has it: the points at `a` round the ring, line by line.
static func _calm(a: float) -> PackedVector3Array:
	var crest: float = 0.5 + 0.29 * cos(4.0 * a - 0.46) + 0.21 * sin(7.0 * a + 0.78)
	var foam: float = 0.5 + 0.3 * sin(13.0 * a) + 0.2 * sin(19.0 * a + 1.5)
	var h: float = 0.505 + 0.309 * crest + 0.045 * cos(a)
	var lip: float = 0.954 + 0.191 * crest
	var curl: float = 0.066 + 0.128 * foam
	var side: float = pow(absf(sin(a)), 5.0)
	var back: float = maxf(0.0, -cos(a))
	var r: float = 1.34 + 0.58 * side + 0.871 * pow(back, 4.0) + 0.118 * cos(5.0 * a + 0.8) + 0.071 * sin(9.0 * a)
	r -= 0.65 * maxf(0.0, r - 1.25) * smoothstep(0.22, 0.80, -cos(a + 0.226))
	var rise: float = 0.46 * side * (0.62 - 0.38 * cos(6.0 * a - 0.4)) + 0.23 * pow(back, 6.0)
	var at: Array[Vector2] = [Vector2(r - 0.13, 0.0), Vector2(r, 0.05 + rise), Vector2(r - 0.06, 0.10 + 0.91 * rise)]
	for k: int in 10:  # the flat water, in to the foot of the wall
		at.append(Vector2(r - 0.15, 0.09 + 0.60 * rise).lerp(Vector2(1.049, 0.158), k / 9.0))
	at.append_array([Vector2(0.961, h * 0.405), Vector2(0.937, h * 0.61), Vector2(lip - 0.046, h - 0.117), Vector2(lip + 0.033, h - 0.114),
		Vector2(lip + curl * 0.78, h - 0.12 - 0.048 * foam), Vector2(lip + curl, h - 0.063), Vector2(lip + curl * 0.77, h + 0.028 * foam),
		Vector2(lip + 0.02, h + 0.052 * foam), Vector2(lip - 0.056, h - 0.034), Vector2(lip - 0.111, h - 0.109),
		Vector2(0.72, h * 0.44), Vector2(0.42, 0.15)])
	var out := PackedVector3Array()
	for one: Vector2 in at:
		out.append(Vector3(sin(a) * one.x, one.y, cos(a) * one.x - 0.12))
	return out
