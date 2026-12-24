class_name GameTest
extends SceneTree
## Base for every test (tests/**/test_*.gd, found and run by tests/check.sh).
## A test `extends GameTest`, puts its checks in run() (it may await), and uses check(). The kit
## prints "TEST PASS" at the end, or logs each failed check as an error and exits 1.
## A test that must survive a restart calls next_phase() and reads phase() on the next run:
## check.sh then runs it again with `-- --phase <n+1>`.

const PASS_MARK: String = "TEST PASS"
const NEXT_PHASE_MARK: String = "TEST NEXT PHASE"
const BASE_SIZE: Vector2i = Vector2i(1366, 1024)
## The shapes an iPad has, held sideways, at the game's 1024 units of height: the 13-inch (and the older 4:3
## ones), the 11-inch (and the Air and the plain iPad, a hair narrower) and the mini.
const IPAD_SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1486, 1024), Vector2i(1560, 1024)]

var _failures: int = 0
var _wants_next_phase: bool = false


func _initialize() -> void:
	_start.call_deferred()


func _start() -> void:
	# A headless window does not start at the game's size; tests run at the iPad's 1366x1024.
	root.size = BASE_SIZE
	GameRouter.of(root).fade_time = 0.0
	await run()
	if _failures > 0:
		push_error("%d check(s) failed" % _failures)
		quit(1)
		return
	if _wants_next_phase:
		print(NEXT_PHASE_MARK)
	print(PASS_MARK)
	quit(0)


## Override with the test's checks.
func run() -> void:
	pass


## Records a failed check (and keeps going, so one run shows every failure).
func check(ok: bool, what: String) -> void:
	if not ok:
		_failures += 1
		push_error("FAILED: " + what)


## Which run this is (1 the first time).
func phase() -> int:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find("--phase")
	if i >= 0 and i + 1 < args.size():
		return int(args[i + 1])
	return 1


## Asks check.sh to run this test again in a new process (for quit-and-restart checks).
func next_phase() -> void:
	_wants_next_phase = true


func wait_frames(count: int) -> void:
	for i: int in count:
		await process_frame


## Sends an input event through Godot's own input path, as a real device would, and lets the game
## react. (Viewport.push_input skips that path, and the menu then ignores the stick.)
func send(event: InputEvent) -> void:
	Input.parse_input_event(event)
	Input.flush_buffered_events()
	await wait_frames(2)


func press_button(button: JoyButton) -> void:
	var down := InputEventJoypadButton.new()
	down.button_index = button
	down.pressed = true
	await send(down)
	var up := InputEventJoypadButton.new()
	up.button_index = button
	up.pressed = false
	await send(up)


func push_stick(axis: JoyAxis, value: float) -> void:
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = axis
	tilt.axis_value = value
	await send(tilt)
	var rest := InputEventJoypadMotion.new()
	rest.axis = axis
	rest.axis_value = 0.0
	await send(rest)


func press_key(key: Key) -> void:
	var down := InputEventKey.new()
	down.physical_keycode = key
	down.keycode = key
	down.pressed = true
	await send(down)
	var up := InputEventKey.new()
	up.physical_keycode = key
	up.keycode = key
	up.pressed = false
	await send(up)


## The middle of a control, in window pixels.
func centre_of(control: Control) -> Vector2:
	return root.get_final_transform() * control.get_global_transform_with_canvas() * (control.size / 2.0)


## Taps the middle of a control with a finger (iPad, ROG touch screen).
func tap(control: Control) -> void:
	var at: Vector2 = centre_of(control)
	var down := InputEventScreenTouch.new()
	down.position = at
	down.pressed = true
	await send(down)
	var up := InputEventScreenTouch.new()
	up.position = at
	up.pressed = false
	await send(up)


## Opens Story Mode's pause menu by finger: its Pause button shows only once the screen was touched, so a
## touch on an empty spot (top middle) comes first.
func tap_pause(button: Button) -> void:
	for down: bool in [true, false]:
		var touch := InputEventScreenTouch.new()
		touch.position = Vector2(root.size.x / 2.0, 6.0)
		touch.pressed = down
		await send(touch)
	check(button.is_visible_in_tree(), "a touch brings the Pause button")
	await tap(button)


## Clicks the middle of a control with the mouse (PC).
func click(control: Control) -> void:
	var at: Vector2 = centre_of(control)
	var move := InputEventMouseMotion.new()
	move.position = at
	await send(move)
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.position = at
	down.pressed = true
	await send(down)
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	up.position = at
	up.pressed = false
	await send(up)


## Waits until the router has finished switching screens (by the clock: 120 frames can be half a second, or twenty).
func settle() -> void:
	var router: GameRouter = GameRouter.of(root)
	var end: int = Time.get_ticks_msec() + 20000
	while router.is_busy() and Time.get_ticks_msec() < end:
		await process_frame
	await wait_frames(3)
