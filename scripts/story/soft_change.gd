class_name SoftChange
extends CanvasLayer
## Goes from one view to another in one soft move, with nothing dark in between: the last picture drawn stays on the
## screen and melts away from one spot outwards while the new view is already running under it (BuildingDoors: from the
## door). Call begin() in the frame the world changes, before it is drawn.
## The picture is copied on the graphics card (a small second viewport that draws only the screen's own last picture), so
## the world is never drawn twice and nothing waits.

## Seconds a change takes.
const TIME: float = 0.32
## A slow frame counts as at most this long, so a change is always seen.
const SLOWEST: float = 1.0 / 30.0

var _copy: SubViewport
var _picture: TextureRect
var _old: ColorRect
var _look: ShaderMaterial
## How much of the change is over (0 to 1).
var _gone: float = 1.0


func _ready() -> void:
	# Over the world and the stick, under the router's own veil.
	layer = 50
	_copy = SubViewport.new()
	_copy.name = "Copy"
	_copy.disable_3d = true
	_copy.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_copy)
	_picture = TextureRect.new()
	_picture.name = "Picture"
	_picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_picture.stretch_mode = TextureRect.STRETCH_SCALE
	_copy.add_child(_picture)
	_look = ShaderMaterial.new()
	_look.shader = load("res://assets/story/shaders/soft_change.gdshader") as Shader
	_look.set_shader_parameter(&"picture", _copy.get_texture())
	_old = ColorRect.new()
	_old.name = "Old"
	_old.material = _look
	_old.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_old.set_anchors_preset(Control.PRESET_FULL_RECT)
	_old.visible = false
	add_child(_old)


## Keeps the picture on the screen now and lets it melt away from `spot` (in the viewport's own units).
func begin(spot: Vector2) -> void:
	var seen: Viewport = get_viewport()
	var size: Vector2 = seen.get_visible_rect().size
	_copy.size = Vector2i(seen.get_texture().get_size()).max(Vector2i(2, 2))
	_picture.texture = seen.get_texture()
	_picture.size = Vector2(_copy.size)
	_copy.render_target_update_mode = SubViewport.UPDATE_ONCE
	_look.set_shader_parameter(&"spot", (spot / size).clamp(Vector2.ZERO, Vector2.ONE))
	_look.set_shader_parameter(&"wide", size.x / size.y)
	_gone = 0.0
	_show()


## True while the old picture still shows.
func is_changing() -> bool:
	return _gone < 1.0


## The old picture goes at once.
func stop() -> void:
	_gone = 1.0
	_show()


func _process(delta: float) -> void:
	if _gone >= 1.0:
		return
	_gone = minf(_gone + minf(delta, SLOWEST) / TIME, 1.0)
	_show()


func _show() -> void:
	_old.visible = _gone < 1.0
	_look.set_shader_parameter(&"gone", _gone)
	if _gone >= 1.0:
		_picture.texture = null
