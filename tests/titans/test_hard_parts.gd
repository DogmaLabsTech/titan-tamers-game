extends GameTest
## The water titans' teeth and claws show (tests/titans/hard_parts.py): none is buried in the skin
## or floats off it, each tooth sits in its titan's mouth, and none is missing. Reads the committed
## GLBs; no Blender needed.


func run() -> void:
	var script: String = ProjectSettings.globalize_path("res://tests/titans/hard_parts.py")
	var output: Array = []
	var code: int = OS.execute("python3", PackedStringArray([script]), output, true)
	print("".join(output))
	check(code == 0, "tests/titans/hard_parts.py passes (exit %d; its FAIL lines are above)" % code)
