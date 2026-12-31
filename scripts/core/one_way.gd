class_name OneWay
extends Node
## Has every 3D picture of the game finished the same way, so the graphics card needs one program for each thing it draws
## and not three.
##
## Godot's Mobile renderer finishes a picture (its brightness and colours) in one of two ways, by itself: in the same go as
## it is drawn, or in a go of its own when the picture glows. A program is made for one way only. As soon as a game has
## shown pictures of both, and see-through ones in linear light too (the menu's little portraits), Godot makes every program
## for all of them, ahead, for every thing that comes into a 3D world: three where one is ever used, which makes the dark
## screen longer and can freeze the start of a first fight.
## An effect after the see-through things needs the go of its own. This one does nothing, so every picture stays as it is.
##   Router adds one; it sees to each camera as it comes in.

## The first picture: this big (px), for so many frames.
const SMALL: int = 16
const FRAMES: int = 3

var _effect: RID
var _ways: RID


## Only the Mobile renderer has two ways (tests draw nothing, and the pictures taken without a graphics card use another).
static func wanted() -> bool:
	return RenderingServer.get_rendering_device() != null and RenderingServer.get_current_rendering_method() == "mobile"


func _ready() -> void:
	name = "OneWay"
	if not wanted():
		return
	_effect = RenderingServer.compositor_effect_create()
	RenderingServer.compositor_effect_set_callback(_effect, RenderingServer.COMPOSITOR_EFFECT_CALLBACK_TYPE_POST_TRANSPARENT, Callable())
	_ways = RenderingServer.compositor_create()
	RenderingServer.compositor_set_compositor_effects(_ways, [_effect])
	for camera: Node in get_tree().root.find_children("*", "Camera3D", true, false):
		_see_to(camera)
	get_tree().node_added.connect(_see_to)
	_show_it_once()


## Until the first 3D picture is drawn Godot takes the other way for granted, and makes everything read before then for that
## one: this is the first, too small to see and gone again at once.
func _show_it_once() -> void:
	var view := SubViewport.new()
	view.size = Vector2i(SMALL, SMALL)
	view.own_world_3d = true
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.add_child(Camera3D.new())
	add_child(view)
	for i: int in FRAMES:
		await get_tree().process_frame
	view.queue_free()


func _see_to(node: Node) -> void:
	var camera: Camera3D = node as Camera3D
	if camera != null and camera.compositor == null:
		RenderingServer.camera_set_compositor(camera.get_camera_rid(), _ways)


func _exit_tree() -> void:
	for made: RID in [_ways, _effect]:
		if made.is_valid():
			RenderingServer.free_rid(made)
