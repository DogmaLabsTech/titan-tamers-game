class_name MenuBackdrop
extends ColorRect
## What stands behind the pause menu: a still picture of the world where it stopped, out of focus in a warm
## light, with a few drifting lights (assets/game/menu/backdrop.gdshader). The picture is made small, then soft,
## on the graphics chip (two little views, drawn once), so opening never waits for it and holding it costs little. Once it covers the
## screen the world behind it is not drawn at all (the world stands still, so nothing is lost), which
## leaves the iPad's graphics for the menu's own models; uncover() draws the world again.

const SHADER: String = "res://assets/game/menu/backdrop.gdshader"
const SHRINK: String = "res://assets/game/menu/shrink.gdshader"
const SOFTEN: String = "res://assets/game/menu/soften.gdshader"
const COVER_TIME: float = 0.14
const CLEAR_TIME: float = 0.14
## The menu's cards are on their way out before the world comes back.
const CLEAR_AFTER: float = 0.1
## The still picture is made this many times smaller in the first view; the second softens that one.
const TIMES: int = 5

var _covering: Viewport
var _fade: Tween
## The two views, the second (soft) one holding the first; and the pictures in them.
var _views: Array[SubViewport] = []
var _pictures: Array[TextureRect] = []
## The world's own buttons, out of sight while the menu is open.
var _hidden: Array[CanvasItem] = []
## The ones still coming back into sight.
var _shy: Array[CanvasItem] = []
## Counts the covers and uncovers: a cover still waiting for its frame sees that it is over.
var _turn: int = 0
## How much of the world is covered (0 to 1).
var _share: float = 0.0


static func make() -> MenuBackdrop:
	var made := MenuBackdrop.new()
	made.name = "Backdrop"
	made.set_anchors_preset(Control.PRESET_FULL_RECT)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.visible = false
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	made.material = look
	made.resized.connect(made._fit)
	return made


func _fit() -> void:
	_set_look(&"wide", size.x / maxf(1.0, size.y))


func _set_look(what: StringName, value: Variant) -> void:
	(material as ShaderMaterial).set_shader_parameter(what, value)


func _shown(share: float) -> void:
	_share = share
	_set_look(&"shown", share)


## Covers the screen, with the picture the player was just looking at, without `over_it` (the world's own
## buttons, which would stay behind the menu as a ghost).
func cover(over_it: Array[CanvasItem] = []) -> void:
	_turn += 1
	var mine: int = _turn
	if _fade != null:
		_fade.kill()
	_give_back()
	for item: CanvasItem in over_it:
		if item.visible:
			_hidden.append(item)
			item.visible = false
	_covering = get_viewport()
	visible = true
	_shown(0.0)
	_set_look(&"has_world", 0.0)
	if DisplayServer.get_name() != "headless":
		# One frame without those buttons, and that one is the picture.
		await RenderingServer.frame_post_draw
		if mine != _turn or not is_inside_tree():
			return
		_take_picture()
	_fade = create_tween()
	_fade.tween_method(_shown, 0.0, 1.0, COVER_TIME)
	_fade.tween_callback(_rest_world.bind(true))


## Shows the world again: drawn at once, the backdrop fading over it.
func uncover() -> void:
	_turn += 1
	if _fade != null:
		_fade.kill()
	_rest_world(false)
	var back: Array[CanvasItem] = _hidden.duplicate()
	_give_back()
	if not is_inside_tree():
		return
	_fade = create_tween()
	_fade.tween_interval(CLEAR_AFTER)
	_fade.tween_method(_shown, _share, 0.0, CLEAR_TIME)
	# They take a press at once, but are seen only as the menu's own buttons go.
	for item: CanvasItem in back:
		item.self_modulate.a = 0.0
		_fade.parallel().tween_property(item, "self_modulate:a", 1.0, CLEAR_TIME).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_IN)
	_shy = back
	_fade.tween_callback(hide)


func _give_back() -> void:
	for item: CanvasItem in _hidden:
		item.visible = true
	_hidden.clear()
	for item: CanvasItem in _shy:
		item.self_modulate.a = 1.0
	_shy.clear()


func _rest_world(on: bool) -> void:
	if is_instance_valid(_covering):
		# A quick press on Camera can already have uncovered the walk.
		_covering.disable_3d = on and visible


func _exit_tree() -> void:
	# The next screen must be drawn, however this one was left.
	_turn += 1
	_rest_world(false)


## The last frame drawn, made small and soft by the two views in the frame that comes.
func _take_picture() -> void:
	if _views.is_empty():
		_make_views()
	var full: Vector2 = _covering.get_visible_rect().size
	var small: Vector2 = (full / TIMES).ceil()
	for i: int in 2:
		_views[i].size = Vector2i(small)
		_pictures[i].size = small
		(_pictures[i].material as ShaderMaterial).set_shader_parameter(&"patch_size", Vector2.ONE / small)
	_pictures[0].texture = _covering.get_texture()
	_pictures[1].texture = _views[0].get_texture()
	for view: SubViewport in _views:
		view.render_target_update_mode = SubViewport.UPDATE_ONCE
	_set_look(&"world", _views[1].get_texture())
	_set_look(&"has_world", 1.0)


func _make_views() -> void:
	for i: int in 2:
		var view := SubViewport.new()
		view.name = ["Small", "Soft"][i]
		view.disable_3d = true
		view.gui_disable_input = true
		view.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var picture := TextureRect.new()
		picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		var look := ShaderMaterial.new()
		look.shader = load([SHRINK, SOFTEN][i]) as Shader
		picture.material = look
		view.add_child(picture)
		_views.append(view)
		_pictures.append(picture)
	# A view inside another is drawn before it.
	_views[1].add_child(_views[0])
	add_child(_views[1])
