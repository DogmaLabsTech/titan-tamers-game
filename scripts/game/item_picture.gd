class_name ItemPicture
extends SubViewportContainer
## An item's 3D model (ItemModel: the Tamer Ball, the supplies, the coin, the badge) turning slowly in a
## small picture of its own, for the screens that show items: the shop's rows, the purse, the healer's
## gift and the badge. The model is framed with room to spare, so no part of it touches the edge.
##   var pic: ItemPicture = ItemPicture.make("coin", 64)
## turn_speed 0 holds it still, facing the camera; a swing (radians) rocks it from side to side instead. pop() makes it jump once (something was bought or won).
## Touch and mouse go through it (it is only a picture).

## The share of the picture's height the model's tallest side fills.
const FILL: float = 0.74
## The picture's light: bright enough that gold reads as gold on the dark panels.
const LIGHT: float = 1.5
const AMBIENT: float = 0.9
const REFLECTION: Color = Color(1.0, 0.94, 0.8)
## How far the model jumps in pop() (a share of its size) and how long it takes (s).
const POP_SCALE: float = 0.3
const POP_TIME: float = 0.35

var id: String
var view: SubViewport
var model: Node3D
## Radians a second.
var turn_speed: float = 0.8
## Above 0: it swings this far (radians) each way instead of turning round, so its face always shows
## (the coin, the badge: flat things look like a line from the side).
var sway: float = 0.0
var _time: float = 0.0
var _pop: Tween


static func make(item: String, pixels: int, turn: float = 0.8, swing: float = 0.0) -> ItemPicture:
	var picture := ItemPicture.new()
	picture.id = item
	picture.turn_speed = turn
	picture.sway = swing
	picture._build(pixels)
	return picture


func _build(pixels: int) -> void:
	name = "Picture"
	custom_minimum_size = Vector2(pixels, pixels)
	stretch = true
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	view = make_view(id, pixels)
	model = view.get_node_or_null("Item") as Node3D
	add_child(view)


## The picture's SubViewport on its own: the model (named "Item", null when it has none), its light
## and camera. Shown through an ItemPicture, or used as a texture (an icon) with view.get_texture().
static func make_view(item: String, pixels: int) -> SubViewport:
	var view := SubViewport.new()
	view.name = "View"
	view.own_world_3d = true
	view.transparent_bg = true
	view.msaa_3d = Viewport.MSAA_2X
	view.gui_disable_input = true
	view.size = Vector2i(pixels, pixels)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-40.0, -30.0, 0.0)
	light.light_energy = LIGHT
	view.add_child(light)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	# Shiny parts (gold, gems) reflect a warm light, not the dark: gold reads as gold on dark panels.
	# The viewport's transparent background keeps the colour itself out of the picture.
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = REFLECTION
	env.environment.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color(0.8, 0.82, 0.9)
	env.environment.ambient_light_energy = AMBIENT
	view.add_child(env)
	# The model is 1 m at its tallest, standing on its bottom middle; the camera looks a little down at
	# its middle and sees 1 / FILL metres from top to bottom.
	var model: Node3D = ItemModel.make(item, 1.0)
	if model != null:
		model.name = "Item"
		view.add_child(model)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = 1.0 / FILL
	var eye := Vector3(0.0, 0.5 + 0.9, 3.0)
	camera.transform = Transform3D(Basis.looking_at(Vector3(0.0, 0.5, 0.0) - eye), eye)
	view.add_child(camera)
	return view


func _process(delta: float) -> void:
	if model == null or turn_speed == 0.0:
		return
	_time += delta
	if sway > 0.0:
		model.rotation.y = sin(_time * turn_speed) * sway
	else:
		model.rotation.y += delta * turn_speed


## A quick jump: bigger, then back.
func pop() -> void:
	if model == null:
		return
	if _pop != null:
		_pop.kill()
	model.scale = Vector3.ONE
	_pop = create_tween()
	_pop.tween_property(model, "scale", Vector3.ONE * (1.0 + POP_SCALE), POP_TIME * 0.4).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_pop.tween_property(model, "scale", Vector3.ONE, POP_TIME * 0.6).set_trans(Tween.TRANS_SINE)
