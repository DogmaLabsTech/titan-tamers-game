class_name MenuStage
extends Control
## The big picture of a page: an item, a badge or a titan in 3D, moving, in a painted scene with slow
## beams of light. Drag it with a finger or the mouse to turn it, tap it to make it jump. show_item() and show_titan() change
## what stands there; each model is made once and kept while the page is open.

const FILL: float = 0.7
## An item sways this far each way (radians), so flat things (the charm, a badge) never show their edge.
const SWAY: float = 0.62
const SWAY_SPEED: float = 0.9
const DRAG: float = 0.012
## Seconds after a drag before it goes back to moving by itself.
const LET_GO: float = 1.6
## A press that moved less than this many pixels is a tap.
const TAP: float = 12.0
const TITAN_TALL: float = 1.0
const FULL: float = 100.0
## Where an item's foot stands in the picture (0 top, 1 bottom).
const FEET: float = 0.86
## Pouring: how far it leans back first, how far it is tipped on its way, when it starts to run and when it is
## empty (radians), and the seconds each part of it takes.
const LEAN: float = -0.2
const ON_ITS_WAY: float = 1.15
const TIP: float = 1.85
const EMPTY_TIP: float = 2.4
const POP_TIME: float = 0.14
const LEAN_TIME: float = 0.08
const FLY_TIME: float = 0.34
const TIP_TIME: float = 0.12
const LAST_DROP: float = 0.10
const BACK_TIME: float = 0.32
const SLIDE_TIME: float = 0.2
## How big the bottle is while it pours over a titan's picture, and how high its mouth is over it (pixels).
const POUR_SIZE: float = 0.74
const OVER: float = 10.0
## The ring a badge stands in on its stage: its middle's distance and its thickness, in badges.
const CUP: Vector2 = Vector2(0.125, 0.05)
const KNOLL: String = "knoll"
## Blades of grass across a meadow picture, before the feet.
const BLADES: float = 34.0

var scene: MenuScene
var picture: TextureRect
var view: SubViewport
var camera: Camera3D
var subject: Node3D
## What stands there: an item id, or "titan:<species id>".
var showing: String = ""
var locked: bool = false
var _made: Dictionary[String, Node3D] = {}
var _bottles: Dictionary[String, MenuBottle] = {}
var _fill: DirectionalLight3D
var _knoll: Node3D
var _cup: Node3D
var _time: float = 0.0
## Frames since it was made.
var _drawn: int = 0
var _spin: float = 0.0
var _held: float = 0.0
## How far the item is tipped over (radians) while it is poured, how much smaller it is drawn then so all of it
## stays in the picture, and where its middle goes.
var _tip: float = 0.0
var _tip_size: float = 0.8
var _tip_move: Vector3 = Vector3.ZERO
## How much of the bottle is still full while it is poured.
var _left: float = 0.0
## The height of its middle.
var _middle: float = 0.5
var _pour: Tween
var _pressed_at: Vector2
var _species: GameTitans.Titan


static func make(tint: Color, hill: float = 0.64) -> MenuStage:
	var stage := MenuStage.new()
	stage.name = "Stage"
	stage._build(tint, hill)
	return stage


func _build(tint: Color, hill: float) -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	scene = MenuScene.make(tint, hill, 20.0, true, 0.0, FEET)
	scene.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(scene)
	view = MenuIcon.make_view(256)
	# Drawn at once, so the page comes with it.
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(view)
	camera = Camera3D.new()
	camera.name = "Camera"
	view.add_child(camera)
	picture = TextureRect.new()
	picture.name = "Picture"
	picture.set_anchors_preset(Control.PRESET_FULL_RECT)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.texture = view.get_texture()
	picture.material = MenuIcon.picture_look(0.0)
	add_child(picture)
	resized.connect(_fit)
	# A titan behind another page does not go on breathing for nobody.
	visibility_changed.connect(func() -> void:
		view.process_mode = Node.PROCESS_MODE_INHERIT if is_visible_in_tree() else Node.PROCESS_MODE_DISABLED)


func _fit() -> void:
	var finer: float = 1.4
	view.size = Vector2i(maxi(16, roundi(size.x * finer)), maxi(16, roundi(size.y * finer)))
	_aim()


## How it stands there: as it is, none left (pale, a bottle empty) or not won yet (carved in stone).
enum State { HERE, NONE_LEFT, LOCKED }


## Shows an item or badge (a MenuIcon id).
func show_item(id: String, tint: Color, state: State = State.HERE) -> void:
	_species = null
	_stop_pour()
	scene.tint(tint)
	scene.grey(state != State.HERE)
	locked = state == State.LOCKED
	_set_look(&"empty", 1.0 if state == State.NONE_LEFT else 0.0)
	_set_look(&"shadow", 0.5)
	if not _made.has(id):
		var model: Node3D = MenuIcon.make_model(id)
		if model == null:
			model = Node3D.new()
		view.add_child(model)
		_made[id] = model
		if id.ends_with("potion"):
			_bottles[id] = MenuBottle.open_up(model)
	if id.begins_with("badge") and _cup == null:
		_cup = _make_cup()
		view.add_child(_cup)
	if id.begins_with("badge"):
		MenuIcon.carve(_made[id], locked, tint)
		MenuIcon.carve(_cup, locked, tint)
	_change_to(id)
	_set_level(-1.0 if state == State.NONE_LEFT else FULL)


## A round gold rest that holds a badge upright, however it turns.
static func _make_cup() -> Node3D:
	var ring := TorusMesh.new()
	ring.inner_radius = CUP.x - CUP.y
	ring.outer_radius = CUP.x + CUP.y
	ring.rings = 40
	ring.ring_segments = 14
	var made := MeshInstance3D.new()
	made.name = "Ring"
	made.mesh = ring
	made.position.y = CUP.y * 0.7
	made.set_surface_override_material(0, MenuIcon.shiny("M_Gold"))
	var cup := Node3D.new()
	cup.name = "Cup"
	cup.add_child(made)
	return cup


func _set_look(what: StringName, value: Variant) -> void:
	(picture.material as ShaderMaterial).set_shader_parameter(what, value)


## How high the potion stands in its bottle (metres in the picture; FULL: as the model has it).
func _set_level(high: float) -> void:
	if _bottles.get(showing) != null:
		_bottles[showing].fill_up_to(high)


## Shows a titan (its model, or its card's cut-out until it has one) standing on a patch of grass under
## a summer sky.
func show_titan(species: GameTitans.Titan) -> void:
	_species = species
	_stop_pour()
	var key: String = "titan:" + species.look_id()
	scene.grey(false)
	locked = false
	_set_look(&"empty", 0.0)
	_set_look(&"shadow", 0.62)
	if _fill == null:
		MenuIcon.add_fill(view)
		_fill = view.get_node("Fill") as DirectionalLight3D
	if _knoll == null and MenuIcon.has_model(KNOLL):
		_knoll = (load(MenuIcon.PATH % KNOLL) as PackedScene).instantiate() as Node3D
		ItemModel.toon_paint(_knoll)
		view.add_child(_knoll)
	if not _made.has(key):
		var holder := Node3D.new()
		view.add_child(holder)
		var figure: TitanFigure = TitanFigure.make(species, TITAN_TALL)
		holder.add_child(figure)
		holder.add_child(_ground_shade(figure))
		_made[key] = holder
	_change_to(key)


## A soft round shade on the grass under a titan.
static func _ground_shade(figure: Node3D) -> MeshInstance3D:
	var box: AABB = ItemModel.bounds(figure)
	var wide: float = clampf(maxf(box.size.x, box.size.z), 0.5, 1.6)
	var shade := MeshInstance3D.new()
	shade.name = "Shade"
	var quad := PlaneMesh.new()
	quad.size = Vector2(wide, wide) * 1.05
	shade.mesh = quad
	shade.position.y = 0.006
	var soft := GradientTexture2D.new()
	soft.gradient = Gradient.new()
	soft.gradient.set_color(0, Color(0.05, 0.12, 0.05, 0.62))
	soft.gradient.set_color(1, Color(0.05, 0.12, 0.05, 0.0))
	soft.fill = GradientTexture2D.FILL_RADIAL
	soft.fill_from = Vector2(0.5, 0.5)
	soft.fill_to = Vector2(1.0, 0.5)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.albedo_texture = soft
	MenuIcon.wear(shade, -1, look)
	shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return shade


func _change_to(key: String) -> void:
	var same: bool = showing == key
	showing = key
	for other: String in _made:
		_made[other].visible = other == key
	subject = _made[key]
	if _knoll != null:
		_knoll.visible = key.begins_with("titan:")
	if _cup != null:
		_cup.visible = key.begins_with("badge")
	_aim()
	if same:
		return
	_time = 0.0
	_spin = 0.0
	_held = 0.0
	_tip = 0.0
	if is_inside_tree():
		subject.scale = Vector3.ONE * 0.78
		var tween: Tween = create_tween()
		tween.tween_property(subject, "scale", Vector3.ONE, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## Puts the camera so that all of the subject is in the picture, whatever the page's shape.
func _aim() -> void:
	if subject == null:
		return
	var aspect: float = float(view.size.x) / float(maxi(1, view.size.y))
	var box: AABB = ItemModel.bounds(subject)
	if box.size.y <= 0.0:
		box = AABB(Vector3(-0.5, 0.0, -0.5), Vector3.ONE)
	if showing.begins_with("titan:"):
		var tall: float = maxf(box.size.y, TITAN_TALL) + 0.34
		var wide: float = maxf(maxf(box.size.x, box.size.z), 1.0) * 1.12
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = 26.0
		var need: float = maxf(tall, wide / aspect)
		var away: float = need / 2.0 / tan(deg_to_rad(camera.fov / 2.0)) + 0.3
		var look_at := Vector3(0.0, need / 2.0 - 0.3, 0.0)
		var eye: Vector3 = look_at + Vector3(0.0, 0.24, 1.0).normalized() * away
		camera.transform = Transform3D(Basis.looking_at(look_at - eye), eye)
		if _knoll != null and camera.is_inside_tree():
			# The patch it stands on has its shade on the meadow, and grass before it.
			var patch: AABB = ItemModel.bounds(_knoll)
			var low: Vector2 = camera.unproject_position(Vector3(0.0, patch.position.y, 0.0)) / Vector2(view.size)
			var side: Vector2 = camera.unproject_position(Vector3(patch.size.x / 2.0, patch.position.y, 0.0)) / Vector2(view.size)
			var near: Vector2 = camera.unproject_position(Vector3(0.0, patch.position.y, patch.size.z / 2.0)) / Vector2(view.size)
			_set_look(&"shadow_at", Vector2(0.5, low.y + 0.012))
			_set_look(&"shadow_size", Vector2((side.x - low.x) * 1.16, maxf(0.02, (near.y - low.y) * 1.3)))
			_set_look(&"blades", BLADES)
		return
	_middle = box.position.y + box.size.y / 2.0
	var middle := Vector3(0.0, _middle, 0.0)
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = maxf(box.size.y + box.size.z * 0.28, box.size.x / aspect) / FILL
	var from: Vector3 = middle + Vector3(0.0, 0.92, 3.0)
	camera.transform = Transform3D(Basis.looking_at(middle - from), from)
	# Its foot stands on the ground, FEET down the picture: the camera goes up by what is missing.
	var foot: float = 0.5 + box.size.y / 2.0 * camera.basis.y.y / camera.size
	camera.position += camera.basis.y * (FEET - foot) * camera.size
	# The shadow sits under the model, whatever its width.
	_set_look(&"blades", BLADES if scene.kind == MenuScene.Kind.MEADOW else 0.0)
	_set_look(&"shadow_at", Vector2(0.5, FEET))
	_set_look(&"shadow_size", Vector2(clampf(box.size.x * 0.62 / camera.size / aspect, 0.06, 0.45), 0.055))


func _process(delta: float) -> void:
	_drawn += 1
	if _drawn == 3:
		# From now on only while its picture is really on the screen, not behind another page.
		view.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	if subject == null or not is_visible_in_tree():
		return
	_time += delta
	if _pour != null and _pour.is_running():
		_spin = lerp_angle(_spin, 0.0, minf(1.0, delta * 14.0))  # Its label to the front.
	elif _held > 0.0:
		_held -= delta
	else:
		var to: float = sin(_time * SWAY_SPEED) * (SWAY if _species == null else 0.4)
		_spin = lerp_angle(_spin, to, minf(1.0, delta * 3.0))
	_stand()


## Turns the subject by _spin, and tips it over its middle by _tip.
func _stand() -> void:
	if _tip == 0.0:
		subject.transform = Transform3D(Basis(Vector3.UP, _spin).scaled(subject.scale), Vector3.ZERO)
		return
	var share: float = clampf(_tip / TIP, 0.0, 1.0)
	var middle := Vector3(0.0, _middle, 0.0)
	var way := (Basis(Vector3.FORWARD, _tip) * Basis(Vector3.UP, _spin)).scaled(Vector3.ONE * lerpf(1.0, _tip_size, share))
	subject.transform = Transform3D(way, middle + _tip_move * share - way * middle)
	if _bottles.get(showing) != null and _bottles[showing].pool.visible:
		_bottles[showing].lie_level(_left)


## Drag to turn it; a tap makes it jump (a titan calls out).
func _gui_input(event: InputEvent) -> void:
	var press: InputEventMouseButton = event as InputEventMouseButton
	if press != null and press.button_index == MOUSE_BUTTON_LEFT:
		if press.pressed:
			_pressed_at = press.position
		elif press.position.distance_to(_pressed_at) < TAP and not locked:
			hello()
		accept_event()
		return
	var move: InputEventMouseMotion = event as InputEventMouseMotion
	if move != null and move.button_mask & MOUSE_BUTTON_MASK_LEFT:
		_spin += move.relative.x * DRAG
		_held = LET_GO
		accept_event()


## It jumps; a titan calls out too.
func hello() -> void:
	if subject == null or not is_inside_tree():
		return
	jump()
	if _species != null:
		GameAudio.of(self).cry(_species.look_id())
	else:
		MenuLook.sound(self, "tap")


## The picture jumps, from the ground it stands on.
func jump() -> void:
	if not is_inside_tree():
		return
	var tween: Tween = create_tween()
	tween.tween_property(view_lift(), "scale", Vector2(1.06, 0.92), 0.08)
	tween.tween_property(view_lift(), "scale", Vector2(0.96, 1.08), 0.13).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tween.tween_property(view_lift(), "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## The picture, set to grow from the ground it stands on.
func view_lift() -> TextureRect:
	picture.pivot_offset = Vector2(size.x / 2.0, size.y * 0.86)
	return picture


## It jumps in a burst of sparkles (a badge looked at).
func celebrate() -> void:
	MenuLook.sparkle(self, 34)
	if is_inside_tree():
		jump()


## The cork pops out and the bottle flies from its picture to `onto` (a titan's picture), tips over above it and
## runs out into `flows` (called as the first of it leaves the mouth()). It comes back empty, and slides away for a
## full one when there are `more_left`. Anything but a bottle jumps, and flows at once.
func pour(more_left: bool, onto: Control, flows: Callable) -> void:
	var bottle: MenuBottle = _bottles.get(showing)
	if not is_inside_tree():
		return
	if bottle == null:
		celebrate()
		var soon: Tween = create_tween()
		soon.tween_interval(0.12)
		soon.tween_callback(flows)
		return
	_stop_pour()
	var box: AABB = ItemModel.bounds(subject)
	var wide: float = camera.size * view.size.x / float(maxi(1, view.size.y))
	# Lying over it is as wide as it was tall: smaller, and in the middle, so all of it stays in its picture.
	_tip_size = minf(0.86, wide * 0.92 / (box.size.y + 0.2 * box.size.x))
	var up: Vector3 = camera.basis.y
	_tip_move = Vector3(0.0, camera.position.y + camera.position.z * up.z / up.y - _middle, 0.0)
	var way: Callable = _fly.bind(_way_to(onto, bottle))
	_left = bottle.full
	bottle.pouring(true)
	bottle.lie_level(_left)
	_pour = create_tween()
	var out := Vector3(0.10, 0.34, 0.0) / maxf(0.001, bottle.cork.global_transform.basis.get_scale().y)
	_pour.tween_property(bottle.cork, "position", out, POP_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	_pour.parallel().tween_property(bottle.cork, "scale", Vector3.ONE * 0.4, POP_TIME).set_ease(Tween.EASE_IN)
	_pour.parallel().tween_property(self, "_tip", LEAN, POP_TIME + LEAN_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_pour.tween_callback(bottle.cork.hide)
	_pour.tween_method(way, 0.0, 1.0, FLY_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_pour.parallel().tween_property(self, "_tip", ON_ITS_WAY, FLY_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_pour.tween_property(self, "_tip", TIP, TIP_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_pour.tween_callback(flows)
	_pour.tween_property(self, "_left", 0.0, MenuStream.FLOW)
	_pour.parallel().tween_property(self, "_tip", EMPTY_TIP, MenuStream.FLOW).set_trans(Tween.TRANS_SINE)
	# It stays over the titan until the last of it has fallen.
	_pour.tween_interval(LAST_DROP)
	_pour.tween_method(way, 1.0, 0.0, BACK_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_pour.parallel().tween_property(self, "_tip", 0.0, BACK_TIME).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_pour.tween_callback(func() -> void:
		bottle.pouring(false)
		_set_level(-1.0))
	if not more_left:
		_pour.tween_method(func(x: float) -> void: _set_look(&"empty", x), 0.0, 1.0, 0.2)
		_pour.parallel().tween_callback(_put_cork_back)
		return
	# The empty one goes, a full one comes.
	var slide: Callable = func(x: float) -> void: _set_look(&"slide", x)
	_pour.tween_method(slide, 0.0, -1.0, SLIDE_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_pour.tween_callback(func() -> void:
		_put_cork_back()
		_set_level(FULL))
	_pour.tween_method(slide, 1.0, 0.0, SLIDE_TIME * 1.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## How far the picture goes (pixels) so that the tipped bottle's mouth is just above the middle of `onto`.
func _way_to(onto: Control, bottle: MenuBottle) -> Vector2:
	_spin = 0.0
	_tip = TIP
	_stand()
	var at: Vector2 = camera.unproject_position(bottle.mouth()) / Vector2(view.size) * size
	_tip = 0.0
	_stand()
	var goal: Vector2 = get_global_transform().affine_inverse() * (onto.get_global_transform() * Vector2(onto.size.x * 0.5, -OVER))
	return goal - size / 2.0 - (at - size / 2.0) * POUR_SIZE


## The picture on its way to where it pours (0 here, 1 there), over everything on the page.
func _fly(share: float, way: Vector2) -> void:
	picture.pivot_offset = size / 2.0
	picture.position = way * share - Vector2(0.0, 46.0 * sin(PI * share))
	picture.scale = Vector2.ONE * lerpf(1.0, POUR_SIZE, share)
	picture.z_index = 7 if share > 0.0 else 0
	_set_look(&"shadow", 0.5 * clampf(1.0 - share * 5.0, 0.0, 1.0))
	_set_look(&"blades", BLADES if share <= 0.0 and scene.kind == MenuScene.Kind.MEADOW else 0.0)


## Seconds from pour() until the first of it leaves the bottle.
func seconds_to_flow() -> float:
	return POP_TIME + LEAN_TIME + FLY_TIME + TIP_TIME if _bottles.get(showing) != null else 0.12


## Where the bottle's mouth is on the screen (anything else: its middle).
func mouth() -> Vector2:
	var at: Vector2 = size / 2.0
	var bottle: MenuBottle = _bottles.get(showing)
	if bottle != null and view.size.x > 0 and is_inside_tree():
		_stand()
		at = camera.unproject_position(bottle.mouth()) / Vector2(view.size) * size
	return picture.get_global_transform() * at


## Stops a pour where it is and puts the bottle back as it was.
func _stop_pour() -> void:
	var bottle: MenuBottle = _bottles.get(showing)
	if _pour != null:
		_pour.kill()
		_pour = null
		if bottle != null:
			bottle.pouring(false)
			_set_level(FULL)
			_fly(0.0, Vector2.ZERO)
	if _tip != 0.0:
		_tip = 0.0
		subject.scale = Vector3.ONE
	_set_look(&"slide", 0.0)
	_put_cork_back()


func _put_cork_back() -> void:
	var bottle: MenuBottle = _bottles.get(showing)
	if bottle != null:
		bottle.cork.position = Vector3.ZERO
		bottle.cork.scale = Vector3.ONE
		bottle.cork.show()
