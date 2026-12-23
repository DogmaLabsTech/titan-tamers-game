class_name GameTheme
extends RefCounted
## The game's look: colours, the font and big kid-sized buttons. build() makes the Godot Theme that
## scenes/build_theme.gd saves to assets/ui/game_theme.tres; project.godot uses that file for every
## screen, so sections get the look without doing anything.

const THEME_PATH: String = "res://assets/ui/game_theme.tres"
const FONT_PATH: String = "res://assets/ui/fonts/inter-variable.ttf"

# Colours
const SKY: Color = Color(0.36, 0.67, 0.98)
const NIGHT: Color = Color(0.07, 0.1, 0.24)
const INK: Color = Color(0.11, 0.13, 0.27)
const CREAM: Color = Color(1.0, 0.98, 0.93)
const SUN: Color = Color(1.0, 0.82, 0.18)
const HIGHLIGHT: Color = Color(1.0, 0.9, 0.2)
## One colour per titan type and per menu section.
const TYPE_COLORS: Dictionary[String, Color] = {
	"fire": Color(1.0, 0.45, 0.25),
	"water": Color(0.25, 0.6, 1.0),
	"nature": Color(0.35, 0.78, 0.35),
	"storm": Color(1.0, 0.8, 0.2),
	"cosmic": Color(0.62, 0.42, 0.95),
}
const SECTION_COLORS: Dictionary[String, Color] = {
	"story": Color(1.0, 0.55, 0.25),
	"dex": Color(0.3, 0.62, 1.0),
	"pack": Color(0.95, 0.35, 0.6),
	"multiplayer": Color(0.32, 0.78, 0.45),
	"upload": Color(0.62, 0.44, 0.95),
}

# Sizes (at the 1366x1024 base size; the screen scales them)
const FONT_SIZE: int = 34
const TITLE_SIZE: int = 96
const HEADING_SIZE: int = 64
const CORNER: int = 32
const BUTTON_MIN_HEIGHT: int = 120
const FOCUS_BORDER: int = 10
const FONT_WEIGHT: int = 800


static func font() -> Font:
	var base: FontFile = load(FONT_PATH)
	var heavy := FontVariation.new()
	heavy.base_font = base
	var weight_tag: int = TextServerManager.get_primary_interface().name_to_tag("wght")
	heavy.variation_opentype = {weight_tag: FONT_WEIGHT}
	return heavy


## A rounded panel or button face.
static func box(fill: Color, border: Color = Color.TRANSPARENT, border_width: int = 0) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = fill
	s.set_corner_radius_all(CORNER)
	s.set_content_margin_all(24.0)
	if border_width > 0:
		s.border_color = border
		s.set_border_width_all(border_width)
	s.shadow_color = Color(0.0, 0.0, 0.0, 0.25)
	s.shadow_size = 10
	s.shadow_offset = Vector2(0.0, 6.0)
	return s


## The thick yellow ring a controller or keyboard highlight shows.
static func focus_ring() -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.draw_center = false
	s.border_color = HIGHLIGHT
	s.set_border_width_all(FOCUS_BORDER)
	s.set_corner_radius_all(CORNER + 6)
	s.set_expand_margin_all(8.0)
	return s


static func build() -> Theme:
	var t := Theme.new()
	t.default_font = font()
	t.default_font_size = FONT_SIZE

	t.set_stylebox("normal", "Button", box(CREAM, INK, 4))
	t.set_stylebox("hover", "Button", box(Color(1.0, 1.0, 1.0), INK, 4))
	t.set_stylebox("pressed", "Button", box(SUN, INK, 4))
	t.set_stylebox("disabled", "Button", box(Color(0.8, 0.8, 0.8), Color(0.5, 0.5, 0.5), 4))
	t.set_stylebox("focus", "Button", focus_ring())
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		t.set_color(state, "Button", INK)
	t.set_constant("h_separation", "Button", 16)
	t.set_constant("icon_max_width", "Button", 0)

	t.set_color("font_color", "Label", CREAM)
	t.set_color("font_outline_color", "Label", INK)
	t.set_constant("outline_size", "Label", 14)
	t.set_color("font_shadow_color", "Label", Color(0.0, 0.0, 0.0, 0.35))
	t.set_constant("shadow_offset_y", "Label", 4)

	t.set_type_variation("TitleLabel", "Label")
	t.set_font_size("font_size", "TitleLabel", TITLE_SIZE)
	t.set_constant("outline_size", "TitleLabel", 24)
	t.set_type_variation("HeadingLabel", "Label")
	t.set_font_size("font_size", "HeadingLabel", HEADING_SIZE)
	t.set_constant("outline_size", "HeadingLabel", 18)

	t.set_stylebox("panel", "PanelContainer", box(Color(1.0, 1.0, 1.0, 0.92), INK, 4))
	return t
