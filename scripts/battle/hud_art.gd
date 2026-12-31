class_name HudArt
extends RefCounted
## What the fight's HUD draws with: its slanted type, its own icons (assets/battle/icons, drawn for
## this game), each titan's face for the team and the lists, and the items' pictures
## (assets/battle/items, drawn for this game after their 3D models).

const ICONS: String = "res://assets/battle/icons/%s.svg"
const INK: Color = Color(0.05, 0.04, 0.15)
const GOLD: Color = Color(1.0, 0.83, 0.28)
## The rims: warm, like the light on the field.
const CREAM: Color = Color(1.0, 0.94, 0.8)
const WORDS: Color = Color(1.0, 0.99, 0.96)
const QUIET: Color = Color(0.9, 0.9, 0.98)
## Words on a greyed button, on GREY_FACE: they must still read.
const GREY_WORDS: Color = Color(0.8, 0.82, 0.9)
const GREY_FACE: Color = Color(0.2, 0.2, 0.29, 0.94)
## The colours of moves without a type.
const PLAIN: Color = Color(0.52, 0.45, 0.62)
const HEAL: Color = Color(0.2, 0.76, 0.5)
const GUARD: Color = Color(0.42, 0.56, 0.95)
## A face picture's size (px).
const FACE: int = 192
## The clear room round a whole picture (a share of its side).
const ROOM: float = 0.05
const ITEMS: String = "res://assets/battle/items/%s.svg"
## In hud_slab.gdshader's order, from 1 (0: a dry brush).
const STROKES: Array[String] = ["fire", "water", "nature", "storm", "cosmic"]

## Where each titan's face is on its cut-out: its middle (shares of the width and the height) and how
## wide to cut (a share of the width), so in the team strip the eyes sit alike. By eye, one by one.
const FACES: Dictionary[String, Vector3] = {
	"abyssa": Vector3(0.49, 0.37, 0.42), "crownadon": Vector3(0.42, 0.24, 0.30), "blazehound": Vector3(0.28, 0.38, 0.48),
	"boulderback": Vector3(0.68, 0.26, 0.38), "bubbo": Vector3(0.63, 0.38, 0.62), "cinderpup": Vector3(0.72, 0.40, 0.54),
	"coalcub": Vector3(0.65, 0.34, 0.62), "cristallord": Vector3(0.52, 0.36, 0.32), "darklord": Vector3(0.50, 0.20, 0.42),
	"diamondhead": Vector3(0.50, 0.37, 0.60), "diamondknite": Vector3(0.40, 0.21, 0.50), "drageen": Vector3(0.37, 0.21, 0.28),
	"driplet": Vector3(0.47, 0.58, 0.64), "emberclaw": Vector3(0.66, 0.14, 0.34), "frostfang": Vector3(0.37, 0.28, 0.44),
	"frostnip": Vector3(0.41, 0.34, 0.58), "galeforce": Vector3(0.48, 0.35, 0.52), "gnashor": Vector3(0.32, 0.18, 0.48),
	"grovecolossus": Vector3(0.40, 0.33, 0.34), "gustling": Vector3(0.57, 0.47, 0.52), "hackeen": Vector3(0.42, 0.28, 0.40),
	"hackerlord": Vector3(0.32, 0.37, 0.44), "magmaw": Vector3(0.50, 0.23, 0.40), "magmite": Vector3(0.44, 0.37, 0.46),
	"mossling": Vector3(0.37, 0.43, 0.54), "obsidraan": Vector3(0.30, 0.29, 0.46), "pebblump": Vector3(0.30, 0.42, 0.54),
	"rockceen": Vector3(0.49, 0.15, 0.34), "rockcor": Vector3(0.56, 0.61, 0.56), "rooktan": Vector3(0.42, 0.19, 0.34),
	"skarn": Vector3(0.60, 0.20, 0.38), "sparkit": Vector3(0.64, 0.40, 0.54), "splashfin": Vector3(0.63, 0.24, 0.42),
	"stormzilla": Vector3(0.78, 0.46, 0.42), "thornbeast": Vector3(0.28, 0.58, 0.46), "tsunamaw": Vector3(0.60, 0.27, 0.64),
	"vinelet": Vector3(0.46, 0.29, 0.46), "voltjaw": Vector3(0.26, 0.36, 0.48), "zaplet": Vector3(0.33, 0.54, 0.54),
	"sizzlet": Vector3(0.40, 0.48, 0.50), "hailjaw": Vector3(0.25, 0.33, 0.46), "snolder": Vector3(0.27, 0.36, 0.50),
	"chugbug": Vector3(0.36, 0.60, 0.52), "boilhorn": Vector3(0.40, 0.58, 0.40), "fossiblaze": Vector3(0.24, 0.24, 0.46),
	"fizzfawn": Vector3(0.40, 0.36, 0.56), "thundeer": Vector3(0.38, 0.42, 0.34),
	"nibula": Vector3(0.35, 0.55, 0.60), "cometooth": Vector3(0.30, 0.60, 0.50), "galaxodon": Vector3(0.30, 0.55, 0.50), "trisnap": Vector3(0.50, 0.21, 0.44), "gillagrin": Vector3(0.25, 0.33, 0.46),
	"briarjaw": Vector3(0.36, 0.20, 0.56), "krakashell": Vector3(0.37, 0.34, 0.36), "voidgryph": Vector3(0.33, 0.28, 0.50),
	"lilybob": Vector3(0.36, 0.58, 0.68), "galeshark": Vector3(0.30, 0.29, 0.36),
}
## A close-up's shape (width to height), the team strip's.
const CLOSE: float = 88.0 / 68.0

static var _fonts: Dictionary[String, Font] = {}
static var _icons: Dictionary[String, Texture2D] = {}
static var _faces: Dictionary[String, Texture2D] = {}
static var _items: Dictionary[String, Texture2D] = {}


## The HUD's type: "title" (heavy, slanted: names and big words), "words" (upright, to read), "number"
## (slanted, every digit as wide as the next, so a running count does not jitter).
static func font(kind: String) -> Font:
	if _fonts.has(kind):
		return _fonts[kind]
	var made := FontVariation.new()
	made.base_font = load(GameTheme.FONT_PATH) as Font
	var text: TextServer = TextServerManager.get_primary_interface()
	made.variation_opentype = {text.name_to_tag("wght"): 700 if kind == "words" else 900, text.name_to_tag("opsz"): 20 if kind == "words" else 32}
	if kind != "words":
		made.variation_transform = Transform2D(Vector2(1.0, HudSlab.LEAN), Vector2(0.0, 1.0), Vector2.ZERO)
	if kind == "number":
		made.opentype_features = {text.name_to_tag("tnum"): 1}
	_fonts[kind] = made
	return made


## A label in the HUD's type, one line, with a thin dark edge so it reads on any paint.
static func label(kind: String, size: int, colour: Color = WORDS, edge: int = 6) -> Label:
	var made := Label.new()
	made.add_theme_font_override("font", font(kind))
	made.add_theme_font_size_override("font_size", size)
	made.add_theme_color_override("font_color", colour)
	made.add_theme_color_override("font_outline_color", Color(INK, 0.85))
	made.add_theme_constant_override("outline_size", edge)
	made.add_theme_color_override("font_shadow_color", Color(INK, 0.45))
	made.add_theme_constant_override("shadow_offset_x", 0)
	made.add_theme_constant_override("shadow_offset_y", 3)
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return made


## The px `label`'s own words need across.
static func width_of(label: Label) -> float:
	return label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x


static func icon(id: String) -> Texture2D:
	if not _icons.has(id):
		_icons[id] = load(ICONS % id) as Texture2D
	return _icons[id]


## An icon as a control of `size` px.
static func icon_view(id: String, size: float) -> TextureRect:
	var view := TextureRect.new()
	view.name = "Icon"
	view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	view.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	view.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	view.custom_minimum_size = Vector2(size, size)
	view.size = Vector2(size, size)
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if not id.is_empty():
		view.texture = icon(id)
	return view


## A move's icon: its type's, a heart, a shield, or a plain strike's.
static func move_icon(move: GameTitans.Move) -> String:
	if move.kind == "heal" or move.kind == "guard":
		return move.kind
	return type_icon(move.type)


static func type_icon(type: String) -> String:
	return type if GameTheme.TYPE_COLORS.has(type) else "strike"


## A type's paint: deep enough that white reads on it.
static func paint_of(type: String) -> Color:
	match type:
		"fire":
			return Color(0.93, 0.34, 0.13)
		"water":
			return Color(0.13, 0.48, 0.93)
		"nature":
			return Color(0.2, 0.62, 0.24)
		"storm":
			return Color(0.88, 0.58, 0.04)
		"cosmic":
			return Color(0.52, 0.3, 0.89)
	return PLAIN


static func move_paint(move: GameTitans.Move) -> Color:
	if move.kind == "heal":
		return HEAL
	if move.kind == "guard":
		return GUARD
	return paint_of(move.type)


## The titan's face from its card's cut-out, made small once with its own mipmaps (null: no picture).
## Whole: all of it, with clear room round it, so nothing is cut off (cards, lists). Not whole: a
## close-up of its face (FACES), edge to edge, for a small slab that cuts it to its shape (the team strip).
static func face(species: GameTitans.Titan, whole: bool = true) -> Texture2D:
	if species == null or species.cutout.is_empty():
		return null
	var key: String = species.look_id() + (" whole" if whole else "")
	if _faces.has(key):
		return _faces[key]
	var made: Texture2D = null
	if ResourceLoader.exists(species.cutout):
		var card: Texture2D = load(species.cutout) as Texture2D
		made = _fitted(card.get_image() if card != null else null, whole, FACES.get(species.id, Vector3(0.5, 0.3, 0.6)))
		if species.dark and made != null:
			made = NightDust.dusty_picture(made)
	_faces[key] = made
	return made


## `image`'s drawn part in a square of FACE px with mipmaps: all of it with room round it, or the
## close-up `at` (null: nothing drawn).
static func _fitted(image: Image, whole: bool, at: Vector3) -> Texture2D:
	if image == null or image.is_empty():
		return null
	if image.is_compressed():
		image.decompress()
	image.convert(Image.FORMAT_RGBA8)
	var used: Rect2i = _solid(image) if whole else image.get_used_rect()
	if not used.has_area():
		return null
	if whole:
		var most: int = maxi(used.size.x, used.size.y)
		var room: int = roundi(FACE * (1.0 - 2.0 * ROOM))
		var small := Vector2i(maxi(1, used.size.x * room / most), maxi(1, used.size.y * room / most))
		var part: Image = image.get_region(used)
		part.resize(small.x, small.y, Image.INTERPOLATE_LANCZOS)
		image = Image.create_empty(FACE, FACE, false, Image.FORMAT_RGBA8)
		image.blit_rect(part, Rect2i(Vector2i.ZERO, small), Vector2i((FACE - small.x) / 2, (FACE - small.y) / 2))
	else:
		var wide: float = at.z * image.get_width()
		var cut := Vector2i(Vector2(wide, wide / CLOSE))
		var from := Vector2i(Vector2(at.x * image.get_width(), at.y * image.get_height()) - Vector2(cut) * 0.5)
		# get_region would fill what lies outside with nothing: the same as beside the titan.
		image = image.get_region(Rect2i(from, cut))
		image.resize(FACE, roundi(FACE / CLOSE), Image.INTERPOLATE_LANCZOS)
	image.fix_alpha_edges()
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


## The part of `image` that is really drawn: a faint glow or shadow round it does not count, so the
## picture is centred by what the eye sees.
static func _solid(image: Image) -> Rect2i:
	var used: Rect2i = image.get_used_rect()
	if not used.has_area():
		return used
	var small: Image = image.get_region(used)
	small.resize(64, 64, Image.INTERPOLATE_BILINEAR)
	var solid := Rect2i()
	for y: int in 64:
		for x: int in 64:
			if small.get_pixel(x, y).a > 0.3:
				var here := Rect2i(x, y, 1, 1)
				solid = here if not solid.has_area() else solid.merge(here)
	if not solid.has_area():
		return used
	# A cell of room, so no thin tip is lost.
	solid = solid.grow(1)
	var share: Vector2 = Vector2(used.size) / 64.0
	var from := Vector2i((Vector2(solid.position) * share).floor())
	var to := Vector2i((Vector2(solid.end) * share).ceil())
	return Rect2i(used.position + from, to - from).intersection(used)


## An item's drawn picture, in the titans' cards' look (null: none drawn).
static func item(id: String) -> Texture2D:
	if not _items.has(id):
		_items[id] = load(ITEMS % id) as Texture2D if ResourceLoader.exists(ITEMS % id) else null
	return _items[id]


## The brush stroke of a type's paint: flame licks, waves, leaves, a zigzag, a soft arc with stars.
static func stroke_of(type: String) -> int:
	return STROKES.find(type) + 1
