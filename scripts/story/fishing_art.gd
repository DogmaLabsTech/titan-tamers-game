class_name FishingArt
extends RefCounted
## The few prompts at the dock share one sheet, made with TextLook and PadGlyph by take_fishing.gd.

const SHEET: String = "res://assets/story/fishing.png"
const TILES: Dictionary[String, Color] = {"Fish": TextLook.PLAIN, "Wait...": TextLook.PLAIN, "Pull!": TextLook.GOLD,
		"Try again": TextLook.PLAIN, "Stop": TextLook.QUIET}
const WORDS: Array[String] = ["Pull when the float dips.", "A bite!", "It got away. Try again?"]
const SIZE: Vector2 = Vector2(420, GameTheme.BUTTON_MIN_HEIGHT)


static func tile(text: String, pad: bool) -> Rect2:
	return Rect2(512 if pad else 0, TILES.keys().find(text) * 136, 512, 136)


static func glyph(family: String, button: String) -> Rect2:
	var n: int = PadLayout.FAMILIES.find(family) * PadLayout.CODES.size() + PadLayout.CODES.keys().find(button)
	return Rect2(n % 12 * 84, 680 + floori(n / 12.0) * 60, 84, 60)


static func words(text: String) -> Rect2:
	var i: int = WORDS.find(text)
	return Rect2(512 if i == 1 else 0, 860 if i < 2 else 942, 512, 82)


## The controller's own glyph fits beside the words on the second tile.
class Tile extends Button:
	var sheet: Texture2D = load(SHEET)
	var job: String = "a"
	var caption: String:
		set(value):
			caption = value
			accessibility_name = value
			queue_redraw()

	func _ready() -> void:
		custom_minimum_size = SIZE
		focus_mode = Control.FOCUS_NONE
		var empty := StyleBoxEmpty.new()
		for state: String in ["normal", "pressed", "hover", "hover_pressed"]:
			add_theme_stylebox_override(state, empty)
		GameInput.of(self).kind_changed.connect(func(_kind: String) -> void: queue_redraw())
		GameInput.of(self).buttons_changed.connect(queue_redraw)

	func _draw() -> void:
		var pad: bool = GameInput.of(self).last_kind == GameInput.CONTROLLER
		var held: bool = get_draw_mode() in [DRAW_PRESSED, DRAW_HOVER_PRESSED]
		var tint: Color = Color(0.85, 0.85, 0.85) if held else Color.WHITE
		var source: Rect2 = FishingArt.tile(caption, pad)
		var middle: Vector2 = size * 0.5 + Vector2.DOWN * (3.0 if held else 0.0)
		draw_texture_rect_region(sheet, Rect2(middle - source.size * 0.5, source.size), source, tint)
		if pad:
			var icon: Rect2 = FishingArt.glyph(PadLayout.family(), PadLayout.button_of(job))
			draw_texture_rect_region(sheet, Rect2(middle - icon.size * 0.5 - Vector2(128, 0), icon.size), icon, tint)
