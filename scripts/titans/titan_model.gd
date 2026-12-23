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
## The name the loaded model gets under this node.
const MODEL_NODE: String = "Model"
## Mesh points lower than this (metres, at rest) are the ones that can touch the ground: paws, feet.
const CONTACT_HEIGHT: float = 0.05
## Models whose own moves reach below the ground (Diamondknite's
## attack by 8 cm): never lifted during a blend, so their moves play as they were made.
const NOT_LIFTED: Array[String] = ["diamondknite"]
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
## True from play_once (or idle coming back) until the new move is BLEND seconds in.
var _blending: bool = false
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
	_contacts = [] if NOT_LIFTED.has(id) else _contact_points(model, _skeleton)
	_player.mixer_applied.connect(_keep_on_ground)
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
## LOOPS (walk) repeats until another move starts. It blends in over BLEND seconds, and idle blends
## back the same way. False if there is no such move.
func play_once(animation: String) -> bool:
	if _player == null or not _player.has_animation(animation):
		return false
	_player.play(animation, BLEND)
	_blending = true
	return true


## Shows a move frozen `at` seconds in (for a still picture): no blend, so the still is the move
## itself and not idle (a blend never advances while the player is stopped). False if there is no
## such move.
func hold(animation: String, at: float) -> bool:
	if _player == null or not _player.has_animation(animation):
		return false
	_player.stop()
	_player.play(animation)
	_player.seek(at, true)
	_player.speed_scale = 0.0
	_blending = false
	_keep_on_ground()
	return true


func _on_finished(animation: StringName) -> void:
	if animation != IDLE:
		_player.play(IDLE, BLEND)
		_blending = true


## While a move blends in or idle blends back, two standing poses mix and a paw can dip below the
## ground (Blazehound's by up to 1.4 cm): lifts the model just enough that no low point is below
## it. Each move alone keeps to the ground, so outside a blend the model stays where it is.
func _keep_on_ground() -> void:
	if _model == null or _skeleton == null or _contacts.is_empty():
		return
	if _blending and _player.current_animation_position >= BLEND:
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
