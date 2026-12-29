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
}
## The names the player sees, in menu order.
const TITLES: Dictionary[String, String] = {
	"story": "Story Mode",
	"dex": "Titan-dex",
	"pack": "Rip a Pack",
	"multiplayer": "Multiplayer",
	"upload": "Upload a Titan",
	"fusion": "Fusion Lab",
}

## Seconds for each half of the fade (out, then in). Tests set it to 0.
var fade_time: float = 0.18
## A last resort: if Godot never reports the new scene within this many seconds, stop waiting, lift
## the veil and follow whatever is showing, so the game can never stay dark and frozen. Long enough
## for any slow scene; tests make it short.
var scene_timeout: float = 10.0
## Asks Godot for the new scene. Tests swap it for one that never finishes, to prove the timeout.
var change_scene: Callable = func(scene_path: String) -> Error:
	return get_tree().change_scene_to_file(scene_path)
var current: String = ""
## The screen left last (the menu highlights the tile you came back from).
var came_from: String = ""
## Reads the next screen's files while this one shows (the menu gives it Story Mode's); let go once another
## screen is up.
var ahead: ReadAhead
var _history: PackedStringArray = []
var _busy: bool = false
var _veil: ColorRect


## The running "Router" autoload. Use this rather than the bare name Router: scene builders and
## tests run as scripts where autoload names do not compile.
static func of(node: Node) -> GameRouter:
	return node.get_node("/root/Router") as GameRouter


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	ahead = ReadAhead.new()
	ahead.name = "ReadAhead"
	add_child(ahead)
	var layer := CanvasLayer.new()
	layer.layer = 100
	add_child(layer)
	_veil = ScreenKit.veil()
	layer.add_child(_veil)
	# The first scene is added after the autoloads are ready, so look for it one frame later.
	_detect_current.call_deferred()
	get_tree().scene_changed.connect(_on_scene_changed)


func _detect_current() -> void:
	var scene: Node = get_tree().current_scene
	if scene != null and current.is_empty():
		current = _section_of(scene.scene_file_path)


## Opens a section ("story", "dex", "pack", "multiplayer", "upload", "fusion" or "menu").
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
	# At zero time still catch taps while Godot changes scenes, without drawing the veil.
	_veil.modulate.a = 1.0 if fade_time > 0.0 else 0.0
	_veil.visible = true
	_veil.mouse_filter = Control.MOUSE_FILTER_STOP
	await _fade_to(1.0)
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
	else:
		came_from = came_from_before
		current = _section_of(_scene_path())
	await _fade_to(0.0)
	_veil.visible = false
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_busy = false
	if err == OK:
		screen_changed.emit(section)
	return err == OK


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
	var tween: Tween = create_tween()
	tween.tween_property(_veil, "color:a", alpha, fade_time)
	await tween.finished


func _section_of(scene_path: String) -> String:
	for key: String in SCREENS:
		if SCREENS[key] == scene_path:
			return key
	return ""
