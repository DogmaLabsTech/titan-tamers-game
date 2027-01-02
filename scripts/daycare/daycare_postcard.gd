class_name DaycarePostcard
extends RefCounted
## A picture on the left, Posy's words on the right. The stamp wears the titan's mark.

static func make(titans: GameTitans, card: Dictionary) -> PanelContainer:
	var species: GameTitans.Titan = titans.get_titan(card.id)
	var paper: PanelContainer = MenuLook.card("Postcard", 450.0)
	paper.custom_minimum_size = Vector2(1140.0, 450.0)
	paper.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 36)
	paper.add_child(row)
	var place: TextureRect = TeamLook.place(species.type, false, 20.0)
	place.custom_minimum_size.x = 402.0
	row.add_child(place)
	var shade := Node2D.new()
	place.add_child(shade)
	shade.scale = Vector2(1.0, 0.16)
	shade.draw.connect(func() -> void: shade.draw_circle(Vector2.ZERO, 112, Color(MenuLook.NIGHT, 0.22), true, -1.0, true))
	place.resized.connect(func() -> void: shade.position = place.size * Vector2(0.5, 0.86))
	var picture := TextureRect.new()
	picture.name = "Picture"
	picture.texture = HudArt.face(species)
	picture.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 18)
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	place.add_child(picture)
	var words := VBoxContainer.new()
	words.name = "Words"
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", 14)
	row.add_child(words)
	var top := HBoxContainer.new()
	words.add_child(top)
	var heading := VBoxContainer.new()
	heading.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	heading.alignment = BoxContainer.ALIGNMENT_CENTER
	top.add_child(heading)
	heading.add_child(MenuLook.rounded(MenuLook.ink("From", "From the daycare", 42)))
	var sky: String = DaycareMail.SKY.get(str(card.get("sky")), "Shellport")
	heading.add_child(MenuLook.ink("Sky", sky, 26, MenuLook.INK_SOFT))
	var stamp := Stamp.new()
	stamp.mark = TeamLook.icon(TeamLook.type_icon(species.type))
	stamp.custom_minimum_size = Vector2(170.0, 116.0)
	top.add_child(stamp)
	for i: int in card.lines.size():
		var line: Label = MenuLook.ink("Line%d" % i, card.lines[i], 32 if i == 0 else 29)
		line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		words.add_child(line)
	return paper


class Stamp:
	extends Control
	var mark: Texture2D

	func _draw() -> void:
		var edge: Color = DaycareLife.KEEPER_TINT
		var ink := Color(MenuLook.INK, 0.52)
		draw_set_transform(Vector2(104, 55), 0.12)
		draw_rect(Rect2(-44, -47, 88, 94), edge)
		draw_rect(Rect2(-38, -41, 76, 82), MenuLook.PAPER_BRIGHT)
		for side: int in [-1, 1]:
			for i: int in 8:
				draw_rect(Rect2(side * 44 - 3, i * 12 - 44, 6, 5), MenuLook.PAPER)
				draw_rect(Rect2(i * 11 - 41, side * 47 - 3, 5, 6), MenuLook.PAPER)
		draw_texture_rect(mark, Rect2(-33, -33, 66, 66), false)
		draw_set_transform(Vector2(0, 68), -0.12)
		for i: int in 3:
			var wave := PackedVector2Array()
			for x: int in range(0, 94, 3):
				wave.append(Vector2(x, sin(x * 0.1) * 4.0 + i * 10))
			draw_polyline(wave, ink, 3.0, true)
