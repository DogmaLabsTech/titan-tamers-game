extends GameTest
## What the kit promises the titan builders (docs/titan-bar.md): the surface picture reaches the game channel by channel,
## a relief is baked without a triangle or a moved sole, an eye sits in its socket, limbs are mirrored and named, and a
## builder that asks for none of it gets its body untouched. Measured in Blender by tests/titans/titan_kit_checks.py;
## without Blender it is skipped only when TT_ALLOW_NO_BLENDER=1.


func run() -> void:
	var blender: String = OS.get_environment("BLENDER") if OS.has_environment("BLENDER") else "blender"
	if OS.execute(blender, ["--version"]) != 0:
		check(OS.get_environment("TT_ALLOW_NO_BLENDER") == "1", "Blender is here to check the titan kit with (set TT_ALLOW_NO_BLENDER=1 to go without)")
		return
	var folder: String = OS.get_cache_dir().path_join("titan-kit-checks-%d" % OS.get_process_id())
	var output: Array = []
	var code: int = OS.execute(blender, ["-b", "-setaudio", "None", "--factory-startup", "--python-exit-code", "1", "-P",
		ProjectSettings.globalize_path("res://tests/titans/titan_kit_checks.py"), "--", folder], output, true)
	# Indented: Blender's own add-on lines may start with "ERROR" (a missing optional library), which tests/check.sh takes for the game's.
	print("".join(output).indent("  "))
	check(code == 0 and "".join(output).contains("PASS (0 failed)"), "titan_kit_checks.py passes (exit %d; its FAIL lines are above)" % code)
	for file: String in DirAccess.get_files_at(folder):
		DirAccess.remove_absolute(folder.path_join(file))
	DirAccess.remove_absolute(folder)
