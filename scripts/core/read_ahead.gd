class_name ReadAhead
extends Node
## Reads files beside the game, one after another, and holds them until let_go(), so the screen that needs them
## opens without waiting for the disk. The Router has one (GameRouter.ahead): the main menu gives it Story Mode's
## files while it shows, and the router lets them go once another screen is up (what that screen uses, it keeps).
##   GameRouter.of(self).ahead.read(paths)

## Set by tests that want the files read ahead; otherwise a script run (tests, stills) reads nothing by itself.
static var in_scripts: bool = false

## Path -> what was read.
var held: Dictionary[String, Resource] = {}
var _to_get: Array[String] = []
## The file being read now, and whether it is to be dropped when it comes.
var _at: String = ""
var _dropping: bool = false


func _ready() -> void:
	set_process(false)


## False under a test or tool script that did not ask for it.
static func wanted() -> bool:
	return in_scripts or Engine.get_main_loop().get_script() == null


## These files from now on, in this order; a missing one is skipped. Files held already stay.
func read(paths: Array[String]) -> void:
	for path: String in held.keys():
		if not paths.has(path):
			held.erase(path)
	_dropping = _dropping and not paths.has(_at)
	_to_get = paths.filter(func(path: String) -> bool: return not held.has(path) and path != _at)
	set_process(true)


## Forgets every file: nothing more is asked for, and the one being read is dropped when it comes.
func let_go() -> void:
	_to_get.clear()
	held.clear()
	_dropping = not _at.is_empty()


## True while files are still to come.
func is_reading() -> bool:
	return not _to_get.is_empty() or not _at.is_empty()


func _process(_delta: float) -> void:
	if not _at.is_empty():
		if ResourceLoader.load_threaded_get_status(_at) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		_take()
	while not _to_get.is_empty():
		var next: String = _to_get.pop_front()
		if ResourceLoader.exists(next) and ResourceLoader.load_threaded_request(next) == OK:
			_at = next
			return
	set_process(false)


## What was asked for is always fetched, wanted or not: Godot holds it until then.
func _take() -> void:
	var got: Resource = ResourceLoader.load_threaded_get(_at)
	if got != null and not _dropping:
		held[_at] = got
	_dropping = false
	_at = ""


func _exit_tree() -> void:
	if not _at.is_empty():
		_take()
