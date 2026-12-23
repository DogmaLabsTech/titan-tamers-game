class_name ShopCounter
extends Control
## The shop's counter in front of Benny: a honey-wood top over a lit glass case, with the till on it (one picture of the
## set, scripts/pack/blender/build_shop_set.py) and his name plate.

const SET: Texture2D = preload("res://assets/pack/shop-counter.webp")
## How much of the screen's bottom the counter takes.
const HEIGHT: float = 154.0
## Where the wooden top's upper edge is in the picture, in its pixels.
const EDGE: float = 187.0


## His name plate stands there while he does.
var named: bool = true:
	set(value):
		named = value
		queue_redraw()


## Where the wooden top starts, in this control's pixels.
func top() -> float:
	return size.y - HEIGHT


func plate_rect() -> Rect2:
	# On the front of the counter, under the hint's line.
	return Rect2(size.x / 2.0 - 522.0, top() + 50.0, 128.0, 40.0)


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _draw() -> void:
	var y: float = top()
	# The counter's shade on the wall behind it.
	draw_polygon(PackedVector2Array([Vector2(0.0, y - 70.0), Vector2(size.x, y - 70.0), Vector2(size.x, y + 4.0), Vector2(0.0, y + 4.0)]),
			PackedColorArray([Color(0.10, 0.02, 0.10, 0.0), Color(0.10, 0.02, 0.10, 0.0), Color(0.10, 0.02, 0.10, 0.42), Color(0.10, 0.02, 0.10, 0.42)]))
	var shown: Vector2 = SET.get_size() / ShopRoom.FINER
	var wide: float = maxf(1.0, size.x / shown.x)
	draw_texture_rect(SET, Rect2(size.x / 2.0 - shown.x * wide / 2.0, y - EDGE / ShopRoom.FINER, shown.x * wide, shown.y), false)
	if not named:
		return
	var plate: Rect2 = plate_rect()
	var box := StyleBoxFlat.new()
	box.bg_color = Color("b57f24")
	box.set_corner_radius_all(11)
	box.shadow_color = Color(0.0, 0.0, 0.0, 0.4)
	box.shadow_size = 6
	box.shadow_offset = Vector2(0.0, 3.0)
	draw_style_box(box, plate)
	box.shadow_size = 0
	box.bg_color = Color("efc463")
	draw_style_box(box, Rect2(plate.position + Vector2(2.0, 1.5), plate.size - Vector2(4.0, 5.0)))
	box.bg_color = Color("ffe6a0")
	draw_style_box(box, Rect2(plate.position + Vector2(8.0, 4.0), Vector2(plate.size.x - 16.0, 5.0)))
	for x: float in [plate.position.x + 11.0, plate.end.x - 11.0]:
		draw_circle(Vector2(x, plate.get_center().y), 3.0, Color("8a5c12"), true, -1.0, true)
	draw_string(get_theme_default_font(), plate.position + Vector2(0.0, 29.0), "Benny", HORIZONTAL_ALIGNMENT_CENTER, plate.size.x, 26, Color("3a2408"))
