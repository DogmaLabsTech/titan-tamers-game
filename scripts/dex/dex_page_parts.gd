class_name DexPageParts
extends RefCounted
## The nodes of a titan's page in the Titan-dex (DexDetail), put into the scene by scenes/dex/build_dex.gd: the hologram's
## stage on the left, the tabs over a sheet of paper on the right, Glim along the foot. Everything stretches with the window.

## Where the page starts: under the Back button; the room at its sides; the room under it, for what the buttons do.
const TOP: float = 132.0
const EDGE: float = ScreenKit.MARGIN
const FOOT: float = 66.0
const HEAD_TOP: float = 30.0
const BACK_SIZE: Vector2 = Vector2(176.0, 84.0)
const GAP: float = 18.0
## How the page's width is shared: the stage and the paper.
const SHARES: Vector2 = Vector2(0.86, 1.0)
const LEAST: float = 714.0
const SLOT_TALL: float = 70.0
const TAB_TALL: float = 78.0
const TAB_ICONS: Dictionary[String, String] = {"about": "team", "power": "strike", "home": "nature", "grows": "up"}
const TAB_ICON: int = 36


## The whole page, hidden: in the Titan-dex's scene (scenes/dex/build_dex.gd), or over another screen (DexDetail.open_over).
static func make() -> Control:
	var detail := Control.new()
	detail.name = "Detail"
	detail.set_script(load("res://scripts/dex/dex_detail.gd"))
	detail.set_anchors_preset(Control.PRESET_FULL_RECT)
	detail.visible = false
	var dim := ColorRect.new()
	dim.name = "Dim"
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	detail.add_child(dim)
	detail.add_child(_pager())
	var close: Button = back_button()
	close.name = "CloseButton"
	detail.add_child(close)
	detail.add_child(_head())
	var panel := HBoxContainer.new()
	panel.name = "Panel"
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	panel.offset_left = EDGE
	panel.offset_right = -EDGE
	panel.offset_top = TOP
	panel.offset_bottom = -FOOT - DexGuide.TALL - GAP
	panel.add_theme_constant_override("separation", int(GAP))
	detail.add_child(panel)
	panel.add_child(_stage())
	panel.add_child(_info())
	var guide := Control.new()
	guide.set_script(load("res://scripts/dex/dex_guide.gd"))
	guide.name = "Guide"
	guide.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	guide.offset_left = EDGE
	guide.offset_right = -EDGE
	guide.offset_top = -FOOT - DexGuide.TALL
	guide.offset_bottom = -FOOT
	detail.add_child(guide)
	return detail


## Back, drawn as big as the pause menu's, pressed as big as every section's (DexLook.reach).
static func back_button() -> Button:
	var b: Button = ScreenKit.back_button()
	b.custom_minimum_size = Vector2(BACK_SIZE.x, BACK_SIZE.y + 2.0 * DexLook.REACH)
	b.offset_left = EDGE
	b.offset_top = HEAD_TOP - DexLook.REACH
	b.offset_right = EDGE + BACK_SIZE.x
	b.offset_bottom = HEAD_TOP + BACK_SIZE.y + DexLook.REACH
	b.add_theme_font_size_override("font_size", 32)
	return b


## Before, "8 / 39" and After, top right: the pages of the book.
static func _pager() -> HBoxContainer:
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


## "No. 1" and the titan's name, where the screen's title is in the grid.
static func _head() -> HBoxContainer:
	var head := HBoxContainer.new()
	head.name = "Head"
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.set_anchors_preset(Control.PRESET_TOP_WIDE)
	head.offset_left = EDGE + BACK_SIZE.x + 22.0
	head.offset_right = -420.0
	head.offset_top = HEAD_TOP
	head.offset_bottom = HEAD_TOP + BACK_SIZE.y
	head.add_theme_constant_override("separation", 18)
	var plate := PanelContainer.new()
	plate.name = "NumberPlate"
	plate.mouse_filter = Control.MOUSE_FILTER_IGNORE
	plate.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	plate.add_theme_stylebox_override("panel", DexLook.plate())
	plate.custom_minimum_size = Vector2(0.0, 62.0)
	plate.add_child(MenuLook.light("Number", "", 27))
	head.add_child(plate)
	var title: Label = ScreenKit.title("")
	title.name = "Name"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	title.clip_text = true
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title)
	return head


static func _stage() -> Control:
	var stage := Control.new()
	stage.name = "Stage"
	stage.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stage.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stage.size_flags_stretch_ratio = SHARES.x
	var look := ColorRect.new()
	look.name = "Look"
	look.mouse_filter = Control.MOUSE_FILTER_IGNORE
	look.set_anchors_preset(Control.PRESET_FULL_RECT)
	stage.add_child(look)
	var frame := Control.new()
	frame.name = "CardFrame"
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 0)
	stage.add_child(frame)
	var card := TextureRect.new()
	card.name = "Card"
	card.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	card.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	card.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	# Its feet (DexPhoto.FEET over the picture's bottom) on the plate.
	card.set_anchors_preset(Control.PRESET_FULL_RECT)
	card.anchor_top = 0.13
	card.anchor_bottom = 0.92
	frame.add_child(card)
	frame.add_child(_model_view())
	var hello := Button.new()
	hello.name = "Hello"
	hello.text = "Say hi!"
	hello.theme_type_variation = &"SunButton"
	hello.focus_mode = Control.FOCUS_ALL
	hello.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	hello.offset_left = -176.0
	hello.offset_top = -92.0
	hello.offset_right = -18.0
	hello.offset_bottom = -18.0
	hello.add_theme_font_size_override("font_size", 28)
	stage.add_child(hello)
	# For a button about this very titan (onto the team, say): DexDetail.team_slot.
	var slot := HBoxContainer.new()
	slot.name = "TeamSlot"
	slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	slot.alignment = BoxContainer.ALIGNMENT_CENTER
	slot.set_anchors_preset(Control.PRESET_TOP_WIDE)
	slot.offset_left = 18.0
	slot.offset_right = -18.0
	slot.offset_top = 16.0
	slot.offset_bottom = 16.0 + SLOT_TALL
	slot.visible = false
	stage.add_child(slot)
	return stage


## The hologram (scripts/dex/dex_model_view.gd): its own small world with a sun, a camera and the titan on a pivot, drawn
## see-through over the stage, and a hint in the corner. (scripts/dex/take_photos.gd takes the photos on the same Stage.)
static func _model_view() -> Control:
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
	var hint: Label = MenuLook.light("Hint", DexModelView.HINT_DRAG, 23, Color(MenuLook.PAPER, 0.75))
	hint.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	hint.offset_left = 24.0
	hint.offset_top = -54.0
	hint.offset_right = -190.0
	hint.offset_bottom = -20.0
	view_root.add_child(hint)
	return view_root


## The right side: four tabs and the sheet they turn (DexDetail puts the pages on it).
static func _info() -> VBoxContainer:
	var info := VBoxContainer.new()
	info.name = "Info"
	info.mouse_filter = Control.MOUSE_FILTER_IGNORE
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	info.size_flags_stretch_ratio = SHARES.y
	# (As wide with the tabs as without: the page of a titan not caught yet has none.)
	info.custom_minimum_size = Vector2(LEAST, 0.0)
	info.add_theme_constant_override("separation", 10)
	var tabs := HBoxContainer.new()
	tabs.name = "Tabs"
	tabs.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tabs.add_theme_constant_override("separation", 10)
	info.add_child(tabs)
	for id: String in DexDetail.TABS:
		var b := Button.new()
		b.name = id.capitalize()
		b.text = DexDetail.TABS[id]
		b.focus_mode = Control.FOCUS_ALL
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size = Vector2(0.0, TAB_TALL)
		b.add_theme_font_size_override("font_size", 27)
		tabs.add_child(b)
	var sheet := PanelContainer.new()
	sheet.name = "Sheet"
	sheet.size_flags_vertical = Control.SIZE_EXPAND_FILL
	sheet.set_script(load("res://scripts/dex/dex_sheet.gd"))
	info.add_child(sheet)
	var pages := Control.new()
	pages.name = "Pages"
	pages.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sheet.add_child(pages)
	return info


## A tab that is open is yellow; the others are plain paper.
static func dress_tab(b: Button, open: bool) -> void:
	b.theme_type_variation = &"SunButton" if open else &""
	b.add_theme_stylebox_override("focus", DexLook.dark_ring() if open else MenuLook.ring())
	b.icon = HudArt.icon(TAB_ICONS[String(b.name).to_lower()])
	# (Its drawing is white, for a dark ground.)
	if b.name == &"Grows":
		for state: String in ["normal", "hover", "pressed", "focus", "hover_pressed"]:
			b.add_theme_color_override("icon_%s_color" % state, MenuLook.PAGE_COLOURS["Dex"].darkened(0.2))
	b.add_theme_constant_override("icon_max_width", TAB_ICON)
	b.add_theme_constant_override("h_separation", 10)
