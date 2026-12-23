class_name DexCheer
extends Control
## What flies when a titan says hi: six stickers, hearts and stars, that pop up in a fan round its head and float away,
## and a little dust where it lands. Only seen, for a moment.

const SECONDS: float = 1.9
## When the first sticker pops, how long after it the next one does, and how long each lives.
const FIRST: float = 0.34
const NEXT: float = 0.07
const LIFE: float = 1.10
## Where they go: degrees from straight up, and how far from the middle (shares of the height). Apart from each other
## and never over the titan's face.
const FAN: Array[Vector2] = [Vector2(-47.0, 0.47), Vector2(49.0, 0.48), Vector2(-74.0, 0.43), Vector2(76.0, 0.42), Vector2(-104.0, 0.42), Vector2(105.0, 0.41)]
const DUST_LIFE: float = 0.45

var _at: float = 0.0
var _colour: Color = Color.WHITE
var _seed: int = 1
var _play: Tween
var _landings: Array[float] = []
var _feet: float = 0.85


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	visible = false


## landings: the seconds at which it comes down; feet: where, as a share of the height.
func burst(colour: Color, landings: Array[float], feet: float) -> void:
	_colour = colour
	_landings = landings
	_feet = feet
	_seed += 1
	visible = true
	if _play != null:
		_play.kill()
	_play = create_tween()
	_play.tween_method(_show, 0.0, SECONDS, SECONDS)
	_play.tween_callback(hide)


func stop() -> void:
	if _play != null:
		_play.kill()
	visible = false


func _show(to: float) -> void:
	_at = to
	queue_redraw()


func _draw() -> void:
	var dice := RandomNumberGenerator.new()
	dice.seed = _seed
	for land: float in _landings:
		_dust((_at - land) / DUST_LIFE, dice)
	for k: int in FAN.size():
		var turn: float = dice.randf_range(-0.28, 0.28)
		var pixels: float = size.y * dice.randf_range(0.038, 0.050)
		var t: float = (_at - FIRST - NEXT * k) / LIFE
		if t <= 0.0 or t >= 1.0:
			continue
		var out: float = 1.0 - pow(1.0 - minf(t / 0.45, 1.0), 3.0)
		var way: float = deg_to_rad(FAN[k].x)
		var here: Vector2 = Vector2(size.x * 0.5, size.y * 0.52) + Vector2(sin(way), -cos(way)) * size.y * FAN[k].y * (0.80 + 0.20 * out)
		# It floats up, swaying.
		here += Vector2(sin(t * 7.0 + k) * 7.0, -34.0 * t * t)
		here.x = clampf(here.x, pixels * 1.5, size.x - pixels * 1.5)
		# Pop: a little too big first; then smaller and gone.
		var pop: float = minf(t / 0.16, 1.0)
		var big: float = pixels * (pop + 0.55 * sin(pop * PI)) * (1.0 - smoothstep(0.70, 1.0, t))
		draw_set_transform(here, turn + sin(t * 6.0 + k * 2.0) * 0.16, Vector2.ONE * maxf(big, 0.01))
		var heart: bool = k in [0, 3, 4]
		var shape: PackedVector2Array = _heart() if heart else _star()
		var paint: Color = Color(0.98, 0.36, 0.42) if k in [0, 3] else (_colour.lightened(0.15) if heart else MenuLook.SUN)
		var edge: PackedVector2Array = shape.duplicate()
		edge.append(shape[0])
		draw_polyline(edge, MenuLook.PAPER_BRIGHT, 0.46, true)
		draw_colored_polygon(shape, paint)
		draw_polyline(edge, paint.darkened(0.12), 0.05, true)
	draw_set_transform(Vector2.ZERO)


## Puffs that roll out to both sides from under it.
func _dust(t: float, dice: RandomNumberGenerator) -> void:
	for k: int in 8:
		var side: float = -1.0 if k % 2 == 0 else 1.0
		var far: float = dice.randf_range(0.06, 0.17)
		var big: float = dice.randf_range(0.016, 0.030)
		if t <= 0.0 or t >= 1.0:
			continue
		var out: float = 1.0 - pow(1.0 - t, 2.4)
		var here := Vector2(size.x * 0.5 + side * size.y * (far + 0.11 * out), size.y * (_feet + 0.012 - 0.030 * out * (k % 3)))
		draw_circle(here, size.y * big * (0.5 + 0.8 * out), Color(1.0, 0.97, 0.90, 0.50 * (1.0 - t)), true, -1.0, true)


static func _heart() -> PackedVector2Array:
	var points := PackedVector2Array()
	for k: int in 28:
		var a: float = TAU * k / 28.0
		points.append(Vector2(16.0 * pow(sin(a), 3.0), -(13.0 * cos(a) - 5.0 * cos(2.0 * a) - 2.0 * cos(3.0 * a) - cos(4.0 * a))) / 14.0)
	return points


## With round tips.
static func _star() -> PackedVector2Array:
	var points := PackedVector2Array()
	for k: int in 5:
		var way: float = TAU * k / 5.0 - PI / 2.0
		for off: float in [-0.13, 0.0, 0.13]:
			points.append(Vector2.from_angle(way + off) * (1.12 if off == 0.0 else 1.04))
		points.append(Vector2.from_angle(way + PI / 5.0) * 0.60)
	return points
