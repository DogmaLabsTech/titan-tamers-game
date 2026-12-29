class_name HearthLife
extends Node3D
## What moves in Hearthfield: the passenger train that passes behind the
## south hedge when HearthSounds blows its horn, the pigeons that peck on the brick streets and fly off
## when the tamer comes near, butterflies over the flower borders by day, flags and bunting in the wind,
## the duck family on Whisper Meadow's lake, and the park's deer, which graze, look up at the tamer and
## trot away when it comes close. All of it is looks only: nothing here blocks the tamer, is saved or can
## be fought. Each kind is one or two draws (MultiMesh; the flags one each) and casts no shadow (but the deer do).
## The scene builder adds this node under World as "HearthLife", after HearthSounds.

const TRAIN_MODEL: String = "train"
## The main line's middle (HearthScenery lays its track), how far either side of the town's middle the
## train is seen, its length and its speed (m, m/s).
const TRAIN_Z: float = HearthScenery.MAIN_LINE_Z
const TRAIN_REACH: float = 36.0
const TRAIN_LENGTH: float = 22.4
const TRAIN_SPEED: float = 7.0
## The smoke leaves the engine's stack here (from its nose).
const STACK: Vector3 = Vector3(-0.65, 3.25, 0.0)

## The pigeons: how many, the spots their flock settles on (all on brick or the trail), how near the
## tamer may come, how long a flight takes and how high it goes.
const PIGEONS: int = 9
const FLOCK_SPOTS: Array[Vector2] = [Vector2(-4.6, -1.1), Vector2(5.6, -0.9), Vector2(5.2, 11.4), Vector2(-4.4, 11.0)]
const FLOCK_REACH: float = 1.15
const SCARE: float = 2.9
const FLIGHT: float = 2.6
const FLIGHT_HEIGHT: float = 3.4
## The share of its flight a pigeon takes to turn from how it stood into the way it flies, and back.
const TURN_SHARE: float = 0.14

## The butterflies' flower borders (x, z), one butterfly each, by day only.
const BUTTERFLIES: Array[Vector2] = [Vector2(-9.9, 8.7), Vector2(-10.2, -5.1), Vector2(6.6, 8.4), Vector2(10.6, 8.4),
	Vector2(6.2, -8.8), Vector2(11.3, -8.8), Vector2(-6.7, 2.3), Vector2(7.6, 13.4)]
const BUTTERFLY_COLOURS: Array[Color] = [Color(1.0, 0.62, 0.16), Color(0.45, 0.68, 1.0), Color(1.0, 0.9, 0.35), Color(1.0, 0.55, 0.75)]

## The flags: [pole's foot, pole height, flag length, height, colour, its stripe's colour, the building under
## it (under World)], on the depot's, the shop's and the clinic's roofs, each hidden while its building is
## see-through (HearthScenery.follow_fade); and the bunting's strings over the trail, as [from, to].
const FLAGS: Array[Array] = [
	[Vector3(-10.95, 4.2, 14.4), 1.9, 1.25, 0.72, Color("#2f5fa8"), Color("#f2c83a"), "Landmarks/Depot"],
	[Vector3(-8.8, 5.4, -6.05), 1.7, 1.2, 0.7, Color("#b8322c"), Color("#f4ecd4"), "Houses/House1"],
	[Vector3(8.6, 5.6, 4.55), 1.95, 1.1, 0.64, Color("#2f7a4f"), Color("#f4ecd4"), "Houses/House2"],
]
const BUNTING: Array[Array] = [[Vector3(-2.2, 2.95, -4.5), Vector3(2.2, 2.95, -10.5)]]
const BUNTING_STEP: float = 0.42
const BUNTING_SAG: float = 0.4
const BUNTING_COLOURS: Array[Color] = [Color("#c8402f"), Color("#f2c83a"), Color("#2f5fa8"), Color("#f4ecd4"), Color("#2f7a4f")]

## The lake's ducks: a mother (size 1) and her ducklings swim a circle this wide round the pond's middle,
## inside the lily pads, each this far (radians) behind the one before.
const LAKE_DUCKS: Array[float] = [1.15, 0.55, 0.55, 0.5, 0.5]
const LAKE_CIRCLE: float = 1.25
const LAKE_GAP: float = 0.42
const LAKE_SPEED: float = 0.3

## The deer: [where it grazes (x, z), where it trots to when the tamer comes close, size, a stag, the way it
## stands (degrees)]. Both spots and the straight line between them are clear of trees, props that block, the path and
## the river (tests/story/test_hearth_life.gd).
const DEER: Array[Array] = [
	[Vector2(-8.2, -24.6), Vector2(-15.2, -25.4), 1.08, true, 20.0],
	[Vector2(-11.4, -25.2), Vector2(-15.3, -29.5), 0.98, false, 200.0],
	[Vector2(-10.0, -24.0), Vector2(-14.2, -27.2), 0.62, false, 330.0],
	[Vector2(-11.2, -33.4), Vector2(-15.6, -33.0), 1.0, false, 120.0],
	[Vector2(-14.2, -49.4), Vector2(-14.6, -45.8), 0.96, false, 280.0],
]
## Where a deer's neck turns (build_hearth_props.py's DEER_NECK), from its foot at size 1, and how far
## (degrees) its head goes down to graze.
const DEER_NECK: Vector3 = Vector3(0.42, 0.98, 0.0)
const GRAZE: float = -108.0
## The tamer nearer than DEER_LOOK: the head comes up. Nearer than DEER_SHY: it trots off, but never towards
## the tamer or past it (deer_may_run): with the tamer in its way it stays and watches; once the tamer is
## DEER_BACK from both spots it wanders home.
const DEER_LOOK: float = 8.0
const DEER_SHY: float = 4.0
const DEER_BACK: float = 10.0
## The least room a running deer leaves the tamer (m).
const DEER_BERTH: float = 1.5
const DEER_TROT: float = 4.2
const DEER_WALK: float = 0.9
## Each kind's soft patch (SoftPatches; m across and along its front), a deer's at size 1.
const PIGEON_PATCH := Vector2(0.24, 0.36)
const BUTTERFLY_PATCH := Vector2(0.3, 0.3)
const DEER_PATCH := Vector2(0.85, 1.7)

var tamer: Tamer
var _scenery: HearthScenery
var _rng := RandomNumberGenerator.new()
var _time: float = 0.0

var _train: Node3D
var _train_glows: Array[BaseMaterial3D] = []
var _smoke: CPUParticles3D
## How far the engine's nose has come (m from the west end); below 0 no train is passing.
var _train_at: float = -1.0

var _pigeons: MultiMeshInstance3D
var _wings: MultiMeshInstance3D
## Each pigeon's place in the flock (x, z from its middle), the way it faces and its own beat.
var _places: Array[Vector2] = []
var _turns: Array[float] = []
## Where each is this frame (pigeon_pose).
var _birds: Array[Transform3D] = []
## Which spot the flock is on (or flies to), where it came from, and how long it has flown (below 0: landed).
var _flock: int = 0
var _flock_from: int = 0
var _flown: float = -1.0

var _butterflies: MultiMeshInstance3D
var _ducks: MultiMeshInstance3D

var _bodies: MultiMeshInstance3D
var _heads: MultiMeshInstance3D
var _stag_head: MultiMeshInstance3D
## Per deer: where it stands, the way it faces (radians), how far its head is down (0 up, 1 grazing), true while
## it is off at its other spot.
var _deer_at: Array[Vector2] = []
var _deer_turn: Array[float] = []
var _deer_down: Array[float] = []
var _deer_away: Array[bool] = []
## How high each is off the ground in its trot (m).
var _deer_hop: Array[float] = []
## The ground under each and its up, looked up again only when it has moved.
var _deer_ground: Array[Vector3] = []
var _deer_lean: Array[Vector3] = []


func _ready() -> void:
	_rng.seed = 1219
	tamer = get_parent().get_node_or_null("Tamer") as Tamer
	_scenery = get_parent().get_node_or_null("HearthScenery") as HearthScenery
	_make_train()
	_make_pigeons()
	_make_flags()
	_butterflies = _row("Butterflies", PropRows.prop_mesh("butterfly"), BUTTERFLIES.size(), true)
	for i: int in BUTTERFLIES.size():
		_butterflies.multimesh.set_instance_color(i, BUTTERFLY_COLOURS[i % BUTTERFLY_COLOURS.size()].srgb_to_linear())
	_butterflies.custom_aabb = AABB(Vector3(-14.0, 0.0, -12.0), Vector3(28.0, 3.0, 28.0))
	_ducks = _row("LakeDucks", PropRows.prop_mesh("duck"), LAKE_DUCKS.size())
	_ducks.custom_aabb = AABB(WildLayout.POND_MIDDLE - Vector3(2.0, 1.0, 2.0), Vector3(4.0, 2.0, 4.0))
	_make_deer()
	var sounds: HearthSounds = get_parent().get_node_or_null("HearthSounds") as HearthSounds
	if sounds != null:
		sounds.train_came.connect(send_train)
	_move(0.0)
	add_to_group(SoftPatches.ROWS)


## The soft patches under the animals (SoftPatches calls this every frame). Not the ducks, which swim, nor the train: its
## bed lies behind the hedge.
func lay_patches(on: SoftPatches) -> void:
	for i: int in PIGEONS:
		var bird: Transform3D = _birds[i]
		var at := Vector3(bird.origin.x, 0.0, bird.origin.z)
		on.lay(at, bird.origin.y - 0.02, PIGEON_PATCH, _front_of(bird.basis), false)
	if _butterflies.visible:
		for i: int in BUTTERFLIES.size():
			var at: Vector3 = _butterfly_at(i)
			on.lay(Vector3(at.x, 0.0, at.z), at.y, BUTTERFLY_PATCH, 0.0, false)
	for i: int in DEER.size():
		var at: Vector2 = _deer_at[i]
		if not at.is_equal_approx(Vector2(_deer_ground[i].x, _deer_ground[i].z)):
			_deer_ground[i] = Vector3(at.x, WildLayout.height(at.x, at.y), at.y)
			_deer_lean[i] = WildGround.normal_at(at.x, at.y)
		on.lay(_deer_ground[i], _deer_hop[i], DEER_PATCH * float(DEER[i][2]), _deer_turn[i] + PI / 2.0, true, _deer_lean[i])


## The way an animal's model looks along the ground (its front is +x), as a yaw.
static func _front_of(turned: Basis) -> float:
	return atan2(turned.x.x, turned.x.z)


## One MultiMesh of `count` copies of `mesh` in the props' toon shading, casting no shadow.
func _row(node_name: String, mesh: Mesh, count: int, coloured: bool = false) -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = coloured
	multi.mesh = mesh
	multi.instance_count = count
	var row := MultiMeshInstance3D.new()
	row.name = node_name
	row.multimesh = multi
	row.material_override = PropRows.toon_material()
	row.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(row)
	return row


func _process(delta: float) -> void:
	# Away in another place (Hearthfield's world hidden) nothing moves, and no train is left half way.
	if not is_visible_in_tree():
		_stop_train()
		return
	_move(delta)


func _move(delta: float) -> void:
	_time += delta
	_move_train(delta)
	_move_pigeons(delta)
	_move_butterflies()
	_move_ducks()
	_move_deer(delta)


func _tamer_at() -> Vector2:
	if tamer == null:
		return Vector2(INF, INF)
	var at: Vector3 = tamer.drawn_position()
	return Vector2(at.x, at.z)


func _night() -> float:
	return _scenery.night_light() if _scenery != null else 0.0


# ---------------------------------------------------------------- the train


func _make_train() -> void:
	_train = (load(HearthTown.model(TRAIN_MODEL)) as PackedScene).instantiate() as Node3D
	_train.name = "Train"
	_train.visible = false
	for found: Node in _train.find_children("*", "MeshInstance3D", true, false):
		(found as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_train)
	_train_glows = DayCycle.glow_materials(_train)
	HearthScenery.soften_windows(_train)
	_smoke = CPUParticles3D.new()
	_smoke.name = "Smoke"
	_smoke.mesh = HouseLife._puff_mesh()
	_smoke.position = STACK
	_smoke.amount = 14
	_smoke.lifetime = 2.2
	_smoke.direction = Vector3.UP
	_smoke.spread = 10.0
	_smoke.initial_velocity_min = 1.4
	_smoke.initial_velocity_max = 2.0
	_smoke.gravity = Vector3(-0.4, 0.3, -0.2)
	_smoke.scale_amount_min = 0.8
	_smoke.scale_amount_max = 1.5
	var fade := Gradient.new()
	fade.set_color(0, Color(0.93, 0.93, 0.95, 0.85))
	fade.set_color(1, Color(0.85, 0.85, 0.88, 0.0))
	_smoke.color_ramp = fade
	_smoke.emitting = false
	_smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_train.add_child(_smoke)


## How long a train takes to pass, from its nose coming into sight to its caboose leaving it (seconds).
static func train_time() -> float:
	return (2.0 * TRAIN_REACH + TRAIN_LENGTH) / TRAIN_SPEED


## Sends a train past, west to east (HearthSounds' horn calls this). One already passing goes on.
func send_train() -> void:
	if _train_at >= 0.0 or not is_visible_in_tree():
		return
	_train_at = 0.0
	_train.visible = true
	_smoke.emitting = true
	_move_train(0.0)


## True while a train passes, and where its nose is (tests and stills read and set it).
func train_passing() -> bool:
	return _train_at >= 0.0


func train_node() -> Node3D:
	return _train


func _stop_train() -> void:
	_train_at = -1.0
	_train.visible = false
	_smoke.emitting = false


func _move_train(delta: float) -> void:
	if _train_at < 0.0:
		return
	_train_at += TRAIN_SPEED * delta
	if _train_at > 2.0 * TRAIN_REACH + TRAIN_LENGTH:
		_stop_train()
		return
	# A little sway on the rails.
	_train.position = Vector3(-TRAIN_REACH + _train_at, HearthScenery.MAIN_LINE_RISE + 0.01 * sin(_train_at * 2.0), TRAIN_Z)
	for material: BaseMaterial3D in _train_glows:
		material.emission_energy_multiplier = lerpf(DayCycle.DAY_GLOW, DayCycle.NIGHT_GLOW, _night())


# ---------------------------------------------------------------- the pigeons


func _make_pigeons() -> void:
	_pigeons = _row("Pigeons", PropRows.prop_mesh("pigeon"), PIGEONS)
	_wings = _row("PigeonWings", PropRows.prop_mesh("pigeon-wings"), PIGEONS)
	_wings.visible = false
	for i: int in PIGEONS:
		# Spread in a sunflower's spiral, so none stands in another.
		var a: float = i * 2.4
		_places.append(Vector2(cos(a), sin(a)) * FLOCK_REACH * sqrt((i + 0.6) / PIGEONS))
		_turns.append(_rng.randf() * TAU)
		_birds.append(Transform3D.IDENTITY)


## True while the flock is in the air; its spot's middle (tests read both).
func pigeons_flying() -> bool:
	return _flown >= 0.0


func flock_at() -> Vector2:
	return FLOCK_SPOTS[_flock]


func pigeon_wings() -> MultiMeshInstance3D:
	return _wings


func _move_pigeons(delta: float) -> void:
	var near: Vector2 = _tamer_at()
	if _flown < 0.0 and near.distance_to(FLOCK_SPOTS[_flock]) < SCARE:
		_flock_from = _flock
		# Off to the spot furthest from the tamer.
		for i: int in FLOCK_SPOTS.size():
			if near.distance_to(FLOCK_SPOTS[i]) > near.distance_to(FLOCK_SPOTS[_flock]):
				_flock = i
		_flown = 0.0
	if _flown >= 0.0:
		_flown += delta
		if _flown > FLIGHT + PIGEONS * 0.05:
			_flown = -1.0
	_wings.visible = _flown >= 0.0
	var low: Vector2 = FLOCK_SPOTS[_flock].min(FLOCK_SPOTS[_flock_from]) - Vector2.ONE * 2.0
	var high: Vector2 = FLOCK_SPOTS[_flock].max(FLOCK_SPOTS[_flock_from]) + Vector2.ONE * 2.0
	if _flown < 0.0:
		low = FLOCK_SPOTS[_flock] - Vector2.ONE * 2.0
		high = FLOCK_SPOTS[_flock] + Vector2.ONE * 2.0
	var box := AABB(Vector3(low.x, -0.2, low.y), Vector3(high.x - low.x, FLIGHT_HEIGHT + 1.5, high.y - low.y))
	_pigeons.custom_aabb = box
	_wings.custom_aabb = box
	for i: int in PIGEONS:
		_place_pigeon(i)


## Pigeon `i` on the ground at flock spot `spot`: a peck now and then, a little turn and a few steps between.
func _pigeon_on_ground(i: int, spot: int) -> Transform3D:
	var beat: float = _time * 0.8 + i * 1.7
	var peck: float = maxf(0.0, sin(beat * 5.0)) * smoothstep(0.2, 0.5, sin(beat))
	var turn: float = _turns[i] + 0.9 * sin(_time * 0.3 + i * 2.0)
	var walk := Vector2(cos(_time * 0.23 + i), sin(_time * 0.19 + i * 1.3)) * 0.14
	var at: Vector2 = FLOCK_SPOTS[spot] + _places[i] + walk
	return Transform3D(Basis(Vector3.UP, turn) * Basis(Vector3.BACK, -0.75 * peck), Vector3(at.x, 0.02, at.y))


func _place_pigeon(i: int) -> void:
	var place: Transform3D = pigeon_pose(i)
	_pigeons.multimesh.set_instance_transform(i, place)
	_birds[i] = place
	if _flown < 0.0:
		return
	# The wings' mesh is a shallow V: stretched up and flat again it beats. Folded away on the ground.
	var u: float = _flight_share(i)
	var flap: float = 1.0 + 1.8 * sin(_flown * 26.0 + i) if u > 0.0 and u < 1.0 else 0.01
	var spread: float = 1.0 if u > 0.0 and u < 1.0 else 0.01
	_wings.multimesh.set_instance_transform(i, place * Transform3D(Basis.from_scale(Vector3(spread, flap, spread)), Vector3(0.0, 0.17, 0.0)))


## How far through its flight pigeon `i` is (0 still waiting its turn, 1 landed).
func _flight_share(i: int) -> float:
	return clampf((_flown - i * 0.05) / FLIGHT, 0.0, 1.0)


## Where pigeon `i` is and how it is turned now (tests read it: a MultiMesh keeps nothing without a screen).
func pigeon_pose(i: int) -> Transform3D:
	if _flown < 0.0:
		return _pigeon_on_ground(i, _flock)
	var start: Transform3D = _pigeon_on_ground(i, _flock_from)
	var end: Transform3D = _pigeon_on_ground(i, _flock)
	var from := Vector2(start.origin.x, start.origin.z)
	var to := Vector2(end.origin.x, end.origin.z)
	var u: float = _flight_share(i)
	var along: float = smoothstep(0.0, 1.0, u)
	var at: Vector2 = from.lerp(to, along)
	var up: float = 0.02 + (FLIGHT_HEIGHT + 0.4 * sin(i * 2.3)) * sin(PI * u)
	var way: Vector2 = to - from
	var heading := Basis(Vector3.UP, atan2(-way.y, way.x)) * Basis(Vector3.BACK, 0.5 * cos(PI * u))
	# It leaves and lands as it stands on the ground: waiting its turn or already down, it just pecks on.
	var ground: Basis = start.basis if u < 0.5 else end.basis
	heading = ground.slerp(heading, smoothstep(0.0, TURN_SHARE, minf(u, 1.0 - u)))
	return Transform3D(heading, Vector3(at.x, up, at.y))


# ---------------------------------------------------------------- flags, butterflies, ducks


## Each flag with its pole is a mesh of its own ("Flag<k>": it hides with its building), the bunting one more
## (hearth_flag.gdshader waves them); the bunting's string is in HearthScenery's solid mesh (add_strings()).
func _make_flags() -> void:
	for k: int in FLAGS.size():
		var tool := SurfaceTool.new()
		tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		var flag: Array = FLAGS[k]
		var top: Vector3 = (flag[0] as Vector3) + Vector3(0.03, float(flag[1]) - 0.06, 0.0)
		var steps: int = 6
		# Three bands: the flag's colour, its stripe, its colour.
		for band: int in 3:
			var y0: float = float(flag[3]) * [0.0, 0.36, 0.64][band]
			var y1: float = float(flag[3]) * [0.36, 0.64, 1.0][band]
			var colour: Color = flag[5] if band == 1 else flag[4]
			for i: int in steps:
				var u0: float = float(i) / steps
				var u1: float = float(i + 1) / steps
				var length: float = float(flag[2])
				for p: Vector2 in [Vector2(u0, y0), Vector2(u1, y0), Vector2(u1, y1), Vector2(u0, y0), Vector2(u1, y1), Vector2(u0, y1)]:
					_cloth(tool, top + Vector3(p.x * length, -p.y, 0.0), colour, p.x, Vector2(p.x * length, k * 2.1))
		# The pole and its gold ball: alpha 0, so the wind leaves them still.
		var foot: Vector3 = flag[0]
		var tall: float = float(flag[1])
		HearthScenery.box(tool, Vector3(0.05, tall, 0.05), foot + Vector3(0.0, tall / 2.0, 0.0), Color(HearthScenery.WHITE, 0.0))
		HearthScenery.box(tool, Vector3(0.11, 0.11, 0.11), foot + Vector3(0.0, tall + 0.04, 0.0), Color(Color("#f2c83a"), 0.0))
		var shown: MeshInstance3D = _add_cloth(tool, "Flag%d" % k)
		if _scenery != null:
			_scenery.follow_fade(shown, get_parent().get_node_or_null(NodePath(str(flag[6]))))
	var tool := SurfaceTool.new()
	tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for string: Array in BUNTING:
		var points: Array[Vector3] = bunting_points(string)
		for i: int in points.size() - 1:
			var a: Vector3 = points[i].lerp(points[i + 1], 0.08)
			var b: Vector3 = points[i].lerp(points[i + 1], 0.92)
			var colour: Color = BUNTING_COLOURS[i % BUNTING_COLOURS.size()]
			_cloth(tool, a, colour, 0.0, Vector2(0.0, i * 0.8))
			_cloth(tool, b, colour, 0.0, Vector2(0.0, i * 0.8))
			_cloth(tool, (a + b) / 2.0 - Vector3(0.0, 0.36, 0.0), colour, 0.6, Vector2(0.0, i * 0.8))
	_add_cloth(tool, "Bunting")


func _add_cloth(tool: SurfaceTool, node_name: String) -> MeshInstance3D:
	tool.generate_normals()
	var flags := MeshInstance3D.new()
	flags.name = node_name
	flags.mesh = tool.commit()
	var look := ShaderMaterial.new()
	look.shader = load("res://assets/story/shaders/hearth_flag.gdshader") as Shader
	flags.material_override = look
	flags.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(flags)
	return flags


static func _cloth(tool: SurfaceTool, at: Vector3, colour: Color, free: float, uv: Vector2) -> void:
	tool.set_color(Color(colour.srgb_to_linear(), free))
	tool.set_uv(uv)
	tool.add_vertex(at)


## The points a bunting string hangs through, BUNTING_STEP apart, sagging in the middle.
static func bunting_points(string: Array) -> Array[Vector3]:
	var a: Vector3 = string[0]
	var b: Vector3 = string[1]
	var n: int = maxi(int(a.distance_to(b) / BUNTING_STEP), 2)
	var out: Array[Vector3] = []
	for i: int in n + 1:
		var u: float = float(i) / n
		out.append(a.lerp(b, u) - Vector3(0.0, BUNTING_SAG * 4.0 * u * (1.0 - u), 0.0))
	return out


## The bunting's strings, drawn into HearthScenery's solid mesh (no draw of their own).
static func add_strings(tool: SurfaceTool) -> void:
	for string: Array in BUNTING:
		var points: Array[Vector3] = bunting_points(string)
		for i: int in points.size() - 1:
			var along: Vector3 = points[i + 1] - points[i]
			HearthScenery.box(tool, Vector3(along.length(), 0.015, 0.015), (points[i] + points[i + 1]) / 2.0, Color(0.2, 0.2, 0.2),
					-atan2(along.z, along.x), atan2(along.y, Vector2(along.x, along.z).length()))


## Where butterfly `i` flutters now.
func _butterfly_at(i: int) -> Vector3:
	var t: float = _time * 0.7 + i * 5.0
	return Vector3(BUTTERFLIES[i].x + 0.9 * sin(t) + 0.2 * sin(t * 3.1), 0.75 + 0.25 * sin(t * 1.7) + 0.06 * sin(t * 9.0),
			BUTTERFLIES[i].y + 0.5 * sin(t * 1.3 + 1.0))


func _move_butterflies() -> void:
	_butterflies.visible = _night() < 0.3
	if not _butterflies.visible:
		return
	for i: int in BUTTERFLIES.size():
		var t: float = _time * 0.7 + i * 5.0
		var at: Vector3 = _butterfly_at(i)
		# The wings beat by folding in towards the body.
		var fold: float = 0.35 + 0.65 * absf(sin(_time * 9.0 + i))
		_butterflies.multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, t * 0.8) * Basis(Vector3.RIGHT, 0.3) * Basis.from_scale(Vector3(fold, 1.0, 1.0)), at))


func _move_ducks() -> void:
	for i: int in LAKE_DUCKS.size():
		var a: float = _time * LAKE_SPEED - i * LAKE_GAP
		var at := WildLayout.POND_MIDDLE + Vector3(cos(a), 0.0, sin(a)) * LAKE_CIRCLE
		at.y = WildLayout.WATER_LEVEL - 0.02 + 0.012 * sin(_time * 2.0 + i)
		_ducks.multimesh.set_instance_transform(i, Transform3D(Basis(Vector3.UP, -a - PI / 2.0).scaled(Vector3.ONE * LAKE_DUCKS[i]), at))


# ---------------------------------------------------------------- the deer


func _make_deer() -> void:
	var stags: int = 0
	for deer: Array in DEER:
		stags += 1 if bool(deer[3]) else 0
		_deer_at.append(deer[0])
		_deer_turn.append(deg_to_rad(float(deer[4])))
		_deer_down.append(1.0)
		_deer_away.append(false)
		_deer_hop.append(0.0)
		_deer_ground.append(Vector3.INF)
		_deer_lean.append(Vector3.UP)
	_bodies = _row("Deer", PropRows.prop_mesh("deer-body"), DEER.size())
	_heads = _row("DeerHeads", PropRows.prop_mesh("deer-head"), DEER.size() - stags)
	_stag_head = _row("StagHeads", PropRows.prop_mesh("deer-stag-head"), stags)
	_bodies.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	var box := AABB(Vector3(DEER[0][0].x, 0.0, DEER[0][0].y), Vector3.ZERO)
	for deer: Array in DEER:
		for spot: Vector2 in [deer[0], deer[1]]:
			box = box.expand(Vector3(spot.x, WildLayout.height(spot.x, spot.y) - 0.5, spot.y))
			box = box.expand(Vector3(spot.x, WildLayout.height(spot.x, spot.y) + 2.5, spot.y))
	for row: MultiMeshInstance3D in [_bodies, _heads, _stag_head]:
		row.custom_aabb = box.grow(1.2)


## Where deer `index` stands, and how far down its head is (1 grazing, 0 up; tests read both).
func deer_at(index: int) -> Vector2:
	return _deer_at[index]


func deer_head_down(index: int) -> float:
	return _deer_down[index]


## True when running from `from` to `to` takes a deer away from the tamer at `near`, not towards or past it.
static func deer_may_run(from: Vector2, to: Vector2, near: Vector2) -> bool:
	if near.distance_to(to) <= near.distance_to(from):
		return false
	return Geometry2D.get_closest_point_to_segment(near, from, to).distance_to(near) >= minf(from.distance_to(near), DEER_BERTH) - 0.01


func _move_deer(delta: float) -> void:
	var near: Vector2 = _tamer_at()
	var does: int = 0
	var stags: int = 0
	for i: int in DEER.size():
		var deer: Array = DEER[i]
		var home: Vector2 = deer[0]
		var other: Vector2 = deer[1]
		var gap: float = near.distance_to(_deer_at[i])
		var goal: Vector2 = other if _deer_away[i] else home
		var resting: bool = _deer_at[i].distance_to(goal) < 0.05
		# On its way with the tamer near and ahead of it: it stops, and turns back when that leads away.
		var blocked: bool = not resting and gap < DEER_LOOK and not deer_may_run(_deer_at[i], goal, near)
		if gap < DEER_SHY and (resting or blocked) and deer_may_run(_deer_at[i], home if _deer_away[i] else other, near):
			_deer_away[i] = not _deer_away[i]
			blocked = false
		elif _deer_away[i] and near.distance_to(home) > DEER_BACK and near.distance_to(other) > DEER_BACK:
			_deer_away[i] = false
		goal = other if _deer_away[i] else home
		var left: Vector2 = goal - _deer_at[i]
		var going: bool = left.length() > 0.05 and not blocked
		var hurry: bool = gap < DEER_LOOK
		var hop: float = 0.0
		if going:
			_deer_at[i] = _deer_at[i].move_toward(goal, (DEER_TROT if hurry else DEER_WALK) * delta)
			_deer_turn[i] = lerp_angle(_deer_turn[i], atan2(-left.y, left.x), minf(1.0, 7.0 * delta))
			hop = absf(sin(_time * (9.0 if hurry else 4.0) + i)) * (0.16 if hurry else 0.03)
		_deer_hop[i] = hop
		# The head: down to graze with a slow nibble, up every so often, and up whenever the tamer is near.
		var look_up: bool = going or hurry or sin(_time * 0.35 + i * 1.9) > 0.72
		_deer_down[i] = move_toward(_deer_down[i], 0.0 if look_up else 1.0, delta * 1.8)
		var size: float = float(deer[2])
		var at: Vector2 = _deer_at[i]
		var body := Transform3D(Basis(Vector3.UP, _deer_turn[i]).scaled(Vector3.ONE * size),
				Vector3(at.x, WildLayout.height(at.x, at.y) + hop, at.y))
		_bodies.multimesh.set_instance_transform(i, body)
		var down: float = smoothstep(0.0, 1.0, _deer_down[i])
		var nod: float = deg_to_rad(GRAZE * down + 4.0 * sin(_time * 3.0 + i) * down)
		var head: Transform3D = body * Transform3D(Basis(Vector3.BACK, nod), DEER_NECK)
		if bool(deer[3]):
			_stag_head.multimesh.set_instance_transform(stags, head)
			stags += 1
		else:
			_heads.multimesh.set_instance_transform(does, head)
			does += 1
