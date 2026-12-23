class_name Purse
extends HBoxContainer
## The player's coins and Tamer Balls as their 3D models (ItemPicture) with the counts beside them, for
## Story Mode's corner and the shop's counter. show_counts() sets them: a change counts up (or down) to
## the new number while its picture jumps, and keeps the purse on screen for HOLD seconds even where it
## is not `wanted` (coins won in the wild are seen on the way back from the fight).

## Seconds the purse stays after a change, and how long the counting takes.
const HOLD: float = 4.0
const COUNT_TIME: float = 0.8
const PICTURE: int = 64

## The screen it is on wants it shown (in the shop, at the counter). A change shows it for HOLD seconds anyway.
var wanted: bool = false:
	set(value):
		wanted = value
		_show()
var coins_picture: ItemPicture
var balls_picture: ItemPicture
var coins_label: Label
var balls_label: Label
## Shows the balls too (make(true)).
var with_balls: bool = true
var coins: int = -1
var balls: int = -1
var _hold: float = 0.0
var _shown_coins: float = 0.0
var _shown_balls: float = 0.0
var _count: Tween


static func make(with_balls: bool = true) -> Purse:
	var purse := Purse.new()
	purse._build(with_balls)
	return purse


func _build(balls_too: bool) -> void:
	with_balls = balls_too
	name = "Purse"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_theme_constant_override("separation", 6)
	coins_picture = ItemPicture.make("coin", PICTURE, 1.6, 0.9)
	coins_picture.name = "Coin"
	add_child(coins_picture)
	coins_label = _count_label("Coins")
	add_child(coins_label)
	if with_balls:
		balls_picture = ItemPicture.make(GameItems.TAMER_BALL, PICTURE, 0.6)
		balls_picture.name = "Ball"
		balls_label = _count_label("Balls")
		var gap := Control.new()
		gap.custom_minimum_size = Vector2(18.0, 0.0)
		gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(gap)
		add_child(balls_picture)
		add_child(balls_label)
	visible = false


func _count_label(node_name: String) -> Label:
	var label := Label.new()
	label.name = node_name
	label.add_theme_color_override("font_color", GameTheme.SUN)
	label.add_theme_color_override("font_outline_color", GameTheme.NIGHT)
	label.add_theme_constant_override("outline_size", 12)
	label.custom_minimum_size = Vector2(70.0, 0.0)
	return label


## The counts to show. The first call (or a quiet one: the change was already shown elsewhere) sets
## them at once; later changes count and jump.
func show_counts(new_coins: int, new_balls: int, quiet: bool = false) -> void:
	if new_coins == coins and new_balls == balls:
		return
	var first: bool = coins < 0 or quiet or not is_inside_tree()
	if not first:
		if new_coins != coins:
			coins_picture.pop()
		if new_balls != balls and balls_picture != null:
			balls_picture.pop()
		_hold = HOLD
	coins = new_coins
	balls = new_balls
	if _count != null:
		_count.kill()
	if first:
		_shown_coins = coins
		_shown_balls = balls
		_write()
	else:
		_count = create_tween().set_parallel()
		_count.tween_method(_set_shown_coins, _shown_coins, float(coins), COUNT_TIME)
		_count.tween_method(_set_shown_balls, _shown_balls, float(balls), COUNT_TIME)
	_show()


func _set_shown_coins(value: float) -> void:
	_shown_coins = value
	_write()


func _set_shown_balls(value: float) -> void:
	_shown_balls = value
	_write()


func _write() -> void:
	coins_label.text = str(roundi(_shown_coins))
	if balls_label != null:
		balls_label.text = str(roundi(_shown_balls))


## Shows it for HOLD seconds, as a change would (the counts were taken quietly while hidden).
func hold() -> void:
	_hold = HOLD
	coins_picture.pop()
	_show()


## True while a change keeps it on screen.
func holding() -> bool:
	return _hold > 0.0


func _process(delta: float) -> void:
	if _hold > 0.0:
		_hold -= delta
		if _hold <= 0.0:
			_show()


func _show() -> void:
	visible = wanted or _hold > 0.0
