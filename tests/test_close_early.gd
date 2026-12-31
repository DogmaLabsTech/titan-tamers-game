extends GameTest
## The game closes cleanly while the main menu still gets the first fight ready. It would crash there on the way out if
## the hidden fight still held a function written inside the menu's script when Godot has thrown that script away. A copy of the game does the closing (close_early.gd), several times: on Linux with
## the C library's own checks on, which end it at the first wrong touch of memory instead of only sometimes.
## And it ends at all when graphics programs are still queued (close_busy.gd).

const TIMES: int = 3
## A copy that has not ended by then never does (s): it takes four.
const LONGEST: float = 15.0
const CHECKS: Dictionary[String, String] = {
	"LD_PRELOAD": "libc_malloc_debug.so.0",
	"GLIBC_TUNABLES": "glibc.malloc.check=3:glibc.malloc.perturb=165",
	# (The checks and a desktop bus that has to be started first do not go together.)
	"DBUS_SESSION_BUS_ADDRESS": "disabled:",
}


func run() -> void:
	var before: Dictionary[String, String] = {}
	if OS.get_name() == "Linux":
		for name: String in CHECKS:
			before[name] = OS.get_environment(name)
			OS.set_environment(name, CHECKS[name])
	var args: PackedStringArray = ["--headless", "--path", ProjectSettings.globalize_path("res://"), "--script", "res://tests/close_early.gd"]
	for i: int in TIMES:
		var said: Array = []
		var code: int = OS.execute(OS.get_executable_path(), args, said, true)
		var words: String = "".join(said)
		check(words.contains("CLOSED with 5 shaders, running true"), "time %d: it is closed while the fight is got ready (%s)" % [i + 1, words.right(400)])
		check(code == 0, "time %d: and ends cleanly (exit %d: %s)" % [i + 1, code, words.right(400)])
	# Closed with graphics programs still queued, it ends too: Godot 4.7 can wait for good there (GameRouter._exit_tree).
	args[-1] = "res://tests/close_busy.gd"
	for i: int in TIMES:
		var ends: Array = await _ends(args)
		check(ends[0], "time %d: it ends with work still queued (%s)" % [i + 1, ends[1]])
	for name: String in before:
		if before[name].is_empty():
			OS.unset_environment(name)
		else:
			OS.set_environment(name, before[name])


## Starts the copy and waits for it, but not for good: [whether it ended cleanly, how].
func _ends(args: PackedStringArray) -> Array:
	var copy: int = OS.create_process(OS.get_executable_path(), args)
	var end: int = Time.get_ticks_msec() + int(LONGEST * 1000.0)
	while OS.is_process_running(copy) and Time.get_ticks_msec() < end:
		await wait_frames(1)
	if OS.is_process_running(copy):
		OS.kill(copy)
		return [false, "still there after %.0f s" % LONGEST]
	return [OS.get_process_exit_code(copy) == 0, "exit %d" % OS.get_process_exit_code(copy)]
