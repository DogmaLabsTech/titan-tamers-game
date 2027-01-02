extends SceneTree
## Draw the fishing prompts once, in the game's window.
## godot --path . --audio-driver Dummy --resolution 1366x1024 --script scripts/story/take_fishing.gd


func _initialize() -> void:
	_draw_sheet.call_deferred()


func _draw_sheet() -> void:
	root.transparent_bg = true
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(1366, 1024)
	for text: String in FishingArt.TILES:
		for pad: bool in [false, true]:
			var b := Button.new()
			b.text = text
			b.size = FishingArt.SIZE
			b.position = FishingArt.tile(text, pad).get_center() - b.size * 0.5
			b.mouse_filter = Control.MOUSE_FILTER_IGNORE
			TextLook.button(b, FishingArt.TILES[text], "", BattleLife.PROMPT_INSET)
			if pad:
				b.add_theme_constant_override("h_separation", 0)
				b.get_theme_stylebox("normal").content_margin_left += 56.0
			root.add_child(b)
	for text: String in FishingArt.WORDS:
		var label: Label = ScreenKit.title(text)
		label.set_anchors_preset(Control.PRESET_TOP_LEFT)
		label.add_theme_font_size_override("font_size", StoryLife.GOAL_SIZE)
		label.size = FishingArt.words(text).size
		label.position = FishingArt.words(text).position
		TextLook.plate(label)
		root.add_child(label)
	var icons := Node2D.new()
	icons.draw.connect(func() -> void:
		for family: String in PadLayout.FAMILIES:
			for button: String in PadLayout.CODES:
				PadGlyph.paint(icons, button, FishingArt.glyph(family, button).get_center(), 46.0, family))
	root.add_child(icons)
	for i: int in 6:
		await RenderingServer.frame_post_draw
	var sheet: Image = root.get_texture().get_image().get_region(Rect2i(0, 0, 1024, 1024))
	quit(sheet.save_png(FishingArt.SHEET))
