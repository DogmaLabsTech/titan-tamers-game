class_name DexModelView
extends Control
## The Titan-dex detail's 3D picture: a titan's 3D model (TitanModel) turning slowly on its own,
## spun by a finger or mouse dragging across it, or by a controller's right stick. Shown in place of
## the card for titans that have a model; DexDetail calls show_titan() and clear().
## It is a hologram (holo.gdshader): it is built from its feet up when it comes (`made`), over the lamp plate of the stage
## behind it (`stage`: holo_stage.gdshader), in the light of its type's home (show_type()). A tap on it, or hello(), makes it
## call out and show off its attack.
## Its own small 3D world (View: lights, camera, the titan on a pivot) and the Hint are built
## by scenes/dex/build_dex.gd. View ignores the pointer, so drags reach this node.

## Degrees a second it turns on its own.
const AUTO_SPEED: float = 34.0
## Degrees a pixel of dragging turns it.
const DRAG_SPEED: float = 0.45
## Degrees a second the right stick turns it, pushed all the way.
const STICK_SPEED: float = 180.0
const STICK_DEADZONE: float = 0.2
## Seconds after a drag or stick push before it starts turning on its own again.
const AUTO_PAUSE: float = 1.5
const HINT_DRAG: String = "Drag to spin"
## A press that moved less than this many pixels is a tap.
const TAP: float = 14.0
## Where the titan's feet and the edge of the ground are in the picture (0 top, 1 bottom).
const FEET: float = 0.845
## How far down the camera looks (degrees), and the shares of the picture the titan fills at most.
const PITCH: float = 12.0
const TALLEST: float = 0.70
const WIDEST: float = 1.02  # (Of its box's corners, which are empty: nothing goes over the edge.)
## Seconds until all of a hologram stands, and how wide its lamp plate may get (shares of the picture's height).
const BUILD: float = 0.95
const PLATE: Vector2 = Vector2(0.24, 0.37)
## How much finer than the screen it is drawn, and the most pixels it may be wide or tall.
const FINER: float = 2.0
const MOST_DRAWN: float = 1500.0
const SHOW_OFF: String = "attack"
const START: float = -24.0
## Where it looks when it says hi (degrees; 0 is straight at the player).
const HELLO_ANGLE: float = -14.0
## How far the camera steps back for that (times its distance).
const STEP_BACK: float = 1.16
## A jump of joy, in seconds.
const CROUCH: float = 0.13
const RISE: float = 0.17
const FALL: float = 0.15
const LAND: float = 0.06
const RECOVER: float = 0.14
const HINT_STICK: String = "Right stick to spin"

var _angle: float = 0.0
var _pause: float = 0.0
## The right stick's sideways push, per controller, from its move events while the view shows (a stick
## already held when the view opens counts once it moves).
var _stick: Dictionary[int, float] = {}
## The stage's look, for its light and the plate (DexDetail gives it).
var stage: ShaderMaterial
var _type: String = "nature"
var _build: Tween
var _pressed_at: Vector2 = Vector2.INF
var _hop: Tween
var _back: float = 1.0
## The titan as it stands, and how far it reaches from its middle as it turns.
var _box: AABB
var _reach: float = 0.0
var _cheer: DexCheer
## Models loaded ahead: path -> the scene, null while it is loading.
var _ahead: Dictionary[String, Resource] = {}
var _dropping: bool = false
## The one on show is a dark one (NightDust).
var _dark: bool = false

@onready var _view: SubViewportContainer = $View
@onready var _viewport: SubViewport = $View/Viewport
@onready var _pivot: Node3D = $View/Viewport/Stage/Pivot
@onready var _titan: TitanModel = $View/Viewport/Stage/Pivot/Titan
@onready var _ground: DexGround = $View/Viewport/Stage/Ground
@onready var _camera: Camera3D = $View/Viewport/Stage/Camera
@onready var _hint: Label = $Hint


func _ready() -> void:
	_cheer = DexCheer.new()
	_cheer.name = "Cheer"
	_cheer.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_cheer)
	move_child(_cheer, _view.get_index() + 1)
	_viewport.use_hdr_2d = MenuIcon.linear_views()
	_view.material = DexLook.holo_look()
	# (A hologram throws no shadow; the photos of scripts/dex/take_photos.gd do.)
	_ground.visible = false
	resized.connect(_fit)
	get_viewport().size_changed.connect(_fit)
	_fit()
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	_on_kind_changed(GameInput.of(self).last_kind)
	# A controller unplugged with its stick pushed sends no release: forget its push.
	Input.joy_connection_changed.connect(_on_joy_connection_changed)
	set_process(false)


## Shows the titan's model, turning; false (and nothing shown) when it has none. The titan already
## on show stays as it is (no reload, same turn). A dark one is asked for by its look_id.
func show_titan(look_id: String) -> bool:
	if visible and not look_id.is_empty() and shown_id() == look_id:
		return true
	var id: String = look_id.trim_suffix(GameTitans.DARK_MARK)
	_dark = id != look_id
	if not TitanModel.has_model(id) or _titan.load_titan(id) != OK:
		clear()
		return false
	LookToon.apply(_titan)
	if _dark:
		NightDust.put_on(_titan)
	_stand()
	_angle = START
	_pause = 0.0
	_apply()
	visible = true
	_frame()
	_build_up()
	set_process(true)
	return true


## It is drawn in light from its feet up.
func _build_up() -> void:
	if _build != null:
		_build.kill()
	_set_look(&"made", 0.0)
	_build = create_tween()
	_build.tween_method(func(to: float) -> void: _set_look(&"made", to), 0.0, 1.0, BUILD).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)


## True once all of it stands.
func is_built() -> bool:
	return _build == null or not _build.is_running()


## Loads these titans' models beside the game, so turning to them does not wait. Only the last ones asked for are kept.
func load_ahead(ids: PackedStringArray) -> void:
	for path: String in _ahead.keys():
		if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_LOADED:
			_ahead[path] = ResourceLoader.load_threaded_get(path)
		if not ids.has(path.get_file().get_basename()) and _ahead[path] != null:
			_ahead.erase(path)
	for id: String in ids:
		var path: String = TitanModel.path_for(id)
		if not _ahead.has(path) and TitanModel.has_model(id) and ResourceLoader.load_threaded_request(path) == OK:
			_ahead[path] = null
	if ids.is_empty() and not _ahead.is_empty() and not _dropping:
		_drop_ahead()


## Drops the ones still loading when the book was closed, as soon as each has come.
func _drop_ahead() -> void:
	_dropping = true
	while is_inside_tree() and not visible and not _ahead.is_empty():
		await get_tree().process_frame
		for path: String in _ahead.keys():
			if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_LOADED:
				ResourceLoader.load_threaded_get(path)
				_ahead.erase(path)
	_dropping = false


## Loads still running end here, so none is left hanging.
func _exit_tree() -> void:
	for path: String in _ahead:
		if _ahead[path] == null:
			ResourceLoader.load_threaded_get(path)
	_ahead.clear()


## The light of its type's home on it.
func show_type(type: String) -> void:
	_type = type
	DexLook.light_stage($View/Viewport/Stage, type)


func _set_look(what: StringName, value: Variant) -> void:
	(_view.material as ShaderMaterial).set_shader_parameter(what, value)


## It calls out, jumps and shows its attack.
func hello() -> void:
	if not visible or shown_id().is_empty():
		return
	GameAudio.of(self).cry(shown_id())
	_titan.play_once(SHOW_OFF)
	_pause = maxf(_pause, AUTO_PAUSE)
	# (Said again in the middle of a jump, it goes on from where it is.)
	var back: float = _back
	var high: float = _pivot.position.y
	var shape: Vector3 = _pivot.scale
	var lean: float = _pivot.rotation.z
	_stand()
	_pivot.position.y = high
	_pivot.scale = shape
	_pivot.rotation.z = lean
	_step_back(back)
	# It looks at the player and jumps for joy, twice; the camera steps back a little, so it stays in the picture.
	_hop = create_tween()
	var turn: float = 0.20
	_hop.tween_method(func(to: float) -> void:
		_angle = to
		_apply(), wrapf(_angle, -180.0, 180.0), HELLO_ANGLE, turn).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_hop.parallel().tween_method(_step_back, back, STEP_BACK, turn).set_trans(Tween.TRANS_SINE)
	_hop.parallel().tween_property(_pivot, "position:y", 0.0, turn).set_trans(Tween.TRANS_SINE)
	_hop.parallel().tween_property(_pivot, "scale", Vector3.ONE, turn).set_trans(Tween.TRANS_SINE)
	_hop.parallel().tween_property(_pivot, "rotation:z", 0.0, turn).set_trans(Tween.TRANS_SINE)
	# Each time: down into its knees, up with a lean to one side, down flat, and up again.
	for jump: Array in [[0.11, 7.0], [0.07, -6.0]]:
		_hop.tween_property(_pivot, "scale", Vector3(1.08, 0.84, 1.08), CROUCH).set_trans(Tween.TRANS_SINE)
		_hop.tween_property(_pivot, "position:y", _box.size.y * float(jump[0]), RISE).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
		_hop.parallel().tween_property(_pivot, "scale", Vector3(0.95, 1.09, 0.95), RISE * 0.7).set_trans(Tween.TRANS_SINE)
		_hop.parallel().tween_property(_pivot, "rotation_degrees:z", float(jump[1]), RISE).set_trans(Tween.TRANS_SINE)
		_hop.tween_property(_pivot, "position:y", 0.0, FALL).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
		_hop.parallel().tween_property(_pivot, "rotation_degrees:z", 0.0, FALL).set_trans(Tween.TRANS_SINE)
		_hop.tween_property(_pivot, "scale", Vector3(1.09, 0.86, 1.09), LAND).set_trans(Tween.TRANS_SINE)
		_hop.tween_property(_pivot, "scale", Vector3.ONE, RECOVER).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_hop.tween_method(_step_back, STEP_BACK, 1.0, 0.45).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	var one: float = CROUCH + RISE + FALL
	_cheer.burst(DexLook.colour_of(_type), [turn + one, turn + 2.0 * one + LAND + RECOVER], FEET)


## Ends a jump at once, the titan back on its feet.
func _stand() -> void:
	if _hop != null:
		_hop.kill()
		_hop = null
	_cheer.stop()
	_pivot.position = Vector3.ZERO
	_pivot.scale = Vector3.ONE
	_pivot.rotation = Vector3(0.0, _pivot.rotation.y, 0.0)
	_back = 1.0


func _step_back(to: float) -> void:
	_back = to
	_aim()


## Hides the view and unloads the model (nothing turns or draws while the card shows).
func clear() -> void:
	visible = false
	set_process(false)
	_stand()
	_stick.clear()
	_titan.titan_id = ""


## The titan on show, by its look_id (empty when none).
func shown_id() -> String:
	return _titan.titan_id + (GameTitans.DARK_MARK if _dark and not _titan.titan_id.is_empty() else "")


## The model's turn in degrees (0 = facing the player).
func angle() -> float:
	return _angle


func _process(delta: float) -> void:
	var push: float = 0.0
	for value: float in _stick.values():
		push += value
	push = clampf(push, -1.0, 1.0)  # two pads pushed together never turn it faster than one
	if absf(push) > STICK_DEADZONE:
		_angle += push * STICK_SPEED * delta
		_pause = AUTO_PAUSE
	elif _pause > 0.0:
		_pause -= delta
	else:
		_angle += AUTO_SPEED * delta
	_angle = fmod(_angle, 360.0)
	_apply()


## A finger, or the mouse with its button held, dragging across the view. Only touch drags are read:
## the project turns mouse drags into touch drags (pointing/emulate_touch_from_mouse), so reading
## mouse motion too would turn the model twice as far.
func _gui_input(event: InputEvent) -> void:
	var press: InputEventMouseButton = event as InputEventMouseButton
	if press != null and press.button_index == MOUSE_BUTTON_LEFT:
		# (A finger's tap comes as a mouse press too.)
		if press.pressed:
			_pressed_at = press.position
		elif press.position.distance_to(_pressed_at) < TAP:
			hello()
		accept_event()
		return
	if event is InputEventScreenDrag:
		_angle = fmod(_angle + (event as InputEventScreenDrag).relative.x * DRAG_SPEED, 360.0)
		_pause = AUTO_PAUSE
		_apply()
		accept_event()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventJoypadMotion and (event as InputEventJoypadMotion).axis == JOY_AXIS_RIGHT_X:
		_stick[event.device] = (event as InputEventJoypadMotion).axis_value


func _apply() -> void:
	_pivot.rotation_degrees.y = _angle


## The picture is drawn finer than the screen and laid on it smaller: that smooths its edges. (MSAA would, too, but
## draws black and white dots round the titans' eyes.)
func _fit() -> void:
	if size.x < 16.0 or size.y < 16.0:
		return
	var screen: float = get_viewport().get_screen_transform().get_scale().x * get_global_transform().get_scale().x
	var finer: float = clampf(FINER * maxf(screen, 1.0), FINER, MOST_DRAWN / maxf(size.x, size.y))
	_viewport.size = Vector2i((size * finer).ceil())
	_view.size = Vector2(_viewport.size)
	_view.scale = size / _view.size
	_frame()


## Measures the model, whatever its size (Bubbo is small, Drageen's wings are wide), with its reach as it turns.
func _frame() -> void:
	if shown_id().is_empty() or size.y < 16.0:
		return
	_box = AABB()
	var first: bool = true
	for node: Node in _titan.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = node as MeshInstance3D
		var b: AABB = (_pivot.global_transform.affine_inverse() * mesh_node.global_transform) * mesh_node.get_aabb()
		_box = b if first else _box.merge(b)
		first = false
	_reach = 0.0
	for x: float in [_box.position.x, _box.end.x]:
		for z: float in [_box.position.z, _box.end.z]:
			_reach = maxf(_reach, Vector2(x, z).length())
	_aim()


## Points the camera at it so it fills the picture, its feet on the painted ground (FEET).
func _aim() -> void:
	if _box.size.y <= 0.0:
		return
	var aspect: float = size.x / size.y
	# How much of the world the picture shows from top to bottom, where the titan stands.
	var tall: float = maxf(_box.size.y / TALLEST, _reach * 2.0 / aspect / WIDEST) * _back
	var away: float = tall * 0.5 / tan(deg_to_rad(_camera.fov) / 2.0) + _reach * 0.4
	var down: float = deg_to_rad(PITCH)
	var middle := Vector3(0.0, _box.position.y + tall * (FEET - 0.5) / cos(down), 0.0)
	_camera.position = middle + Vector3(0.0, sin(down), cos(down)) * away
	_camera.look_at(middle, Vector3.UP)
	_set_look(&"span", Vector2(FEET - _box.size.y / tall * cos(down), FEET))
	_set_look(&"aspect", aspect)
	_set_look(&"tall", size.y)
	if stage != null and is_equal_approx(_back, 1.0):
		stage.set_shader_parameter(&"wide", clampf(_reach / tall * 0.92, PLATE.x, minf(PLATE.y, aspect * 0.40)))


func _on_joy_connection_changed(device: int, _connected: bool) -> void:
	_stick.erase(device)


func _on_kind_changed(kind: String) -> void:
	_hint.text = HINT_STICK if kind == GameInput.CONTROLLER else HINT_DRAG
