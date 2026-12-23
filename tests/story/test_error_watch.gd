extends GameTest
## ErrorWatch (tests/story/error_watch.gd), which fails the place tests on an error line as check.sh
## would: it keeps script errors (an invalid cast) and engine errors, and leaves out warnings and the
## test kit's own failed checks. The lines are handed to it here as the engine would, so this run
## prints no error line itself.


func run() -> void:
	var watch := ErrorWatch.new()
	var none: Array[ScriptBacktrace] = []
	watch._log_error("visit", "res://tests/story/zorblax.gd", 12, "Invalid cast: could not convert value to 'Vector2'.", "", false,
			Logger.ERROR_TYPE_SCRIPT, none)
	check(watch.seen().size() == 1 and watch.seen()[0].contains("Invalid cast") and watch.seen()[0].contains("zorblax.gd:12"), "a script error is kept, with where it was (%s)" % watch.seen())
	watch._log_error("load", "core/io/resource_loader.cpp", 300, "No loader found for resource: res://zorblax.glb.", "", false,
			Logger.ERROR_TYPE_ERROR, none)
	check(watch.seen().size() == 2, "an engine error is kept")
	watch._log_error("push_warning", "core/variant/variant_utility.cpp", 1, "PlaceKit: no sound called zorb", "", false,
			Logger.ERROR_TYPE_WARNING, none)
	watch._log_error("push_error", "core/variant/variant_utility.cpp", 1, "FAILED: the zorblax fades", "", false,
			Logger.ERROR_TYPE_ERROR, none)
	watch._log_error("push_error", "core/variant/variant_utility.cpp", 1, "2 check(s) failed", "", false,
			Logger.ERROR_TYPE_ERROR, none)
	check(watch.seen().size() == 2, "warnings and the kit's own failed checks are not (%d)" % watch.seen().size())
	watch._log_error("parse", "res://tests/story/zorblax.gd", 7, "Zorb FAILED: parse of 3 check(s) failed", "", false,
			Logger.ERROR_TYPE_SCRIPT, none)
	watch._log_error("zorb", "res://tests/story/zorblax.gd", 9, "FAILED: zorb", "", false, Logger.ERROR_TYPE_ERROR, none)
	check(watch.seen().size() == 4, "an error that only reads like the kit's lines is still kept (%d)" % watch.seen().size())
	var listening: ErrorWatch = ErrorWatch.start()
	listening.stop()
	check(listening.seen().is_empty(), "a watch started and stopped with nothing going wrong has seen nothing")
