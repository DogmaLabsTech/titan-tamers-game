class_name TeamStage
extends Control
## The big picture of a titan: its own 3D model, alive, standing in its type's painted place, in that place's light,
## with grass, stones or crystals before its feet. Drag it with a finger or the mouse (or push the right stick) to turn
## it; a tap makes it show off its attack and call out. A worn-out one sleeps: eyes shut, head down, Zzz.

## How high a titan of each stage stands (a share of the picture): a kaiju fills it, a little one does not. In a wide
## picture, which is low, all stand higher.
const TALL: Array[float] = [0.62, 0.71, 0.78]
const TALL_WIDE: Array[float] = [0.74, 0.79, 0.83]
const WIDE_FROM: float = 1.3
## The most of the picture's width it takes.
const WIDEST: float = 0.96
## Where its feet are (0 top, 1 bottom) in a wide picture and in a tall one (which shows its place from nearer).
const FEET: float = 0.88
const FEET_TALL: float = 0.80
const SEEN_TALL: float = 0.76
const SEEN: float = 0.95
## What grows before the feet is seen from this much nearer.
const NEAR: float = 0.78
## Nearer still in a narrow picture and where the grass is short: some of it stands before the feet.
const NEAR_NARROW: float = 0.56
const NEAR_OF: Dictionary[String, float] = {"cosmic": 0.58}
## It steps back this much while words are on the picture.
const STEP_BACK: float = 0.18
## The painting's own height where feet stand.
const GROUND: float = 0.84
## A square or tall picture cannot show a whole painting: it is centred here, on what makes the place (0 left, 1 right).
const HEART: Dictionary[String, float] = {"fire": 0.47, "water": 0.37, "nature": 0.34, "storm": 0.62, "cosmic": 0.64}
## The same for a narrow one, where that would be only a cloud.
const HEART_NARROW: Dictionary[String, float] = {"storm": 0.78}
const NARROW: float = 0.75
## These hop on the spot: so far down (a share of their height) that they touch the ground between two hops.
const SINK: Dictionary[String, float] = {"zaplet": 0.05}
## The camera looks down this much (radians).
const DOWN: float = 0.15
const SWAY: float = 0.42
const DRAG: float = 0.012
const STICK: float = 2.8
const DEADZONE: float = 0.2
## Seconds after a turn before it moves by itself again.
const LET_GO: float = 1.6
## A press that moved less than this many pixels is a tap.
const TAP: float = 12.0
## So many models are kept while the page is open, the ones seen last.
const KEEP: int = 6
const CORNER: float = 20.0
const DIM: float = 0.38
## How far a sleeping one breathes.
const BREATH: float = 0.028

var back: TextureRect
var front: TextureRect
var picture: TextureRect
var view: SubViewport
var camera: Camera3D
## What stands there now (its model comes into it as soon as it is read).
var subject: Node3D
var species: GameTitans.Titan
var asleep: bool = false
## By key (TeamStudio.key_of): a sleeping titan is a model of its own.
var _stands: Dictionary[String, Node3D] = {}
## The keys, the one seen last at the end.
var _order: Array[String] = []
var _boxes: Dictionary[String, AABB] = {}
## The titans that may be asked for next: their models are read already, so they come at once.
var soon: Array[String] = []
## The titan whose model is being read for it ("": none).
var waits_for: String = ""
var _way: float = 0.0
var _snores: Array[Label] = []
var _snore_at: Vector2 = Vector2(0.6, 0.3)
var _time: float = 0.0
var _spin: float = 0.0
var _held: float = 0.0
var _moved: float = 0.0
var _pop: Tween
var _pan: Tween
var _from: float = 1.0
var _back: float = 0.0
var _back_to: float = 0.0
## Whose place is painted now (_key).
var _placed: String = ""
var _pressed: bool = false
var _dim: float = 0.0
var _dimming: Tween
var _rim_way: Vector2 = Vector2.ZERO
var _stepping: Tween


static func make() -> TeamStage:
	var made := TeamStage.new()
	made.name = "Stage"
	made._build()
	return made


func _build() -> void:
	add_to_group(TeamStudio.STAGES)
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	back = TeamLook.place("", false, CORNER)
	TeamLook.set_look(back, &"alive", 1.0)
	add_child(back)
	view = TeamStudio.view(Vector2i(64, 64))
	view.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	add_child(view)
	camera = Camera3D.new()
	camera.name = "Camera"
	camera.fov = 24.0
	view.add_child(camera)
	picture = TextureRect.new()
	picture.name = "Picture"
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.texture = view.get_texture()
	var look := ShaderMaterial.new()
	look.shader = load(TeamFace.CUT) as Shader
	look.set_shader_parameter(&"linear_light", TeamStudio.linear())
	look.set_shader_parameter(&"radius", CORNER)
	picture.material = look
	add_child(picture)
	front = TeamLook.place("", true, CORNER)
	TeamLook.set_look(front, &"sway", 0.004)
	add_child(front)
	for k: int in 3:
		var z: Label = TeamLook.plump(TeamLook.light("Snore%d" % k, "Z", 34 + k * 14, Color(0.86, 0.93, 1.0)), Color(0.20, 0.26, 0.52))
		z.visible = false
		add_child(z)
		_snores.append(z)
	resized.connect(_fit)
	visibility_changed.connect(func() -> void:
		view.process_mode = Node.PROCESS_MODE_INHERIT if is_visible_in_tree() else Node.PROCESS_MODE_DISABLED)


func _fit() -> void:
	view.size = Vector2i(maxi(16, roundi(size.x * 1.4)), maxi(16, roundi(size.y * 1.4)))
	TeamLook.set_look(picture, &"size", size)
	_frame_place()
	_aim()


## Which part of the paintings is seen: never past their edges.
func _frame_place() -> void:
	if size.y < 2.0:
		return
	var share: float = SEEN_TALL if _tall() else SEEN
	for layer: TextureRect in [back, front]:
		var narrow: bool = size.x < size.y * NARROW
		var near: float = NEAR_NARROW if narrow else (NEAR_OF.get(species.type, NEAR) if species != null else NEAR)
		var tall: float = share * (near if layer == front else 1.0)
		var half: float = minf(tall * size.x / size.y / 1.5, 0.97) / 2.0
		var heart: float = HEART.get(species.type, 0.5) if species != null else 0.5
		if species != null and narrow:
			heart = HEART_NARROW.get(species.type, heart)
		var under: float = (1.0 - _feet()) * tall
		var at := Vector2(clampf(heart, half + 0.005, 0.995 - half), minf(GROUND, 0.99 - under) if layer == back else 0.99)
		TeamLook.set_look(layer, &"focus", at)
		TeamLook.set_look(layer, &"anchor", Vector2(0.5, _feet() if layer == back else 1.0))
		TeamLook.set_look(layer, &"seen", tall)


func _tall() -> bool:
	return size.x < size.y * 0.85


func _feet() -> float:
	return FEET_TALL if _tall() else FEET


## Words come onto the picture (or go): the titan steps back from them.
func step_back(on: bool) -> void:
	var to: float = STEP_BACK if on else 0.0
	if to == _back_to:
		return
	_back_to = to
	if _stepping != null:
		_stepping.kill()
	if not is_inside_tree():
		_back = to
		return
	_stepping = create_tween()
	_stepping.tween_method(func(share: float) -> void:
		_back = share
		_aim(), _back, to, 0.28).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## Shows a titan. way: which side the place slides in from (1 right, -1 left, 0 not at all). Its place is there at
## once, and it springs up in it as soon as its model is read.
func show_titan(of_species: GameTitans.Titan, worn_out: bool = false, way: float = 0.0) -> void:
	if species == of_species and asleep == worn_out:
		return
	species = of_species
	asleep = worn_out
	_way = way
	waits_for = ""
	if _stands.has(_key()):
		_switch()
	elif DisplayServer.get_name() == "headless" or not TitanModel.has_model(species.id) or TeamStudio.has_read(species.id):
		_stand_up()
	else:
		_put_place()
		_show_only("")
		waits_for = species.id
		TeamStudio.read(species.id, true)


## Reads the models of `ids` ahead.
func read_ahead(ids: Array[String]) -> void:
	soon = ids
	if DisplayServer.get_name() != "headless":
		for id: String in ids:
			if TitanModel.has_model(id):
				TeamStudio.read(id)


## Has TeamStudio to keep the model of `id` for it?
func wants(id: String) -> bool:
	return waits_for == id or soon.has(id)


func _key() -> String:
	return TeamStudio.key_of(species.look_id(), asleep)


func _put_place() -> void:
	if _placed == _key():
		return
	if not _placed.is_empty():
		_fade_old()
	_placed = _key()
	TeamLook.put_place(back, species.type)
	TeamLook.put_place(front, species.type, true)
	TeamStudio.shine(view, species.type)
	var air: Array = TeamStudio.AIR.get(species.type, TeamStudio.AIR["nature"])
	TeamLook.set_look(picture, &"air", air[0])
	TeamLook.set_look(picture, &"ground", air[1])
	TeamLook.set_look(picture, &"haze", air[2])
	_frame_place()
	var rim: Array = TeamStudio.RIM.get(species.type, TeamStudio.RIM["nature"])
	_rim_way = rim[0]
	TeamLook.set_look(picture, &"rim", rim[1])
	_dim_to(DIM if asleep else 0.0)
	_slide_place(_way)


## Evening falls over the picture (or goes).
func _dim_to(to: float) -> void:
	if _dimming != null:
		_dimming.kill()
	var show: Callable = func(dim: float) -> void:
		_dim = dim
		for layer: CanvasItem in [back, picture, front]:
			TeamLook.set_look(layer, &"dim", dim)
	if not is_inside_tree():
		show.call(to)
		return
	_dimming = create_tween()
	_dimming.tween_method(show, _dim, to, 0.35)


## The place there was goes softly.
func _fade_old() -> void:
	if not is_inside_tree():
		return
	var old := TextureRect.new()
	old.name = "Old"
	old.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	old.mouse_filter = Control.MOUSE_FILTER_IGNORE
	old.set_anchors_preset(Control.PRESET_FULL_RECT)
	old.texture = back.texture
	old.material = back.material.duplicate() as Material
	back.add_sibling(old)
	var tween: Tween = old.create_tween()
	tween.tween_property(old, "modulate:a", 0.0, 0.22)
	tween.tween_callback(old.queue_free)


## Makes the titan's stand: its model (or its card's picture), one high, on its own shadow.
func _stand_up() -> void:
	var stand := Node3D.new()
	stand.name = "Stand"
	view.add_child(stand)
	var figure: Node3D
	var made := TitanModel.new()
	if TitanModel.has_model(species.id) and made.load_titan(species.id) == OK:
		if asleep:
			TeamSleep.put(made, species.id)
		TeamStudio.dress(made, species, false)
		figure = made
	else:
		made.free()
		figure = TitanFigure.make(species, 1.0)
	stand.add_child(figure)
	var box: AABB = TeamStudio.bounds(figure)
	if box.size.y <= 0.0:
		box = AABB(Vector3(-0.5, 0.0, -0.3), Vector3(1.0, 1.0, 0.6))
	var shadow: MeshInstance3D = TeamGround.make(_key(), figure, box, TeamStudio.LIGHT.get(species.type, TeamStudio.LIGHT["nature"])[4])
	figure.scale *= 1.0 / box.size.y
	# One that floats (its idle lifts it) starts from the ground here.
	figure.position.y -= maxf(0.0, box.position.y) / box.size.y + SINK.get(species.id, 0.0)
	stand.add_child(shadow)
	shadow.transform = Transform3D(Basis.from_scale(Vector3.ONE / box.size.y), shadow.position / box.size.y)
	stand.set_meta(&"tall", box.size.y)
	_stands[_key()] = stand
	_boxes[_key()] = AABB(Vector3(box.position.x, minf(box.position.y, 0.0), box.position.z) / box.size.y, box.size / box.size.y)
	_switch()


## The titan asked for comes on, in its place.
func _switch() -> void:
	var now: String = _key()
	_put_place()
	_show_only(now)
	_order.erase(now)
	_order.append(now)
	while _order.size() > KEEP:
		var old: String = _order.pop_front()
		_stands[old].queue_free()
		_stands.erase(old)
		_boxes.erase(old)
	_time = 0.0
	_spin = 0.0
	_held = 0.0
	if model() != null and model().animation_player() != null:
		model().animation_player().speed_scale = 0.4 if asleep else 1.0
		# Left in the middle of its attack, it does not go on with it.
		model().animation_player().play(TitanModel.IDLE)
	_come()


## Of the stands there are only this one is seen, and moves ("": none).
func _show_only(now: String) -> void:
	for key: String in _stands:
		_stands[key].visible = key == now
		_stands[key].process_mode = Node.PROCESS_MODE_INHERIT if key == now else Node.PROCESS_MODE_DISABLED
	subject = _stands.get(now)
	for z: Label in _snores:
		z.visible = asleep and subject != null
		z.modulate.a = 0.0


## The model standing there, or null (not read yet, or the titan has none).
func model() -> TitanModel:
	return subject.get_child(0) as TitanModel if subject != null and subject.get_child_count() > 0 else null


## It is there: it springs up from the ground.
func _come() -> void:
	_aim()
	if not is_inside_tree():
		return
	if _pop != null:
		_pop.kill()
	# Squashed, up a little too high, and settled.
	_from = 0.62
	picture.modulate.a = 0.0
	_pop = create_tween()
	_pop.tween_property(self, "_from", 1.07, 0.16).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_pop.parallel().tween_property(picture, "modulate:a", 1.0, 0.10)
	_pop.tween_property(self, "_from", 0.97, 0.10).set_trans(Tween.TRANS_SINE)
	_pop.tween_property(self, "_from", 1.0, 0.10).set_trans(Tween.TRANS_SINE)


func _slide_place(way: float) -> void:
	if _pan != null:
		_pan.kill()
	var to: Callable = func(x: float) -> void:
		TeamLook.set_look(back, &"slide", x * 0.05)
		TeamLook.set_look(front, &"slide", x * 0.12)
	if way == 0.0 or not is_inside_tree():
		to.call(0.0)
		return
	_pan = create_tween()
	_pan.tween_method(to, -way, 0.0, 0.42).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## Puts the camera so that all of the titan is in the picture, its feet at _feet(), whatever the page's shape.
func _aim() -> void:
	if species == null or subject == null or not _boxes.has(_order[-1]) or size.y < 2.0:
		return
	var box: AABB = _boxes[_order[-1]]
	var aspect: float = size.x / size.y
	# How wide it can get as it sways, and how much of the ground before it is in the picture.
	var wide: float = maxf(box.size.x, box.size.x * cos(SWAY) + box.size.z * sin(SWAY))
	var tall: float = (TALL_WIDE if aspect > WIDE_FROM else TALL)[clampi(species.stage, 1, 3) - 1]
	var seen: float = maxf(1.0 / tall, wide / aspect / WIDEST) / (1.0 - _back)
	var half: float = tan(deg_to_rad(camera.fov / 2.0))
	var away: float = seen / 2.0 / half + box.size.z * 0.5
	var basis := Basis(Vector3.RIGHT, -DOWN)
	# Straight ahead of the camera is (feet - 0.5) of the picture above the feet.
	var up: float = (_feet() - _back - 0.5) * 2.0 * half * away
	camera.transform = Transform3D(basis, basis * Vector3(0.0, up, away))
	TeamLook.set_look(picture, &"feet", _feet() - _back)
	TeamLook.set_look(picture, &"rim_way", _rim_way * 5.0 / size)
	_snore_at = Vector2(0.5 + 0.22 / seen / aspect, _feet() - _back - 0.74 / seen)


func _process(delta: float) -> void:
	if species == null or not is_visible_in_tree():
		return
	if not waits_for.is_empty():
		if TeamStudio.has_read(waits_for):
			waits_for = ""
			_stand_up()
		else:
			TeamStudio.read(waits_for, true)  # (Asked for until it is there; asking twice costs nothing.)
	if subject == null:
		return
	_time += delta
	var push: float = 0.0
	for pad: int in Input.get_connected_joypads():
		push += Input.get_joy_axis(pad, JOY_AXIS_RIGHT_X)
	if absf(push) > DEADZONE:
		_spin += clampf(push, -1.0, 1.0) * STICK * delta
		_held = LET_GO
	elif _held > 0.0:
		_held -= 0.0 if _pressed else delta
	elif not asleep:
		_spin = lerp_angle(_spin, sin(_time * 0.7) * SWAY, minf(1.0, delta * 3.0))
	var high: float = _from * (1.0 + BREATH * sin(_time * 1.9) if asleep else 1.0)
	var wide: float = 1.0 + (1.0 - high) * 0.45
	subject.transform = Transform3D(Basis(Vector3.UP, _spin).scaled(Vector3(wide, high, wide)), Vector3.ZERO)
	_follow_hop()
	if asleep:
		# One Z after the other goes up from its head, bigger as it goes.
		for k: int in _snores.size():
			var t: float = fposmod(_time / 3.6 - k / 3.0, 1.0)
			_snores[k].position = size * (_snore_at + Vector2(0.03 + 0.11 * t + 0.012 * sin(t * 9.0), -0.02 - 0.20 * t)) - _snores[k].size / 2.0
			_snores[k].pivot_offset = _snores[k].size / 2.0
			_snores[k].scale = Vector2.ONE * (0.45 + 0.65 * t)
			_snores[k].rotation = 0.16 * sin(t * 7.0)
			_snores[k].modulate.a = smoothstep(0.0, 0.15, t) * smoothstep(1.0, 0.75, t)


## Its shadow grows smaller and fainter as it leaves the ground.
func _follow_hop() -> void:
	var made: TitanModel = model() if subject.has_node("Shadow") else null
	if made == null or asleep:
		return
	var bones: Skeleton3D = made.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D if not subject.has_meta(&"bones") else subject.get_meta(&"bones") as Skeleton3D
	if bones == null or bones.get_bone_count() < 2:
		return
	subject.set_meta(&"bones", bones)
	var hips: int = bones.find_bone("hips")
	if hips < 0:
		hips = 1  # one without legs: its body, ball or cloud, right after the root
	var up: float = (bones.get_bone_global_pose(hips).origin.y - bones.get_bone_global_rest(hips).origin.y) / float(subject.get_meta(&"tall")) - 0.04
	var shadow := subject.get_node("Shadow") as MeshInstance3D
	var share: float = clampf(up * 5.0, 0.0, 1.0)
	(shadow.material_override as StandardMaterial3D).albedo_color.a = 1.0 - share * 0.55
	(shadow.mesh as PlaneMesh).size = Vector2.ONE * float(shadow.get_meta(&"wide")) * (1.0 - share * 0.22)


func _gui_input(event: InputEvent) -> void:
	var press := event as InputEventMouseButton
	if press != null and press.button_index == MOUSE_BUTTON_LEFT:
		_pressed = press.pressed
		if _pressed:
			_moved = 0.0
		elif _moved < TAP:
			hello()
		accept_event()
	var move := event as InputEventMouseMotion
	if move != null and move.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_moved += move.relative.length()
		if _moved >= TAP:
			_spin += move.relative.x * DRAG
			_held = LET_GO
		accept_event()


## It shows off its attack and calls out. (Not a worn-out one: let it sleep.)
func hello() -> void:
	if asleep or species == null or not waits_for.is_empty():
		return
	if model() != null:
		model().play_once("attack")
	if is_inside_tree() and has_node("/root/Audio"):
		GameAudio.of(self).cry(species.look_id())
