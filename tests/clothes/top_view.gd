extends SceneTree
## Pictures of a top (scripts/clothes/blender/build_hoodie.py) on the hero, in the style's own light. Not a test (the check does not run it):
##   xvfb-run -a -s "-screen 0 1600x700x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1600x700 --fixed-fps 30 \
##     --script tests/clothes/top_view.gd -- --out <file.png> --rows "trail-hoodie:idle:0;none:run:0.3" [--from <folder>/] [--views body|top|sides|close|back|arms]
## One row for each top:move:share of the move, and :hat if he wears one too ("none": his own shirt). Hats come from the same folder (--hats <folder>/: another).

const VIEWS: Dictionary[String, Array] = {
	# degrees round (0: from the front), eye's height, height looked at, how much is seen (m)
	"body": [[0.0, 1.05, 0.84, 1.75], [35.0, 1.2, 0.84, 1.75], [90.0, 1.05, 0.84, 1.75], [200.0, 1.3, 0.84, 1.75]],
	"top": [[0.0, 1.10, 1.03, 0.80], [38.0, 1.18, 1.03, 0.80], [90.0, 1.08, 1.03, 0.80], [205.0, 1.20, 1.03, 0.80]],
	"sides": [[0.0, 1.10, 1.06, 0.95], [40.0, 1.18, 1.06, 0.95], [90.0, 1.08, 1.06, 0.95], [180.0, 1.20, 1.06, 0.95]],
	"arms": [[25.0, 1.12, 1.12, 0.45], [90.0, 1.10, 1.12, 0.45], [-90.0, 1.10, 1.12, 0.45], [205.0, 1.20, 1.12, 0.45]],
	"close": [[0.0, 1.12, 1.12, 0.42], [40.0, 1.25, 1.12, 0.42], [-40.0, 1.25, 1.12, 0.42]],
	"back": [[150.0, 1.12, 1.03, 0.80], [180.0, 1.3, 1.10, 0.60], [215.0, 1.32, 1.18, 0.45], [-90.0, 1.08, 1.03, 0.80]],
}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var views: Array = VIEWS[_arg("--views", "body")]
	var rows: PackedStringArray = _arg("--rows", "none:idle:0").split(";")
	var from: String = _arg("--from", TopFit.TOPS)
	var hats: String = _arg("--hats", _arg("--from", HatFit.HATS))
	var world := Node3D.new()
	root.add_child(world)
	LookLight.add_to(world)
	var env: Environment = (world.get_node("LookEnvironment") as WorldEnvironment).environment
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("5f8296")
	env.background_energy_multiplier = 0.55
	env.fog_enabled = false
	var kid := (load(FightTamer.MODEL) as PackedScene).instantiate() as Node3D
	world.add_child(kid)
	LookToon.apply(kid)
	var player := kid.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	var camera := Camera3D.new()
	camera.fov = 14.0
	world.add_child(camera)
	camera.current = true
	var size: Vector2i = root.size
	var sheet := Image.create(size.x, size.y * rows.size(), false, Image.FORMAT_RGB8)
	var wide: int = size.x / views.size()
	for r: int in rows.size():
		var row: PackedStringArray = rows[r].split(":")
		var t: int = Time.get_ticks_usec()
		TopFit.outfit(kid, row[3] if row.size() > 3 else "", "" if row[0] == "none" else row[0], hats, from)
		print("%s on in %.1f ms" % [":".join(row), (Time.get_ticks_usec() - t) / 1000.0])
		player.play(row[1])
		player.seek(player.current_animation_length * row[2].to_float(), true)
		player.pause()
		# The raised shoulders come in as in the game; the other shapes it drives by hand (TamerLife) can be tried with --shapes hem_front=1,breath=1
		TamerPose.new(kid.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D).shoulders()
		var body: MeshInstance3D = HatFit._body(kid)
		for given: String in _arg("--shapes", "").split(",", false):
			body.set_blend_shape_value(body.find_blend_shape_by_name(given.get_slice("=", 0)), given.get_slice("=", 1).to_float())
		var middle: Vector3 = _middle(kid)
		for v: int in views.size():
			var view: Array = views[v]
			var far: float = float(view[3]) * maxf(1.0, float(size.y) / wide) / (2.0 * tan(deg_to_rad(camera.fov / 2.0)))
			var a: float = deg_to_rad(float(view[0]))
			var look := Vector3(middle.x, float(view[2]) + middle.y, middle.z)
			camera.look_at_from_position(look + Vector3(sin(a) * far, (float(view[1]) - float(view[2])) * far, -cos(a) * far), look)
			for n: int in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			var shot: Image = root.get_texture().get_image()
			shot.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(shot, Rect2i((size.x - wide) / 2, 0, wide, size.y), Vector2i(v * wide, r * size.y))
	sheet.save_png(_arg("--out", "/tmp/top.png"))
	quit(0)


## How far the hero's chest has moved from where it is at rest.
func _middle(look: Node) -> Vector3:
	var body: MeshInstance3D = HatFit._body(look)
	var skeleton := body.get_node(body.skeleton) as Skeleton3D
	var chest: int = skeleton.find_bone("chest")
	return skeleton.global_transform * (skeleton.get_bone_global_pose(chest).origin - skeleton.get_bone_global_rest(chest).origin)
