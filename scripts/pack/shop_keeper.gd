class_name ShopKeeper
extends Control
## Benny behind his counter: a picture (assets/pack/benny-shop.webp, drawn by art/draw_shopkeeper.py) in two pieces. He
## breathes, nods now and then, blinks (lids drawn over his eyes) and hops twice for a pack.
## Drawn to the control's height, centred across it.

const PICTURE_PATH: String = "res://assets/pack/benny-shop.webp"
## His soft shadow: the picture's shape blurred, 24 pixels larger on every side.
const SHADOW_PATH: String = "res://assets/pack/benny-shadow.png"
const SHADOW_ROOM: float = 24.0
## The shop's warm light on him.
const WARM: Color = Color(1.07, 1.0, 0.92)
## The picture's size; the numbers below are in its pixels.
const PICTURE: Vector2 = Vector2(235.0, 569.0)
## The head is cut off here, and the body from a little higher so no gap shows.
const HEAD_BOTTOM: float = 221.0
const BODY_TOP: float = 213.0
const NECK: Vector2 = Vector2(119.0, 219.0)
const FEET: Vector2 = Vector2(118.0, 569.0)
const EYES: Array[Vector2] = [Vector2(90.0, 141.0), Vector2(166.0, 133.0)]
## Half the width and height of a lid: it must cover all of the eye white.
const LID: Vector2 = Vector2(22.0, 16.0)
const BREATH_SECONDS: float = 3.2
const NOD_SECONDS: float = 7.0
const BLINK_SECONDS: float = 4.4
const HOP_SECONDS: float = 0.7
const HOPS: int = 2
## The nod: [share of its time, degrees].
const NOD: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(0.55, 0.0), Vector2(0.64, 3.5), Vector2(0.76, 3.5),
		Vector2(0.86, -2.0), Vector2(1.0, 0.0)]

## The little tail of his speech bubble, over his head.
var tail: bool = true
## Seconds he has been standing there.
var age: float = 0.0
var _hopping: float = HOP_SECONDS * HOPS
var _picture: Texture2D
var _shadow: Texture2D


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_picture = load(PICTURE_PATH) as Texture2D
	_shadow = load(SHADOW_PATH) as Texture2D


func _process(delta: float) -> void:
	age += delta
	_hopping += delta
	queue_redraw()


func cheer() -> void:
	_hopping = 0.0


func is_hopping() -> bool:
	return _hopping < HOP_SECONDS * HOPS


## How far off the floor he is, as a share of his height.
func hop_height() -> float:
	if not is_hopping():
		return 0.0
	var share: float = fmod(_hopping, HOP_SECONDS) / HOP_SECONDS
	return 0.05 * sin(PI * (share / 0.45 * 0.5 if share < 0.45 else 0.5 + (share - 0.45) / 0.55 * 0.5))


## 0 to 1: how full his chest is.
static func breath_at(seconds: float) -> float:
	return 0.5 - 0.5 * cos(TAU * seconds / BREATH_SECONDS)


## His head's tilt in degrees.
static func nod_at(seconds: float) -> float:
	var share: float = fmod(seconds, NOD_SECONDS) / NOD_SECONDS
	for i: int in range(1, NOD.size()):
		if share <= NOD[i].x:
			var between: float = (share - NOD[i - 1].x) / (NOD[i].x - NOD[i - 1].x)
			return lerpf(NOD[i - 1].y, NOD[i].y, smoothstep(0.0, 1.0, between))
	return 0.0


static func eyes_shut_at(seconds: float) -> bool:
	var share: float = fmod(seconds, BLINK_SECONDS) / BLINK_SECONDS
	return share > 0.925 and share < 0.96


func _draw() -> void:
	if _picture == null:
		return
	var unit: float = size.y / PICTURE.y
	var up := Vector2((size.x - PICTURE.x * unit) / 2.0, -hop_height() * size.y)
	var stand := Transform2D(0.0, Vector2(unit, unit), 0.0, up)
	if tail:
		var tip := Vector2(size.x / 2.0 - 4.0, 2.0)
		draw_colored_polygon(PackedVector2Array([tip + Vector2(-9.0, -24.0), tip + Vector2(17.0, -24.0), tip]), MenuLook.PAPER)
	# His shadow on the wall.
	draw_set_transform_matrix(stand * Transform2D(0.0, Vector2(20.0, 16.0)))
	draw_texture_rect(_shadow, Rect2(Vector2.ZERO, PICTURE).grow(SHADOW_ROOM), false, Color(0.08, 0.01, 0.10, 0.36))
	var full: float = breath_at(age)
	var chest: Transform2D = stand * Transform2D(0.0, FEET) * Transform2D(0.0, Vector2(1.0 + 0.008 * full, 1.0 + 0.016 * full), 0.0, Vector2.ZERO) \
			* Transform2D(0.0, -FEET)
	draw_set_transform_matrix(chest)
	_piece(BODY_TOP, PICTURE.y)
	var head: Transform2D = chest * Transform2D(deg_to_rad(nod_at(age)), NECK) * Transform2D(0.0, -NECK)
	draw_set_transform_matrix(head)
	_piece(0.0, HEAD_BOTTOM)
	if eyes_shut_at(age):
		for eye: Vector2 in EYES:
			_lid(head, eye)
	draw_set_transform(Vector2.ZERO)


## The picture between two heights, where it belongs.
func _piece(from: float, to: float) -> void:
	var rect := Rect2(0.0, from, PICTURE.x, to - from)
	var share: Vector2 = _picture.get_size() / PICTURE
	draw_texture_rect_region(_picture, rect, Rect2(rect.position * share, rect.size * share), WARM)


func _lid(head: Transform2D, eye: Vector2) -> void:
	draw_set_transform_matrix(head * Transform2D(deg_to_rad(-8.0), eye))
	var shape: PackedVector2Array = []
	for i: int in 24:
		shape.append(Vector2.from_angle(TAU * i / 24.0) * LID)
	draw_colored_polygon(shape, Color("e8955c"))
	var lash: PackedVector2Array = []
	for i: int in 13:
		var x: float = lerpf(-18.0, 18.0, i / 12.0)
		lash.append(Vector2(x, 3.0 + 4.5 * (1.0 - x * x / 324.0)))
	draw_polyline(lash, Color("3a1f14"), 3.0, true)
