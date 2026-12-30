class_name TitanMoves
extends SkeletonModifier3D
## A fighter dodges, counters, stumbles and trips (TitanClips), laid over whatever its model plays: the
## whole titan travels, turns and stretches, its spine, legs, arms, tail and wings go along, and its tail
## and ears drag behind its turns by themselves. Each bone is turned round the titan's own axes from where
## its move has it, so it works for any model with titan_kit's bones, whatever their rest pose.
## However it is built, no part of it goes under the ground (_stay_above): it is lifted onto what would.
## FightDuel plays the clips on the fight's clock; without one nothing here runs.

## Seconds a new clip takes over from the pose the last one left, and a dropped one eases out in.
const TAKE_OVER: float = 0.07
## A flip or a spin cut short goes on round to its end over this long; one hardly begun (a share of a turn) goes back.
const TURN_OUT: float = 0.20
const BEGUN: float = 0.2
const EASE_OUT: float = 0.14
## How far (radians a turn a second) and how much at most a tail and the ears lag behind the body's turns.
const DRAG: float = 0.16
const DRAG_MOST: float = 1.0
## How straight a swung arm is held (the rest of its bend stays the model's own).
const STRAIGHT: float = 0.65
const NODE: String = "Moves"
## About how many points of its skin are looked at to find those that stick out (_outline), and how many ways they may.
const SKIN_POINTS: int = 3000
const WAYS_OUT: int = 44
## How deep in the grass it may stand (m) before it is lifted.
const TOE: float = 0.01
## The channels that turn the whole titan: yaw, pitch and roll (TitanClips.CHANNELS).
const TURNS: Array[int] = [4, 5, 6]

var figure: TitanFigure
## Its evade, its strike and how it trips (TitanClips).
var evade: String = "whirl"
var strike: String = "dash"
var trip: String = "trip"
## Where it stands, the way to the other one, how far a strike carries it (m) and where one starts from.
var home: Vector3 = Vector3.ZERO
var ahead: Vector3 = Vector3.BACK
var reach: float = 2.0
var _start: Vector3 = Vector3.ZERO
var _pose: PackedFloat32Array
var _from: PackedFloat32Array
var _was: Vector3 = Vector3.ZERO
var _drag: Vector3 = Vector3.ZERO
var _fade: float = 1.0
var _playing: bool = false
## Which play() has the titan now: an older one's steps no longer move it.
var turn: int = 0
var _legs: TitanLegs
var _spine: PackedInt32Array = []
var _tail: PackedInt32Array = []
var _bones: Dictionary[String, int] = {}
## The water it stands in (Tsunamaw's; null for any other): its dodges and strikes kick up spray in place of dust.
var surf: TitanSurf
var _model_rest: Transform3D
## The points of its skin that stick out furthest, by bone (_outline), and how high it is lifted onto them now (m).
var _skin: Dictionary = {}
var _lift: float = 0.0
## Each titan's outline, found once.
static var _outlines: Dictionary[String, Dictionary] = {}


## The moves of `of` (made the first time; null for a flat stand-in, which has no bones).
static func of(of_figure: TitanFigure) -> TitanMoves:
	if of_figure == null or of_figure.model == null:
		return null
	var skeletons: Array[Node] = of_figure.model.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return null
	var skeleton: Skeleton3D = skeletons.front() as Skeleton3D
	var found: TitanMoves = skeleton.get_node_or_null(NODE) as TitanMoves
	if found == null:
		found = TitanMoves.new()
		found.name = NODE
		found.figure = of_figure
		found.active = false
		found._find_bones(skeleton)
		if found._legs != null:
			skeleton.add_child(found._legs)
		skeleton.add_child(found)
	return found


func _find_bones(skeleton: Skeleton3D) -> void:
	evade = TitanClips.evade_of(skeleton, figure.height)
	strike = TitanClips.strike_of(skeleton, figure.height)
	trip = TitanClips.trip_of(skeleton)
	_pose = TitanClips.still()
	_from = _pose
	for bone: int in skeleton.get_bone_count():
		var bone_name: String = skeleton.get_bone_name(bone)
		_bones[bone_name] = bone
		if bone_name in ["spine", "chest"]:
			_spine.append(bone)
		elif bone_name.begins_with("tail."):
			_tail.append(bone)
	surf = TitanSurf.of(figure.model)
	if surf != null:
		# FightFx warms the solid particle shader and meshes. Cache the aligned
		# droplet's paint and curve too, while the fighter is being set up.
		FxKit.shared("fx_shape", "water", {"tumble": 0.0})
		FxKit.size_curve("hold")
	var legs := TitanLegs.new()
	legs.name = "MoveLegs"
	legs.body = figure.body if figure.body != null else figure.model
	legs.active = false
	if legs.find_bones(skeleton) and legs.has_legs():
		_legs = legs
	else:
		legs.free()
	_skin = _outline(figure.model, skeleton)


## The points of the skin that stick out furthest from each bone, as that bone sees them: enough to know how low
## a body reaches in any pose.
static func _outline(model: TitanModel, skeleton: Skeleton3D) -> Dictionary:
	if _outlines.has(model.titan_id):
		return _outlines[model.titan_id]
	var parts: Array[Array] = []
	var many: int = 0
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		if mesh.skin == null or mesh.mesh == null:
			continue
		for s: int in mesh.mesh.get_surface_count():
			var arrays: Array = mesh.mesh.surface_get_arrays(s)
			if arrays[Mesh.ARRAY_BONES] != null:
				parts.append([mesh.skin, arrays])
				many += (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var by_bone: Dictionary = {}
	for part: Array in parts:
		var skin: Skin = part[0]
		var arrays: Array = part[1]
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
		var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
		var per: int = bones.size() / maxi(1, points.size())
		for i: int in range(0, points.size(), maxi(1, many / SKIN_POINTS)):
			var most: int = i * per
			for k: int in range(most + 1, (i + 1) * per):
				if weights[k] > weights[most]:
					most = k
			var bind: int = bones[most]
			var bone: int = skin.get_bind_bone(bind)
			if bone < 0:
				bone = skeleton.find_bone(skin.get_bind_name(bind))
			if bone >= 0:
				by_bone.get_or_add(bone, []).append(skin.get_bind_pose(bind) * points[i])
	var ways := PackedVector3Array()
	for i: int in WAYS_OUT:  # evenly all round
		var up: float = 1.0 - (2.0 * i + 1.0) / WAYS_OUT
		ways.append(Vector3(cos(i * 2.39996) * sqrt(1.0 - up * up), up, sin(i * 2.39996) * sqrt(1.0 - up * up)))
	var out: Dictionary = {}
	for bone: int in by_bone:
		var kept := {}
		for way: Vector3 in ways:
			var furthest: Vector3 = by_bone[bone][0]
			var far: float = -INF
			for point: Vector3 in by_bone[bone]:
				var d: float = way.dot(point)
				if d > far:
					far = d
					furthest = point
			kept[furthest] = true
		out[bone] = PackedVector3Array(kept.keys())
	_outlines[model.titan_id] = out
	return out


func playing() -> bool:
	return _playing


## Takes the titan over for a clip: it stands at `at`, the other one is `to` it, and a strike carries it
## `how_far` m. Returns the clip's turn, to hand to step().
func take(at: Vector3, to: Vector3, how_far: float) -> int:
	turn += 1
	if not _playing:
		_model_rest = _resting()
		_start = Vector3.ZERO
		_from = TitanClips.still()
		_drag = Vector3.ZERO
	else:
		_start = figure.position - home
		_from = _pose
		for channel: String in ["yaw", "pitch", "roll"]:
			var k: int = TitanClips.index(channel)
			_from[k] = wrapf(_from[k], -1.0 + BEGUN, BEGUN) if _from[k] > 0.0 else wrapf(_from[k], -BEGUN, 1.0 - BEGUN)
	home = at
	ahead = Vector3(to.x, 0.0, to.z).normalized()
	reach = how_far
	_fade = 1.0
	_was = Vector3.INF
	_playing = true
	active = true
	if _legs != null:
		_legs.active = true
	return turn


## The model as it stands with nothing done to it (FightFx.grow keeps its size and place in metas).
func _resting() -> Transform3D:
	var model: Node3D = figure.model
	var size: Vector3 = model.get_meta(&"fx_scale", model.scale)
	return Transform3D(Basis.from_scale(size), model.get_meta(&"fx_at", model.position))


## `t` seconds into `clip` for whoever has `its_turn`; `since` seconds of the fight since it took over. Whether it still has it.
func step(its_turn: int, clip: String, t: float, since: float, mirror: float, strikes: bool = false) -> bool:
	if its_turn != turn or not _playing or figure == null:
		return false
	var now: PackedFloat32Array = TitanClips.pose(clip, t, mirror)
	var in_now: float = smoothstep(0.0, TAKE_OVER, since)
	if in_now < 1.0:
		for i: int in range(3, now.size()):
			if not i in TURNS:
				now[i] = lerpf(_from[i], now[i], in_now)
	if since < TURN_OUT:
		for i: int in TURNS:
			now[i] += _from[i] * (1.0 - smoothstep(0.0, TURN_OUT, since))
	_pose = now
	var size: float = clampf(figure.height / 1.75, 0.75, 1.15)
	var left: Vector3 = Vector3.UP.cross(ahead)
	var go: Vector3 = left * _of("side") * size + ahead * _of("fwd") * (reach if strikes else size) + Vector3.UP * maxf(_of("up"), 0.0) * size
	# From where the last clip left it, onto this one's way.
	figure.position = home + go + _start * (1.0 - smoothstep(0.0, TitanClips.HIT * 0.8 if strikes else TAKE_OVER * 2.0, since))
	_turn_model()
	return true


## The clip is over: it stands at home as it was.
func finish(its_turn: int) -> void:
	if its_turn == turn and _playing:
		figure.position = home
		_stop()


## Drops it on the spot (a hit throws it, FightFx.flinch): the body is the fight's again at once, its limbs
## ease back. Returns how far from home it was and how it was turned, for the one who takes it from there.
func let_go() -> Transform3D:
	if not _playing:
		return Transform3D.IDENTITY
	turn += 1
	var was := Transform3D(figure.model.transform.basis.orthonormalized(), figure.position - home + Vector3(0.0, _lift, 0.0))
	figure.position = home
	figure.model.transform = _model_rest
	for i: int in TitanClips.ROOT_CHANNELS:
		_pose[i] = 0.0
	_playing = false
	_lift = 0.0
	_fade = 1.0
	return was


func _stop() -> void:
	_playing = false
	_lift = 0.0
	figure.model.transform = _model_rest
	_pose = TitanClips.still()
	_rest()


func _rest() -> void:
	active = false
	if _legs != null:
		_legs.fold = 0.0
		_legs.tuck = 0.0
		_legs.active = false


func _of(channel: String) -> float:
	return _pose[TitanClips.index(channel)]


## The whole titan turned round its middle (or its feet) and stretched.
func _turn_model() -> void:
	var tall: float = figure.height
	var yaw: float = _of("yaw") * TAU + _of("aim") * _to_face()
	var pitch: float = _of("pitch") * TAU
	var roll: float = _of("roll") * TAU
	if _spine.is_empty():
		pitch += _of("bend") * 0.6
		yaw += _of("twist") * 0.6
		roll += _of("sway") * 0.6
	var squash: float = _of("squash") + (0.10 * _of("fold") if _legs == null else 0.0)
	var turned: Basis = Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, -roll) * Basis(Vector3.RIGHT, pitch)
	# As much as its body gives: stone keeps its shape, and its knees (_legs) do the rest.
	var gives: float = clampf(figure.bounce, 0.25, 1.1)
	squash *= gives
	var size := Basis.from_scale(Vector3(1.0 + squash * 0.5, 1.0 - squash, 1.0 + squash * 0.5 + _of("long") * gives))
	var about := Vector3(0.0, tall * _of("pivot"), 0.0)
	# It squashes from its feet up, then turns.
	var middle: Vector3 = Vector3(about.x, about.y * (1.0 - squash), about.z)
	figure.model.transform = Transform3D(Basis(), middle) * Transform3D(turned, Vector3.ZERO) * Transform3D(Basis(), -middle) * Transform3D(size, Vector3.ZERO) * _model_rest
	# As high as it was lifted last: the bones say how high it must be now (_stay_above).
	figure.model.position.y += _lift


## How far its stance (turned a little to the camera) is off the way to the other one.
func _to_face() -> float:
	return angle_difference(figure.rotation.y + figure._open, atan2(ahead.x, ahead.z))


func _process_modification_with_delta(delta: float) -> void:
	var skeleton: Skeleton3D = get_skeleton()
	if skeleton == null or not is_instance_valid(figure):
		return
	if not _playing:
		_fade -= delta / EASE_OUT
		if _fade <= 0.0:
			_rest()
			return
	var by: float = clampf(_fade, 0.0, 1.0)
	var drawn: Node3D = figure.body if figure.body != null else figure.model
	var to_bones: Basis = skeleton.global_transform.basis.orthonormalized().inverse() * drawn.global_transform.basis.orthonormalized()
	_lag(delta)
	if _legs != null:
		# Read by the legs' own modifier, which stands before this one: a frame behind, which nobody sees.
		_legs.fold = _of("fold") * by
		_legs.tuck = _of("tuck") * by
	_swing_legs(skeleton, to_bones, by)
	for bone: int in _spine:
		var share: float = by / _spine.size()
		_turn(skeleton, bone, to_bones, _basis(_of("bend") * share, _of("twist") * share, _of("sway") * share))
	var head: int = _bones.get("head", -1)
	if head >= 0:
		var before: Transform3D = skeleton.get_bone_global_pose(head)
		# It keeps its eyes on the other one: what the spine turned, the head turns half back.
		_turn(skeleton, head, to_bones, _basis((_of("nod") - _of("bend") * 0.5) * by, (_of("look") - _of("twist") * 0.6) * by, -_of("sway") * 0.5 * by))
		TitanModel.carry_loose(skeleton, head, before)
	if _bones.has("jaw"):
		_turn(skeleton, _bones["jaw"], to_bones, _basis(_of("jaw") * by, 0.0, 0.0))
	_arm(skeleton, to_bones, ".L", "ax", 1.0, by)
	_arm(skeleton, to_bones, ".R", "bx", -1.0, by)
	for k: int in _tail.size():
		var share: float = by * (1.5 if k == 0 else 1.0) / (_tail.size() + 0.5)
		_turn(skeleton, _tail[k], to_bones, _basis((_of("tail_up") - _drag.x) * share, (_of("tail_side") - _drag.y) * share, 0.0))
	for side: String in [".L", ".R"]:
		var out: float = 1.0 if side == ".L" else -1.0
		if _bones.has("wing" + side):
			_turn(skeleton, _bones["wing" + side], to_bones, Basis(Vector3.BACK, _of("wing") * out * by))
		if _bones.has("ear" + side):
			_turn(skeleton, _bones["ear" + side], to_bones, _basis(-_drag.x * 0.4 * by, -_drag.y * 0.4 * by, _drag.z * 0.4 * by))
	if _playing:
		_stay_above(skeleton)


## Lifts it so that nothing of it, turned and bent as it is now, is under the ground it stands on.
func _stay_above(skeleton: Skeleton3D) -> void:
	var low: float = INF
	for bone: int in _skin:
		var at: Transform3D = skeleton.global_transform * skeleton.get_bone_global_pose(bone)
		for point: Vector3 in at * (_skin[bone] as PackedVector3Array):
			low = minf(low, point.y)
	if low == INF:
		return
	var ground: float = figure.global_position.y - (figure.position.y - home.y) - TOE
	var lift: float = maxf(0.0, _lift + ground - low)
	figure.model.position.y += lift - _lift
	_lift = lift


## What hangs loose stays behind as the body turns: how fast it turns, smoothed.
func _lag(delta: float) -> void:
	var now := Vector3(_of("pitch") * TAU + _of("bend"), _of("yaw") * TAU + _of("twist"), _of("roll") * TAU)
	if _was.is_finite() and delta > 0.0:
		var fast: Vector3 = (now - _was) / delta * DRAG
		_drag = _drag.lerp(fast.clampf(-DRAG_MOST, DRAG_MOST), 1.0 - exp(-14.0 * delta))
	_was = now


## Front and hind legs swung (a stride, a spring), each round its hip.
func _swing_legs(skeleton: Skeleton3D, to_bones: Basis, by: float) -> void:
	for side: String in [".L", ".R"]:
		var split: float = _of("split") * (1.0 if side == ".L" else -1.0)
		if _bones.has("frontpaw" + side) and _bones.has("upperarm" + side):
			var front: float = (_of("front") - split * 0.7) * by
			_turn(skeleton, _bones["upperarm" + side], to_bones, _basis(-front, 0.0, 0.0))
			# Reaching out, the paw straightens; swung back, the elbow folds.
			if _bones.has("forearm" + side):
				_turn(skeleton, _bones["forearm" + side], to_bones, _basis(0.35 * minf(front, 0.0), 0.0, 0.0))
		if _bones.has("thigh" + side):
			var hind: float = (_of("hind") + split) * by
			_turn(skeleton, _bones["thigh" + side], to_bones, _basis(-hind, 0.0, 0.0))
			if _bones.has("shin" + side):
				_turn(skeleton, _bones["shin" + side], to_bones, _basis(absf(hind) * 0.45, 0.0, 0.0))
		if _bones.has("foot" + side):
			_turn(skeleton, _bones["foot" + side], to_bones, _basis(_of("toes") * by, 0.0, 0.0))


## An arm (not a front leg) swung to point where its pose says, out to its own side, up and forward.
func _arm(skeleton: Skeleton3D, to_bones: Basis, side: String, channel: String, out: float, by: float) -> void:
	var upper: int = _bones.get("upperarm" + side, -1)
	var fore: int = _bones.get("forearm" + side, -1)
	var at: int = TitanClips.index(channel)
	var much: float = clampf(_pose[at + 3], 0.0, 1.0) * by
	if upper < 0 or fore < 0 or much <= 0.001 or _bones.has("frontpaw" + side):
		return
	var way: Vector3 = to_bones * Vector3(_pose[at] * out, _pose[at + 1], _pose[at + 2])
	if way.length() < 0.05:
		return
	way = way.normalized()
	_point(skeleton, upper, skeleton.get_bone_global_pose(fore).origin, way, much)
	var hand: int = _bones.get("hand" + side, -1)
	if hand >= 0:
		_point(skeleton, fore, skeleton.get_bone_global_pose(hand).origin, way, much * STRAIGHT)


## Turns `bone` so that its end comes to lie along `way` (`much` of it).
static func _point(skeleton: Skeleton3D, bone: int, end: Vector3, way: Vector3, much: float) -> void:
	var pose: Transform3D = skeleton.get_bone_global_pose(bone)
	var now: Vector3 = (end - pose.origin).normalized()
	if now.length() < 0.5 or now.dot(way) < -0.999:
		return
	pose.basis = Basis(Quaternion.IDENTITY.slerp(Quaternion(now, way), much)) * pose.basis
	skeleton.set_bone_global_pose(bone, pose)


## A turn forward and down, to its left, and over to its left (the titan's own frame, front +z).
static func _basis(down: float, to_left: float, over: float) -> Basis:
	return Basis(Vector3.UP, to_left) * Basis(Vector3.RIGHT, down) * Basis(Vector3.BACK, -over)


static func _turn(skeleton: Skeleton3D, bone: int, to_bones: Basis, by: Basis) -> void:
	var pose: Transform3D = skeleton.get_bone_global_pose(bone)
	pose.basis = to_bones * by * to_bones.inverse() * pose.basis
	skeleton.set_bone_global_pose(bone, pose)
