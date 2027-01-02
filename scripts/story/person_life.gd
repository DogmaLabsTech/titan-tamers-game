class_name PersonLife
extends SkeletonModifier3D
## The life in a person of the story (StoryFigure) or a room's keeper (RoomLife), over the clips of their model:
## they blink, turn their head to the tamer who comes near, wave once at them, and now and then do a habit of
## their own (the clip `fidget`: a stretch, a scratched head, a stroked beard). Only while someone can see them:
## far away or hidden they hold still and cost nothing. Added to their skeleton by PersonLife.give.

const NAME: String = "PersonLife"
const IDLE: StringName = &"idle"
const FIDGET: StringName = &"fidget"
const WAVE: StringName = &"wave"
const TALK: StringName = &"talk"
const BLINK: StringName = &"blink"
## The blend shape that opens the mouth: while they talk it flaps this fast (a second), in words of WORD seconds.
const MOUTH: StringName = &"talk"
const FLAPS: float = 5.2
const WORD: float = 0.62
## Seconds between blinks and between habits (from, to), and how long one blink takes.
const BLINK_EVERY: Vector2 = Vector2(1.8, 5.2)
const BLINK_TIME: float = 0.17
const FIDGET_EVERY: Vector2 = Vector2(7.0, 16.0)
## A person watches the tamer nearer than this (m), while they are within this turn of their front (degrees); the
## head turns at most HEAD_TURN and HEAD_TILT, this fast (a second).
const WATCH: float = 4.2
const WATCH_ANGLE: float = 100.0
const HEAD_TURN: float = 58.0
const HEAD_TILT: float = 20.0
const HEAD_SPEED: float = 4.0
## The neck's share of a turned head.
const NECK_SHARE: float = 0.35
## Waves at a tamer who comes this near (m), and not again for this long (s).
const GREET: float = 3.4
const GREET_AGAIN: float = 45.0
## Beyond this (m) from the camera, or hidden, the person holds still.
const AWAKE: float = 46.0
const LOOK_AGAIN: float = 0.4
const FADE: float = 0.25

var player: AnimationPlayer
var mesh: MeshInstance3D
## The hat to carry with the head, and where it sits on it at rest.
var hat: Node3D
## Does not wave (a trainer who is about to spot the tamer, a person on the way somewhere).
var quiet: bool = false
var awake: bool = true
## How near (m) the tamer comes before they wave (within WATCH).
var greet: float = GREET
## Says how open their mouth is now (0 to 1), while somebody gives them a voice; below 0 it flaps by itself.
var mouth_from: Callable
var _hat_placed: Transform3D
var _hat_rest: Transform3D
var _hat_known: bool = false
var _blink: int = -1
var _mouth: int = -1
var _open: float = 0.0
var _said: float = 0.0
var _blink_in: float = 1.0
var _blinking: float = -1.0
var _fidget_in: float = 5.0
var _greet_in: float = 0.0
var _check_in: float = 0.0
var _turn: float = 0.0
var _tilt: float = 0.0
var _watched: Node3D
var _asked: bool = false
var _head: int = -1
var _neck: int = -1
var _dice := RandomNumberGenerator.new()


## The life of `person` (a model with the people's skeleton), made the first time; null when it has none.
static func give(person: Node) -> PersonLife:
	for found: Node in person.find_children("*", "Skeleton3D", true, false):
		var bones := found as Skeleton3D
		if bones.find_bone("head") < 0:
			continue
		var out := bones.get_node_or_null(NAME) as PersonLife
		if out == null:
			out = PersonLife.new()
			out.name = NAME
			for node: Node in person.find_children("*", "AnimationPlayer", true, false):
				out.player = node as AnimationPlayer
			for node: Node in person.find_children("*", "MeshInstance3D", true, false):
				if (node as MeshInstance3D).skin != null and (node as MeshInstance3D).get_blend_shape_count() > 0 and out.mesh == null:
					out.mesh = node as MeshInstance3D
			out._head = bones.find_bone("head")
			out._neck = bones.find_bone("neck")
			out._dice.seed = hash(str(person.name)) + person.get_instance_id()
			bones.add_child(out)
			out._start()
		return out
	return null


func _start() -> void:
	_blink = mesh.find_blend_shape_by_name(BLINK) if mesh != null else -1
	_mouth = mesh.find_blend_shape_by_name(MOUTH) if mesh != null else -1
	_blink_in = _dice.randf_range(0.3, BLINK_EVERY.y)
	_fidget_in = _dice.randf_range(2.0, FIDGET_EVERY.y)
	_check_in = _dice.randf_range(0.0, LOOK_AGAIN)
	if player == null:
		return
	for clip: StringName in [IDLE, TALK, &"walk"]:
		if player.has_animation(clip):
			player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
	for clip: StringName in [FIDGET, WAVE]:
		if player.has_animation(clip):
			player.get_animation(clip).loop_mode = Animation.LOOP_NONE
			player.animation_set_next(clip, IDLE)
	if player.has_animation(IDLE):
		player.play(IDLE)
		# No two people breathe in step.
		player.seek(_dice.randf() * player.get_animation(IDLE).length, true)


## Carries `worn` (a child of the person, placed on the head at rest) with the head from now on.
func carry(worn: Node3D) -> void:
	hat = worn
	_hat_placed = worn.transform
	_hat_known = false


## The skeleton's place in the space of the node the hat hangs on.
func _to_person(bones: Skeleton3D) -> Transform3D:
	var out := Transform3D.IDENTITY
	var node: Node = bones
	while node is Node3D and node != hat.get_parent():
		out = (node as Node3D).transform * out
		node = node.get_parent()
	return out


func _process(delta: float) -> void:
	_check_in -= delta
	if _check_in <= 0.0:
		_check_in = LOOK_AGAIN
		_look_who_sees()
	if not awake:
		return
	_blink_step(delta)
	_mouth_step(delta)
	_greet_in = maxf(_greet_in - delta, 0.0)
	_watch(delta)
	if player == null or player.current_animation != IDLE:
		return
	_fidget_in -= delta
	if _fidget_in <= 0.0:
		_fidget_in = _dice.randf_range(FIDGET_EVERY.x, FIDGET_EVERY.y)
		_do(FIDGET)


## Awake when drawn and near enough to be seen; a sleeper's clips stop too.
func _look_who_sees() -> void:
	var camera: Camera3D = get_viewport().get_camera_3d()
	var bones: Skeleton3D = get_skeleton()
	var seen: bool = bones.is_visible_in_tree() and (camera == null or camera.global_position.distance_to(bones.global_position) < AWAKE)
	if seen != awake:
		awake = seen
		if player != null:
			player.active = seen
		active = seen


func _blink_step(delta: float) -> void:
	if _blink < 0:
		return
	if _blinking >= 0.0:
		_blinking += delta
		mesh.set_blend_shape_value(_blink, clampf(1.6 * sin(PI * minf(_blinking / BLINK_TIME, 1.0)), 0.0, 1.0))
		if _blinking >= BLINK_TIME:
			_blinking = -1.0
			mesh.set_blend_shape_value(_blink, 0.0)
		return
	_blink_in -= delta
	if _blink_in <= 0.0:
		# Now and then twice in a row.
		_blink_in = 0.28 if _dice.randf() < 0.16 else _dice.randf_range(BLINK_EVERY.x, BLINK_EVERY.y)
		_blinking = 0.0


## The mouth goes with their voice; without one it opens and shuts while they talk, with a breath between words.
func _mouth_step(delta: float) -> void:
	if _mouth < 0:
		return
	var want: float = 0.0
	var heard: float = mouth_from.call() if mouth_from.is_valid() else -1.0
	if heard >= 0.0:
		want = heard
	elif player != null and player.current_animation == TALK:
		_said += delta
		if fmod(_said, WORD * 3.0) < WORD * 2.5:
			want = 0.25 + 0.75 * absf(sin(PI * FLAPS * _said * (0.8 + 0.2 * sin(_said * 2.3))))
	if _open > 0.0 or want > 0.0:
		_open = move_toward(_open, want, 14.0 * delta)
		mesh.set_blend_shape_value(_mouth, _open)


## Turns the head towards the tamer in reach (and back when they leave), and waves at them once.
func _watch(delta: float) -> void:
	var turn: float = 0.0
	var tilt: float = 0.0
	var tamer: Node3D = _tamer()
	var bones: Skeleton3D = get_skeleton()
	if tamer != null:
		var face: Transform3D = bones.global_transform * bones.get_bone_global_rest(_head)
		var to: Vector3 = tamer.global_position + Vector3(0.0, 1.4, 0.0) - face.origin
		var flat := Vector2(to.x, to.z)
		var front: Vector3 = _front(bones)
		var angle: float = rad_to_deg(Vector3(front.x, 0.0, front.z).signed_angle_to(Vector3(to.x, 0.0, to.z), Vector3.UP))
		if flat.length() < WATCH and flat.length() > 0.2 and absf(angle) < WATCH_ANGLE:
			turn = clampf(angle, -HEAD_TURN, HEAD_TURN)
			tilt = clampf(rad_to_deg(atan2(to.y, flat.length())), -HEAD_TILT, HEAD_TILT)
			if flat.length() < greet and _greet_in <= 0.0 and not quiet and player != null and player.current_animation == IDLE:
				_greet_in = GREET_AGAIN
				_do(WAVE)
	var share: float = 1.0 - exp(-HEAD_SPEED * delta)
	_turn = lerpf(_turn, turn, share)
	_tilt = lerpf(_tilt, tilt, share)


## The way the person faces: their toes' (a foot's bone runs from the ankle to the toes), whichever way the model is turned.
func _front(bones: Skeleton3D) -> Vector3:
	return (bones.global_transform.basis * bones.get_bone_global_rest(bones.find_bone("foot.L")).basis.y).normalized()


## The tamer of the world this person stands in (a node "Tamer" beside one of the nodes they are in).
func _tamer() -> Node3D:
	if is_instance_valid(_watched) or _asked:
		return _watched if is_instance_valid(_watched) else null
	_asked = true
	var node: Node = get_parent()
	while node != null and _watched == null:
		_watched = node.get_node_or_null(^"Tamer") as Node3D
		node = node.get_parent()
	return _watched


func _do(clip: StringName) -> void:
	if player != null and player.has_animation(clip):
		player.play(clip, FADE)


func _process_modification_with_delta(_delta: float) -> void:
	var bones: Skeleton3D = get_skeleton()
	if bones == null:
		return
	if absf(_turn) + absf(_tilt) > 0.05:
		var side: Vector3 = (bones.global_transform.basis.inverse() * _front(bones)).cross(Vector3.UP).normalized()
		for part: Array in [[_neck, NECK_SHARE], [_head, 1.0 - NECK_SHARE]]:
			if int(part[0]) < 0:
				continue
			var share: float = part[1]
			var pose: Transform3D = bones.get_bone_global_pose(part[0])
			pose.basis = Basis(Vector3.UP, deg_to_rad(_turn * share)) * Basis(side, deg_to_rad(_tilt * share)) * pose.basis
			bones.set_bone_global_pose(part[0], pose)
	if is_instance_valid(hat):
		if not _hat_known:  # not in carry(): a skeleton outside the tree does not know its bones' places yet
			_hat_known = true
			_hat_rest = (_to_person(bones) * bones.get_bone_global_rest(_head)).affine_inverse() * _hat_placed
		hat.transform = _to_person(bones) * bones.get_bone_global_pose(_head) * _hat_rest
