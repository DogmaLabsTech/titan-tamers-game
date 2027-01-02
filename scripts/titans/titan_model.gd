class_name TitanModel
extends Node3D
## A titan's 3D model, loaded by its id from assets/titans/<id>.glb, playing `idle` on a loop.
## For the dex, the menu and Story Mode: add a TitanModel and set titan_id (before it enters the
## tree it loads on entering; inside the tree it loads at once), or call load_titan(id) yourself. A titan without a model yet gives an error code and
## error_text, never a crash, so callers can fall back to the card art.
## Models are made by scripts/titans/blender/build_<id>.py (docs/how-it-works.md, "Assets made in Blender").

const MODEL_PATH: String = "res://assets/titans/%s.glb"
const IDLE: String = "idle"
## Moves that repeat until another move starts (idle, and walk where a titan has one).
const LOOPS: Array[String] = [IDLE, "walk"]
## Seconds a move takes to blend in from idle, and idle back in after it: moves start and end on
## the rest pose while idle sways, so a cut would snap tails and fins (up to 35 degrees).
const BLEND: float = 0.3
## The moves that must be seen sooner (blend_of): a fight's strike lands about 0.3 s after the attack starts, so over
## BLEND its wind-up would be mostly idle, and a hit would show late. Any shorter and most titans snap out of their idle's sway.
const BLENDS: Dictionary[String, float] = {"attack": 0.12, "hit": 0.12}
## The titans whose idle sways too far from a move's start for that: the shortest time in which no bone snaps, measured by
## test_titan_motion.gd's limits (tests/titans/measure_blends.gd). Take a line out when its model does not need it.
const SLOWER: Dictionary[String, Dictionary] = {
	"abyssa": {"attack": 0.25, "hit": 0.18}, "blazehound": {"hit": 0.15}, "bubbo": {"attack": 0.25, "hit": 0.15},
	"cinderpup": {"attack": 0.3}, "coalcub": {"attack": 0.25}, "frostnip": {"attack": 0.2}, "galeforce": {"attack": 0.25, "hit": 0.18}, "magmite": {"attack": 0.3, "hit": 0.21},
	"chugbug": {"attack": 0.18, "hit": 0.15}, "boilhorn": {"attack": 0.18, "hit": 0.21}, "fossiblaze": {"hit": 0.15}, "nibula": {"hit": 0.15}, "cometooth": {"hit": 0.15},
	"galaxodon": {"attack": 0.18, "hit": 0.18},
	"sizzlet": {"attack": 0.15, "hit": 0.21}, "snolder": {"attack": 0.25}, "krakashell": {"hit": 0.18}, "lilybob": {"attack": 0.25, "hit": 0.15},
	"pebblump": {"attack": 0.18}, "rockcor": {"attack": 0.25, "hit": 0.18}, "rooktan": {"attack": 0.15}, "voltjaw": {"hit": 0.15},
}
## Seconds a move takes to come in when it cuts another one short (a hit in the middle of an attack): from the pose the titan has
## at that moment, held still. The engine's own blend lets the cut move run on and turns some titans the wrong way round (Galeforce
## by 132 degrees in one frame). Any shorter, some go faster than they ever do in a move.
const CUT: float = 0.21
## While one of BLENDS plays, and while idle blends back after it, the painted eyes do not blink (look_titan.gdshaderinc:
## eyes_held): how fast they open for it, and how slowly the blink may come back after it (s).
const EYES_OPEN: float = 0.05
const EYES_EASE: float = 0.15
const EYES_HELD: StringName = &"eyes_held"
## The name the loaded model gets under this node.
const MODEL_NODE: String = "Model"
## Mesh points lower than this (metres, at rest) are the ones that can touch the ground: paws, feet.
const CONTACT_HEIGHT: float = 0.05
## What the bones of loose parts are called (carry_loose).
const LOOSE: String = "drop."

## The titan shown (inside the tree), or the one to show when this node enters the tree. Setting it
## inside the tree loads that titan at once (empty takes the model away); after a failed load it is
## empty, and error_text says why.
@export var titan_id: String = "":
	get:
		return _id
	set(value):
		if not is_inside_tree():
			_id = value
		elif value.is_empty():
			error_text = ""
			_clear()
		elif value != _id or _player == null:
			load_titan(value)

## Why the last load_titan() failed (empty after a good load).
var error_text: String = ""
var _id: String = ""
var _player: AnimationPlayer
var _model: Node3D
var _skeleton: Skeleton3D
## The low mesh points (CONTACT_HEIGHT), each [rest position, [[bone, bind pose, weight], ...]].
var _contacts: Array = []
## True from play_once (or idle coming back) until the new move has blended in (blend_of).
var _blending: bool = false
## How long the move playing now takes to blend in (s).
var _blend: float = BLEND
## What each bone was at when a move was cut short ([place, turn, size]), while the next one comes in from there; else empty.
var _cut_pose: Array = []
## The move that comes in from there.
var _cut_to: String = ""
## The bones that move moves, each as a sum: 1 its place, 2 its turn, 4 its size. The others go to their rest.
var _cut_moved: PackedInt32Array = []
## How far the blink is held open on this titan (0 it blinks, 1 its eyes stay open), and the meshes that are told.
var _eyes: float = 0.0
var _meshes: Array[GeometryInstance3D] = []
static var _ID_PATTERN: RegEx = RegEx.create_from_string("^[a-z0-9-]+$")


func _ready() -> void:
	if not _id.is_empty() and _player == null:
		load_titan(_id)


## Where a titan's model lives, whether it exists or not.
static func path_for(id: String) -> String:
	return MODEL_PATH % id


## True when the titan has a model (ids are lowercase letters, digits and dashes).
static func has_model(id: String) -> bool:
	return _valid_id(id) and ResourceLoader.exists(path_for(id))


## Loads the titan's model in place of any earlier one and starts idle. OK, or an error code with
## error_text saying what went wrong. The earlier model goes first either way, so after a failed
## load nothing is shown (titan_id is then empty) and the caller can show the card art instead.
func load_titan(id: String) -> Error:
	error_text = ""
	_clear()
	if not _valid_id(id):
		return _fail(ERR_INVALID_PARAMETER, "TitanModel: '%s' is not a titan id" % id)
	if not ResourceLoader.exists(path_for(id)):
		return _fail(ERR_FILE_NOT_FOUND, "TitanModel: titan '%s' has no model yet (no %s)" % [id, path_for(id)])
	var scene: PackedScene = load(path_for(id)) as PackedScene
	if scene == null:
		return _fail(ERR_FILE_CORRUPT, "TitanModel: %s is not a model Godot can load" % path_for(id))
	var model: Node = scene.instantiate()
	model.name = MODEL_NODE
	add_child(model)
	var players: Array[Node] = model.find_children("*", "AnimationPlayer", true, false)
	_player = players.front() as AnimationPlayer if not players.is_empty() else null
	if _player == null or not _player.has_animation(IDLE):
		_clear()
		return _fail(ERR_INVALID_DATA, "TitanModel: %s has no '%s' animation" % [path_for(id), IDLE])
	_id = id
	_model = model as Node3D
	var skeletons: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	_skeleton = skeletons.front() as Skeleton3D if not skeletons.is_empty() else null
	TitanSurf.put_on(self, id, _model, _skeleton)
	_contacts = _contact_points(model, _skeleton)
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		_meshes.append(node as MeshInstance3D)
	_player.mixer_applied.connect(_after_step)
	for move: String in LOOPS:
		if _player.has_animation(move):
			_player.get_animation(move).loop_mode = Animation.LOOP_LINEAR
	_player.animation_finished.connect(_on_finished)
	_player.play(IDLE)
	return OK


## The loaded model's AnimationPlayer (null before a good load).
func animation_player() -> AnimationPlayer:
	return _player


## Plays a move (for example "attack"): a one-shot move plays once, then idle comes back; a move in
## LOOPS (walk) repeats until another move starts. It blends in over blend_of() seconds, and idle
## blends back over BLEND. In the middle of another one-shot move it cuts that short (CUT). False if there is no such move.
func play_once(animation: String) -> bool:
	if _player == null or not _player.has_animation(animation):
		return false
	var now: String = _player.current_animation
	if now == animation:  # it goes on, and so does the way it is coming in
		return true
	_blend = blend_of(animation, _id)
	_blending = true
	_cut_pose = []
	if _skeleton != null and not now.is_empty() and not LOOPS.has(now):
		_blend = maxf(_blend, CUT)
		_cut_to = animation
		_hold_pose(_player.get_animation(animation))
		_player.play(animation, 0.0)
	else:
		_player.play(animation, _blend)
	return true


## Keeps the pose the titan has now, for `next` to come in from.
func _hold_pose(next: Animation) -> void:
	_cut_moved.resize(_skeleton.get_bone_count())
	_cut_moved.fill(0)
	for bone: int in _skeleton.get_bone_count():
		_cut_pose.append([_skeleton.get_bone_pose_position(bone), _skeleton.get_bone_pose_rotation(bone), _skeleton.get_bone_pose_scale(bone)])
	const KINDS: Dictionary[int, int] = {Animation.TYPE_POSITION_3D: 1, Animation.TYPE_ROTATION_3D: 2, Animation.TYPE_SCALE_3D: 4}
	for track: int in next.get_track_count():
		var bone: int = _skeleton.find_bone(next.track_get_path(track).get_concatenated_subnames())
		if bone >= 0:
			_cut_moved[bone] |= KINDS.get(next.track_get_type(track), 0)


## Seconds `animation` takes to blend in, on the titan `id` ("": on most of them).
static func blend_of(animation: String, id: String = "") -> float:
	var usual: float = BLENDS.get(animation, BLEND)
	return (SLOWER[id] as Dictionary).get(animation, usual) if SLOWER.has(id) else usual


## Shows a move frozen `at` seconds in (for a still picture): no blend, so the still is the move
## itself and not idle (a blend never advances while the player is stopped). False if there is no
## such move.
func hold(animation: String, at: float) -> bool:
	if _player == null or not _player.has_animation(animation):
		return false
	_cut_pose = []  # before stop(), which takes a step of its own: a cut still coming in would write its pose into the still
	_player.stop()
	_player.play(animation)
	_player.seek(at, true)
	_player.speed_scale = 0.0
	_blending = false
	_after_step()
	return true


## Asleep it waits slowly, with its eyes shut. A wild one wakes when the light changes or it meets the tamer.
func fall_asleep(asleep: bool = true) -> void:
	if _player == null:
		return
	_player.speed_scale = 0.35 if asleep else 1.0
	_eyes = -1.0 if asleep else 0.0
	for mesh: GeometryInstance3D in _meshes:
		mesh.set_instance_shader_parameter(EYES_HELD, _eyes)


func _on_finished(animation: StringName) -> void:
	if animation != IDLE:
		_blend = blend_of(IDLE)
		_player.play(IDLE, _blend)
		_blending = true
		_cut_pose = []


## After every step of the moves, before the titan is drawn.
func _after_step() -> void:
	_come_from_cut()
	_keep_on_ground()
	_hold_eyes()


## While a move comes in that cut another one short: every bone on its way from where it was then to where the move has it now. A loose
## part (LOOSE: a drop in the air) is not pulled back across the air: it shrinks away where it is and grows at its new place.
func _come_from_cut() -> void:
	if _cut_pose.is_empty() or _player == null or _player.current_animation.is_empty():
		return
	if _player.current_animation != _cut_to:  # another move was started on the player itself (the Team page, walk_pace)
		_cut_pose = []
		return
	var way: float = minf(_player.current_animation_position / _blend, 1.0)
	for bone: int in _cut_pose.size():
		var was: Array = _cut_pose[bone]
		var rest: Transform3D = _skeleton.get_bone_rest(bone)
		var moved: int = _cut_moved[bone]
		var place: Vector3 = _skeleton.get_bone_pose_position(bone) if moved & 1 else rest.origin
		var turn: Quaternion = _skeleton.get_bone_pose_rotation(bone) if moved & 2 else rest.basis.get_rotation_quaternion()
		var size: Vector3 = _skeleton.get_bone_pose_scale(bone) if moved & 4 else rest.basis.get_scale()
		if not _skeleton.get_bone_name(bone).begins_with(LOOSE):
			place = (was[0] as Vector3).lerp(place, way)
			turn = (was[1] as Quaternion).slerp(turn, way)
			size = (was[2] as Vector3).lerp(size, way)
		elif way < 0.5:
			place = was[0]
			turn = was[1]
			size = (was[2] as Vector3) * maxf(1.0 - 2.0 * way, 0.001)
		else:
			size *= maxf(2.0 * way - 1.0, 0.001)
		_skeleton.set_bone_pose_position(bone, place)
		_skeleton.set_bone_pose_rotation(bone, turn)
		_skeleton.set_bone_pose_scale(bone, size)
	if way >= 1.0:
		_cut_pose = []


## While a move blends in or idle blends back, two standing poses mix and a paw can dip below the
## ground (Blazehound's by up to 1.4 cm): lifts the model just enough that no low point is below
## it. Each move alone keeps to the ground, so outside a blend the model stays where it is.
func _keep_on_ground() -> void:
	if _model == null or _skeleton == null or _contacts.is_empty():
		return
	if _blending and _player.current_animation_position >= _blend:
		_blending = false
	var lift := 0.0
	if _blending:
		var lowest := INF
		for point: Array in _contacts:
			var at := Vector3.ZERO
			for influence: Array in point[1]:
				at += influence[2] * (_skeleton.get_bone_global_pose(influence[0]) * influence[1] * point[0])
			lowest = minf(lowest, (_skeleton.transform * at).y)
		lift = maxf(0.0, -lowest)
	_model.position.y = lift


## Keeps the eyes open while the titan attacks or is hit: the shader blinks by its own clock, and a titan would shut its eyes
## calmly in the middle of its smash. Told to this titan's meshes, not to the material: two of a kind share that.
func _hold_eyes() -> void:
	if _player == null or _player.current_animation.is_empty() or _eyes < 0.0:
		return
	var at: float = _player.current_animation_position
	var held: float = 0.0
	if BLENDS.has(_player.current_animation):
		held = maxf(_eyes, minf(at / EYES_OPEN, 1.0))
	elif _player.speed_scale == 0.0:  # a still (hold): a picture is kept, and must not catch it in a blink
		held = 1.0
	elif _eyes > 0.0:
		held = minf(_eyes, 1.0 - clampf((at - BLEND) / EYES_EASE, 0.0, 1.0))
	if held == _eyes:
		return
	_eyes = held
	for mesh: GeometryInstance3D in _meshes:
		mesh.set_instance_shader_parameter(EYES_HELD, held)


## The mesh points that can touch the ground, with the bones that move them (as the skin does).
static func _contact_points(model: Node, skeleton: Skeleton3D) -> Array:
	var out: Array = []
	if skeleton == null:
		return out
	var seen: Dictionary = {}
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_instance := node as MeshInstance3D
		var skin: Skin = mesh_instance.skin
		if skin == null or mesh_instance.mesh == null:
			continue
		var bind_bone: PackedInt32Array = []
		for b: int in skin.get_bind_count():
			var bone: int = skin.get_bind_bone(b)
			bind_bone.append(bone if bone >= 0 else skeleton.find_bone(skin.get_bind_name(b)))
		for surface: int in mesh_instance.mesh.get_surface_count():
			var arrays: Array = mesh_instance.mesh.surface_get_arrays(surface)
			var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
			var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
			var per: int = bones.size() / maxi(verts.size(), 1)
			for v: int in verts.size():
				var key: Vector3 = verts[v].snapped(Vector3.ONE * 0.0005)
				if verts[v].y > CONTACT_HEIGHT or seen.has(key):
					continue
				seen[key] = true
				var influences: Array = []
				for w: int in per:
					if weights[v * per + w] > 0.0:
						var bind: int = bones[v * per + w]
						influences.append([bind_bone[bind], skin.get_bind_pose(bind), weights[v * per + w]])
				out.append([verts[v], influences])
	return out


## Takes the shown model away (if any).
func _clear() -> void:
	_id = ""
	_player = null
	_model = null
	_skeleton = null
	_contacts = []
	_blending = false
	_cut_pose = []
	_eyes = 0.0
	_meshes = []
	var old: Node = get_node_or_null(MODEL_NODE)
	if old != null:
		remove_child(old)
		old.queue_free()


func _fail(code: Error, text: String) -> Error:
	error_text = text
	push_warning(text)
	return code


static func _valid_id(id: String) -> bool:
	# The whole id must match: "$" alone would also let a trailing newline through.
	var found: RegExMatch = _ID_PATTERN.search(id)
	return found != null and found.get_string() == id


## The bones of loose parts that lie in the head but hang from the root (LOOSE: Driplet's drops, hidden in its splash until a
## move throws them) go along with a head that code turned: call it after the turn, with the head's global pose from before.
static func carry_loose(skeleton: Skeleton3D, head: int, before: Transform3D) -> void:
	if not skeleton.has_meta(&"loose_bones"):
		var found: PackedInt32Array = []
		for bone: int in skeleton.get_bone_count():
			if skeleton.get_bone_name(bone).begins_with(LOOSE):
				found.append(bone)
		skeleton.set_meta(&"loose_bones", found)
	var loose: PackedInt32Array = skeleton.get_meta(&"loose_bones")
	if loose.is_empty():
		return
	var turn: Transform3D = skeleton.get_bone_global_pose(head) * before.affine_inverse()
	for bone: int in loose:
		skeleton.set_bone_global_pose(bone, turn * skeleton.get_bone_global_pose(bone))
