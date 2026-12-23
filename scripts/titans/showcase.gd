class_name TitanShowcase
extends Node3D
## The titan showcase: a titan's block-out on the left, its finished model on the right, both on a slow
## turntable under soft studio light, both playing idle. Built by scenes/titans/build_showcase.gd
## (Diamondknite beside its block-out); show_titan() shows any other titan, beside its
## block-out when assets/titans/compare/<id>-old.glb exists, alone in the middle when not.
## Screenshots and the turntable video come from tests/titans/capture_showcase.gd.

## The block-outs call their idle clip this too.
const OLD_IDLE: String = "idle"
## Where a titan's block-out is kept.
const OLD_PATH: String = "res://assets/titans/compare/%s-old.glb"
const OLD_CAPTION: String = "Block-out"
const NEW_CAPTION: String = "Finished"
## Space between the two models and round the edges of the view (metres).
const GAP: float = 0.5
## The stands' radius (scenes/titans/build_showcase.gd).
const STAND_RADIUS: float = 1.0

## Degrees a second the turntables turn (0 stops them).
@export var turn_speed: float = 20.0

var _angle: float = 0.0


func _ready() -> void:
	_play_old_idle()
	_apply()
	_frame()
	# The camera distance depends on the window's shape: fit again when it changes.
	if not get_viewport().size_changed.is_connected(_frame):
		get_viewport().size_changed.connect(_frame)


func _process(delta: float) -> void:
	if turn_speed != 0.0:
		_angle = fmod(_angle + turn_speed * delta, 360.0)
		_apply()


## Shows a titan, beside its block-out: old_path, or else the one in OLD_PATH when there
## is one (else the titan stands alone in the middle). OK, or the TitanModel's error.
## A titan without a model is refused before anything changes: the titan on show stays.
func show_titan(id: String, old_path: String = "") -> Error:
	if not TitanModel.has_model(id):
		return ERR_FILE_NOT_FOUND
	var err: Error = new_model().load_titan(id)
	if err != OK:
		return err
	var old_pivot: Node3D = get_node("OldPivot") as Node3D
	var old: Node = old_pivot.get_node_or_null("OldTitan")
	if old != null:
		old_pivot.remove_child(old)
		old.queue_free()
	var path: String = old_path if not old_path.is_empty() else OLD_PATH % id
	var has_old: bool = false
	if not old_path.is_empty() and not ResourceLoader.exists(old_path):
		push_warning("TitanShowcase: no older model at '%s'; the titan stands alone" % old_path)
	elif ResourceLoader.exists(path):
		var model: Node3D = _instance_3d(path)
		has_old = model != null
		if has_old:
			model.name = "OldTitan"
			old_pivot.add_child(model)
			_play_old_idle()
		else:
			push_warning("TitanShowcase: '%s' is not a 3D model; the titan stands alone" % path)
	for part: String in ["OldPivot", "OldStand", "OldLabel"]:
		(get_node(part) as Node3D).visible = has_old
	_frame()
	return OK


## The scene at path as a 3D node, or null when it is no scene or its root is not 3D.
func _instance_3d(path: String) -> Node3D:
	var scene: PackedScene = load(path) as PackedScene
	if scene == null:
		return null
	var root: Node = scene.instantiate()
	if root is Node3D:
		return root as Node3D
	root.free()
	return null


## The captions under the two stands.
func set_captions(old_caption: String, new_caption: String) -> void:
	(get_node("OldLabel") as Label3D).text = old_caption
	(get_node("NewLabel") as Label3D).text = new_caption


## Turns both models to the same angle (0 = facing the camera, -90 = showing their right side).
func set_angle(degrees: float) -> void:
	_angle = degrees
	_apply()


func angle() -> float:
	return _angle


## The finished titan (a TitanModel).
func new_model() -> TitanModel:
	return get_node("NewPivot/Titan") as TitanModel


func _apply() -> void:
	for pivot: String in ["OldPivot", "NewPivot"]:
		(get_node(pivot) as Node3D).rotation_degrees.y = _angle


func _play_old_idle() -> void:
	var old_player: AnimationPlayer = _first_player(get_node("OldPivot"))
	if old_player != null and old_player.has_animation(OLD_IDLE):
		old_player.get_animation(OLD_IDLE).loop_mode = Animation.LOOP_LINEAR
		old_player.play(OLD_IDLE)
	elif get_node("OldPivot").get_child_count() > 0:
		push_warning("TitanShowcase: the older model has no '%s' clip; it stands still" % OLD_IDLE)


## Places the stands so the models never overlap however they turn, and pulls the camera back far
## enough to see them whole (a small Bubbo and a wide-winged Drageen need different framing).
func _frame() -> void:
	var has_old: bool = (get_node("OldPivot") as Node3D).visible and get_node("OldPivot").get_child_count() > 0
	var new_box: AABB = _bounds(get_node("NewPivot"))
	var old_box: AABB = _bounds(get_node("OldPivot")) if has_old else AABB()
	var new_reach: float = maxf(_reach(new_box), STAND_RADIUS)
	var old_reach: float = maxf(_reach(old_box), STAND_RADIUS) if has_old else 0.0
	var new_x: float = (new_reach + GAP / 2.0) if has_old else 0.0
	var old_x: float = -(old_reach + GAP / 2.0)
	for side: Array in [["New", new_x], ["Old", old_x]]:
		for part: String in ["Pivot", "Stand", "Label"]:
			var node: Node3D = get_node(str(side[0]) + part) as Node3D
			node.position.x = side[1]
	var width: float = (new_x + new_reach) - ((old_x - old_reach) if has_old else -new_reach)
	var height: float = maxf(maxf(new_box.end.y, old_box.end.y) + 0.4, 2.2)  # never so close that the stand and its caption leave the view
	var camera: Camera3D = get_node("Camera") as Camera3D
	var half_fov: float = deg_to_rad(camera.fov) / 2.0
	var aspect: float = 16.0 / 9.0 if get_viewport() == null else get_viewport().get_visible_rect().size.aspect()
	# + half a reach: the models also turn towards the camera
	var distance: float = maxf(height / 2.0 / tan(half_fov), width / 2.0 / (tan(half_fov) * aspect)) + new_reach * 0.5
	var centre_x: float = ((new_x + new_reach) + ((old_x - old_reach) if has_old else -new_reach)) / 2.0
	camera.position = Vector3(centre_x, height * 0.5, distance)
	camera.rotation_degrees = Vector3(-5.0, 0, 0)


## The farthest a model reaches from its turntable's axis (its half-width once it turns).
func _reach(box: AABB) -> float:
	if box.size == Vector3.ZERO:
		return 0.0
	var corners: float = 0.0
	for x: float in [box.position.x, box.end.x]:
		for z: float in [box.position.z, box.end.z]:
			corners = maxf(corners, Vector2(x, z).length())
	return corners


## The rest-pose bounds of the meshes under a pivot, in the pivot's space.
func _bounds(pivot: Node) -> AABB:
	var box := AABB()
	var first: bool = true
	for node: Node in pivot.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = node as MeshInstance3D
		var local: Transform3D = (pivot as Node3D).global_transform.affine_inverse() * mesh_node.global_transform
		var b: AABB = local * mesh_node.get_aabb()
		box = b if first else box.merge(b)
		first = false
	return box


func _first_player(node: Node) -> AnimationPlayer:
	var players: Array[Node] = node.find_children("*", "AnimationPlayer", true, false)
	return players.front() as AnimationPlayer if not players.is_empty() else null
