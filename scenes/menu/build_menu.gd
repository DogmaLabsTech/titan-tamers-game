extends SceneBuilder
## Builds scenes/menu/menu.tscn: the main menu. An evening scene in layers (sky, clouds, the far
## town, the hill, the tamer and Diamondknite, leaves in front: pictures in assets/menu/, rendered in
## Blender from the game's own models by scripts/menu/blender/build_menu_scene.py) that move in
## depth, and a row of five mode cards along the bottom.
## The animation itself is in scripts/menu/menu.gd.
## Run: godot --headless --script scenes/menu/build_menu.gd

const SCENE_PATH: String = "res://scenes/menu/menu.tscn"
const ART: String = "res://assets/menu/%s.webp"
## The painting is 16:9: a share of its width is this many shares of its height.
const ART_RATIO: float = 16.0 / 9.0

## The painting's layers, back to front: [name, picture, where it sits in the 16:9 painting (share of
## its width and height), depth (how far it drifts: far layers least), lift (how far it is lowered
## at the start of the opening)]. The places are printed by the Blender script when it renders the
## layers (assets/menu/README.md). The tamer and titan move with the hill they stand on. The top
## leaves hang from the painting's top edge, so the opening never lowers them (their cut top would show).
const LAYERS: Array[Array] = [
	["Sky", "sky", Rect2(0.0, 0.0, 1.0, 1.0), 0.1, 0.0],
	["City", "city", Rect2(0.0, 0.3833, 1.0, 0.7167), 0.3, 0.35],
	["Hill", "hill", Rect2(0.0, 0.5296, 1.0, 0.5704), 0.7, 0.8],
	["Heroes", "heroes", Rect2(0.4219, 0.2269, 0.3271, 0.4296), 0.7, 0.8],
	["LeavesTop", "leaves-top", Rect2(0.8708, 0.0, 0.1292, 0.3889), 1.2, 0.0],
	["LeavesBottom", "leaves-bottom", Rect2(0.0, 0.8176, 0.2641, 0.2824), 1.2, 1.0],
]
## Clouds in the sky: [picture, height in the painting, start across it, width, speed]. They drift
## right and come round again (menu.gd).
const CLOUDS: Array[Array] = [
	["cloud", 0.19, 0.1, 0.2, 1.0],
	["cloud", 0.26, 0.62, 0.16, 0.7],
	["cloud", 0.33, -0.2, 0.12, 0.5],
]
## The wind in each swaying layer: [amount, speed, waves, held at the top].
const SWAY: Dictionary[String, Array] = {
	"Hill": [0.0012, 1.1, 24.0, false],
	"LeavesTop": [0.006, 0.8, 5.0, true],
	"LeavesBottom": [0.008, 0.95, 4.0, false],
}

## Mode cards, in menu order: section and its picture.
const MODES: Array[Array] = [
	["story", "mode-story"],
	["dex", "mode-dex"],
	["pack", "mode-pack"],
	["multiplayer", "mode-multiplayer"],
	["upload", "mode-upload"],
]
const CARD_FONT_SIZE: int = 36
const CARD_BORDER: int = 6
const NAME_HEIGHT: float = 62.0


func _initialize() -> void:
	var root := Control.new()
	root.name = "Menu"
	root.set_script(load("res://scripts/menu/menu.gd"))
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_scene())
	_add_sounds(root)
	_add_ui(root)
	save_scene(root, SCENE_PATH)


## The painting: its layers in order, with the clouds and birds behind the city's front and the
## sparkles round the tamer and titan.
func _scene() -> Control:
	var scene := Control.new()
	scene.name = "Scene"
	scene.set_anchors_preset(Control.PRESET_FULL_RECT)
	scene.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for entry: Array in LAYERS:
		var layer: TextureRect = _layer(str(entry[0]), str(entry[1]), entry[2], entry[3], entry[4])
		scene.add_child(layer)
		if layer.name == "Sky":
			scene.add_child(_clouds())
		elif layer.name == "City":
			scene.add_child(_birds())
		elif layer.name == "Heroes":
			layer.add_child(_sparkles())
	return scene


func _layer(layer_name: String, picture: String, place: Rect2, depth: float, lift: float) -> TextureRect:
	var layer := TextureRect.new()
	layer.name = layer_name
	layer.texture = load(ART % picture)
	layer.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	layer.stretch_mode = TextureRect.STRETCH_SCALE
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.set_meta("art_rect", place)
	layer.set_meta("depth", depth)
	layer.set_meta("lift", lift)
	if layer_name == "City":
		layer.material = _shader_material("twinkle")
	elif SWAY.has(layer_name):
		var wind: Array = SWAY[layer_name]
		var m: ShaderMaterial = _shader_material("sway")
		m.set_shader_parameter("amount", wind[0])
		m.set_shader_parameter("speed", wind[1])
		m.set_shader_parameter("waves", wind[2])
		m.set_shader_parameter("held_at_top", wind[3])
		layer.material = m
	return layer


func _shader_material(shader_name: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://scenes/menu/%s.gdshader" % shader_name)
	return m


func _clouds() -> Control:
	var clouds := Control.new()
	clouds.name = "Clouds"
	clouds.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for i: int in CLOUDS.size():
		var entry: Array = CLOUDS[i]
		var texture: Texture2D = load(ART % str(entry[0]))
		var width: float = entry[3]
		# Height from the picture's own shape (the painting is 16:9).
		var height: float = width * ART_RATIO * float(texture.get_height()) / float(texture.get_width())
		var cloud: TextureRect = _layer("Cloud%d" % i, str(entry[0]), Rect2(entry[2], entry[1], width, height), 0.15, 0.05)
		cloud.set_meta("along", entry[2])
		cloud.set_meta("speed", entry[4])
		cloud.flip_h = i % 2 == 1
		clouds.add_child(cloud)
	return clouds


## Three little birds in a loose V, drawn as dark wing strokes; menu.gd flies and flaps them.
func _birds() -> Node2D:
	var flock := Node2D.new()
	flock.name = "Birds"
	flock.visible = false
	var spots: Array[Vector2] = [Vector2(0.0, 0.0), Vector2(-26.0, 12.0), Vector2(-48.0, -6.0)]
	for i: int in spots.size():
		var bird := Line2D.new()
		bird.name = "Bird%d" % i
		bird.points = PackedVector2Array([Vector2(-9.0, -4.0), Vector2(0.0, 2.0), Vector2(9.0, -4.0)])
		bird.width = 2.6
		bird.default_color = Color(0.22, 0.12, 0.3, 0.85)
		bird.joint_mode = Line2D.LINE_JOINT_ROUND
		bird.begin_cap_mode = Line2D.LINE_CAP_ROUND
		bird.end_cap_mode = Line2D.LINE_CAP_ROUND
		bird.position = spots[i]
		flock.add_child(bird)
	return flock


## A few warm glints rising slowly round the tamer and titan (menu.gd keeps them in the middle of
## the layer).
func _sparkles() -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.name = "Sparkles"
	p.amount = 10
	p.lifetime = 4.0
	p.preprocess = 4.0
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = Vector2(220.0, 140.0)
	p.direction = Vector2.UP
	p.spread = 30.0
	p.gravity = Vector2(0.0, -6.0)
	p.initial_velocity_min = 8.0
	p.initial_velocity_max = 22.0
	p.scale_amount_min = 0.35
	p.scale_amount_max = 0.8
	p.color_ramp = _fade_ramp(Color(1.0, 0.92, 0.6))
	p.texture = _dot_texture()
	p.material = _additive()
	# The glints move with the layer (the opening's rise, the drift), not left where they began.
	p.local_coords = true
	return p


func _additive() -> CanvasItemMaterial:
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	return m


## Fades a particle in, holds it, then fades it out.
func _fade_ramp(color: Color) -> Gradient:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.2, 0.8, 1.0])
	g.colors = PackedColorArray([Color(color, 0.0), color, color, Color(color, 0.0)])
	return g


## A soft round dot (bright middle, clear edge).
func _dot_texture() -> GradientTexture2D:
	var g := Gradient.new()
	g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
	g.colors = PackedColorArray([Color.WHITE, Color(1.0, 1.0, 1.0, 0.8), Color(1.0, 1.0, 1.0, 0.0)])
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.width = 16
	tex.height = 16
	return tex


## A soft blip when the choice moves or a card is pointed at, and a rising tone when one opens.
func _add_sounds(root: Control) -> void:
	var hover := AudioStreamPlayer.new()
	hover.name = "HoverSound"
	hover.stream = load("res://assets/audio/flip.mp3")
	hover.volume_db = -12.0
	hover.pitch_scale = 1.3
	hover.max_polyphony = 2
	root.add_child(hover)
	var press := AudioStreamPlayer.new()
	press.name = "PressSound"
	press.stream = load("res://assets/audio/charge.mp3")
	press.volume_db = -6.0
	root.add_child(press)


func _add_ui(root: Control) -> void:
	var ui := CanvasLayer.new()
	ui.name = "UI"
	root.add_child(ui)
	var layout := Control.new()
	layout.name = "Layout"
	layout.set_anchors_preset(Control.PRESET_FULL_RECT)
	layout.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(layout)

	layout.add_child(_logo())

	# The cards are placed by menu.gd (a row that slides round), not by a container.
	var row := Control.new()
	row.name = "Carousel"
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layout.add_child(row)
	for entry: Array in MODES:
		row.add_child(_card(str(entry[0]), str(entry[1])))

	# While the intro plays, a tap or click anywhere lands here and only skips the intro
	# (menu.gd hides it after), so the first tap never opens a section by surprise.
	var catcher := Control.new()
	catcher.name = "IntroCatcher"
	catcher.set_anchors_preset(Control.PRESET_FULL_RECT)
	catcher.mouse_filter = Control.MOUSE_FILTER_STOP
	layout.add_child(catcher)


## The game's name, big, top left. A band of light (Shine) sweeps across the letters only: the
## title clips what it holds to its own drawing.
func _logo() -> Label:
	var title := Label.new()
	title.name = "Title"
	title.text = "Titan Tamers"
	title.theme_type_variation = "TitleLabel"
	title.set_anchors_preset(Control.PRESET_TOP_LEFT)
	title.position = MainMenu.LOGO_REST
	title.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW

	var band := Gradient.new()
	band.offsets = PackedFloat32Array([0.0, 0.5, 1.0])
	band.colors = PackedColorArray([Color(1.0, 1.0, 0.9, 0.0), Color(1.0, 1.0, 0.9, 0.85), Color(1.0, 1.0, 0.9, 0.0)])
	var tex := GradientTexture2D.new()
	tex.gradient = band
	tex.width = 64
	tex.height = 4
	var shine := TextureRect.new()
	shine.name = "Shine"
	shine.texture = tex
	shine.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	shine.stretch_mode = TextureRect.STRETCH_SCALE
	shine.anchor_top = 0.0
	shine.anchor_bottom = 1.0
	# Full height of the title, SHINE_WIDTH wide, waiting just left of the letters.
	shine.offset_left = -MainMenu.SHINE_WIDTH
	shine.offset_right = 0.0
	shine.mouse_filter = Control.MOUSE_FILTER_IGNORE
	title.add_child(shine)
	return title


## One mode card: a button (for taps, clicks and the controller ring) holding its face: the mode's
## picture over its colour, with its name below. The face is greyed by its own shader (menu.gd).
func _card(section: String, picture: String) -> Button:
	var color: Color = GameTheme.SECTION_COLORS[section]
	var card := Button.new()
	card.name = section.capitalize().replace(" ", "") + "Card"
	card.set_meta("section", section)
	card.focus_mode = Control.FOCUS_ALL
	card.size = MainMenu.CARD_SIZE
	# The face draws the card; the button itself only shows the focus ring.
	var clear := StyleBoxEmpty.new()
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
		card.add_theme_stylebox_override(state, clear)

	var face := Panel.new()
	face.name = "Face"
	face.set_anchors_preset(Control.PRESET_FULL_RECT)
	face.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.add_theme_stylebox_override("panel", GameTheme.box(color, Color.WHITE, CARD_BORDER))
	face.material = _shader_material("card_grey")
	card.add_child(face)

	var picture_rect := TextureRect.new()
	picture_rect.name = "Picture"
	picture_rect.texture = load(ART % picture)
	picture_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	picture_rect.offset_left = CARD_BORDER
	picture_rect.offset_top = CARD_BORDER
	picture_rect.offset_right = -CARD_BORDER
	picture_rect.offset_bottom = -NAME_HEIGHT
	picture_rect.use_parent_material = true
	# Drawn at about half size or less on the grey cards: mipmaps keep it from shimmering as it slides.
	picture_rect.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	picture_rect.clip_contents = true
	picture_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.add_child(picture_rect)

	var label := Label.new()
	label.name = "Name"
	label.text = GameRouter.TITLES[section]
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_size_override("font_size", CARD_FONT_SIZE)
	label.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	label.offset_top = -NAME_HEIGHT
	label.offset_bottom = -CARD_BORDER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	face.add_child(label)
	return card
