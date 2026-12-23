extends SceneTree
## Writes the licence texts that a released game has to carry: Godot, the parts it is made of, and the Inter font.
##   godot --headless --path . --script tools/licence_text.gd -- <file.txt>
## tools/make_release.sh puts the file in every download.


func _initialize() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.size() != 1:
		push_error("licence_text: give the file to write")
		quit(1)
		return
	var text: PackedStringArray = [
		"Titan Tamers: (c) 2026 the owner of Titan Tamers. All rights reserved. Playing it is free.",
		"It uses the works below, under their own licences.",
		"", "==== Godot Engine ====", "", Engine.get_license_text(),
		"", "==== Inter (font) ====", "", FileAccess.get_file_as_string("res://assets/ui/fonts/inter-license.txt"),
		"", "==== Parts of Godot Engine ====", "",
	]
	for part: Dictionary in Engine.get_copyright_info():
		text.append(str(part["name"]))
		for piece: Dictionary in part["parts"]:
			for line: String in piece["copyright"]:
				text.append("    (c) " + line)
			text.append("    Licence: " + str(piece["license"]))
		text.append("")
	var licences: Dictionary = Engine.get_license_info()
	for title: String in licences:
		text.append_array(["", "==== Licence: %s ====" % title, "", str(licences[title])])
	var file: FileAccess = FileAccess.open(args[0], FileAccess.WRITE)
	if file == null or not file.store_string("\n".join(text) + "\n"):
		push_error("licence_text: could not write " + args[0])
		quit(1)
		return
	file.close()
	quit()
