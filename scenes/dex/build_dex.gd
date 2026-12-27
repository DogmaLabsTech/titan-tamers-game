extends SceneBuilder
## Builds scenes/dex/dex.tscn, the Titan-dex screen: a field book lying open. Its cover (the backdrop), a page with a
## scrolling grid of titan cards (filled in by scripts/dex/dex.gd from the titan data and the save) and over it the page
## about one titan (DexPageParts). The book's look is DexLook's, put on when the screen opens.
## Run: godot --headless --script scenes/dex/build_dex.gd

const SCENE_PATH: String = "res://scenes/dex/dex.tscn"
## Where the page starts: under the Back button.
const TOP: float = DexPageParts.TOP
const EDGE: float = DexPageParts.EDGE
## The room under the page, for the line that says what the buttons do.
const FOOT: float = DexPageParts.FOOT
const BACK_SIZE: Vector2 = DexPageParts.BACK_SIZE
const HEAD_TOP: float = DexPageParts.HEAD_TOP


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
	screen.add_child(DexPageParts.back_button())
	screen.add_child(DexPageParts.make())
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
