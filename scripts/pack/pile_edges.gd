class_name PileEdges
extends Control
## The rest of the pile behind the top card: card backs with a pale edge, the same for every card, so they
## give nothing away (the sides are for "Check the sides").

const STEP: Vector2 = Vector2(8.0, 9.0)

var _back: Texture2D = load(CardView.BACK_PATH)
## How many to draw, 0 to 2.
var count: int = 0:
	set(value):
		count = clampi(value, 0, 2)
		queue_redraw()
## Where the top card lies, in this control's pixels.
var card_rect: Rect2 = Rect2():
	set(value):
		card_rect = value
		queue_redraw()


func _draw() -> void:
	if count == 0:
		return
	var shadow := StyleBoxFlat.new()
	shadow.bg_color = Color(0.0, 0.0, 0.04, 0.3)
	shadow.set_corner_radius_all(int(CardView.BACK_CORNER))
	shadow.shadow_color = Color(0.0, 0.0, 0.04, 0.3)
	shadow.shadow_size = 14
	draw_style_box(shadow, Rect2(card_rect.position + STEP * count + Vector2(3.0, 8.0), card_rect.size))
	for i: int in range(count, 0, -1):
		var at := Rect2(card_rect.position + STEP * i, card_rect.size)
		# The card's thickness, then its back.
		var board := StyleBoxFlat.new()
		board.bg_color = Color("b9ad98")
		board.set_corner_radius_all(int(CardView.BACK_CORNER))
		draw_style_box(board, Rect2(at.position + Vector2(1.5, 2.5), at.size))
		draw_texture_rect(_back, at, false, Color(1.0, 1.0, 1.0).darkened(0.12 * i))
