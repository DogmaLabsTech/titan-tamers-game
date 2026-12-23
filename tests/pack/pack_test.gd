class_name PackTest
extends GameTest
## Shared steps for the Rip a Pack tests: a save file of their own (never the player's), opening the
## pack screen with a fixed pull, and real swipes, drags and button holds on it.

const COMMON_PULL: PackedStringArray = ["bubbo", "pebblump", "vinelet", "magmite", "zaplet"]
## The rarest last after sorting: legendary obsidraan, then epic rooktan, rare cinderpup.
const LEGENDARY_PULL: PackedStringArray = ["obsidraan", "bubbo", "rooktan", "cinderpup", "pebblump"]


const ALL_NORMAL: PackedStringArray = ["normal", "normal", "normal", "normal", "normal"]


## A file of its own per checkout and test (the user:// folder is shared by every copy of the project).
func save_file(name: String) -> String:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	return "user://tests/%s/%s.json" % [checkout, name]


func clear_save(file: String) -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


## Starts `file` as a fresh save with `coins` (packs cost coins; a new player has enough for two) and uses it.
func use_save_with_coins(file: String, coins: int = 100000) -> void:
	clear_save(file)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": %d}\n' % coins)
	out.close()
	GameSave.of(root).use_file(file)


## The coins the save file on disk holds (-1 when it has none).
func coins_on_disk(file: String) -> int:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	if data is Dictionary and ((data as Dictionary).get("coins") is float or (data as Dictionary).get("coins") is int):
		return int((data as Dictionary)["coins"])
	return -1


## Opens the pack screen from the menu with `pull` as the next pack.
func open_pack_screen(pull: PackedStringArray) -> PackScreen:
	var router: GameRouter = GameRouter.of(root)
	if router.current != GameRouter.MENU:
		await router.go(GameRouter.MENU)
	await router.go("pack")
	await settle()
	var screen: PackScreen = current_scene as PackScreen
	if screen != null:
		use_pull(screen, pull)
	return screen


## Fixes the next pack: its titans and, plainest first, its cards' versions (all Normal unless told).
func use_pull(screen: PackScreen, pull: PackedStringArray, prints: PackedStringArray = ALL_NORMAL) -> void:
	screen.draw_pack = func() -> PackedStringArray: return pull
	screen.draw_prints = func() -> PackedStringArray: return prints.duplicate()


## In window pixels, a point on the pack's tear line `share` of the way across from its left edge.
func on_tear_line(screen: PackScreen, share: float) -> Vector2:
	var pack: Rect2 = screen.pack_view.get_global_rect()
	var at: Vector2 = Vector2(pack.position.x + 10.0 + pack.size.x * share, pack.position.y + PackView.STRIP_HEIGHT)
	return root.get_final_transform() * at


## A finger ("finger") or mouse ("mouse") pressed at `from`, moved to `to` in steps and, when
## `lift`, let go. Returns without waiting a frame after the last move, so a check right after sees
## the game before any animation frame.
func swipe(how: String, from: Vector2, to: Vector2, lift: bool = true) -> void:
	_pointer(how, from, true)
	await wait_frames(1)
	var steps: int = 6
	for i: int in steps:
		var at: Vector2 = from.lerp(to, (i + 1.0) / steps)
		if how == "finger":
			var drag := InputEventScreenDrag.new()
			drag.position = at
			drag.relative = (to - from) / steps
			Input.parse_input_event(drag)
		else:
			var move := InputEventMouseMotion.new()
			move.position = at
			move.button_mask = MOUSE_BUTTON_MASK_LEFT
			move.relative = (to - from) / steps
			Input.parse_input_event(move)
		Input.flush_buffered_events()
		if i < steps - 1:
			await wait_frames(1)
	if lift:
		_pointer(how, to, false)


func _pointer(how: String, at: Vector2, pressed: bool) -> void:
	if how == "finger":
		var touch := InputEventScreenTouch.new()
		touch.position = at
		touch.pressed = pressed
		Input.parse_input_event(touch)
	else:
		var button := InputEventMouseButton.new()
		button.button_index = MOUSE_BUTTON_LEFT
		button.position = at
		button.pressed = pressed
		if pressed:
			button.button_mask = MOUSE_BUTTON_MASK_LEFT
		Input.parse_input_event(button)
	Input.flush_buffered_events()


## A full swipe across the pack's top: it rips.
func rip_by_swipe(screen: PackScreen, how: String = "finger") -> void:
	await swipe(how, on_tear_line(screen, 0.0), on_tear_line(screen, PackScreen.SWIPE_SHARE + 0.1))


func hold_button(button: JoyButton, pressed: bool) -> void:
	var e := InputEventJoypadButton.new()
	e.button_index = button
	e.pressed = pressed
	Input.parse_input_event(e)
	Input.flush_buffered_events()


## Waits until `ready` returns true, for at most `seconds`. Returns whether it did.
func wait_until(ready: Callable, seconds: float) -> bool:
	var deadline: int = Time.get_ticks_msec() + int(seconds * 1000.0)
	while not ready.call():
		if Time.get_ticks_msec() > deadline:
			return false
		await process_frame
	return true


## Lets the game's own clock run (tweens go by time, and headless frames are very quick).
func wait_seconds(seconds: float) -> void:
	await create_timer(seconds).timeout


## Uncovers the next card (or, after the last, opens the end panel) and waits for the slide.
func uncover(screen: PackScreen) -> void:
	await wait_until(screen.can_advance, 3.0)
	screen.advance()
	await wait_until(func() -> bool: return not screen.is_sliding(), 3.0)


func card(screen: PackScreen, number: int) -> CardView:
	return screen.card_layer.get_node("Card%d" % number) as CardView
