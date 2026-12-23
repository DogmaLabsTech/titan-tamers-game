extends SceneTree
## Stills and turntable frames of the look test (scenes/titans/look_test.tscn) on a hidden screen.
## Not a test (the check does not run it). From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/titans/capture_look_test.gd -- --out <file.png> [--view front|three-quarter|side|back]
##   ... -- --out <file.png> --titan-move attack [--at 0.47] [--tamer-move run [--tamer-at 0.3]]   (frozen mid-move)
##   ... -- --out <file.png> --close face|kid   (the camera close in front of the tamer: the face, or head to toe)
##   ... -- --turntable <folder, made if missing> [--seconds 12]   (one slow turn of the camera)
## --turntable saves one PNG a frame (frame-0000.png ...); make the video with
##   ffmpeg -framerate 30 -i <folder>/frame-%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 turntable.mp4
## Use --resolution 1366x1024 (and -screen 0 1366x1024x24) for the iPad's shape.

const VIEWS: Dictionary[String, float] = {"front": 0.0, "three-quarter": -35.0, "side": -90.0, "back": 180.0}
const SCENE: String = "res://scenes/titans/look_test.tscn"
## Frames to wait before a still, so idle is moving and the shadows have settled.
const SETTLE_FRAMES: int = 45
const VIDEO_FPS: int = 30
## Close-ups (--close): how far above the head bone the camera aims (m), how far away it stands (m),
## and its field of view (degrees).
const CLOSE: Dictionary[String, Array] = {"face": [0.07, 0.62, 30.0], "kid": [-0.55, 2.6, 34.0]}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var turntable: String = _arg("--turntable", "")
	var view: String = _arg("--view", "front")
	if (out.is_empty() == turntable.is_empty()) or not VIEWS.has(view):
		push_error("capture_look_test: give -- --out <file.png> [--view front|three-quarter|side|back] or -- --turntable <folder>")
		quit(1)
		return
	var frames: int = int(float(_arg("--seconds", "12")) * VIDEO_FPS)
	var folder: String = turntable if out.is_empty() else out.get_base_dir()
	if (not turntable.is_empty() and frames <= 0) or (not folder.is_empty() and DirAccess.make_dir_recursive_absolute(folder) != OK):
		push_error("capture_look_test: a turntable's --seconds must be above 0 and the folder %s must be makeable" % folder)
		quit(1)
		return
	var look: LookTest = (load(SCENE) as PackedScene).instantiate() as LookTest
	root.add_child(look)
	if turntable.is_empty():
		look.set_orbit(VIEWS[view])
		for i: int in SETTLE_FRAMES:
			await process_frame
		if not _hold_moves(look) or not _close_up(look, _arg("--close", "")):
			quit(1)
			return
		await process_frame
		quit(0 if await _save(out) else 1)
		return
	for i: int in frames:
		look.set_orbit(-360.0 * i / frames)
		await process_frame
		if not await _save(turntable.path_join("frame-%04d.png" % i)):
			quit(1)
			return
	quit(0)


## Freezes the titan and the tamer at a moment of a move when asked (--titan-move, --tamer-move).
func _hold_moves(look: LookTest) -> bool:
	var titan_move: String = _arg("--titan-move", "")
	if not titan_move.is_empty():
		if not look.titan().hold(titan_move, float(_arg("--at", "0.47"))):
			push_error("capture_look_test: the titan has no move '%s'" % titan_move)
			return false
	var tamer_move: String = _arg("--tamer-move", "")
	if not tamer_move.is_empty():
		if not look.play_tamer(StringName(tamer_move)):
			push_error("capture_look_test: the tamer has no move '%s'" % tamer_move)
			return false
		_freeze(look.tamer_player(), float(_arg("--tamer-at", "0.3")))
	return true


## Moves the camera close in front of the tamer (--close face: the head fills the view; --close kid:
## head to toe), a little to the sun's side, so the face shows its light and its shade.
func _close_up(look: LookTest, what: String) -> bool:
	if what.is_empty():
		return true
	if not CLOSE.has(what):
		push_error("capture_look_test: --close takes face or kid, not '%s'" % what)
		return false
	var tamer: Node3D = look.get_node("Tamer") as Node3D
	var skeleton: Skeleton3D = tamer.find_children("*", "Skeleton3D", true, false).front() as Skeleton3D
	var head: Vector3 = skeleton.global_transform * skeleton.get_bone_global_pose(skeleton.find_bone("head")).origin
	var shot: Array = CLOSE[what]
	var aim: Vector3 = head + Vector3(0.0, shot[0], 0.0)
	# The tamer's model faces -z; turn the camera's place a little towards the sun (its left).
	var front: Vector3 = (tamer.global_basis * Vector3(0.0, 0.0, -1.0)).rotated(Vector3.UP, deg_to_rad(-18.0))
	var camera: Camera3D = look.get_node("CameraPivot/Camera") as Camera3D
	camera.fov = shot[2]
	camera.global_position = aim + front.normalized() * shot[1] + Vector3(0.0, 0.03, 0.0)
	camera.look_at(aim)
	return true


func _freeze(player: AnimationPlayer, at: float) -> void:
	player.seek(at, true)
	player.speed_scale = 0.0


func _save(path: String) -> bool:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(path)
	if err != OK:
		push_error("capture_look_test: could not save %s (%s)" % [path, error_string(err)])
		return false
	print("saved %s (%dx%d)" % [path, image.get_width(), image.get_height()])
	return true
