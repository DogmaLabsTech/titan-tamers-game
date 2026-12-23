class_name TeamMeter
extends Range
## A round bar for health or learning (value 0 to 1): a dark groove, a painted fill with a light along its top.
## slide_to() moves the fill there, fill_to() lets it run in from empty; `value` is right at once.

var colour: Color = TeamLook.GOOD:
	set(to):
		colour = to
		queue_redraw()
## Its colour goes with how much is left (health).
var by_share: bool = false
var _shown: float = 0.0
var _slide: Tween


static func make(node_name: String, tall: float, fill: Color, health: bool = false) -> TeamMeter:
	var bar := TeamMeter.new()
	bar.name = node_name
	bar.max_value = 1.0
	bar.step = 0.0
	bar.colour = fill
	bar.by_share = health
	bar.custom_minimum_size = Vector2(40.0, tall)
	bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return bar


func slide_to(share: float, seconds: float = 0.35) -> void:
	value = share
	if _slide != null:
		_slide.kill()
	if not is_inside_tree() or seconds <= 0.0:
		_show(share)
		return
	_slide = create_tween()
	_slide.tween_method(_show, _shown, share, seconds).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## For another titan: from empty, so it never looks as if this one lost what the last one had.
func fill_to(share: float) -> void:
	_shown = 0.0
	slide_to(share)


func _show(share: float) -> void:
	_shown = share
	queue_redraw()


## The faces drawn with, made once for each colour and roundness: a sliding bar is drawn every frame.
static var _faces: Dictionary[Array, StyleBoxFlat] = {}


static func _face(paint: Color, corner: int) -> StyleBoxFlat:
	var key: Array = [paint, corner]
	if not _faces.has(key):
		_faces[key] = TeamLook.face(paint, corner)
	return _faces[key]


func _draw() -> void:
	var r: float = size.y / 2.0
	draw_style_box(_face(Color(TeamLook.INK, 0.88), ceili(r)), Rect2(Vector2.ZERO, size))
	var inside: Rect2 = Rect2(Vector2.ZERO, size).grow(-3.0)
	draw_style_box(_face(Color(0.36, 0.38, 0.52), ceili(r)), inside)
	if _shown <= 0.0:
		return
	var fill: Color = TeamLook.health_colour(maxf(_shown, value)) if by_share else colour
	var full := Rect2(inside.position, Vector2(maxf(inside.size.y, inside.size.x * _shown), inside.size.y))
	draw_style_box(_face(fill.darkened(0.16), ceili(r)), full)
	draw_style_box(_face(fill, ceili(r)), Rect2(full.position, full.size - Vector2(0.0, full.size.y * 0.26)))
	if full.size.x > size.y * 1.4:
		var shine := Rect2(full.position + Vector2(r * 0.8, full.size.y * 0.16), Vector2(full.size.x - r * 1.6, full.size.y * 0.20))
		draw_style_box(_face(Color(1.0, 1.0, 1.0, 0.5), ceili(r)), shine)
