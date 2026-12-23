extends SceneTree
## Screenshots and turntable frames of the titan look test (scenes/titans/showcase.tscn), on a hidden
## screen. From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/titans/capture_showcase.gd -- --out <file.png> [--view front|three-quarter|side|back]
##   ... -- --out <file.png> --view front --move attack [--at 0.45]   (the titan frozen mid-move)
##   ... -- --turntable <folder, made if missing> [--seconds 12]   (more than 0 seconds)
## Any of these also takes [--titan <id>] (default diamondknite: shown beside an older model
## when assets/titans/compare/<id>-old.glb exists), [--old <res:// path of another model to put on
## the left>] and [--captions "Left|Right"].
## --turntable saves one PNG a frame (frame-0000.png ...) for one full turn; make the video with
##   ffmpeg -framerate 30 -i <folder>/frame-%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 turntable.mp4
## Use --resolution 1366x1024 (and -screen 0 1366x1024x24) for the iPad's shape.

const VIEWS: Dictionary[String, float] = {"front": 0.0, "three-quarter": -35.0, "side": -90.0, "back": 180.0}
const SCENE: String = "res://scenes/titans/showcase.tscn"
## Frames to wait before a screenshot, so idle is moving and the shadows have settled.
const SETTLE_FRAMES: int = 45
## Turntable frames a second (the video is made at this rate; run with --fixed-fps 30 to match).
const VIDEO_FPS: int = 30


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var turntable: String = _arg("--turntable", "")
	var view: String = _arg("--view", "three-quarter")
	if (out.is_empty() == turntable.is_empty()) or not VIEWS.has(view):
		push_error("capture_showcase: give -- --out <file.png> [--view front|three-quarter|side|back] or -- --turntable <folder>")
		quit(1)
		return
	var frames: int = int(float(_arg("--seconds", "12")) * VIDEO_FPS)
	if not turntable.is_empty() and frames <= 0:
		push_error("capture_showcase: --seconds must be a number above 0")
		quit(1)
		return
	var folder: String = turntable if out.is_empty() else out.get_base_dir()
	if not folder.is_empty() and DirAccess.make_dir_recursive_absolute(folder) != OK:
		push_error("capture_showcase: could not make the folder %s" % folder)
		quit(1)
		return
	var showcase: TitanShowcase = (load(SCENE) as PackedScene).instantiate() as TitanShowcase
	root.add_child(showcase)
	var titan: String = _arg("--titan", "")
	var old: String = _arg("--old", "")
	if (not titan.is_empty() or not old.is_empty()) and showcase.show_titan(titan if not titan.is_empty() else "diamondknite", old) != OK:
		push_error("capture_showcase: cannot show titan '%s' (%s)" % [titan, showcase.new_model().error_text])
		quit(1)
		return
	var captions: PackedStringArray = _arg("--captions", "").split("|")
	if captions.size() == 2:
		showcase.set_captions(captions[0], captions[1])
	if turntable.is_empty():
		showcase.turn_speed = 0.0
		showcase.set_angle(VIEWS[view])
		for i: int in SETTLE_FRAMES:
			await process_frame
		var move: String = _arg("--move", "")
		if not move.is_empty() and not _hold(showcase.new_model(), move, float(_arg("--at", "0.45"))):
			push_error("capture_showcase: the titan has no move '%s'" % move)
			quit(1)
			return
		await process_frame
		quit(0 if await _save(out) else 1)
		return
	showcase.turn_speed = 0.0
	for i: int in frames:
		showcase.set_angle(-360.0 * i / frames)
		await process_frame
		if not await _save(turntable.path_join("frame-%04d.png" % i)):
			quit(1)
			return
	quit(0)


## Freezes the titan at a moment of a move (for a still of the attack).
func _hold(titan: TitanModel, move: String, at: float) -> bool:
	return titan.hold(move, at)


func _save(path: String) -> bool:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("capture_showcase: could not save %s (%s)" % [path, error_string(err)])
		return false
	print("saved %s (%dx%d)" % [path, image.get_width(), image.get_height()])
	return true
