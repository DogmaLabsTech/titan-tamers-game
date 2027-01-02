extends SceneTree
## A copy of the game that is closed while a queue of graphics programs is still to be made (test_close_early.gd starts
## it). Not a test by itself. The programs are played by jobs that only sleep, put in the same queue: as many as a first
## fight leaves there, and no graphics card is needed.

const FILE: String = "user://tests/close-early.json"
const JOBS: int = 40
const LONG: int = 50


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	GameSave.of(root).use_file(FILE)
	for i: int in JOBS:
		WorkerThreadPool.add_task(OS.delay_msec.bind(LONG))
	print("CLOSED with %d jobs waiting" % JOBS)
	quit(0)
