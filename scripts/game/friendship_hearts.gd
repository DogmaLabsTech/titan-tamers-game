class_name FriendshipHearts
extends Control
## The same five little hearts on the team and in the book.

var count: int = 0


static func make(pixels: float) -> FriendshipHearts:
	var row := FriendshipHearts.new()
	row.name = "Hearts"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.custom_minimum_size = Vector2(pixels * Fighter.FULL_HEARTS, pixels)
	row.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	return row


func show_for(f: Fighter) -> void:
	visible = f != null
	if visible:
		count = f.hearts()
		queue_redraw()


func _draw() -> void:
	var wide: float = custom_minimum_size.y
	for i: int in Fighter.FULL_HEARTS:
		var box := Rect2(i * wide, 0.0, wide, wide)
		draw_texture_rect(MenuLook.heart(), box, false, MenuLook.PAPER_BRIGHT)
		draw_texture_rect(MenuLook.heart(), box.grow(-2.0), false, MenuLook.HEART if i < count else MenuLook.INK_SOFT)


## One by the name of a friend with all five hearts.
static func badge(pixels: float) -> TextureRect:
	var heart := TextureRect.new()
	heart.name = "Friend"
	heart.texture = MenuLook.heart_sticker()
	heart.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	heart.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	heart.mouse_filter = Control.MOUSE_FILTER_IGNORE
	heart.custom_minimum_size = Vector2.ONE * pixels
	heart.size = heart.custom_minimum_size
	heart.visible = false
	return heart


## Twelve wide capitals can leave little room beside a heart. Keep the letters tall.
static func fit_name(label: Label, pixels: int) -> void:
	var font: Font = TeamLook._words
	if font != null and label.size.x > 1.0:
		var wide: float = font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, TeamLook.SMALLEST).x
		if wide > label.size.x - 3.0 and label.size.x > 100.0:
			var narrow := font.duplicate() as FontVariation
			narrow.spacing_glyph = floori((label.size.x - 4.0 - wide) / maxf(1.0, label.text.length() - 1.0))
			var scale_x: float = 1.0 + narrow.spacing_glyph * label.text.length() / wide
			narrow.variation_transform = Transform2D.IDENTITY.scaled(Vector2(scale_x, 1.0))
			label.add_theme_font_override("font", narrow)
		elif label.get_theme_font("font") != font:
			label.add_theme_font_override("font", font)
	TeamLook.fit(label, pixels)
