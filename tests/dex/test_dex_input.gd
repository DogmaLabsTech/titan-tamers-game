extends DexTest
## The dex works on every device: a finger drags the grid (and a drag never opens a card), the
## mouse wheel scrolls, the controller moves a visible highlight through the grid (the grid follows
## it), A opens and B closes the detail view, then B, Escape or Back return to the menu.

const CAUGHT: PackedStringArray = ["cinderpup", "bubbo", "hackeen"]


func run() -> void:
	await drag_scrolls_without_opening()
	await drag_after_a_tap_that_opened()
	await wheel_scrolls()
	await controller_moves_and_opens()
	await controller_in_the_detail()
	await keyboard_moves_and_opens()
	await back_returns_to_menu()


func drag_scrolls_without_opening() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	var start: Vector2 = centre_of(dex.cells[dex.grid.columns + 1])
	var before: int = dex.scroll.scroll_vertical
	var down := InputEventScreenTouch.new()
	down.position = start
	down.pressed = true
	await send(down)
	var at: Vector2 = start
	for i: int in 10:
		var next: Vector2 = at + Vector2(0.0, -30.0)
		var drag := InputEventScreenDrag.new()
		drag.position = next
		drag.relative = next - at
		await send(drag)
		at = next
	var up := InputEventScreenTouch.new()
	up.position = at
	await send(up)
	await wait_frames(2)
	check(dex.scroll.scroll_vertical >= before + 250, "a finger dragging up scrolls the grid down (from %d to %d)" % [before, dex.scroll.scroll_vertical])
	check(not dex.detail.visible, "a drag does not open a card")
	check(root.gui_get_focus_owner() == null, "a drag leaves no highlight ring")
	# A short wobble is still a tap.
	var cell: Button = dex.cells[dex.grid.columns + 1]
	if not dex.scroll.get_global_rect().encloses(cell.get_global_rect()):
		dex.scroll.ensure_control_visible(cell)
		await wait_frames(2)
	var tap_at: Vector2 = centre_of(cell)
	var press := InputEventScreenTouch.new()
	press.position = tap_at
	press.pressed = true
	await send(press)
	var wobble := InputEventScreenDrag.new()
	wobble.position = tap_at + Vector2(0.0, 6.0)
	wobble.relative = Vector2(0.0, 6.0)
	await send(wobble)
	var release := InputEventScreenTouch.new()
	release.position = tap_at + Vector2(0.0, 6.0)
	await send(release)
	await wait_frames(2)
	check(dex.detail.visible and dex.detail.titan_id == str(cell.get_meta("titan")), "a tap with a small wobble opens the card")
	dex.detail.close()
	await wait_frames(2)


## A tap that opens a card, then Escape, then a drag: the drag scrolls from where it starts (the
## tap's finger was let go while the detail showed, and must not be remembered), and a tap still
## opens. (A tap on Back would hide the bug: its own release is seen after the view closed.)
func drag_after_a_tap_that_opened() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	await tap(dex.cells[0])
	await wait_frames(2)
	check(dex.detail.visible, "a tap opens the first card")
	await press_key(KEY_ESCAPE)
	await wait_frames(2)
	check(not dex.detail.visible and router.current == "dex", "Escape closes it")
	var start: Vector2 = centre_of(dex.cells[dex.grid.columns + 2])
	var down := InputEventScreenTouch.new()
	down.position = start
	down.pressed = true
	await send(down)
	var drag := InputEventScreenDrag.new()
	drag.position = start + Vector2(0.0, -200.0)
	drag.relative = Vector2(0.0, -200.0)
	await send(drag)
	check(absi(dex.scroll.scroll_vertical - 200) <= 2, "after a tap that opened a card, a drag of 200 px scrolls 200 px (got %d)" % dex.scroll.scroll_vertical)
	var up := InputEventScreenTouch.new()
	up.position = drag.position
	await send(up)
	await wait_frames(2)
	check(not dex.detail.visible, "that drag opens nothing")
	var cell: Button = dex.cells[dex.grid.columns + 2]
	dex.scroll.ensure_control_visible(cell)
	await wait_frames(2)
	await tap(cell)
	await wait_frames(2)
	check(dex.detail.visible and dex.detail.titan_id == str(cell.get_meta("titan")), "after the drag a tap opens a card again")


func wheel_scrolls() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	var at: Vector2 = centre_of(dex.cells[0])
	var move := InputEventMouseMotion.new()
	move.position = at
	await send(move)
	for i: int in 3:
		for pressed: bool in [true, false]:
			var wheel := InputEventMouseButton.new()
			wheel.button_index = MOUSE_BUTTON_WHEEL_DOWN
			wheel.position = at
			wheel.pressed = pressed
			wheel.factor = 1.0
			await send(wheel)
	check(dex.scroll.scroll_vertical > 0, "the mouse wheel scrolls the grid (got %d)" % dex.scroll.scroll_vertical)
	check(not dex.detail.visible, "the wheel opens nothing")


func controller_moves_and_opens() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	var columns: int = dex.grid.columns
	await tap(dex.get_node("Title") as Control)
	check(root.gui_get_focus_owner() == null, "after a tap there is no highlight")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == dex.cells[0], "the first controller press highlights the first card (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == dex.cells[1], "right moves to the second card")
	await push_stick(JOY_AXIS_LEFT_Y, 1.0)
	check(root.gui_get_focus_owner() == dex.cells[1 + columns], "the stick down moves one row down")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == dex.cells[columns], "left moves back one card")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	check(root.gui_get_focus_owner() == dex.cells[columns], "left stops at the row's start")
	# All the way down: the grid scrolls so the highlighted card is on screen.
	for i: int in dex.cells.size() / columns + 1:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(40)
	var focused: Button = root.gui_get_focus_owner() as Button
	check(focused != null and dex.cells.find(focused) >= dex.cells.size() - columns, "down reaches the last row (got %s)" % focused)
	if focused != null:
		check(dex.scroll.get_global_rect().encloses(focused.get_global_rect()), "the grid scrolled to show the highlighted card")
		check(dex.scroll.scroll_vertical > 0, "the grid scrolled down")
	var last: Button = dex.cells[dex.cells.size() - 1]
	while root.gui_get_focus_owner() != last and root.gui_get_focus_owner() != null:
		var was: Control = root.gui_get_focus_owner()
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		if root.gui_get_focus_owner() == was:
			break
	check(root.gui_get_focus_owner() == last, "right reaches the last card")
	var hackeen: Button = dex.cells.filter(func(cell: Button) -> bool: return str(cell.get_meta("titan")) == "hackeen").front()
	hackeen.grab_focus()
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(dex.detail.visible and dex.detail.titan_id == "hackeen", "A opens the highlighted card")
	check(root.gui_get_focus_owner() == dex.detail.first_wanted() and dex.detail.first_wanted() != dex.detail.first_button(), "the highlight is on what a child wants first, not on Back (got %s)" % root.gui_get_focus_owner())
	check(root.gui_get_focus_owner() == dex.detail.find_child("Hello", true, false), "that is Say hi (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == dex.detail.guide().button, "down from there is Glim's button (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_UP)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(not dex.detail.visible and router.current == "dex", "B closes the detail and stays in the dex")
	check(root.gui_get_focus_owner() == hackeen, "the highlight returns to the card that was open")
	for i: int in dex.cells.size() / columns + 2:
		await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == dex.get_node("BackButton"), "up from the top row reaches Back")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == dex.cells[0], "down from Back reaches the first card")
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU, "B in the grid returns to the menu")


## In the detail with a controller: right reaches the tabs, A opens one, down reaches the evolution line on Grows, A on a stage not caught shows
## ??? and keeps the highlight on that stage in its line, up goes to Back and down to the line again, Tab never leaves
## the view, Back under the view only closes it, and closing puts the highlight on the card
## that was opened, also when the view was opened from code.
func controller_in_the_detail() -> void:
	var dex: TitanDex = await open_dex(["cinderpup", "blazehound"])
	# A tap first, so the first controller press only shows the highlight on the first card.
	await tap(dex.get_node("Title") as Control)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == dex.cells[1], "the highlight is on blazehound")
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(dex.detail.titan_id == "blazehound", "A opens blazehound")
	for id: String in ["about", "power", "home", "grows"]:
		await press_button(JOY_BUTTON_DPAD_RIGHT)
		check(root.gui_get_focus_owner() == dex.detail.tab_button(id), "right goes on to the tab %s (got %s)" % [id, root.gui_get_focus_owner()])
	check(dex.detail.tab == "about", "looking at the tabs turns none")
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(dex.detail.tab == "grows", "A opens the tab (got %s)" % dex.detail.tab)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	var focused: Control = root.gui_get_focus_owner()
	check(focused != null and str(focused.get_meta("titan", "")) == "emberclaw", "the d-pad reaches emberclaw in the line (got %s)" % focused)
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(dex.detail.is_locked() and dex.detail.titan_id == "emberclaw", "A on a stage not caught shows ???")
	focused = root.gui_get_focus_owner()
	check(focused is DexCard and (focused as DexCard).chosen and (focused as DexCard).species.id == "emberclaw", "the highlight stays on emberclaw in the line (got %s)" % focused)
	await press_button(JOY_BUTTON_DPAD_UP)
	check(root.gui_get_focus_owner() == dex.detail.first_button(), "up from the line is Back (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == dex.detail.evolution_buttons()[0], "down from Back is the line again")
	dex.open_titan("magmaw")
	await wait_frames(3)
	dex.detail.first_button().grab_focus()
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == dex.detail.guide().button, "down from Back on a ??? page without a line is Glim's button")
	dex.open_titan("blazehound")
	await wait_frames(2)
	for i: int in 10:
		await press_key(KEY_TAB)
		var on: Control = root.gui_get_focus_owner()
		check(on != null and dex.detail.is_ancestor_of(on), "Tab %d stays in the detail (got %s)" % [i + 1, on])
	for i: int in 10:
		await press_shift_tab()
		var on: Control = root.gui_get_focus_owner()
		check(on != null and dex.detail.is_ancestor_of(on), "Shift+Tab %d stays in the detail (got %s)" % [i + 1, on])
	(dex.get_node(ScreenKit.BACK_BUTTON_NAME) as Button).pressed.emit()
	await settle()
	check(not dex.detail.visible and router.current == "dex", "Back under the detail only closes the detail")
	check(root.gui_get_focus_owner() == dex.cells[1], "closing puts the highlight on blazehound's card (got %s)" % root.gui_get_focus_owner())
	dex.open_titan("cinderpup")
	await wait_frames(2)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(root.gui_get_focus_owner() == dex.cells[0], "closing a view opened from code highlights that titan's card (got %s)" % root.gui_get_focus_owner())


func press_shift_tab() -> void:
	for pressed: bool in [true, false]:
		var key := InputEventKey.new()
		key.physical_keycode = KEY_TAB
		key.keycode = KEY_TAB
		key.shift_pressed = true
		key.pressed = pressed
		await send(key)


func keyboard_moves_and_opens() -> void:
	# The controller was used last, so the first card has the highlight already.
	var dex: TitanDex = await open_dex(CAUGHT)
	await press_key(KEY_RIGHT)
	await press_key(KEY_RIGHT)
	check(root.gui_get_focus_owner() == dex.cells[2], "the arrow keys move the highlight (got %s)" % root.gui_get_focus_owner())
	await press_key(KEY_ENTER)
	await wait_frames(2)
	check(dex.detail.visible and dex.detail.titan_id == str(dex.cells[2].get_meta("titan")), "Enter opens the highlighted card")
	await press_key(KEY_ESCAPE)
	await settle()
	check(not dex.detail.visible and router.current == "dex", "Escape closes the detail first")
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == GameRouter.MENU, "Escape in the grid returns to the menu")


func back_returns_to_menu() -> void:
	for how: String in ["tap", "click"]:
		var dex: TitanDex = await open_dex(CAUGHT)
		var back_button: Control = dex.get_node(ScreenKit.BACK_BUTTON_NAME) as Control
		if how == "tap":
			await tap(back_button)
		else:
			await click(back_button)
		await settle()
		check(router.current == GameRouter.MENU and current_scene is MainMenu, "a %s on Back returns to the menu" % how)
