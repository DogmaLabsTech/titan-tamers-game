class_name MenuMeter
extends Control
## A rounded bar for health or XP: how full it is, and in an empty, breathing outline how full it would
## get (a potion's help, shown before it is given). fill_to() moves it there.

var colour: Color = MenuLook.GOOD:
	set(value):
		colour = value
		queue_redraw()
## Colours itself by how full it is (health).
var by_health: bool = false
var value: float = 0.0
var preview: float = 0.0
var _time: float = 0.0
var _move: Tween


static func make(node_name: String, tall: float = 20.0, health: bool = true) -> MenuMeter:
	var meter := MenuMeter.new()
	meter.name = node_name
	meter.by_health = health
	meter.custom_minimum_size = Vector2(0.0, tall)
	meter.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	meter.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return meter


## Sets it at once: `now` full, and `after` (0: none) the outlined part.
func show_share(now: float, after: float = 0.0) -> void:
	if _move != null:
		_move.kill()
	value = clampf(now, 0.0, 1.0)
	preview = clampf(after, 0.0, 1.0)
	queue_redraw()


## Fills (or empties) to `to` over a moment, starting `after` seconds from now.
func fill_to(to: float, after: float = 0.0, seconds: float = 0.6) -> void:
	if not is_inside_tree():
		show_share(to)
		return
	if _move != null:
		_move.kill()
	preview = 0.0
	_move = create_tween()
	_move.tween_interval(after)
	_move.tween_method(_set_value, value, clampf(to, 0.0, 1.0), seconds).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


func _set_value(now: float) -> void:
	value = now
	queue_redraw()


func _process(delta: float) -> void:
	if preview > value and is_visible_in_tree():
		_time += delta
		queue_redraw()


func _draw() -> void:
	var tall: float = size.y
	_piece(1.0, Color(MenuLook.INK, 0.2), tall)
	if preview > value:
		var breath: float = 0.5 + 0.5 * sin(_time * 4.0)
		_piece(preview, Color(MenuLook.GOOD.lightened(0.6), 0.30 + 0.25 * breath), tall, Color(MenuLook.GOOD, 0.7 + 0.3 * breath))
	if value > 0.0:
		var fill: Color = MenuLook.health_colour(value) if by_health else colour
		_piece(value, fill, tall)
		# A light along its top, so it reads round.
		var long: float = maxf(tall, size.x * value)
		if long > tall * 3.0:  # On a short stub it would look like a minus.
			draw_line(Vector2(tall * 0.5, tall * 0.3), Vector2(long - tall * 0.5, tall * 0.3), Color(1.0, 1.0, 1.0, 0.35), tall * 0.16, true)


func _piece(share: float, fill: Color, tall: float, edge: Color = Color.TRANSPARENT) -> void:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	if edge.a > 0.0:
		s.border_color = edge
		s.set_border_width_all(maxi(2, roundi(tall * 0.15)))
	s.set_corner_radius_all(roundi(tall / 2.0))
	draw_style_box(s, Rect2(0.0, 0.0, maxf(tall, size.x * share), tall))
