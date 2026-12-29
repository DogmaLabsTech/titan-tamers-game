class_name MapLook
extends RefCounted
## The map page's paint and paper: its colours, its pictures (assets/game/map, painted by scripts/game/map/paint_map.py),
## its hand-cut paper and its words. PauseMap, MapView, MapPin, MapLife and MapCard all draw with these.

const ART: String = "res://assets/game/map/%s.webp"
const PAPER: Color = Color(0.992, 0.957, 0.867)
const INK: Color = Color(0.13, 0.15, 0.29)
const INK_SOFT: Color = Color(0.33, 0.33, 0.45)
const LINE: Color = Color(0.25, 0.17, 0.20)
const NIGHT: Color = Color(0.09, 0.14, 0.28)
const SUN: Color = Color(1.0, 0.80, 0.22)
const GOOD: Color = Color(0.20, 0.58, 0.32)
const FAR: Color = Color(0.20, 0.42, 0.66)
const SHUT: Color = Color(0.42, 0.42, 0.50)
## The titans in titans.webp, in its order, this many to a row (paint_map.py prints the list).
const TITANS: Array[String] = [
	"abyssa", "crownadon", "blazehound", "boulderback", "bubbo", "cinderpup", "coalcub", "cristallord", "darklord",
	"diamondhead", "diamondknite", "drageen", "driplet", "emberclaw", "frostfang", "frostnip", "galeforce", "gnashor",
	"grovecolossus", "gustling", "hackeen", "hackerlord", "magmaw", "magmite", "mossling", "obsidraan", "pebblump",
	"rockceen", "rockcor", "rooktan", "skarn", "sparkit", "splashfin", "stormzilla", "thornbeast", "tsunamaw", "vinelet",
	"voltjaw", "zaplet", "boilhorn", "chugbug", "fossiblaze", "fizzfawn", "thundeer", "cometooth", "galaxodon", "nibula", "gillagrin", "trisnap",
]
const TITAN_COLUMNS: int = 8
const TITAN_SIZE: float = 128.0
const BADGE_SIZE: float = 192.0
## The paper sheets: [the picture, how much of its edge is shadow, how much of it is never stretched].
const SHEETS: Dictionary[String, Array] = {
	"sheet": ["sheet", 18.0, 50.0], "sun": ["sheet-sun", 18.0, 50.0], "night": ["sheet-night", 18.0, 50.0],
	"tag": ["tag", 10.0, 30.0], "tag-sun": ["tag-sun", 10.0, 30.0], "tag-off": ["tag-off", 10.0, 30.0], "frame": ["frame", 18.0, 62.0],
}

## Every picture the map draws with but the places' cards: PauseMenu reads them ahead (files).
const PICTURES: Array[String] = [
	"island", "island-lines", "sea", "titans", "badges", "boat", "here", "star", "puff", "dot", "dot-pale", "compass",
	"cloud-1", "cloud-2", "cloud-3", "face", "lock",
]


## The files the map page opens with when the tamer is in `area`.
static func files(area: String) -> Array[String]:
	var out: Array[String] = []
	var sheets: Array = SHEETS.values().map(func(how: Array) -> String: return how[0])
	for picture: String in PICTURES + sheets + ["card-" + area]:
		out.append(ART % picture)
	return out


static func art(name: String) -> Texture2D:
	return load(ART % name) as Texture2D


## A sheet of paper as a panel or button face; `room`: the space between its edge and what is on it.
static func paper(kind: String, room: float = 18.0) -> StyleBoxTexture:
	var how: Array = SHEETS[kind]
	var s := StyleBoxTexture.new()
	s.texture = art(how[0])
	s.set_texture_margin_all(how[2])
	s.set_expand_margin_all(how[1])
	s.set_content_margin_all(room)
	s.draw_center = kind != "frame"
	return s


## The ring round what a controller or the keyboard is on: white with a night-blue rim, seen on yellow, paper and paint.
static func ring(corner: int = 26) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.draw_center = false
	s.border_color = Color(1.0, 1.0, 1.0)
	s.set_border_width_all(6)
	s.set_corner_radius_all(corner)
	s.set_expand_margin_all(8.0)
	s.shadow_color = Color(NIGHT, 0.95)
	s.shadow_size = 5
	return s


## Words: ink on paper.
static func ink(node_name: String, size: int, colour: Color = INK) -> Label:
	var l := Label.new()
	l.name = node_name
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", colour)
	l.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	l.add_theme_constant_override("outline_size", 0)
	l.add_theme_constant_override("line_spacing", -2)
	return l


## Words: light, on the night-blue paper.
static func light(node_name: String, size: int, colour: Color = PAPER) -> Label:
	var l: Label = ink(node_name, size, colour)
	l.add_theme_color_override("font_shadow_color", Color(NIGHT, 0.6))
	return l


## A paper button; `kind` "sheet" or "sun".
static func button(node_name: String, words: String, kind: String, size: int) -> Button:
	var b := Button.new()
	b.name = node_name
	b.text = words
	b.add_theme_font_size_override("font_size", size)
	for state: String in ["normal", "hover", "pressed", "disabled"]:
		b.add_theme_stylebox_override(state, paper("sun" if state == "pressed" else kind, 12.0))
	b.add_theme_stylebox_override("focus", ring())
	for state: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(state, INK)
	return b


## The picture of gym `gym`'s badge, or of the stone it is until it is won.
static func badge(gym: String, won: bool) -> AtlasTexture:
	var t := AtlasTexture.new()
	t.atlas = art("badges")
	t.region = Rect2(BADGE_SIZE * maxi(GameGyms.ORDER.find(gym), 0), 0.0 if won else BADGE_SIZE, BADGE_SIZE, BADGE_SIZE)
	return t


static func has_titan(id: String) -> bool:
	return TITANS.has(id)


static func titan(id: String) -> AtlasTexture:
	var at: int = maxi(TITANS.find(id), 0)
	var t := AtlasTexture.new()
	t.atlas = art("titans")
	t.region = Rect2(Vector2(at % TITAN_COLUMNS, at / TITAN_COLUMNS) * TITAN_SIZE, Vector2.ONE * TITAN_SIZE)
	return t


## The controller's A on a round spot, `size` pixels wide round `at`.
static func draw_a(on: CanvasItem, at: Vector2, size: float) -> void:
	on.draw_circle(at, size / 2.0, NIGHT, true, -1.0, true)
	on.draw_circle(at, size / 2.0 - 3.0, Color(0.36, 0.72, 0.38), true, -1.0, true)
	var font: Font = ThemeDB.fallback_font if not on is Control else (on as Control).get_theme_default_font()
	var text: int = int(size * 0.62)
	on.draw_string(font, at + Vector2(-size / 2.0, (font.get_ascent(text) - font.get_descent(text)) / 2.0 - 1.0), "A", HORIZONTAL_ALIGNMENT_CENTER, size, text, Color.WHITE)
