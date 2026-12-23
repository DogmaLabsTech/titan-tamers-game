class_name MenuShelf
extends Node
## Keeps the pause menu's models and paintings loaded, so opening it never waits for the disk. They are read one
## at a time beside the game while the world plays; what is on the shelf stays there from place to place.
##   shelf.keep(paths)

static var _kept: Dictionary[String, Resource] = {}

var _to_get: Array[String] = []
var _at: String = ""


## These files, and no others.
func keep(paths: Array[String]) -> void:
	for path: String in _kept.keys():
		if not paths.has(path):
			_kept.erase(path)
	_to_get = paths.filter(func(path: String) -> bool: return not _kept.has(path) and path != _at)
	set_process(true)


static func has(path: String) -> bool:
	return _kept.has(path)


func _process(_delta: float) -> void:
	if not _at.is_empty():
		if ResourceLoader.load_threaded_get_status(_at) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_take()
		return
	if _to_get.is_empty():
		set_process(false)
		return
	var next: String = _to_get.pop_front()
	if ResourceLoader.exists(next) and ResourceLoader.load_threaded_request(next) == OK:
		_at = next


func _take() -> void:
	var got: Resource = ResourceLoader.load_threaded_get(_at)
	if got != null:
		_kept[_at] = got
	_at = ""


func _exit_tree() -> void:
	if not _at.is_empty():
		_take()  # What was asked for is always fetched.
