extends SceneTree
## Pictures of hats on the hero, from four sides, in the style's own light. Not a test (the check does not run it):
##   xvfb-run -a -s "-screen 0 1600x1000x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1600x1000 --fixed-fps 30 \
##     --script tests/clothes/hat_view.gd -- --out <file.png> --hats a,b [--from <folder>/] [--views head|body|close|all|one|under] [--move run --at 0.3]
## One row for each hat ("none": bare; "<hat>--<colour>": in another colour; "<hat>:<move>:<share of it>": in that pose). --from takes hats straight from the builder's HATS_OUT.

const VIEWS: Dictionary[String, Array] = {
	# degrees round (0: from the front), eye's height, height looked at, how much is seen (m)
	"head": [[0.0, 1.52, 1.49, 0.62], [38.0, 1.60, 1.49, 0.62], [90.0, 1.52, 1.49, 0.62], [205.0, 1.72, 1.49, 0.62]],
	"body": [[0.0, 1.2, 0.86, 1.95], [35.0, 1.3, 0.86, 1.95], [90.0, 1.2, 0.86, 1.95], [200.0, 1.7, 0.86, 1.95]],
	"close": [[0.0, 1.55, 1.56, 0.46], [40.0, 1.72, 1.56, 0.46]],
	"all": [[0.0, 1.54, 1.54, 0.58], [90.0, 1.54, 1.54, 0.58], [180.0, 1.60, 1.54, 0.58]],
	"one": [[24.0, 1.56, 1.52, 0.47]],
	"under": [[20.0, 1.25, 1.52, 0.55], [100.0, 1.25, 1.52, 0.55], [180.0, 1.35, 1.52, 0.55]],
}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var views: Array = VIEWS[_arg("--views", "head")]
	var hats: PackedStringArray = _arg("--hats", "none").split(",")
	var from: String = _arg("--from", HatFit.HATS)
	root.msaa_3d = Viewport.MSAA_4X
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
	player.play(_arg("--move", "idle"))
	player.seek(player.current_animation_length * _arg("--at", "0").to_float(), true)
	player.pause()
	(kid.find_child("Skeleton3D", true, false) as Skeleton3D).modifier_callback_mode_process = Skeleton3D.MODIFIER_CALLBACK_MODE_PROCESS_IDLE
	var camera := Camera3D.new()
	camera.fov = 14.0
	world.add_child(camera)
	camera.current = true
	var size: Vector2i = root.size
	var sheet := Image.create(size.x, size.y * hats.size(), false, Image.FORMAT_RGB8)
	var wide: int = size.x / views.size()
	for h: int in hats.size():
		var t: int = Time.get_ticks_usec()
		if hats[h].contains(":"):  # <hat>:<move>:<share of it>
			var how: PackedStringArray = hats[h].split(":")
			hats[h] = how[0]
			player.play(how[1])
			player.seek(player.current_animation_length * how[2].to_float(), true)
			player.pause()
		HatFit.wear(kid, "" if hats[h] == "none" else hats[h], from)
		print("%s on in %.1f ms" % [hats[h], (Time.get_ticks_usec() - t) / 1000.0])
		for v: int in views.size():
			var view: Array = views[v]
			var far: float = float(view[3]) * maxf(1.0, float(size.y) / wide) / (2.0 * tan(deg_to_rad(camera.fov / 2.0)))
			var a: float = deg_to_rad(float(view[0]))
			var look := Vector3(0.0, view[2], 0.0)
			# The hero stands still in the light; the eye goes round.
			camera.look_at_from_position(look + Vector3(sin(a) * far, (float(view[1]) - float(view[2])) * far / 1.0, -cos(a) * far), look)
			for n: int in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			var shot: Image = root.get_texture().get_image()
			shot.convert(Image.FORMAT_RGB8)
			sheet.blit_rect(shot, Rect2i((size.x - wide) / 2, 0, wide, size.y), Vector2i(v * wide, h * size.y))
	sheet.save_png(_arg("--out", "/tmp/hat.png"))
	quit(0)
