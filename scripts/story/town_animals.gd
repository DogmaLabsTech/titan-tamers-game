class_name TownAnimals
extends Node3D
## The other towns' small animals. Like HearthLife they only move for the eye, one row per kind.
## Spots are from the place's middle, on the things already there. The models face +x.

# Two pairs of posts on the millrace rail, and two clear stretches of the gorge river's sandy bank.
const POSTS := [Vector3(-13.55, 1.115, 9.4), Vector3(-13.55, 1.115, 11.467)]
const LAND := [Vector3(-13.55, 1.115, 3.767), Vector3(-13.55, 1.115, 5.783)]
const BANK := [Vector3(-9.46, 0.044, -25.25), Vector3(-9.9, 0.044, -23.79)]
# Cinder Hollow's clock tower has a round limestone seat. The lamps stand in pairs up Main Street.
const LEDGE := Vector3(2.87, 0.52, -3.51)
const LAMPS := [Vector3(-2, 3.23, 6), Vector3(2, 3.23, 6), Vector3(-2, 3.23, -7), Vector3(2, 3.23, -7)]
# The cap of Galecrest's east wall, and Starfall's hives and picnic lawn.
const WALL := [Vector3(16, 1.08, 10.72), Vector3(16, 1.08, 11.78)]
const HIVES := Vector3(-5.9, 1.22, 14.9)
const LAWN := Vector3(11.3, 0, 11.85)
const FLIGHT: float = 1.65
const SHY: float = 2.25
const BACK: float = 5.0

var _tamer: Tamer
var _day: DayCycle
var _time: float = 0.0
var _gulls: MultiMeshInstance3D
var _rest: Mesh
var _glide: Mesh
## Time along the flight, from 0 (home) to FLIGHT (landed) and back.
var _flight: float = 0.0
var _away: bool = false
var _leaves: MultiMeshInstance3D
var _drift: float = 0.0
var _insects: MultiMeshInstance3D
var _kind: String
var _moths: bool = false
var _feet: MultiMeshInstance3D
## Each animal's resting spot, the spot it runs to, and the share of the way it has gone.
var _homes: Array[Vector3] = []
var _ends: Array[Vector3] = []
var _along: Array[float] = []
var _turns: Array[float] = []
var _poses: Array[Transform3D] = []


static func make(area: PlaceArea) -> TownAnimals:
	# A plain map has no posts, lamps, walls or hives.
	if area.landmarks == null or not area.id in ["shellport", "cinder-hollow", "galecrest", "starfall-summit"]:
		return null
	var life := TownAnimals.new()
	life.name = "TownAnimals"
	life.position = PlaceMaps.origin(area.id)
	life._tamer = area.tamer
	life._build(area.id)
	return life


func _build(place: String) -> void:
	match place:
		"shellport":
			_gulls = _row("Gulls", "gull", POSTS.size())
			_rest = _gulls.multimesh.mesh
			_glide = PropRows.prop_mesh("gull-glide")
			_on_foot("Crabs", "crab", BANK, Vector3(0.0, 0, -0.64))
		"cinder-hollow":
			_moths = true
			_insects = _row("Moths", "butterfly", LAMPS.size() * 2)
			_on_foot("Lizard", "lizard", [LEDGE], Vector3(-1.65, -0.5, 0.3))
		"galecrest":
			_leaves = _row("Leaves", "wind-leaf", 12)
			_on_foot("HillBirds", "hill-bird", WALL, Vector3(0, 0, 1.58))
		"starfall-summit":
			_insects = _row("Bees", "bee", 5)
			_on_foot("Hare", "snow-hare", [LAWN], Vector3(2.5, 0, -1.63))


func _row(called: String, model: String, count: int) -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = PropRows.prop_mesh(model)
	multi.instance_count = count
	var row := MultiMeshInstance3D.new()
	row.name = called
	row.multimesh = multi
	row.material_override = PropRows.toon_material()
	row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(row)
	return row


func _on_foot(called: String, model: String, homes: Array, way: Vector3) -> void:
	_kind = model
	_feet = _row(called, model, homes.size())
	for home: Vector3 in homes:
		_homes.append(home)
		# The crabs run apart on the two little strips of dry gravel.
		if model == "crab" and _homes.size() == 2:
			way = -way
		_ends.append(home + way)
		_along.append(0.0)
		_turns.append(atan2(-way.z, way.x))
		_poses.append(Transform3D.IDENTITY)


func _ready() -> void:
	if _tamer != null and _tamer.get_parent() != null:
		_day = _tamer.get_parent().get_node_or_null("DayCycle") as DayCycle
	add_to_group(SoftPatches.ROWS)
	_process(0.0)


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	_time += delta
	var near: Vector3 = _tamer.drawn_position() - position if _tamer != null else Vector3.INF
	var night: bool = _day != null and _day.night() >= 0.3
	var wet: bool = _day != null and _day.weather != null and _day.weather.falls > 0.1
	_feet.visible = _kind == "snow-hare" or (not night and not wet)
	if _feet.visible:
		for i: int in _homes.size():
			_move_feet(i, near, delta)
	if _gulls != null:
		_gulls.visible = _feet.visible
		if _gulls.visible:
			_fly(near, delta)
	if _insects != null:
		_insects.visible = night == _moths and not wet
		if _insects.visible:
			_flutter()
	if _leaves != null:
		_blow(delta)


## The gulls leave together, bank out over the water and settle on the next posts.
func _fly(near: Vector3, delta: float) -> void:
	var home: float = minf(near.distance_to(POSTS[0]), near.distance_to(POSTS[1]))
	var away: float = minf(near.distance_to(LAND[0]), near.distance_to(LAND[1]))
	if _flight == 0.0 and home < 2.9 and home < away:
		_away = true
	elif _flight == FLIGHT and ((away < 2.9 and home > away) or minf(home, away) > BACK):
		_away = false
	_flight = move_toward(_flight, FLIGHT if _away else 0.0, delta)
	var u: float = _flight / FLIGHT
	var lift: float = sin(PI * u) if 0.0 < u and u < 1.0 else 0.0
	var wings: float = smoothstep(0.0, 0.35, lift)
	var mesh: Mesh = _glide if wings > 0.0 else _rest
	if _gulls.multimesh.mesh != mesh:
		_gulls.multimesh.mesh = mesh
	for i: int in POSTS.size():
		var at: Vector3 = POSTS[i].lerp(LAND[i], smoothstep(0.0, 1.0, u))
		at += Vector3(-1.0, 1.9 + 0.35 * i, 0.0) * lift
		var yaw: float = lerp_angle(0.63 * sin(_time + i * 2.7), PI / 2.0 if _away else -PI / 2.0, wings)
		var turn := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, 0.32 * lift * cos(TAU * u))
		var spread: float = 0.43 + 0.57 * wings if wings > 0.0 else 1.0
		var scale := Vector3(1, 1, spread)
		_gulls.multimesh.set_instance_transform(i, Transform3D(turn * Basis.from_scale(scale * 0.83), at))


## Go back when both spots are clear. As with the deer, never run through the tamer.
func _move_feet(i: int, near: Vector3, delta: float) -> void:
	var home: Vector3 = _homes[i]
	var other: Vector3 = _ends[i]
	var start: Vector3 = home.lerp(other, _along[i])
	var gap: float = start.distance_to(near)
	var back: bool = near.distance_to(home) > BACK and near.distance_to(other) > BACK
	var goal: float = 0.0 if back else 1.0
	var hop: bool = _kind == "hill-bird" or _kind == "snow-hare"
	var crab: bool = _kind == "crab"
	var going: bool = _along[i] != goal and (back or gap < SHY or _along[i] > 0.0)
	if going and not back and _along[i] == 0.0:
		going = HearthLife.deer_may_run(Vector2(start.x, start.z), Vector2(other.x, other.z), Vector2(near.x, near.z))
	var way: Vector3 = other - home
	var yaw: float = atan2(-way.z, way.x)
	var lean: float = 0.0
	if going:
		var seconds: float = 0.87 if hop else 0.45
		_along[i] = move_toward(_along[i], goal, delta / seconds)
		if back:
			yaw += PI
	elif hop:
		lean = lerpf(-0.28, 0.16, 1.0 - smoothstep(SHY, 4.8, gap)) + 0.06 * sin(_time * 3.0 + i)
		yaw = PI if _kind == "hill-bird" else -2.6
	if crab:
		yaw = 0.0
		lean = 0.055 * sin(_time * (35.0 if going else 2.5) + i)
	_turns[i] = lerp_angle(_turns[i], yaw, minf(delta * 13.0, 1.0))
	var u: float = _along[i]
	var at: Vector3 = home.lerp(other, u)
	if hop:
		at.y += absf(sin(3.0 * PI * u)) * (0.3 if _kind == "hill-bird" else 0.43)
	elif not crab:
		at.y = lerpf(home.y, other.y, smoothstep(0.29, 0.56, u))
		lean = sin(_time * 27.0) * 0.06 if going else 0.04 * sin(_time * 2.0)
	var turn := Basis(Vector3.UP, _turns[i]) * Basis(Vector3.BACK, lean)
	var size: float = 0.75 if _kind == "hill-bird" or crab else 0.86
	_poses[i] = Transform3D(turn.scaled(Vector3.ONE * size), at)
	_feet.multimesh.set_instance_transform(i, _poses[i])


func lay_patches(on: SoftPatches) -> void:
	if not _feet.visible:
		return
	for i: int in _homes.size():
		var pose: Transform3D = _poses[i]
		var floor_at: Vector3 = pose.origin
		floor_at.y = _homes[i].y if _along[i] < 0.3 else _ends[i].y
		var size := Vector2(0.24, 0.4) if _kind == "hill-bird" else Vector2(0.36, 0.53)
		on.lay(position + floor_at, pose.origin.y - floor_at.y, size, atan2(pose.basis.x.x, pose.basis.x.z), false)


func _flutter() -> void:
	for i: int in _insects.multimesh.instance_count:
		_insects.multimesh.set_instance_transform(i, insect_pose(i))


func insect_pose(i: int) -> Transform3D:
	var fold: float = 0.42 + 0.58 * absf(sin(_time * 14.0 + i))
	if _moths:
		var a: float = _time * (2.0 + (i >> 1) * 0.17) + i * PI
		var at: Vector3 = LAMPS[i >> 1] + Vector3(0.91 * cos(a), 0.34 * sin(1.7 * a), 0.66 * sin(a))
		var turn := Basis(Vector3.UP, -a) * Basis(Vector3.RIGHT, 0.87 + 0.34 * sin(a * 3.0))
		return Transform3D(turn * Basis.from_scale(Vector3(fold, 1, 1) * 1.45), at)
	# Keep a little space between bees on the way to the flower tub.
	var a: float = _time * 1.55 + TAU * i / _insects.multimesh.instance_count
	var at: Vector3 = HIVES + Vector3(0.86 * cos(a) + 0.22, 0.21 * sin(1.8 * a), -1.05 - 0.94 * sin(a))
	var turn := Basis(Vector3.UP, a + PI / 2.0) * Basis(Vector3.RIGHT, 0.3 * cos(a))
	return Transform3D(turn * Basis.from_scale(Vector3(1, 1, 0.6 + 0.4 * fold)), at)


func _blow(delta: float) -> void:
	_drift += delta * lerpf(1.2, 3.3, TownWind.gust(_time))
	for i: int in _leaves.multimesh.instance_count:
		_leaves.multimesh.set_instance_transform(i, leaf_pose(i))


func leaf_pose(i: int) -> Transform3D:
	var u: float = fposmod(_drift / 10.0 + i * 0.38197, 1.0)
	var along: Vector2 = TownWind.DIRECTION * (10.0 * u)
	var at := Vector3(-4.6 + along.x, 2.45, -3.3 + 1.1 * sin(i * 4.0) + along.y)
	at.y += 0.27 * sin(_time * 2.1 + i) - 2.1 * u
	var turn := Basis(Vector3.UP, i + _time * 2.1) * Basis(Vector3.RIGHT, i + _time * 3.0)
	var size: float = 1.2 * smoothstep(0.0, 0.12, minf(u, 1.0 - u))
	return Transform3D(turn.scaled(Vector3.ONE * size), at)
