extends DexTest
## The window is made wider and narrower with the Titan-dex open: the cards are laid out again at once,
## none beside the screen and none sideways of the page, the d-pad follows the new columns, and the page still
## shows the card that was in view, with its picture.

## 6 columns, 4 columns, and a window narrower than the game is wide (4 columns, taller).
const WIDE: Vector2i = Vector2i(1920, 1080)
const NARROW: Vector2i = Vector2i(1366, 1024)
const TALL: Vector2i = Vector2i(1000, 1080)
const CAUGHT: PackedStringArray = ["cinderpup", "bubbo", "hackeen"]
## The fourth row of four: in sight there, and above it when six stand in a row and the page has not followed.
const MIDDLE: int = 12

## A size the window is to get at the start of the next frame, as a real window's resize arrives (before the frame lays
## anything out). Set from anywhere else in a test, it arrives a whole frame early.
var _next_size: Vector2i = Vector2i.ZERO


func _process(_delta: float) -> bool:
	if _next_size != Vector2i.ZERO:
		root.size = _next_size
		_next_size = Vector2i.ZERO
	return false


func run() -> void:
	await wide_narrow_wide()
	await keeps_the_card_in_view()
	await highlight_and_dpad_follow()
	await highlight_after_the_mouse_moved()
	await page_open_during_resize()
	await no_way_sideways()
	await a_window_edge_dragged()
	root.size = BASE_SIZE


func wide_narrow_wide() -> void:
	var dex: TitanDex = await open_at(WIDE)
	check_fits(dex, 6, "wide")
	for step: Array in [[NARROW, 4, "narrowed"], [TALL, 4, "narrower than the game"], [WIDE, 6, "widened again"], [NARROW, 4, "narrowed again"]]:
		_next_size = step[0]
		# Already in the frames right after: the page never slides sideways.
		for i: int in 3:
			await process_frame
			check(dex.scroll.scroll_horizontal == 0, "%s, frame %d: nothing sideways (got %d)" % [step[2], i + 1, dex.scroll.scroll_horizontal])
		await rest()
		check_fits(dex, step[1], step[2])
		await check_last_card(dex, step[2])


func keeps_the_card_in_view() -> void:
	var dex: TitanDex = await open_at(NARROW)
	# By finger: no highlight to hold the card.
	await tap(dex.get_node("Title") as Control)
	await scroll_to_card(dex, dex.cells[MIDDLE])
	for step: Array in [[WIDE, "widened"], [NARROW, "narrowed"], [TALL, "narrower than the game"], [WIDE, "widened again"]]:
		await resize(step[0])
		check_shown(dex, dex.cells[MIDDLE], "%s: the card that was in view" % step[1])
		check_pictures(dex, step[1])


func highlight_and_dpad_follow() -> void:
	var dex: TitanDex = await open_at(NARROW)
	await tap(dex.get_node("Title") as Control)
	await press_button(JOY_BUTTON_DPAD_RIGHT)  # Shows the highlight on the first card.
	for i: int in 4:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	var held: DexCard = dex.cells[4 * 4]
	await rest()
	check(root.gui_get_focus_owner() == held, "four down with four in a row (got %s)" % root.gui_get_focus_owner())
	for step: Array in [[WIDE, 6, "widened"], [NARROW, 4, "narrowed"]]:
		await resize(step[0])
		check(root.gui_get_focus_owner() == held, "%s: the highlight stays on its card (got %s)" % [step[2], root.gui_get_focus_owner()])
		check_shown(dex, held, "%s: the highlighted card" % step[2])
		check(is_equal_approx(held.scale.x, MenuLook.PICKED), "%s: the highlighted card stays grown (scale %.3f)" % [step[2], held.scale.x])
		# A little narrower, the same columns: the grid is laid out again all the same.
		await resize(Vector2i(root.size.x - 20, root.size.y))
		check(is_equal_approx(held.scale.x, MenuLook.PICKED), "%s, then a little: it stays grown (scale %.3f)" % [step[2], held.scale.x])
		await press_button(JOY_BUTTON_DPAD_DOWN)
		check(root.gui_get_focus_owner() == dex.cells[16 + int(step[1])], "%s: down goes one row of %d (got %s)" % [step[2], step[1], root.gui_get_focus_owner()])
		await press_button(JOY_BUTTON_DPAD_UP)
		check(root.gui_get_focus_owner() == held, "%s: up comes back (got %s)" % [step[2], root.gui_get_focus_owner()])
		await rest()
	# A tall window made low: the highlight low on the tall page is still on the low one.
	await resize(TALL)
	for i: int in 2:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	await rest()
	held = root.gui_get_focus_owner() as DexCard
	await resize(WIDE)
	check(held != null and root.gui_get_focus_owner() == held, "a tall window made low: the highlight stays")
	if held != null:
		check_shown(dex, held, "a tall window made low: the highlighted card")


## A mouse that only moved leaves the keys' highlight on its card, and that card is still the one the page holds on to.
func highlight_after_the_mouse_moved() -> void:
	var dex: TitanDex = await open_at(WIDE)
	await tap(dex.get_node("Title") as Control)
	await press_key(KEY_RIGHT)  # Shows the highlight on the first card.
	for i: int in 2:
		await press_key(KEY_DOWN)
	await rest()
	var held: DexCard = dex.cells[2 * 6]
	check(root.gui_get_focus_owner() == held, "two down with six in a row (got %s)" % root.gui_get_focus_owner())
	var move := InputEventMouseMotion.new()
	move.position = centre_of(dex.get_node("Title") as Control)
	await send(move)
	await resize(NARROW)
	check(root.gui_get_focus_owner() == held, "after the mouse moved: the highlight stays (got %s)" % root.gui_get_focus_owner())
	check_shown(dex, held, "after the mouse moved: the highlighted card")


func page_open_during_resize() -> void:
	for device: String in ["finger", "controller"]:
		var dex: TitanDex = await open_at(NARROW)
		await tap(dex.get_node("Title") as Control)
		if device == "controller":
			await press_button(JOY_BUTTON_DPAD_RIGHT)
			await rest()  # (Its glide to the first card is over before the page is scrolled.)
		await scroll_to_card(dex, dex.cells[MIDDLE])
		var held: DexCard = dex.cells[MIDDLE]
		dex.open_titan(held.species.id)
		await rest()
		await resize(WIDE)
		check(dex.detail.visible and dex.detail.titan_id == held.species.id, "%s: the page stays open through a resize" % device)
		dex.detail.close()
		await rest()
		check_fits(dex, 6, "%s, page closed after widening" % device)
		check_shown(dex, held, "%s: the card of the page just closed" % device)
		if device == "controller":
			check(root.gui_get_focus_owner() == held, "controller: it has the highlight (got %s)" % root.gui_get_focus_owner())


## The page can scroll up and down only, whatever is tried.
func no_way_sideways() -> void:
	var dex: TitanDex = await open_at(WIDE)
	for step: Array in [[WIDE, 6], [NARROW, 4]]:
		await resize(step[0])
		var wide: int = step[1]
		var left: float = dex.grid.global_position.x + dex.cells[0].position.x
		await shift_wheel(dex.cells[1])
		check(dex.scroll.scroll_horizontal == 0, "%d in a row: shift and the wheel go nowhere sideways" % wide)
		for way: Vector2 in [Vector2(-300.0, 0.0), Vector2(-300.0, -120.0)]:
			await drag(dex.cells[wide + 1], way)
			check(dex.scroll.scroll_horizontal == 0, "%d in a row: a finger going %s goes nowhere sideways" % [wide, way])
		check(not dex.detail.visible, "%d in a row: none of that opens a card" % wide)
		dex.scroll.scroll_vertical = 0
		await tap(dex.get_node("Title") as Control)
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		for i: int in wide:
			await press_button(JOY_BUTTON_DPAD_RIGHT)
		await rest()
		check(root.gui_get_focus_owner() == dex.cells[wide - 1], "%d in a row: right ends on the far card (got %s)" % [wide, root.gui_get_focus_owner()])
		check(dex.scroll.scroll_horizontal == 0, "%d in a row: the far card moves nothing sideways" % wide)
		check(is_equal_approx(dex.grid.global_position.x + dex.cells[0].position.x, left), "%d in a row: the first card stands where it stood" % wide)


## Ten sizes in ten frames, as a window edge being dragged gives them.
func a_window_edge_dragged() -> void:
	var dex: TitanDex = await open_at(NARROW)
	await tap(dex.get_node("Title") as Control)
	await scroll_to_card(dex, dex.cells[MIDDLE])
	# (Six in a row from about 1890 wide: the columns change again and again.)
	for width: int in [1900, 1700, 1910, 1600, 1920, 1500, 1895, 1440, 1850, 1920]:
		_next_size = Vector2i(width, 1080)
		await process_frame
		check(dex.scroll.scroll_horizontal == 0, "dragged to %d: nothing sideways" % width)
	await rest()
	check_fits(dex, 6, "after the drag")
	check_shown(dex, dex.cells[MIDDLE], "after the drag: the card that was in view")
	check_pictures(dex, "after the drag")
	await check_last_card(dex, "after the drag")


func open_at(size: Vector2i) -> TitanDex:
	root.size = size
	var dex: TitanDex = await open_dex(CAUGHT)
	await rest()
	return dex


func resize(size: Vector2i) -> void:
	_next_size = size
	await rest()


## Long enough for the cards' springs and the page's glide.
func rest() -> void:
	await create_timer(0.5).timeout
	await wait_frames(4)


func scroll_to_card(dex: TitanDex, card: DexCard) -> void:
	dex.scroll.scroll_vertical = int(card.position.y)
	await rest()
	check_shown(dex, card, "before any resize")


func check_fits(dex: TitanDex, columns: int, what: String) -> void:
	var screen: Rect2 = root.get_visible_rect()
	var area: Rect2 = dex.scroll.get_global_rect()
	check(screen.encloses(area), "%s: the grid area is on screen (%s in %s)" % [what, area, screen])
	check(dex.grid.columns == columns, "%s: %d cards in a row (got %d)" % [what, columns, dex.grid.columns])
	check(dex.scroll.scroll_horizontal == 0, "%s: nothing sideways" % what)
	var outside: int = 0
	for cell: DexCard in dex.cells:
		var r: Rect2 = cell.get_global_rect()
		if r.position.x < maxf(area.position.x, screen.position.x) or r.end.x > minf(area.end.x, screen.end.x):
			outside += 1
	check(outside == 0, "%s: every card is inside the page's width (%d are not)" % [what, outside])


func check_last_card(dex: TitanDex, what: String) -> void:
	var before: int = dex.scroll.scroll_vertical
	dex.scroll.scroll_vertical = 100000
	await wait_frames(3)
	check_shown(dex, dex.cells[dex.cells.size() - 1], "%s: scrolled to the end, the last card" % what)
	dex.scroll.scroll_vertical = before
	await wait_frames(3)


func check_shown(dex: TitanDex, card: DexCard, what: String) -> void:
	var area: Rect2 = dex.scroll.get_global_rect().grow(1.0).intersection(root.get_visible_rect())
	# Its place in the grid: the highlighted card is grown a little past it.
	var r := Rect2(dex.grid.global_position + card.position, card.size)
	check(area.encloses(r), "%s is fully in view (%s in %s)" % [what, r, area])


func check_pictures(dex: TitanDex, what: String) -> void:
	var area: Rect2 = dex.scroll.get_global_rect()
	var blank: int = 0
	for cell: DexCard in dex.cells:
		if cell.picture == null and area.intersects(cell.get_global_rect()):
			blank += 1
	check(blank == 0, "%s: every card in view has its picture (%d have none)" % [what, blank])


## A mouse wheel turned with Shift held, and the wheel's own sideways tilt.
func shift_wheel(over: Control) -> void:
	var at: Vector2 = centre_of(over)
	var move := InputEventMouseMotion.new()
	move.position = at
	await send(move)
	for spec: Array in [[MOUSE_BUTTON_WHEEL_DOWN, true], [MOUSE_BUTTON_WHEEL_RIGHT, false]]:
		for pressed: bool in [true, false]:
			var wheel := InputEventMouseButton.new()
			wheel.button_index = spec[0]
			wheel.shift_pressed = spec[1]
			wheel.position = at
			wheel.pressed = pressed
			wheel.factor = 1.0
			await send(wheel)


func drag(from: Control, by: Vector2) -> void:
	var start: Vector2 = centre_of(from)
	var down := InputEventScreenTouch.new()
	down.position = start
	down.pressed = true
	await send(down)
	var at: Vector2 = start
	for i: int in 6:
		var motion := InputEventScreenDrag.new()
		motion.position = start + by * (i + 1) / 6.0
		motion.relative = motion.position - at
		await send(motion)
		at = motion.position
	var up := InputEventScreenTouch.new()
	up.position = at
	await send(up)
	await rest()
