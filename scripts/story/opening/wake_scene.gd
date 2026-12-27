class_name WakeScene
extends Node3D
## The hero wakes up in their own bed, in the home's loft (assets/story/buildings/home): asleep, called by name, a slow
## blink, sitting up, rubbing both eyes, two quick blinks, and then the player stands on the floor in the same room.
## The one in bed is a copy of the tamer's own model as it is drawn now (whatever look it has), posed by SleepyPose; the
## tamer itself waits unseen where the player will start. Placed in the home's room; its origin is the bed's middle on
## the loft's floor. pose_at() gives any moment, so tests and pictures need not wait for it.

## The bed (build_home.py: bed(k, -3.3, 1.55, -2.3, ...)), from the middle of the room's floor.
const BED: Vector3 = Vector3(-3.3, 1.55, -2.3)
## The hips of whoever lies in it, from the bed; the hips' height on the standing model is read from its skeleton.
const HIPS: Vector3 = Vector3(0.0, 0.64, -0.16)
## On the back, the head to the north: the body's right, up and front in the room.
const LYING: Basis = Basis(Vector3(-1.0, 0.0, 0.0), Vector3(0.0, 0.0, -1.0), Vector3(0.0, -1.0, 0.0))
const BLANKET: String = "res://assets/story/opening/blanket.glb"
## Where the player starts, from the middle of the floor: beside the ladder, turned to the table where Grandpa Rowan
## stands (degrees; 0 looks north).
const START: Vector3 = Vector3(-2.1, 0.0, 0.75)
const START_YAW: float = -40.0

## The waking, in seconds from the last word: each part's start. It is over at DONE.
const OPENS: float = 0.5
const SITS: float = 3.5
const RUBS: float = 5.4
const RUB_ENDS: float = 7.9
const BLINKS: float = 8.7
const DONE: float = 10.0
## The slow blink: [at, how far shut (1 closed)], the way eyes give in twice before they stay open.
const LIDS: Array[Vector2] = [Vector2(0.0, 1.0), Vector2(0.5, 1.0), Vector2(1.2, 0.62), Vector2(1.7, 1.0), Vector2(2.0, 1.0), Vector2(2.7, 0.3),
	Vector2(3.0, 0.95), Vector2(3.2, 0.95), Vector2(3.9, 0.1), Vector2(5.2, 0.15), Vector2(5.6, 1.0), Vector2(8.0, 1.0),
	Vector2(8.35, 0.0), Vector2(8.7, 0.0), Vector2(8.78, 1.0), Vector2(8.9, 0.0), Vector2(9.15, 0.0), Vector2(9.23, 1.0), Vector2(9.35, 0.0)]
## One breath asleep (s).
const BREATH: float = 3.4
## The camera (from the bed): [eye, look at] close on the sleeper, and on the hero sitting up.
const NEAR: Array[Vector3] = [Vector3(0.95, 1.72, 0.6), Vector3(0.0, 0.72, -0.5)]
const SITTING: Array[Vector3] = [Vector3(0.7, 1.85, 1.5), Vector3(0.0, 1.0, -0.2)]
const FOV: float = 36.0
const LAMP_LOW: float = 0.12
## The early light: this share of the room's own exposure.
const EARLY: float = 0.84

var camera: Camera3D
## The hero in bed, and their pose (null when the model has not the bones for it: then the bed scene is left out).
var sleeper: Node3D
var pose: SleepyPose
var _cloth: MeshInstance3D
var _snore: Array[Label3D] = []
## The room's own lamp, turned low while they sleep: it hangs near the loft and would bleach the face. [lamp, its strength].
var _lamps: Array[Array] = []


## The scene for `tamer` in the room whose floor's middle is `room`, with that room's `lamps`; not in the tree yet.
static func make(tamer: Tamer, room: Vector3, lamps: Array[Node]) -> WakeScene:
	var scene := WakeScene.new()
	for lamp: Node in lamps:
		scene._lamps.append([lamp, (lamp as Light3D).light_energy])
	scene.name = "WakeScene"
	scene.position = room + BED
	scene._build(tamer)
	return scene


## The lamp is as it was when this goes.
func _notification(what: int) -> void:
	if what == NOTIFICATION_EXIT_TREE:
		_set_lamps(1.0)


## The camera sees the room by an early light of its own (`room`: the world's look, left as it is).
func early_light(room: Environment) -> void:
	if room == null:
		return
	camera.environment = room.duplicate() as Environment
	camera.environment.tonemap_exposure *= EARLY


func _set_lamps(share: float) -> void:
	for lamp: Array in _lamps:
		if is_instance_valid(lamp[0]):
			(lamp[0] as Light3D).light_energy = float(lamp[1]) * share


func _build(tamer: Tamer) -> void:
	camera = Camera3D.new()
	camera.name = "WakeCamera"
	camera.fov = FOV
	add_child(camera)
	var cover: Node3D = (load(BLANKET) as PackedScene).instantiate() as Node3D
	cover.name = "Blanket"
	add_child(cover)
	for found: Node in cover.find_children("*", "MeshInstance3D", true, false):
		_cloth = found as MeshInstance3D
	var model: Node3D = tamer.look().get_node_or_null("Model") as Node3D
	if model == null:
		return
	sleeper = model.duplicate() as Node3D
	sleeper.name = "Sleeper"
	# Its own clips and move tree would pose it again every frame.
	for found: Node in sleeper.find_children("*", "AnimationMixer", true, false):
		(found as AnimationMixer).active = false
	var bones: Skeleton3D = sleeper.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
	if not SleepyPose.fits(bones):
		push_warning("WakeScene: the tamer's model has not the bones to lie in bed")
		sleeper.free()
		sleeper = null
		return
	add_child(sleeper)
	pose = SleepyPose.new(bones)
	var hips: Vector3 = bones.get_bone_global_rest(bones.find_bone("hips")).origin * model.scale
	sleeper.transform = Transform3D(LYING.scaled(model.scale), HIPS - LYING * hips)
	for i: int in 3:
		var z := Label3D.new()
		z.text = "z"
		z.font_size = 96
		z.outline_size = 22
		z.pixel_size = 0.0012 + 0.0004 * i
		z.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		z.modulate = GameTheme.CREAM
		z.outline_modulate = GameTheme.NIGHT
		add_child(z)
		_snore.append(z)


## The moment `t` seconds after the last word (below 0: still asleep), `clock` seconds of breathing in.
func pose_at(t: float, clock: float) -> void:
	var up: float = clampf((t - SITS) / 1.5, 0.0, 1.0)
	var settle: float = smoothstep(0.0, 1.0, up)
	var asleep: float = 1.0 - clampf(t / OPENS, 0.0, 1.0)
	var breath: float = sin(clock * TAU / BREATH) * (0.4 + 0.6 * asleep)
	if pose != null:
		var rub: float = clampf((t - RUBS) / 0.65, 0.0, 1.0) * (1.0 - clampf((t - RUB_ENDS) / 0.7, 0.0, 1.0))
		# A stir at the name, a nod as sleep pulls once more, then a look round the room.
		var stir: float = sin(clampf((t - 0.2) / 1.4, 0.0, 1.0) * PI) * 7.0
		var nod: float = sin(clampf((t - SITS - 1.1) / 0.9, 0.0, 1.0) * PI) * 9.0
		var look: float = sin(clampf((t - BLINKS - 0.2) / 1.1, 0.0, 1.0) * TAU) * 14.0
		pose.pose(up, rub, maxf(t - RUBS, 0.0), lids_at(t), breath, nod, stir + look)
		_hide_pack()
	if _cloth != null and _cloth.mesh != null:
		_set_shape("sit", settle)
		_set_shape("breathe", (0.5 + 0.5 * breath) * (1.0 - settle))
	for i: int in _snore.size():
		var rise: float = fposmod(clock / 2.4 + i / 3.0, 1.0)
		_snore[i].position = Vector3(0.14 + 0.2 * rise + 0.04 * sin(rise * 9.0), 0.92 + 0.3 * rise, -0.72)
		_snore[i].modulate.a = sin(rise * PI) * asleep
		_snore[i].outline_modulate.a = _snore[i].modulate.a * 0.8
	_set_lamps(LAMP_LOW)
	var near: float = smoothstep(0.0, 1.0, clampf((t - SITS + 0.5) / 2.1, 0.0, 1.0))
	var drift := Vector3(0.0, 0.02, -0.05) * clampf(t / DONE, 0.0, 1.0)
	camera.look_at_from_position(global_position + NEAR[0].lerp(SITTING[0], near) + drift, global_position + NEAR[1].lerp(SITTING[1], near))


## How far shut the eyes are at `t` (LIDS).
static func lids_at(t: float) -> float:
	if t <= LIDS[0].x:
		return LIDS[0].y
	for i: int in range(1, LIDS.size()):
		if t <= LIDS[i].x:
			return lerpf(LIDS[i - 1].y, LIDS[i].y, smoothstep(0.0, 1.0, (t - LIDS[i - 1].x) / (LIDS[i].x - LIDS[i - 1].x)))
	return LIDS[-1].y


func _set_shape(shape: StringName, value: float) -> void:
	var at: int = _cloth.find_blend_shape_by_name(shape)
	if at >= 0:
		_cloth.set_blend_shape_value(at, value)


## Nobody sleeps in a backpack: its bone is made as good as nothing (the pillow is where it would be).
func _hide_pack() -> void:
	var pack: int = pose.skeleton.find_bone("pack")
	if pack >= 0:
		pose.skeleton.set_bone_pose_scale(pack, Vector3.ONE * 0.001)
