extends SceneTree
## A card-beside-model sheet of one titan as the game draws it (the style light, LookLight,
## and the toon shading, LookToon), on a hidden screen. From the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1600x400x24" godot --path . --display-driver x11 --rendering-driver opengl3 --resolution 1600x400 \
##     --audio-driver Dummy --fixed-fps 30 --script tests/titans/capture_titan_sheet.gd -- --titan <id> \
##     --out <sheet.png> [--move attack --at 0.45] [--turn 42] [--frames <folder> --move <clip>]
## The sheet is one row of
## square tiles as tall as the window: the card, then the model from the front, three-quarter, side and
## back, the camera fitted to the model. --move holds the model at --at seconds of that move.
## --turn turns its head to its side (degrees), as a fight does (TitanGaze).
## --frames saves every frame of --move (one loop or one play) from the three-quarter view, as
## frame-0000.png ..., to make a moves video:
##   ffmpeg -framerate 30 -i <folder>/frame-%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 moves.mp4

const VIEWS: Array[float] = [0.0, -35.0, -90.0, 180.0]
const SETTLE_FRAMES: int = 20

var _titan: TitanModel
var _pivot: Node3D
var _camera: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var id: String = _arg("--titan", "")
	var out: String = _arg("--out", "")
	var frames: String = _arg("--frames", "")
	if id.is_empty() or (out.is_empty() and frames.is_empty()):
		push_error("capture_titan_sheet: give -- --titan <id> --out <sheet.png> (or --frames <folder> --move <clip>)")
		quit(1)
		return
	var stage := Node3D.new()
	root.add_child(stage)
	LookLight.add_to(stage)
	var ground := LookGround.make()
	stage.add_child(ground)
	_pivot = Node3D.new()
	stage.add_child(_pivot)
	_titan = TitanModel.new()
	_pivot.add_child(_titan)
	if _titan.load_titan(id) != OK:
		push_error("capture_titan_sheet: " + _titan.error_text)
		quit(1)
		return
	LookToon.apply(_titan)
	_pivot.position.y = LookGround.surface_height(Vector2.ZERO)
	_camera = Camera3D.new()
	_camera.fov = 30.0
	stage.add_child(_camera)
	_camera.make_current()
	for i: int in SETTLE_FRAMES:
		await process_frame
	var box: AABB = _bounds()
	var move: String = _arg("--move", "")
	if not frames.is_empty():
		quit(0 if await _film(frames, move, box) else 1)
		return
	if not move.is_empty() and not _titan.hold(move, float(_arg("--at", "0.45"))):
		push_error("capture_titan_sheet: %s has no move '%s'" % [id, move])
		quit(1)
		return
	if _degrees() != 0.0 and not await _turn_head(_degrees()):
		push_error("capture_titan_sheet: %s has no head to turn" % id)
		quit(1)
		return
	var size: int = root.get_visible_rect().size.y
	var tiles: Array[Image] = [_card(id, size)]
	for turn: float in VIEWS:
		_aim(turn, box)
		for i: int in 3:
			await process_frame
		await RenderingServer.frame_post_draw
		tiles.append(_square(root.get_texture().get_image(), size))
	var sheet := Image.create(size * tiles.size(), size, false, Image.FORMAT_RGB8)
	for i: int in tiles.size():
		sheet.blit_rect(tiles[i], Rect2i(0, 0, size, size), Vector2i(i * size, 0))
	DirAccess.make_dir_recursive_absolute(out.get_base_dir())
	var err: Error = sheet.save_png(out)
	print("saved %s" % out if err == OK else "capture_titan_sheet: could not save %s" % out)
	quit(0 if err == OK else 1)


func _degrees() -> float:
	return float(_arg("--turn", "0"))


## Turns its head `degrees` to its side and lets it get there.
func _turn_head(degrees: float) -> bool:
	var bones: Array[Node] = _titan.find_children("*", "Skeleton3D", true, false)
	if bones.is_empty():
		return false
	var gaze := TitanGaze.new()
	bones.front().add_child(gaze)
	if not gaze.find_bones():
		return false
	gaze.target = _titan.global_position + Basis(Vector3.UP, deg_to_rad(degrees)) * Vector3(0.0, 0.5, 60.0)
	for i: int in 60:
		await process_frame
	return true


## Every frame of a move from the three-quarter view (a loop once, a move once, then a little idle).
func _film(folder: String, move: String, box: AABB) -> bool:
	var player: AnimationPlayer = _titan.animation_player()
	if move.is_empty() or player == null or not player.has_animation(move):
		push_error("capture_titan_sheet: --frames needs a --move the titan has")
		return false
	DirAccess.make_dir_recursive_absolute(folder)
	if _degrees() != 0.0 and not await _turn_head(_degrees()):
		return false
	_aim(-35.0, box)
	var length: float = player.get_animation(move).length
	var count: int = int(ceil(length * 30.0)) + (0 if move in TitanModel.LOOPS else 15)
	if move in TitanModel.LOOPS:
		count *= 2
		player.play(move)
	else:
		_titan.play_once(move)
	for i: int in count:
		await process_frame
		await RenderingServer.frame_post_draw
		var path: String = folder.path_join("frame-%04d.png" % i)
		if root.get_texture().get_image().save_png(path) != OK:
			push_error("capture_titan_sheet: could not save %s" % path)
			return false
	print("saved %d frames in %s" % [count, folder])
	return true


## The camera looking at the model from `turn` degrees round it, a little above, the whole model in view.
func _aim(turn: float, box: AABB) -> void:
	var centre: Vector3 = box.get_center() + Vector3(0, _pivot.position.y, 0)
	var radius: float = box.size.length() * 0.5
	var distance: float = radius / sin(deg_to_rad(_camera.fov * 0.5)) * 1.02
	var dir := Vector3(sin(deg_to_rad(turn)), 0.28, cos(deg_to_rad(turn))).normalized()
	_camera.position = centre + dir * distance
	_camera.look_at(centre, Vector3.UP)


func _bounds() -> AABB:
	var box := AABB()
	var first: bool = true
	for found: Node in _titan.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		var part: AABB = (_titan.global_transform.affine_inverse() * mesh.global_transform) * mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box


## The middle square of a screenshot, scaled to size.
func _square(image: Image, size: int) -> Image:
	var w: int = image.get_width()
	var h: int = image.get_height()
	var side: int = mini(w, h)
	var cut: Image = image.get_region(Rect2i((w - side) / 2, (h - side) / 2, side, side))
	cut.convert(Image.FORMAT_RGB8)
	cut.resize(size, size, Image.INTERPOLATE_LANCZOS)
	return cut


func _card(id: String, size: int) -> Image:
	var path: String = "res://assets/cards/%s.png" % id
	var image := Image.new()
	if ResourceLoader.exists(path):
		image = (load(path) as Texture2D).get_image()
		image.decompress()
	else:
		image = Image.create(size, size, false, Image.FORMAT_RGB8)
	image.convert(Image.FORMAT_RGB8)
	image.resize(size, size, Image.INTERPOLATE_LANCZOS)
	return image
