class_name GameRouter
extends Node
## Autoload "Router": switches between the menu and the five sections as a circle closes and opens.
## go("dex") opens a section, back() returns to the screen before it (the menu from a section).
## The cancel button (B, Escape, Backspace) calls back() unless the open screen handled it first
## (Backspace never goes back while a text field is on screen):
## a screen that wants cancel for itself (closing a popup) calls get_viewport().set_input_as_handled().

signal screen_changed(section: String)

const MENU: String = "menu"
## Section name -> its scene. Each section has its own folder.
const SCREENS: Dictionary[String, String] = {
	"menu": "res://scenes/menu/menu.tscn",
	"story": "res://scenes/story/story.tscn",
	"dex": "res://scenes/dex/dex.tscn",
	"pack": "res://scenes/pack/pack.tscn",
	"multiplayer": "res://scenes/multiplayer/multiplayer.tscn",
	"upload": "res://scenes/upload/upload.tscn",
	"fusion": "res://scenes/fusion/fusion.tscn",
	"clothes": "res://scenes/clothes/clothes.tscn",
}
## The names the player sees, in menu order.
const TITLES: Dictionary[String, String] = {
	"story": "Story Mode",
	"dex": "Titan-dex",
	"pack": "Rip a Pack",
	"multiplayer": "Multiplayer",
	"upload": "Upload a Titan",
	"fusion": "Fusion Lab",
	"clothes": "Clothing Shop",
}

## A slow frame counts as at most this long while the circle starts to move (PlaceTravel's too), so it is always seen.
const SLOWEST: float = 1.0 / 30.0
## So many frames after a change of screen may be slow ones: the new screen is read, built and drawn for the first time.
const FIRST_FRAMES: int = 3

## What stands on the dark screen while a section takes long to open. Story Mode's first time after an update makes the
## graphics card's programs for the whole world and its fights: half a minute, which must not look like a crash.
const NOTES: Dictionary[String, String] = {
	"story": "Getting the world ready...\nThe first time after an update takes a little longer.",
}
const NOTE_SIZE: int = 36
## How far down the screen the words' room begins (a share of its height).
const NOTE_FROM: float = 0.72
## The longest a screen may stay dark to get ready (s): several times what the slowest first opening took.
const READY_TIMEOUT: float = 120.0
## The longest the closing game waits for its queue of graphics programs (ms).
const CLOSE_TIMEOUT: int = 30000

## Seconds for each half of the change (the circle closes, then opens). Tests set it to 0.
var fade_time: float = 0.18
## A last resort: if Godot never reports the new scene within this many seconds, stop waiting, lift
## the veil and follow whatever is showing, so the game can never stay dark and frozen. Long enough
## for any slow scene; tests make it short.
var scene_timeout: float = 10.0
## Asks Godot for the new scene. Tests swap it for one that never finishes, to prove the timeout.
var change_scene: Callable = func(scene_path: String) -> Error:
	return get_tree().change_scene_to_file(scene_path)
var current: String = ""
## The section being opened, while is_busy().
var going_to: String = ""
## The screen left last (the menu highlights the tile you came back from).
var came_from: String = ""
## Reads the next screen's files while this one shows (the menu gives it Story Mode's); let go once another
## screen is up.
var ahead: ReadAhead
var _history: PackedStringArray = []
var _busy: bool = false
var _veil: ColorRect
var _note: Label


## The running "Router" autoload. Use this rather than the bare name Router: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameRouter:
	return node.get_node("/root/Router") as GameRouter


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	ahead = ReadAhead.new()
	ahead.name = "ReadAhead"
	add_child(ahead)
	add_child(OneWay.new())
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	_veil = ScreenKit.veil()
	layer.add_child(_veil)
	_note = Label.new()
	_note.set_anchors_preset(Control.PRESET_FULL_RECT)
	# Under the ball that stands in the middle of the dark screen (ScreenKit.veil).
	_note.anchor_top = NOTE_FROM
	_note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_note.add_theme_font_size_override("font_size", NOTE_SIZE)
	_note.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_note.visible = false
	layer.add_child(_note)
	# The first scene is added after the autoloads are ready, so look for it one frame later.
	_detect_current.call_deferred()
	get_tree().scene_changed.connect(_on_scene_changed)


## The game closes (the Router never leaves the tree before): waits until the last of the graphics programs still queued
## has begun, which Godot waits for anyway. With some still queued Godot 4.7 can count one of its threads as busy for
## good, and a game closed in the middle of a fight may then never end.
func _exit_tree() -> void:
	var behind: int = WorkerThreadPool.add_task(Engine.get_frames_drawn)
	var end: int = Time.get_ticks_msec() + CLOSE_TIMEOUT
	while not WorkerThreadPool.is_task_completed(behind):
		if Time.get_ticks_msec() > end:
			return
		# (A file read beside the game may wait for this thread to take what it has for the graphics card.)
		RenderingServer.force_sync()
		OS.delay_msec(1)
	WorkerThreadPool.wait_for_task_completion(behind)


func _detect_current() -> void:
	var scene: Node = get_tree().current_scene
	if scene != null and current.is_empty():
		current = _section_of(scene.scene_file_path)


## Opens a section ("story", "dex", "pack", "multiplayer", "upload", "fusion", "clothes" or "menu").
func go(section: String) -> void:
	if not SCREENS.has(section):
		push_error("Router: unknown section " + section)
		return
	if _busy or section == current:
		return
	var leaving: String = current
	if not await _switch(section):
		return
	if section == MENU:
		# The menu is the root of every trip: nothing to go back to from here.
		_history.clear()
	elif not leaving.is_empty():
		_history.append(leaving)


## Returns to the screen before this one. Does nothing on the menu.
func back() -> void:
	if _busy or current == MENU or current.is_empty():
		return
	var previous: String = MENU
	if not _history.is_empty():
		previous = _history[_history.size() - 1]
	if await _switch(previous) and not _history.is_empty():
		_history.remove_at(_history.size() - 1)


## True while a fade is running (input is ignored then).
func is_busy() -> bool:
	return _busy


## Nothing can be pressed on a screen that is not seen yet, or no more: the veil stops the mouse and touch, this the keys
## and the controller. (Letting go passes, so nothing stays pressed.)
func _input(event: InputEvent) -> void:
	if _busy and event.is_pressed() and (event is InputEventKey or event is InputEventJoypadButton or event is InputEventJoypadMotion):
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and current != MENU:
		if _is_backspace(event) and _has_text_field(get_tree().current_scene):
			# Someone may be typing (a nickname): Backspace only deletes there, even when the field
			# lost focus. Escape and the controller's B still go back.
			return
		get_viewport().set_input_as_handled()
		back()


func _is_backspace(event: InputEvent) -> bool:
	return event is InputEventKey and (event as InputEventKey).physical_keycode == KEY_BACKSPACE


## True when a visible text field (LineEdit or TextEdit) is on the screen.
func _has_text_field(scene: Node) -> bool:
	if scene == null:
		return false
	for field: Node in scene.find_children("*", "LineEdit", true, false) + scene.find_children("*", "TextEdit", true, false):
		if (field as Control).is_visible_in_tree():
			return true
	return false


## Fades out, changes the scene, fades in. Returns true when the new screen is showing. Always
## lifts the veil and clears _busy, so a failed switch never leaves the game dark and frozen.
func _switch(section: String) -> bool:
	_busy = true
	going_to = section
	# At zero time still catch taps while Godot changes scenes, without drawing the veil.
	_veil.modulate.a = 1.0 if fade_time > 0.0 else 0.0
	_veil.visible = true
	_veil.mouse_filter = Control.MOUSE_FILTER_STOP
	await _fade_to(1.0)
	await _show_note(NOTES.get(section, ""))
	if section == "story":
		await FightWarm.finish(get_tree())
	var target: String = SCREENS[section]
	# Set before the change: the new screen reads it in its _ready (the menu highlights that tile).
	var came_from_before: String = came_from
	came_from = current
	var err: Error = change_scene.call(target)
	if err != OK:
		push_error("Router: could not open %s (%s)" % [target, error_string(err)])
	else:
		# However long the change takes, Godot says when it is done (scene_timeout is only a last
		# resort). Another change made in the meantime replaces ours, and then the screen showing is
		# that one.
		if not await _scene_changed_within(scene_timeout):
			push_warning("Router: %s did not appear within %.0f s; showing what is there" % [target, scene_timeout])
			err = ERR_TIMEOUT
		elif _scene_path() != target:
			push_warning("Router: another scene change replaced %s; showing what is there" % target)
			err = ERR_ALREADY_IN_USE
	if err == OK:
		current = section
		if section != MENU:
			ahead.let_go()
		await _get_ready(get_tree().current_scene)
		if _scene_path() != target:
			push_warning("Router: %s was replaced before it was seen; showing what is there" % target)
			err = ERR_ALREADY_IN_USE
	if err != OK:
		came_from = came_from_before
		current = _section_of(_scene_path())
	await _fade_to(0.0)
	_veil.visible = false
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_busy = false
	if err == OK:
		screen_changed.emit(section)
	return err == OK


## Puts `words` on the dark screen ("" for none), and waits until they are seen: loading stops every frame after this.
func _show_note(words: String) -> void:
	# (At zero time no dark screen is drawn, so there is nothing to write on.)
	if words.is_empty() or fade_time <= 0.0:
		return
	_note.text = words
	_note.visible = true
	for i: int in 2:
		await get_tree().process_frame


## A screen with a get_ready_to_show() has things to do before it is seen (Story Mode draws its town once, DrawAhead):
## the veil stays down until it has, for READY_TIMEOUT at most and only while that screen is the one showing (one that is
## freed meanwhile never says it is done).
func _get_ready(screen: Node) -> void:
	if screen == null or not screen.has_method(&"get_ready_to_show"):
		return
	var state: Dictionary = {"done": false}
	var prepare: Callable = func() -> void:
		await screen.call(&"get_ready_to_show")
		state["done"] = true
	prepare.call()
	var deadline: int = Time.get_ticks_msec() + int(READY_TIMEOUT * 1000.0)
	while not state["done"] and is_instance_valid(screen) and get_tree().current_scene == screen and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame


## Waits for Godot's scene_changed signal, for at most `seconds`. True when it came.
func _scene_changed_within(seconds: float) -> bool:
	var state: Dictionary = {"changed": false}
	var mark: Callable = func() -> void:
		state["changed"] = true
	get_tree().scene_changed.connect(mark, CONNECT_ONE_SHOT)
	var deadline: int = Time.get_ticks_msec() + int(seconds * 1000.0)
	while not state["changed"] and Time.get_ticks_msec() < deadline:
		await get_tree().process_frame
	if get_tree().scene_changed.is_connected(mark):
		get_tree().scene_changed.disconnect(mark)
	return state["changed"]


## A scene changed without the router (a script called change_scene_to_file itself): follow it, so
## Back and the cancel button match the screen that is really showing.
func _on_scene_changed() -> void:
	if not _busy:
		current = _section_of(_scene_path())


func _scene_path() -> String:
	var scene: Node = get_tree().current_scene
	return "" if scene == null else scene.scene_file_path


func _fade_to(alpha: float) -> void:
	if fade_time <= 0.0:
		_veil.color.a = 0.0
		return
	# Stepped by hand and not by a tween: the first frames of a new screen are long ones, and a tween would count them
	# whole and have the circle open before it was ever drawn.
	var from: float = _veil.color.a
	var gone: float = 0.0
	var frames: int = 0
	while gone < fade_time:
		await get_tree().process_frame
		frames += 1
		gone += minf(get_process_delta_time(), SLOWEST) if frames <= FIRST_FRAMES else get_process_delta_time()
		_veil.color.a = lerpf(from, alpha, minf(gone / fade_time, 1.0))
		# The words go as the circle starts to open, never before.
		_note.visible = _note.visible and alpha > 0.0


func _section_of(scene_path: String) -> String:
	for key: String in SCREENS:
		if SCREENS[key] == scene_path:
			return key
	return ""
