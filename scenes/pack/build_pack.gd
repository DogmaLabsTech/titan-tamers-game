extends SceneBuilder
## Builds scenes/pack/pack.tscn, the Rip a Pack screen: Benny's Card Shop. Run: godot --headless --script scenes/pack/build_pack.gd
## The layers, back to front: the shop (Room, Benny as Keeper, the Counter and his Bubble), rays, dim and
## the card's glow (BackFx), the pack, the pile and
## the cards (Stage), sparks and flash (FrontFx), the tap area that takes taps, drags and A, then the
## words and buttons, and over them "Check the sides" (Sides).

const SCENE_PATH: String = "res://scenes/pack/pack.tscn"
const PACK_ART: String = "res://assets/pack/silver-crest.png"
const PACK_SIZE: Vector2 = Vector2(378.0, 630.0)
const SOUND_FILES: Dictionary[String, String] = {
	"Rip": "res://assets/audio/rip.mp3",
	"Charge": "res://assets/audio/charge.mp3",
	"Sting": "res://assets/audio/sting.mp3",
	"Flip": "res://assets/audio/flip.mp3",
	"Super": "res://assets/audio/super.mp3",
	"Fanfare": "res://assets/audio/music/fanfare.mp3",
	"Drumroll": "res://assets/audio/music/drumroll.mp3",
}


func _initialize() -> void:
	var root := Control.new()
	root.name = "Pack"
	root.set_script(load("res://scripts/pack/pack.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "pack"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(_drawn("Room", "res://scripts/pack/shop_room.gd"))
	screen.add_child(_keeper())
	screen.add_child(_drawn("Counter", "res://scripts/pack/shop_counter.gd"))
	screen.add_child(_bubble())
	screen.add_child(_fx("BackFx"))
	screen.add_child(_stage())
	var front: Control = _fx("FrontFx")
	# Over the cards, which stand on z 1.
	front.z_index = 3
	screen.add_child(front)
	screen.add_child(_tap_area())
	screen.add_child(_shop_sign())
	screen.add_child(_title())
	screen.add_child(_banner())
	screen.add_child(_new_tag())
	screen.add_child(_warning())
	screen.add_child(_hint())
	screen.add_child(_done_box())
	screen.add_child(_peek_button())
	screen.add_child(_skip_button())
	screen.add_child(_count_box())
	screen.add_child(_sides())
	var back: Button = ScreenKit.back_button()
	back.focus_neighbor_bottom = NodePath("../TapArea")
	back.focus_neighbor_right = NodePath("../TapArea")
	# Seen over "Check the sides" too.
	back.z_index = 9
	screen.add_child(back)
	screen.add_child(_sounds())
	save_scene(screen, SCENE_PATH)


func _full(c: Control, name: String) -> Control:
	c.name = name
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


func _fx(name: String) -> Control:
	var fx := Control.new()
	fx.set_script(load("res://scripts/pack/fx_layer.gd"))
	return _full(fx, name)


func _stage() -> Control:
	var stage: Control = _full(Control.new(), "Stage")
	var pack := Control.new()
	pack.set_script(load("res://scripts/pack/pack_view.gd"))
	pack.name = "PackArt"
	(pack as PackView).art = load(PACK_ART)
	pack.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pack.anchor_left = 0.5
	pack.anchor_right = 0.5
	pack.anchor_top = 0.53
	pack.anchor_bottom = 0.53
	pack.offset_left = -PACK_SIZE.x / 2.0
	pack.offset_right = PACK_SIZE.x / 2.0
	pack.offset_top = -PACK_SIZE.y / 2.0
	pack.offset_bottom = PACK_SIZE.y / 2.0
	stage.add_child(pack)
	var pile := Control.new()
	pile.set_script(load("res://scripts/pack/pile_edges.gd"))
	stage.add_child(_full(pile, "Pile"))
	stage.add_child(_full(Control.new(), "Cards"))
	return stage


## A full-screen layer drawn by its script.
func _drawn(name: String, script: String) -> Control:
	var layer := Control.new()
	layer.set_script(load(script))
	return _full(layer, name)


## Benny, behind the counter, left of the pack.
func _keeper() -> Control:
	var keeper := Control.new()
	keeper.set_script(load("res://scripts/pack/shop_keeper.gd"))
	keeper.name = "Keeper"
	keeper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	keeper.anchor_left = 0.5
	keeper.anchor_right = 0.5
	keeper.offset_left = -572.0
	keeper.offset_right = -357.0
	keeper.offset_top = 478.0
	keeper.offset_bottom = 998.0
	return keeper


## What Benny says.
func _bubble() -> Label:
	var l: Label = _label("Bubble", "", 0.0, 0.0)
	l.anchor_left = 0.5
	l.anchor_right = 0.5
	l.offset_left = -640.0
	l.offset_right = -322.0
	l.offset_top = 356.0
	l.offset_bottom = 460.0
	# A slip of the menus' paper; the keeper draws its tail.
	l.add_theme_stylebox_override("normal", MenuLook.paper())
	l.add_theme_font_size_override("font_size", 27)
	l.add_theme_color_override("font_color", MenuLook.INK)
	l.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	l.add_theme_constant_override("outline_size", 0)
	return l


## The shop's sign over the screen's name.
func _shop_sign() -> Label:
	var l: Label = _label("ShopSign", "HeadingLabel", 0.0, 0.0)
	l.text = "Benny's Card Shop"
	l.autowrap_mode = TextServer.AUTOWRAP_OFF
	l.anchor_left = 0.5
	l.anchor_right = 0.5
	l.offset_left = -310.0
	l.offset_right = 310.0
	l.offset_top = 20.0
	l.offset_bottom = 116.0
	l.add_theme_stylebox_override("normal", StyleBoxEmpty.new())
	# The carved board it is painted on, hung from the ceiling (the set's picture).
	var board := TextureRect.new()
	board.name = "Board"
	board.texture = load("res://assets/pack/shop-sign.webp")
	board.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	board.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	board.show_behind_parent = true
	board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	board.position = Vector2(-30.0, -28.0)
	board.size = Vector2(680.0, 144.0)
	l.add_child(board)
	l.add_theme_font_size_override("font_size", 50)
	l.add_theme_color_override("font_color", Color("ffe9a8"))
	l.add_theme_color_override("font_outline_color", Color("ffe9a8"))
	l.add_theme_constant_override("outline_size", 5)
	l.add_theme_color_override("font_shadow_color", Color("3f0d12"))
	l.add_theme_constant_override("shadow_outline_size", 14)
	l.add_theme_constant_override("shadow_offset_y", 3)
	return l


## The screen's name, small, under the sign (every section shows its name).
func _title() -> Label:
	var l: Label = ScreenKit.title(GameRouter.TITLES["pack"])
	# On a little board of its own under the big sign.
	l.set_anchors_preset(Control.PRESET_CENTER_TOP)
	l.offset_left = -122.0
	l.offset_right = 122.0
	l.offset_top = 122.0
	l.offset_bottom = 168.0
	var board := StyleBoxFlat.new()
	board.bg_color = Color("7c2f3b")
	board.border_color = Color("c9913c")
	board.set_border_width_all(4)
	board.set_corner_radius_all(14)
	board.shadow_color = Color(0.0, 0.0, 0.0, 0.35)
	board.shadow_size = 7
	board.shadow_offset = Vector2(0.0, 4.0)
	l.add_theme_stylebox_override("normal", board)
	l.add_theme_font_size_override("font_size", 28)
	l.add_theme_constant_override("outline_size", 3)
	l.add_theme_constant_override("shadow_outline_size", 8)
	return l


## Takes every tap, drag and click on the screen (buttons above it get theirs first), and A when it
## has the highlight. It draws nothing.
func _tap_area() -> Control:
	var area: Control = _full(Control.new(), "TapArea")
	area.mouse_filter = Control.MOUSE_FILTER_STOP
	area.focus_mode = Control.FOCUS_ALL
	area.focus_neighbor_top = NodePath("../" + ScreenKit.BACK_BUTTON_NAME)
	area.focus_neighbor_left = NodePath("../" + ScreenKit.BACK_BUTTON_NAME)
	return area


func _label(name: String, variation: String, top: float, bottom: float) -> Label:
	var l := Label.new()
	l.name = name
	l.theme_type_variation = variation
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.set_anchors_preset(Control.PRESET_TOP_WIDE)
	l.offset_left = 320.0
	l.offset_right = -320.0
	l.offset_top = top
	l.offset_bottom = bottom
	return l


## "New!" beside a titan the player did not have: a slip of sun-yellow paper, a little askew.
func _new_tag() -> Label:
	var l: Label = _label("NewTag", "", 0.0, 0.0)
	l.text = "New!"
	l.autowrap_mode = TextServer.AUTOWRAP_OFF
	l.set_anchors_preset(Control.PRESET_CENTER)
	l.offset_left = 256.0
	l.offset_right = 416.0
	l.offset_top = -302.0
	l.offset_bottom = -220.0
	l.rotation = deg_to_rad(5.0)
	l.add_theme_stylebox_override("normal", MenuLook.paper("sun"))
	l.add_theme_font_size_override("font_size", 40)
	l.add_theme_color_override("font_color", MenuLook.INK)
	l.add_theme_color_override("font_outline_color", MenuLook.INK)
	l.add_theme_constant_override("outline_size", 4)
	l.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	l.z_index = 5
	l.visible = false
	return l


func _peek_button() -> Button:
	var b: Button = _button("PeekButton", "Check the sides")
	b.anchor_left = 0.5
	b.anchor_right = 0.5
	b.anchor_top = 1.0
	b.anchor_bottom = 1.0
	b.offset_left = -200.0
	b.offset_right = 200.0
	b.offset_top = -132.0
	b.offset_bottom = -12.0
	b.visible = false
	b.focus_neighbor_top = NodePath("../TapArea")
	b.focus_neighbor_left = NodePath("../" + ScreenKit.BACK_BUTTON_NAME)
	b.focus_neighbor_right = NodePath(".")
	b.focus_neighbor_bottom = NodePath(".")
	return b


## "Show them all", right of "Check the sides": only on a pile of several packs.
func _skip_button() -> Button:
	var b: Button = _button("SkipButton", "Show them all")
	b.anchor_left = 0.5
	b.anchor_right = 0.5
	b.anchor_top = 1.0
	b.anchor_bottom = 1.0
	b.offset_left = 220.0
	b.offset_right = 580.0
	b.offset_top = -132.0
	b.offset_bottom = -12.0
	b.visible = false
	b.focus_neighbor_top = NodePath("../TapArea")
	b.focus_neighbor_left = NodePath("../PeekButton")
	b.focus_neighbor_right = NodePath(".")
	b.focus_neighbor_bottom = NodePath(".")
	return b


## How many packs one rip opens: a choice for each of PackScreen.COUNTS, right of the pack.
func _count_box() -> Control:
	var box := VBoxContainer.new()
	box.name = "CountBox"
	box.add_theme_constant_override("separation", 16)
	box.anchor_left = 0.5
	box.anchor_right = 0.5
	box.anchor_top = 0.53
	box.anchor_bottom = 0.53
	box.offset_left = 250.0
	box.offset_right = 490.0
	box.offset_top = -264.0
	box.offset_bottom = 264.0
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	var counts: Array[int] = PackScreen.COUNTS
	for i: int in counts.size():
		var n: int = counts[i]
		var b: Button = _button("Count%d" % n, PackScreen.COUNT_TEXT_ONE if n == 1 else PackScreen.COUNT_TEXT % n)
		b.custom_minimum_size.x = 240.0
		b.toggle_mode = true
		b.button_pressed = n == 1
		b.focus_neighbor_left = NodePath("../../TapArea")
		b.focus_neighbor_right = NodePath(".")
		b.focus_neighbor_top = NodePath("../Count%d" % counts[i - 1]) if i > 0 else NodePath("../../" + ScreenKit.BACK_BUTTON_NAME)
		b.focus_neighbor_bottom = NodePath("../Count%d" % counts[i + 1]) if i + 1 < counts.size() else NodePath(".")
		box.add_child(b)
	return box


func _sides() -> Control:
	var sides := Control.new()
	sides.set_script(load("res://scripts/pack/pile_sides.gd"))
	_full(sides, "Sides")
	sides.mouse_filter = Control.MOUSE_FILTER_STOP
	sides.focus_mode = Control.FOCUS_ALL
	# The highlight stays on it (it draws no ring) until it is closed.
	for side: String in ["left", "right", "top", "bottom"]:
		sides.set("focus_neighbor_" + side, NodePath("."))
	sides.z_index = 8
	sides.visible = false
	return sides


## The "GOLD!" / "Epic titan!" shout. It takes the title's place (the screen hides the title while it
## shows), above the cards.
func _banner() -> Label:
	var l: Label = _label("Banner", "TitleLabel", ScreenKit.MARGIN, ScreenKit.MARGIN + GameTheme.BUTTON_MIN_HEIGHT)
	l.offset_left = 0.0
	l.offset_right = 0.0
	# Plump letters in the card's colour with a thick dark edge.
	l.add_theme_font_size_override("font_size", 92)
	l.add_theme_color_override("font_outline_color", MenuLook.INK)
	l.add_theme_constant_override("outline_size", 26)
	l.add_theme_color_override("font_shadow_color", Color(MenuLook.NIGHT, 0.55))
	l.add_theme_constant_override("shadow_outline_size", 34)
	l.add_theme_constant_override("shadow_offset_y", 6)
	l.z_index = 5
	l.visible = false
	return l


## Says the cards were not saved. Drawn above the cards (they stand on z 2) on a dark box, so it
## stays readable over a card.
func _warning() -> Label:
	var l: Label = _label("Warning", "", 160.0, 250.0)
	# The screen sets the words, by why the save failed.
	l.add_theme_color_override("font_color", Color(1.0, 0.62, 0.55))
	l.add_theme_stylebox_override("normal", GameTheme.box(Color(GameTheme.NIGHT, 0.9), Color(1.0, 0.45, 0.4), 4))
	l.z_index = 10
	l.visible = false
	return l


func _hint() -> Label:
	var l: Label = _label("Hint", "", 0.0, 0.0)
	# As wide as its words, on a dark plate, so it reads on wood, glass and cards.
	l.autowrap_mode = TextServer.AUTOWRAP_OFF
	l.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
	l.grow_horizontal = Control.GROW_DIRECTION_BOTH
	l.offset_left = 0.0
	l.offset_right = 0.0
	l.offset_top = -92.0
	l.offset_bottom = -34.0
	var plate: StyleBoxFlat = MenuLook.plate(0.66, 29)
	plate.content_margin_left = 34.0
	plate.content_margin_right = 34.0
	plate.content_margin_top = 4.0
	plate.content_margin_bottom = 6.0
	l.add_theme_stylebox_override("normal", plate)
	l.add_theme_font_size_override("font_size", 34)
	return l


func _done_box() -> Control:
	var box := VBoxContainer.new()
	box.name = "DoneBox"
	box.visible = false
	box.add_theme_constant_override("separation", 36)
	box.anchor_left = 0.5
	box.anchor_right = 0.5
	box.anchor_top = 0.77
	box.anchor_bottom = 0.77
	box.offset_left = -474.0
	box.offset_right = 474.0
	box.offset_top = -150.0
	box.offset_bottom = 150.0
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	var heading: Label = _label("Heading", "HeadingLabel", 0.0, 0.0)
	heading.text = "You got 5 titans!"
	# The screen writes the count in; after several packs a second line says the row is the best five.
	heading.autowrap_mode = TextServer.AUTOWRAP_OFF
	box.add_child(heading)
	var buttons := HBoxContainer.new()
	buttons.name = "Buttons"
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 24)
	buttons.add_child(_button("AgainButton", "Rip another!"))
	buttons.add_child(_button("BinderButton", "My binder"))
	buttons.add_child(_button("DexButton", "My Titan-dex"))
	box.add_child(buttons)
	var row: Array[Button] = []
	for b: Node in buttons.get_children():
		row.append(b as Button)
	for i: int in row.size():
		row[i].custom_minimum_size.x = 300.0  # Three fit between Benny and the screen's edge.
		# Down and outward stay on the button: below lies only the invisible tap area, which shows no ring.
		row[i].focus_neighbor_left = NodePath("../" + row[i - 1].name) if i > 0 else NodePath(".")
		row[i].focus_neighbor_right = NodePath("../" + row[i + 1].name) if i + 1 < row.size() else NodePath(".")
		row[i].focus_neighbor_top = NodePath("../../../" + ScreenKit.BACK_BUTTON_NAME)
		row[i].focus_neighbor_bottom = NodePath(".")
	return box


func _button(name: String, text: String) -> Button:
	var b := Button.new()
	b.name = name
	b.text = text
	b.custom_minimum_size = Vector2(360.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	b.focus_mode = Control.FOCUS_ALL
	return b


func _sounds() -> Node:
	var sounds := Node.new()
	sounds.name = "Sounds"
	for sound_name: String in SOUND_FILES:
		var player := AudioStreamPlayer.new()
		player.name = sound_name
		player.stream = load(SOUND_FILES[sound_name])
		sounds.add_child(player)
	return sounds
