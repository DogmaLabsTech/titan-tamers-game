extends SceneTree
## Writes down everything the people of the story say aloud (StoryLines.all()), for make_voices.py:
##   godot --headless --path . --script scripts/story/voice/list_lines.gd -- --out /tmp/lines.json


func _initialize() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find("--out")
	if i < 0 or i + 1 >= args.size():
		push_error("list_lines: give -- --out <file>")
		quit(1)
		return
	var lines: Array[Array] = StoryLines.all()
	var file := FileAccess.open(args[i + 1], FileAccess.WRITE)
	file.store_string(JSON.stringify(lines, "\t"))
	file.close()
	print("%d lines" % lines.size())
	quit()
