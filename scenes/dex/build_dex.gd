extends SceneBuilder
## Builds scenes/dex/dex.tscn, the Titan-dex screen: a field book lying open. Its cover (the backdrop), a page with a
## scrolling grid of titan cards (filled in by scripts/dex/dex.gd from the titan data and the save) and a detail view
## over it, two pages about one titan. The book's look is DexLook's, put on when the screen opens.
## Run: godot --headless --script scenes/dex/build_dex.gd

const SCENE_PATH: String = "res://scenes/dex/dex.tscn"
## Where the page starts: under the Back button.
const TOP: float = 132.0
const EDGE: float = ScreenKit.MARGIN
## The room under the page, for the line that says what the buttons do.
const FOOT: float = 66.0
const BACK_SIZE: Vector2 = Vector2(176.0, 84.0)
const HEAD_TOP: float = 30.0
const SMALL_FONT: int = 26
## The room for a titan's two lines and its story on the left page.
const SAID: float = 186.0
const NAME_COLUMN: float = 122.0
const VALUE_COLUMN: float = 48.0


func _initialize() -> void:
	var root := Control.new()
	root.name = "Dex"
	root.set_script(load("res://scripts/dex/dex.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "dex"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(_sheet("Backdrop"))
	screen.add_child(_title())
	screen.add_child(_count())
	screen.add_child(_page("Page"))
	screen.add_child(_grid_area())
	screen.add_child(_back(ScreenKit.back_button()))
	screen.add_child(_detail())
	save_scene(screen, SCENE_PATH)


## A rectangle over the whole screen, for the book's cover.
func _sheet(node_name: String) -> ColorRect:
	var sheet := ColorRect.new()
	sheet.name = node_name
	sheet.set_anchors_preset(Control.PRESET_FULL_RECT)
	sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return sheet


## The paper on the cover, a little bigger than it looks (DexLook.ROOM), for its shadow.
func _page(node_name: String) -> ColorRect:
	var page: ColorRect = _sheet(node_name)
	_place(page, -DexLook.ROOM)
	return page


## Where the paper lies: `inside` pixels in from its edge on every side.
func _place(control: Control, inside: float) -> void:
	control.set_anchors_preset(Control.PRESET_FULL_RECT)
	control.offset_left = EDGE + inside
	control.offset_top = TOP + inside
	control.offset_right = -EDGE - inside
	control.offset_bottom = -FOOT - inside


func _back(b: Button) -> Button:
	# Drawn as big as the pause menu's, pressed as big as every section's (DexLook.reach).
	b.custom_minimum_size = Vector2(BACK_SIZE.x, BACK_SIZE.y + 2.0 * DexLook.REACH)
	b.offset_left = EDGE
	b.offset_top = HEAD_TOP - DexLook.REACH
	b.offset_right = EDGE + BACK_SIZE.x
	b.offset_bottom = HEAD_TOP + BACK_SIZE.y + DexLook.REACH
	b.add_theme_font_size_override("font_size", 32)
	return b


func _title() -> Label:
	var l: Label = ScreenKit.title(GameRouter.TITLES["dex"])
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	l.offset_left = EDGE + BACK_SIZE.x + 22.0
	l.offset_right = -420.0
	l.offset_top = HEAD_TOP
	l.offset_bottom = HEAD_TOP + BACK_SIZE.y
	return l


## "Caught 3 / 39", top right, over a bar that fills up (the script adds the bar).
func _count() -> PanelContainer:
	var plate := PanelContainer.new()
	plate.name = "CountPlate"
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	plate.offset_left = -EDGE - 306.0
	plate.offset_right = -EDGE
	plate.offset_top = HEAD_TOP
	plate.offset_bottom = HEAD_TOP + BACK_SIZE.y
	plate.add_theme_stylebox_override("panel", DexLook.plate())
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 3)
	plate.add_child(column)
	var l: Label = MenuLook.light("Count", "", 29)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(l)
	return plate


## The scrolling area. The script adds one card button per titan to Grid and sets its columns to
## fit the screen width. Grid and its margin stop presses in the gaps, so only the screen's own drag
## code scrolls by touch (a press reaching the ScrollContainer would start its built-in drag too).
func _grid_area() -> ScrollContainer:
	var scroll := ScrollContainer.new()
	scroll.name = "Scroll"
	_place(scroll, 10.0)
	# (Not DISABLED: that makes the area as wide as the cards' columns at least, so a window made narrower would keep
	# the old columns, and cards beside the screen. The columns always fit, so there is nothing to scroll sideways.)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	scroll.follow_focus = false  # (dex.gd brings a card into sight with room for its ring.)
	var margin := MarginContainer.new()
	margin.name = "Margin"
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	# (Left as much more as the scroll bar takes on the right, so the fold of the cards is the fold of the book.)
	for side: Array in [["left", 44], ["right", 20], ["top", 20], ["bottom", 20]]:
		margin.add_theme_constant_override("margin_" + str(side[0]), side[1])
	margin.mouse_filter = Control.MOUSE_FILTER_STOP
	scroll.add_child(margin)
	var grid := Container.new()
	grid.name = "Grid"
	grid.set_script(load("res://scripts/dex/dex_grid.gd"))
	grid.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	grid.mouse_filter = Control.MOUSE_FILTER_STOP
	margin.add_child(grid)
	return scroll


## The detail view: hidden until a card is opened. scripts/dex/dex_detail.gd fills it in.
func _detail() -> Control:
	var detail := Control.new()
	detail.name = "Detail"
	detail.set_script(load("res://scripts/dex/dex_detail.gd"))
	detail.set_anchors_preset(Control.PRESET_FULL_RECT)
	detail.visible = false
	var dim: ColorRect = _sheet("Dim")
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	detail.add_child(dim)
	detail.add_child(_title())
	detail.add_child(_pager())
	var close: Button = _back(ScreenKit.back_button())
	close.name = "CloseButton"
	detail.add_child(close)
	detail.add_child(_page("Book"))

	var panel := PanelContainer.new()
	panel.name = "Panel"
	_place(panel, 0.0)
	var room := StyleBoxEmpty.new()
	room.set_content_margin_all(30.0)
	room.content_margin_top = 28.0
	panel.add_theme_stylebox_override("panel", room)
	detail.add_child(panel)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.add_theme_constant_override("separation", 60)
	panel.add_child(row)
	row.add_child(_picture_page())
	row.add_child(_info())
	var leaf := ColorRect.new()
	leaf.name = "Leaf"
	leaf.set_script(load("res://scripts/dex/dex_leaf.gd"))
	detail.add_child(leaf)
	return detail


## Before, "8 / 39" and After, top right: the pages of the book.
func _pager() -> HBoxContainer:
	var pager := HBoxContainer.new()
	pager.name = "Pager"
	pager.alignment = BoxContainer.ALIGNMENT_END
	pager.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pager.add_theme_constant_override("separation", 14)
	pager.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	pager.offset_left = -EDGE - 370.0
	pager.offset_right = -EDGE
	pager.offset_top = HEAD_TOP
	pager.offset_bottom = HEAD_TOP + BACK_SIZE.y
	for way: String in ["Before", "Where", "After"]:
		if way == "Where":
			var plate := PanelContainer.new()
			plate.name = "WherePlate"
			plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
			plate.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			plate.add_theme_stylebox_override("panel", DexLook.plate())
			plate.custom_minimum_size = Vector2(0.0, 62.0)
			var where: Label = MenuLook.light("Where", "", 29)
			where.custom_minimum_size = Vector2(106.0, 0.0)
			where.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			plate.add_child(where)
			pager.add_child(plate)
			continue
		var b := Button.new()
		b.name = way
		b.custom_minimum_size = Vector2(92.0, BACK_SIZE.y)
		b.focus_mode = Control.FOCUS_ALL
		pager.add_child(b)
	return pager


## The left page: the photo of the titan in its home (its 3D model, or its card), what is said about it, and "Say hi!".
func _picture_page() -> VBoxContainer:
	var page := VBoxContainer.new()
	page.name = "PicturePage"
	page.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	page.add_theme_constant_override("separation", 14)
	var photo := PanelContainer.new()
	photo.name = "Photo"
	photo.size_flags_vertical = Control.SIZE_EXPAND_FILL
	photo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	page.add_child(photo)
	var frame := Control.new()
	frame.name = "CardFrame"
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	photo.add_child(frame)
	var card := TextureRect.new()
	card.name = "Card"
	card.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	card.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	card.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 26)
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.add_child(card)
	frame.add_child(_model_view())
	var hello := Button.new()
	hello.name = "Hello"
	hello.text = "Say hi!"
	hello.theme_type_variation = &"SunButton"
	hello.focus_mode = Control.FOCUS_ALL
	hello.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	hello.offset_left = -170.0
	hello.offset_top = -84.0
	hello.offset_right = -12.0
	hello.offset_bottom = -10.0
	hello.add_theme_font_size_override("font_size", 28)
	frame.add_child(hello)
	# As high as the longest words, so the photo keeps its size from page to page.
	var said := VBoxContainer.new()
	said.name = "Said"
	said.custom_minimum_size = Vector2(0.0, SAID)
	said.mouse_filter = Control.MOUSE_FILTER_IGNORE
	said.add_theme_constant_override("separation", 8)
	page.add_child(said)
	for line: Array in [["Flavor", 27, MenuLook.INK], ["Lore", 24, MenuLook.INK_SOFT]]:
		var words: Label = MenuLook.ink(line[0], "", line[1], line[2])
		words.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		said.add_child(words)
	said.add_child(MenuLook.ink("Wonder", "", 27))
	var trail := Control.new()
	trail.name = "Trail"
	trail.set_script(load("res://scripts/dex/dex_trail.gd"))
	trail.size_flags_vertical = Control.SIZE_EXPAND_FILL
	trail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	said.add_child(trail)
	return page


## The 3D picture shown in place of the card for titans with a 3D model (scripts/dex/
## dex_model_view.gd): its own small world with a sun, a camera and the titan on a pivot,
## drawn see-through over its painted home, and a hint in the corner.
func _model_view() -> Control:
	var view_root := Control.new()
	view_root.name = "Model"
	view_root.set_script(load("res://scripts/dex/dex_model_view.gd"))
	view_root.visible = false
	view_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	view_root.mouse_filter = Control.MOUSE_FILTER_STOP
	var container := SubViewportContainer.new()
	container.name = "View"
	container.stretch = false  # (The script sizes it: DexModelView._fit.)
	container.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	view_root.add_child(container)
	var viewport := SubViewport.new()
	viewport.name = "Viewport"
	viewport.own_world_3d = true
	viewport.transparent_bg = true
	viewport.render_target_update_mode = SubViewport.UPDATE_WHEN_VISIBLE
	container.add_child(viewport)
	var stage := Node3D.new()
	stage.name = "Stage"
	viewport.add_child(stage)
	var env_node := WorldEnvironment.new()
	env_node.name = "WorldEnvironment"
	var env := Environment.new()
	# Black and see-through, so the titan's soft edges carry no colour of the room.
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.82, 0.84, 0.92)
	env.ambient_light_energy = 0.75
	env_node.environment = env
	stage.add_child(env_node)
	# name, direction (degrees x, y), colour, energy (the pause menu's light; each home colours it: DexLook.LIGHT)
	for spec: Array in [["KeyLight", Vector3(-42, -34, 0), Color(1.0, 0.95, 0.86), 1.45],
			["FillLight", Vector3(24, 18, 0), Color(1.0, 0.93, 0.84), 0.48],
			["RimLight", Vector3(-20, 152, 0), Color(0.78, 0.87, 1.0), 0.95]]:
		var light := DirectionalLight3D.new()
		light.name = spec[0]
		light.rotation_degrees = spec[1]
		light.light_color = spec[2]
		light.light_energy = spec[3]
		if spec[0] == "FillLight":
			light.light_specular = 0.0
		stage.add_child(light)
	var ground := MeshInstance3D.new()
	ground.name = "Ground"
	ground.set_script(load("res://scripts/dex/dex_ground.gd"))
	stage.add_child(ground)
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.fov = 26.0
	camera.position = Vector3(0, 1.0, 6.0)
	camera.current = true
	stage.add_child(camera)
	var pivot := Node3D.new()
	pivot.name = "Pivot"
	stage.add_child(pivot)
	var titan := TitanModel.new()
	titan.name = "Titan"
	pivot.add_child(titan)
	var hint: Label = MenuLook.light("Hint", DexModelView.HINT_DRAG, 23)
	hint.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	hint.offset_left = 18.0
	hint.offset_top = -46.0
	hint.offset_right = -180.0
	hint.offset_bottom = -14.0
	view_root.add_child(hint)
	return view_root


## The right page: the titan's number, name, type, stats, moves and evolution line.
func _info() -> VBoxContainer:
	var info := VBoxContainer.new()
	info.name = "Info"
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.add_theme_constant_override("separation", 13)

	info.add_child(MenuLook.ink("Number", "", 25, MenuLook.INK_SOFT))
	var title: Label = MenuLook.rounded(MenuLook.ink("Name", "", 54))
	title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	info.add_child(title)

	var tags := HBoxContainer.new()
	tags.name = "Tags"
	tags.add_theme_constant_override("separation", 12)
	info.add_child(tags)

	var locked: Label = MenuLook.ink("Locked", DexDetail.LOCKED_TEXT, 30, MenuLook.INK_SOFT)
	locked.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(locked)
	info.add_child(DexLook.heading("ClueHeading", "Where to look"))
	var clue: Label = MenuLook.ink("Clue", "", 28)
	clue.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.add_child(clue)
	info.add_child(_stats())
	info.add_child(_air("Air1"))
	info.add_child(_heading("MovesHeading", "Moves"))
	var moves := HFlowContainer.new()
	moves.name = "Moves"
	moves.add_theme_constant_override("h_separation", 10)
	moves.add_theme_constant_override("v_separation", 10)
	info.add_child(moves)
	info.add_child(_air("Air2"))
	info.add_child(_heading("EvolutionHeading", "Evolution"))
	var evolution := HBoxContainer.new()
	evolution.name = "Evolution"
	evolution.add_theme_constant_override("separation", 6)
	info.add_child(evolution)
	var blank := Control.new()
	blank.name = "Blank"
	blank.set_script(load("res://scripts/dex/dex_blank.gd"))
	blank.size_flags_vertical = Control.SIZE_EXPAND_FILL
	blank.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.add_child(blank)
	var stamp := Control.new()
	stamp.name = "Stamp"
	stamp.set_script(load("res://scripts/dex/dex_stamp.gd"))
	stamp.set_anchors_preset(Control.PRESET_FULL_RECT)
	stamp.mouse_filter = Control.MOUSE_FILTER_IGNORE
	blank.add_child(stamp)
	return info


## Four rows: an icon, the stat's name, a bar (the script puts it in its place), the number.
func _stats() -> GridContainer:
	var stats := GridContainer.new()
	stats.name = "Stats"
	stats.columns = 4
	stats.add_theme_constant_override("h_separation", 12)
	stats.add_theme_constant_override("v_separation", 13)
	for key: String in DexBook.STAT_NAMES:
		var icon: TextureRect = HudArt.icon_view(DexBook.STAT_ICONS[key], 34.0)
		icon.name = "StatIcon_" + key
		if key == "spd":
			icon.self_modulate = Color(0.93, 0.62, 0.16)
		stats.add_child(icon)
		var label: Label = MenuLook.ink("StatName_" + key, DexBook.STAT_NAMES[key], SMALL_FONT)
		label.custom_minimum_size = Vector2(NAME_COLUMN, 0.0)
		stats.add_child(label)
		var slot := MarginContainer.new()
		slot.name = "StatSlot_" + key
		slot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		stats.add_child(slot)
		var value: Label = MenuLook.ink("StatValue_" + key, "", SMALL_FONT)
		value.custom_minimum_size = Vector2(VALUE_COLUMN, 0.0)
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		stats.add_child(value)
	return stats


## Room between two sections: they share what the page has left.
func _air(node_name: String) -> Control:
	var air := Control.new()
	air.name = node_name
	air.size_flags_vertical = Control.SIZE_EXPAND_FILL
	air.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return air


func _heading(node_name: String, text: String) -> PanelContainer:
	return DexLook.heading(node_name, text)
