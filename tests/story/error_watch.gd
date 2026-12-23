class_name ErrorWatch
extends Logger
## Keeps the error lines a test's run prints (a SCRIPT ERROR such as an invalid cast, or an engine
## ERROR), as tests/check.sh fails a run on them, so a test that keeps going after one can still fail
## (PlacesKit: the place walk and visit tests). Warnings and the test's own failed checks
## ("FAILED: ...", already failures) are not kept. Start with start(), read seen() before the end,
## then stop(). The engine may call _log_error from any thread: a mutex guards the list.

## The test kit's own failed checks, as GameTest prints them with push_error: check()'s line starts
## so, and the ending line is "<n> check(s) failed".
const OWN_PREFIX: String = "FAILED: "
const OWN_ENDING: String = " check(s) failed"

var _seen: PackedStringArray = []
var _lock := Mutex.new()


## A watch that is listening.
static func start() -> ErrorWatch:
	var watch := ErrorWatch.new()
	OS.add_logger(watch)
	return watch


func stop() -> void:
	OS.remove_logger(self)


## The error lines seen so far ("file:line: what").
func seen() -> PackedStringArray:
	_lock.lock()
	var out: PackedStringArray = _seen.duplicate()
	_lock.unlock()
	return out


func _log_error(function: String, file: String, line: int, code: String, rationale: String, _editor_notify: bool,
		error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
	if error_type == ERROR_TYPE_WARNING:
		return
	var what: String = rationale if not rationale.is_empty() else code
	if is_own_line(function, what, error_type):
		return
	_lock.lock()
	_seen.append("%s:%d (%s): %s" % [file, line, function, what])
	_lock.unlock()


## True for a line GameTest itself printed (a failed check, already a failure): pushed with push_error,
## starting "FAILED: " or reading "<n> check(s) failed". A script or engine error never is.
static func is_own_line(function: String, what: String, error_type: int) -> bool:
	if function != "push_error" or error_type != ERROR_TYPE_ERROR:
		return false
	return what.begins_with(OWN_PREFIX) or (what.ends_with(OWN_ENDING) and what.trim_suffix(OWN_ENDING).is_valid_int())
