extends SceneTree
## Takes the pictures on the shop's cards (assets/clothes/pictures/<id>.webp), see-through round the thing: every hat in every colour by
## itself, and the hero's hoodies, jackets, shirt, trousers, shoes and backpack in each of theirs, on him. Again after a hat or tamer.glb is built anew,
## then import:
##   xvfb-run -a -s "-screen 0 640x512x24" godot --path . --display-driver x11 --rendering-driver opengl3 --rendering-method gl_compatibility \
##     --audio-driver Dummy --resolution 640x512 --fixed-fps 30 --script scripts/clothes/take_ware_pictures.gd [-- <id> ...]

const OUT: String = "res://assets/clothes/pictures/%s.webp"
const KEPT: Vector2i = Vector2i(320, 256)
## shelf -> degrees round (0: from the front), height looked at, how high the eye is over that, metres seen.
const VIEWS: Dictionary[String, Array] = {
	"hat": [28.0, 1.60, 0.06, 0.62], "top": [20.0, 1.00, 0.06, 0.66], "shirt": [20.0, 1.03, 0.04, 0.60], "trousers": [24.0, 0.44, 0.02, 0.78],
	"shoes": [38.0, 0.09, 0.16, 0.36], "pack": [205.0, 1.06, 0.06, 0.50],
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var only: PackedStringArray = OS.get_cmdline_user_args()
	root.transparent_bg = true
	root.msaa_3d = Viewport.MSAA_4X
	var world := Node3D.new()
	root.add_child(world)
	LookLight.add_to(world)
	var env: Environment = (world.get_node("LookEnvironment") as WorldEnvironment).environment
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.glow_enabled = false
	env.fog_enabled = false
	var camera := Camera3D.new()
	camera.fov = 12.0
	world.add_child(camera)
	camera.current = true
	var kid := (load(FightTamer.MODEL) as PackedScene).instantiate() as Node3D
	world.add_child(kid)
	LookToon.apply(kid)
	var player := kid.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.play("idle")
	player.pause()
	for slot: String in ClothesList.SLOTS:
		var ids: Array[String] = []
		for id: String in ClothesList.on_shelf(slot):
			ids.append_array(ClothesList.colours(id))
		ids.append("own-" + slot)
		for id: String in ids:
			if not only.is_empty() and not only.has(id):
				continue
			var own: bool = id.begins_with("own-")
			var alone: Node3D = null
			kid.visible = slot != "hat" or own
			var on: Dictionary[String, String] = {}
			if slot == "hat" and not own:
				alone = HatFit.show(id)
				world.add_child(alone)
			elif not own:
				on[slot] = id
			HeroClothes.dress(kid, on)
			var view: Array = VIEWS[slot]
			var high: float = view[1]
			var seen: float = view[3]
			if slot == "hat":
				var box: AABB = _box(alone) if alone != null else AABB(Vector3(-0.2, 1.33, -0.2), Vector3(0.4, 0.36, 0.4))
				high = box.get_center().y
				seen = maxf(box.size.y, maxf(box.size.x, box.size.z) * KEPT.y / KEPT.x) * 1.08
			var far: float = seen / (2.0 * tan(deg_to_rad(camera.fov / 2.0)))
			var a: float = deg_to_rad(float(view[0]))
			var at := Vector3(0.0, high, 0.0)
			camera.look_at_from_position(at + Vector3(sin(a) * far, float(view[2]) * far, -cos(a) * far), at)
			for n: int in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			var shot: Image = root.get_texture().get_image()
			shot.convert(Image.FORMAT_RGBA8)
			shot.resize(KEPT.x, KEPT.y, Image.INTERPOLATE_LANCZOS)
			shot.adjust_bcs(1.14, 1.0, 1.05)
			shot.fix_alpha_edges()
			shot.save_webp(ProjectSettings.globalize_path(OUT % id), true, 0.9)
			if alone != null:
				world.remove_child(alone)
				alone.queue_free()
	quit(0)


func _box(of: Node3D) -> AABB:
	var out := AABB()
	for node: Node in of.find_children("*", "MeshInstance3D", true, false):
		var box: AABB = (node as MeshInstance3D).mesh.get_aabb()
		out = box if out.size == Vector3.ZERO else out.merge(box)
	return out
