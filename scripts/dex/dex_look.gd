class_name DexLook
extends RefCounted
## What the Titan-dex is made of: a field book in the pause menu's paper (MenuLook), its teal cover, its pages, the
## homes the titans are seen in and the ink a titan not caught yet is drawn with. The pictures are painted by
## scripts/dex/paint_dex_art.py.

const COVER: String = "res://assets/dex/cover.gdshader"
const PAGE: String = "res://assets/dex/page.gdshader"
const LEAF: String = "res://assets/dex/leaf.gdshader"
const SHAPE: String = "res://assets/dex/shape.gdshader"
const STAMP: String = "res://assets/dex/stamp.gdshader"
const PAINT: String = "res://assets/dex/paint.gdshader"
const SKETCH: String = "res://assets/dex/sketch.gdshader"
const TILE: String = "res://assets/dex/%s.png"
const TITAN: String = "res://assets/dex/titan.gdshader"
## Every titan's photo, taken by scripts/dex/take_photos.gd.
const PHOTO: String = "res://assets/dex/photos/%s.webp"
## Every titan's outline and eyes from its most telling side, by the same script: for one not caught yet.
const OUTLINE: String = "res://assets/dex/shapes/%s.webp"
const HOME: String = "res://assets/dex/home_%s.webp"
## The paper stands this far inside its node, for its shadow (page.gdshader's room).
const ROOM: float = 28.0
## The stain on the pages when no titan's own colour is on them.
const WASH: Color = Color(0.42, 0.68, 0.66)
const PENCIL: Color = Color(0.42, 0.38, 0.36)
## A finger may press this much (pixels) over and under where Back is drawn: with it, it is GameTheme.BUTTON_MIN_HEIGHT high.
const REACH: float = 18.0

## How the light falls in each type's home: the sun, the light from everywhere, the light round the back, the light the ground throws
## up at it, and the colour of a shadow on that ground.
const LIGHT: Dictionary[String, Array] = {
	"fire": [Color(1.0, 0.86, 0.68), Color(0.92, 0.78, 0.78), Color(1.0, 0.74, 0.50), Color(1.0, 0.62, 0.42), Color(0.20, 0.07, 0.07)],
	"water": [Color(1.0, 0.97, 0.90), Color(0.80, 0.88, 0.95), Color(0.74, 0.92, 1.0), Color(1.0, 0.90, 0.68), Color(0.28, 0.19, 0.12)],
	"nature": [Color(1.0, 0.97, 0.84), Color(0.82, 0.90, 0.82), Color(0.90, 1.0, 0.72), Color(0.74, 0.96, 0.52), Color(0.05, 0.16, 0.06)],
	"storm": [Color(1.0, 0.94, 0.80), Color(0.80, 0.84, 0.94), Color(1.0, 0.90, 0.62), Color(0.80, 0.94, 0.60), Color(0.08, 0.16, 0.08)],
	"cosmic": [Color(1.0, 0.92, 0.94), Color(0.84, 0.80, 0.98), Color(0.70, 0.94, 1.0), Color(0.80, 0.68, 1.0), Color(0.12, 0.08, 0.26)],
}
## The grass before a titan's feet where its home is green: how many blades across a picture, their colour at the foot
## and at the tip. (Sand, rock and crystal are bare.)
const BLADES: Dictionary[String, Array] = {
	"nature": [30.0, Color(0.20, 0.50, 0.14), Color(0.62, 0.84, 0.32)],
	"storm": [30.0, Color(0.26, 0.46, 0.16), Color(0.70, 0.80, 0.34)],
}


static func cover_look() -> ShaderMaterial:
	return _look(COVER, ["cloth", "leaves"])


## fold: where the fold is (0: a single page). rim: only the paper's upper and lower edges, so deep, over what scrolls on it.
static func page_look(fold: float = 0.0, rim: float = 0.0) -> ShaderMaterial:
	var look: ShaderMaterial = _look(PAGE, ["grain", "leaves"])
	look.set_shader_parameter(&"fold", fold)
	look.set_shader_parameter(&"rim", rim)
	look.set_shader_parameter(&"wash", WASH)
	return look


static func leaf_look() -> ShaderMaterial:
	return _look(LEAF, ["grain"])


## A titan on its home's ground. living: from the page's own 3D view, else from its photo.
static func titan_look(living: bool) -> ShaderMaterial:
	var look: ShaderMaterial = _look(TITAN, [])
	look.set_shader_parameter(&"living", living)
	look.set_shader_parameter(&"linear_light", MenuIcon.linear_views())
	return look


## A titan stretches and squashes for joy, its feet on the ground.
static func hop(on: Node, look: ShaderMaterial) -> Tween:
	var squash: Callable = func(to: Vector2) -> void: look.set_shader_parameter(&"squash", to)
	var jump: Tween = on.create_tween()
	var last := Vector2.ONE
	for step: Array in [[Vector2(1.08, 0.88), 0.08], [Vector2(0.94, 1.09), 0.13], [Vector2(1.04, 0.95), 0.12], [Vector2.ONE, 0.14]]:
		jump.tween_method(squash, last, step[0], step[1]).set_trans(Tween.TRANS_SINE)
		last = step[0]
	return jump


## The blades of a type's home before the titan's feet. share: fewer on a small picture.
static func grow(look: ShaderMaterial, type: String, share: float = 1.0) -> void:
	var blades: Array = BLADES.get(type, [0.0, Color.BLACK, Color.BLACK])
	look.set_shader_parameter(&"blades", float(blades[0]) * share)
	look.set_shader_parameter(&"blade_low", blades[1])
	look.set_shader_parameter(&"blade_high", blades[2])


## The light of a type's home on a stage (scenes/dex/build_dex.gd).
static func light_stage(stage: Node, type: String) -> void:
	var light: Array = LIGHT.get(type, LIGHT["nature"])
	(stage.get_node("KeyLight") as DirectionalLight3D).light_color = light[0]
	(stage.get_node("WorldEnvironment") as WorldEnvironment).environment.ambient_light_color = light[1]
	(stage.get_node("RimLight") as DirectionalLight3D).light_color = light[2]
	(stage.get_node("FillLight") as DirectionalLight3D).light_color = light[3]
	var ground := stage.get_node_or_null("Ground") as DexGround
	if ground != null:
		ground.tint(light[4])


## A titan's photo, or its card's cut-out while there is none.
static func photo_of(t: GameTitans.Titan) -> Texture2D:
	var path: String = PHOTO % t.id
	return load(path if ResourceLoader.exists(path) else t.cutout) as Texture2D


## The outline a titan not caught yet is drawn from.
static func outline_of(t: GameTitans.Titan) -> Texture2D:
	var path: String = OUTLINE % t.id
	return load(path if ResourceLoader.exists(path) else t.cutout) as Texture2D


## A leather label sewn on the book's cover, with a gold rim.
static func plate() -> StyleBoxTexture:
	var made := StyleBoxTexture.new()
	made.texture = load(TILE % "plate") as Texture2D
	made.set_texture_margin_all(32.0)
	made.set_expand_margin_all(10.0)
	made.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	made.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	made.set_content_margin_all(9.0)
	made.content_margin_left = 22.0
	made.content_margin_right = 22.0
	return made


## The scroll bar of a book: a silk bookmark in a groove of the paper.
static func bookmark(bar: ScrollBar) -> void:
	var groove := StyleBoxFlat.new()
	groove.bg_color = Color(PENCIL, 0.20)
	groove.set_corner_radius_all(5)
	groove.expand_margin_left = -7.0
	groove.expand_margin_right = -7.0
	groove.content_margin_left = 12.0
	groove.content_margin_right = 12.0
	bar.add_theme_stylebox_override("scroll", groove)
	for state: Array in [["grabber", 1.0], ["grabber_highlight", 1.12], ["grabber_pressed", 0.88]]:
		var silk := StyleBoxTexture.new()
		silk.texture = load(TILE % "ribbon") as Texture2D
		silk.texture_margin_top = 16.0
		silk.texture_margin_bottom = 24.0
		silk.texture_margin_left = 11.0
		silk.texture_margin_right = 11.0
		silk.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		silk.modulate_color = Color(state[1], state[1], state[1])
		bar.add_theme_stylebox_override(state[0], silk)


## A bar painted with a brush. `seed`: no two look alike.
static func brushed(bar: MenuMeter, seed: float) -> MenuMeter:
	var look: ShaderMaterial = _look(PAINT, ["grain"])
	look.set_shader_parameter(&"seed", seed)
	wear(bar, look)
	return bar


## The highlight for a yellow button: the sun ring would not show on it.
static func dark_ring() -> StyleBoxFlat:
	var made: StyleBoxFlat = MenuLook.ring()
	made.border_color = MenuLook.INK
	made.set_border_width_all(5)
	made.set_expand_margin_all(9.0)
	made.shadow_color = Color(1.0, 0.97, 0.88, 0.95)
	made.shadow_size = 5
	return made


static func shape_look() -> ShaderMaterial:
	return _look(SHAPE, ["grain"])


static func sketch_look() -> ShaderMaterial:
	return _look(SKETCH, ["grain"])


static func stamp_look() -> ShaderMaterial:
	return _look(STAMP, ["grain"])


static func _look(shader: String, tiles: Array[String]) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(shader) as Shader
	for tile: String in tiles:
		look.set_shader_parameter(tile, load(TILE % tile))
	return look


## Gives `node` this material and tells it the node's size, now and whenever it changes.
static func wear(node: Control, look: ShaderMaterial) -> void:
	node.material = look
	var fit: Callable = func() -> void: look.set_shader_parameter(&"size", node.size)
	node.resized.connect(fit)
	fit.call()


## A type's own colour for things on paper: a tag, a bar, a stain.
static func colour_of(type: String) -> Color:
	return HudArt.paint_of(type)


## A rounded tag in `colour` with an icon and a word on it.
static func tag(node_name: String, icon: String, text: String, colour: Color, pixels: int = 26) -> PanelContainer:
	var made: PanelContainer = MenuLook.pill(node_name, text, colour, MenuLook.PAPER_BRIGHT, pixels)
	var box := made.get_theme_stylebox("panel") as StyleBoxFlat
	box.set_corner_radius_all(22)
	box.content_margin_left = 10.0 if not icon.is_empty() else 18.0
	box.content_margin_right = 18.0
	box.content_margin_top = 3.0
	box.content_margin_bottom = 4.0
	box.border_color = colour.darkened(0.28)
	box.border_width_bottom = 4
	var words := made.get_node("Words") as Label
	words.add_theme_color_override("font_outline_color", colour.darkened(0.45))
	words.add_theme_constant_override("outline_size", 5)
	if icon.is_empty():
		return made
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 7)
	made.remove_child(words)
	made.add_child(row)
	row.add_child(HudArt.icon_view(icon, pixels * 1.3))
	row.add_child(words)
	return made


## A section's name on a brush stroke.
static func heading(node_name: String, text: String) -> PanelContainer:
	var made: PanelContainer = MenuLook.section(node_name, text, MenuLook.PAGE_COLOURS["Dex"])
	var stroke := made.get_theme_stylebox("panel") as StyleBoxTexture
	stroke.content_margin_left = 18.0
	# (A long name needs more of the stroke: its tail is dry.)
	var wide: float = MenuLook.round_font().get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 27).x
	stroke.content_margin_right = 76.0 + wide * 0.32
	stroke.content_margin_top = 6.0
	stroke.content_margin_bottom = 9.0
	var words := made.get_node("Words") as Label
	words.add_theme_font_size_override("font_size", 27)
	words.add_theme_constant_override("outline_size", 3)
	words.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	return made


## A round stamp with a type's icon, for a card's corner.
static func stamp(type: String, pixels: float = 44.0) -> Panel:
	var made := Panel.new()
	made.name = "Stamp"
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.custom_minimum_size = Vector2(pixels, pixels)
	made.size = made.custom_minimum_size
	var box := StyleBoxFlat.new()
	box.bg_color = colour_of(type).lightened(0.12)
	box.border_color = MenuLook.PAPER_BRIGHT
	box.set_border_width_all(4)
	box.set_corner_radius_all(roundi(pixels / 2.0))
	box.shadow_color = Color(MenuLook.NIGHT, 0.32)
	box.shadow_size = 4
	box.shadow_offset = Vector2(0.0, 2.0)
	made.add_theme_stylebox_override("panel", box)
	var icon: TextureRect = HudArt.icon_view(HudArt.type_icon(type), pixels * 0.60)
	icon.position = Vector2.ONE * pixels * 0.20
	made.add_child(icon)
	return made


## A round button of `colour` with a picture on it, for the head of a line.
static func icon_chip(picture: Texture2D, colour: Color, pixels: float) -> Panel:
	var made := Panel.new()
	made.name = "Chip"
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.custom_minimum_size = Vector2(pixels, pixels)
	var box := StyleBoxFlat.new()
	box.bg_color = colour
	box.set_corner_radius_all(roundi(pixels / 2.0))
	box.border_color = colour.darkened(0.28)
	box.border_width_bottom = 4
	made.add_theme_stylebox_override("panel", box)
	var icon: TextureRect = HudArt.icon_view("", pixels * 0.62)
	icon.texture = picture
	icon.position = Vector2(0.19, 0.17) * pixels
	made.add_child(icon)
	return made


## The look of the stage a hologram stands on, and of the titan on it.
static func stage_look() -> ShaderMaterial:
	return _look("res://assets/dex/holo_stage.gdshader", [])


static func holo_look() -> ShaderMaterial:
	var look: ShaderMaterial = _look("res://assets/dex/holo.gdshader", [])
	look.set_shader_parameter(&"linear_light", MenuIcon.linear_views())
	return look


static func holo_shape_look() -> ShaderMaterial:
	return _look("res://assets/dex/holo_shape.gdshader", [])


## Draws a pencil's dashes round `rect` with round corners.
static func dashes(on: CanvasItem, rect: Rect2, corner: float, colour: Color, wide: float = 3.0, dash: float = 13.0) -> void:
	var points := PackedVector2Array()
	for k: int in 4:
		var middle: Vector2 = [rect.end - Vector2(corner, corner), Vector2(rect.position.x + corner, rect.end.y - corner),
				rect.position + Vector2(corner, corner), Vector2(rect.end.x - corner, rect.position.y + corner)][k]
		for step: int in 7:
			points.append(middle + Vector2.from_angle(PI / 2.0 * (k + step / 6.0)) * corner)
	points.append(points[0])
	var lines := PackedVector2Array()
	var gone: float = 0.0
	for i: int in points.size() - 1:
		var from: Vector2 = points[i]
		var long: float = from.distance_to(points[i + 1])
		var done: float = 0.0
		while done < long - 0.01:
			var left: float = dash - fmod(gone, dash)
			var now: float = minf(left if left > 0.01 else dash, long - done)
			if int((gone + 0.01) / dash) % 2 == 0:
				lines.append_array([from.lerp(points[i + 1], done / long), from.lerp(points[i + 1], (done + now) / long)])
			done += now
			gone += now
	on.draw_multiline(lines, colour, wide, true)


## Draws a button that is REACH too high above and below as if it were not: only a press finds the rest.
static func reach(b: Button) -> Button:
	for state: StringName in [&"normal", &"hover", &"pressed", &"hover_pressed", &"disabled", &"focus"]:
		var drawn: StyleBox = b.get_theme_stylebox(state).duplicate() as StyleBox
		if drawn is StyleBoxFlat or drawn is StyleBoxTexture:
			for side: Side in [SIDE_TOP, SIDE_BOTTOM]:
				drawn.call(&"set_expand_margin", side, float(drawn.call(&"get_expand_margin", side)) - REACH)
			b.add_theme_stylebox_override(state, drawn)
	return b
