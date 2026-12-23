extends SceneBuilder
## Builds assets/ui/game_theme.tres from scripts/core/theme.gd.
## Run: godot --headless --script scenes/build_theme.gd


func _initialize() -> void:
	var path: String = out_path(GameTheme.THEME_PATH)
	var err: Error = ResourceSaver.save(GameTheme.build(), path)
	if err != OK:
		push_error("save failed: %s (%s)" % [path, error_string(err)])
		quit(1)
		return
	print("saved " + path)
	report_check_copy(GameTheme.THEME_PATH, path)
	quit(0)
