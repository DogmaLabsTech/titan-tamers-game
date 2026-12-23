class_name PhotoPicker
extends Node
## Lets the player pick a picture file: the system's own file window where there is one (PC, ROG,
## and any device whose Godot build has a native picker), else Godot's file window inside the game,
## which works by touch, mouse and controller. Emits `picked` with the file's bytes, or `cancelled`.

signal picked(bytes: PackedByteArray)
signal cancelled

const FILTERS: PackedStringArray = ["*.jpg, *.jpeg, *.png, *.webp ; Pictures"]

var _dialog: FileDialog


## True when this device can pick a file at all (a phone or tablet without a native picker can only
## see the game's own folder, which holds no pictures).
static func can_pick() -> bool:
	if DisplayServer.has_feature(DisplayServer.FEATURE_NATIVE_DIALOG_FILE):
		return true
	return not OS.has_feature("mobile")


func pick() -> void:
	var start: String = OS.get_system_dir(OS.SYSTEM_DIR_PICTURES)
	if DisplayServer.has_feature(DisplayServer.FEATURE_NATIVE_DIALOG_FILE):
		var err: Error = DisplayServer.file_dialog_show("Pick a picture", start, "", false,
			DisplayServer.FILE_DIALOG_MODE_OPEN_FILE, FILTERS, _on_native_done)
		if err == OK:
			return
		push_warning("PhotoPicker: the system file window did not open (%s); using the game's own" % error_string(err))
	_open_own_dialog(start)


func _on_native_done(status: bool, paths: PackedStringArray, _filter: int) -> void:
	if status and not paths.is_empty():
		_read(paths[0])
	else:
		cancelled.emit()


func _open_own_dialog(start: String) -> void:
	if _dialog == null:
		_dialog = FileDialog.new()
		_dialog.title = "Pick a picture"
		_dialog.access = FileDialog.ACCESS_FILESYSTEM
		_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
		_dialog.filters = FILTERS
		_dialog.use_native_dialog = false
		_dialog.file_selected.connect(_read)
		_dialog.canceled.connect(func() -> void: cancelled.emit())
		add_child(_dialog)
	if not start.is_empty():
		_dialog.current_dir = start
	_dialog.popup_centered_ratio(0.85)


func _read(path: String) -> void:
	var f: FileAccess = FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_warning("PhotoPicker: could not open the picked file (%s)" % error_string(FileAccess.get_open_error()))
		picked.emit(PackedByteArray())
		return
	if f.get_length() > PhotoPrep.MAX_INPUT_BYTES:
		f.close()
		picked.emit(PackedByteArray())
		return
	var bytes: PackedByteArray = f.get_buffer(f.get_length())
	f.close()
	picked.emit(bytes)
