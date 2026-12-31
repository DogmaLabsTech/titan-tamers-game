extends SceneTree
## Pictures of the clothing shop's inside (scripts/clothes/blender/build_shop_room.py) with the hero on its stand and a hat on
## every hat stand, as the shop's own camera sees it. Not a test (the check does not run it):
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1366x768 --fixed-fps 30 \
##     --script tests/clothes/room_view.gd -- --out <file.png> [--panel] [--bare] [--worn <hat>] [--wide]
##     [--eye x,y,z --look x,y,z --fov 34]
## --panel: a grey plate where the menu will be. --bare: no hats. --wide: a tall screen keeps the 16:9 picture's width.
## The light and the paint are the shop's own (ClothesStage).

const MODEL: String = "res://assets/clothes/shop-room.glb"
const HATS: Array[String] = ["ranger-felt", "trail-cap", "sun-straw", "cinderpup-hood", "starfall-hat", "pond-bucket", "sky-goggles", "snow-beanie"]
const EYE: Vector3 = Vector3(0.95, 1.45, 4.7)
const LOOK: Vector3 = Vector3(0.95, 1.02, 0.0)
const HIGH: float = 34.0
const GLASS: Vector2 = Vector2(1.0, 1.85)
## What the mirror's own picture leaves out: its glass.
const GLASS_LAYER: int = 1 << 9


func _initialize() -> void:
	_run.call_deferred()


## A real mirror picture on the glass at `place` (the model's node "Mirror"), as seen from `eye`.
static func mirror(parent: Node3D, place: Node3D, eye: Vector3, sharp: int = 640) -> void:
	var at: Transform3D = place.global_transform.orthonormalized()
	var seen: Vector3 = at.affine_inverse() * eye
	var view := SubViewport.new()
	view.name = "MirrorView"
	view.size = Vector2i(int(sharp * GLASS.x / GLASS.y), sharp)
	view.msaa_3d = Viewport.MSAA_4X
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	parent.add_child(view)
	var camera := Camera3D.new()
	view.add_child(camera)
	# The eye behind the glass, looking out through it: its near plane is the glass.
	camera.global_transform = at * Transform3D(Basis(Vector3.UP, PI), Vector3(seen.x, seen.y, -seen.z))
	camera.set_frustum(GLASS.y, Vector2(seen.x, -seen.y), seen.z, 30.0)
	camera.cull_mask = 0xFFFFF & ~GLASS_LAYER
	camera.current = true
	var glass := MeshInstance3D.new()
	glass.name = "MirrorGlass"
	var quad := QuadMesh.new()
	quad.size = GLASS
	glass.mesh = quad
	glass.layers = GLASS_LAYER
	glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.disable_receive_shadows = true
	m.albedo_texture = view.get_texture()
	m.albedo_color = Color(0.93, 0.97, 0.98)
	m.uv1_scale = Vector3(-1.0, 1.0, 1.0)
	m.uv1_offset = Vector3(1.0, 0.0, 0.0)
	glass.material_override = m
	parent.add_child(glass)
	glass.global_transform = at


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _spot(name: String, fallback: Vector3) -> Vector3:
	var v: PackedFloat64Array = _arg(name, "").split_floats(",")
	return Vector3(v[0], v[1], v[2]) if v.size() == 3 else fallback


func _run() -> void:
	var flags: PackedStringArray = OS.get_cmdline_user_args()
	root.msaa_3d = Viewport.MSAA_4X
	var world := Node3D.new()
	root.add_child(world)
	ClothesStage.light(world)
	var room := (load(MODEL) as PackedScene).instantiate() as Node3D
	world.add_child(room)
	ClothesStage.paint_room(room)
	var kid := (load(FightTamer.MODEL) as PackedScene).instantiate() as Node3D
	world.add_child(kid)
	LookToon.apply(kid)
	kid.position.y = 0.16
	kid.rotation.y = PI + 0.22
	var player := kid.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.play("idle")
	if not _arg("--worn", "").is_empty():
		HatFit.wear(kid, _arg("--worn", ""))
	if not flags.has("--bare"):
		for i: int in HATS.size():
			var stand := room.find_child("Hat%d" % (i + 1), true, false) as Node3D
			var hat := (load(HatFit.HATS + HATS[i] + ".glb") as PackedScene).instantiate() as Node3D
			world.add_child(hat)
			LookToon.apply(hat)
			var turn := Basis(Vector3.UP, PI)
			hat.global_transform = stand.global_transform.orthonormalized() * Transform3D(turn, turn * -Vector3(0.0, 1.50, 0.01))
	var eye: Vector3 = _spot("--eye", EYE)
	var camera := Camera3D.new()
	camera.fov = _arg("--fov", str(HIGH)).to_float()
	if flags.has("--wide"):
		camera.keep_aspect = Camera3D.KEEP_WIDTH
		camera.fov = rad_to_deg(2.0 * atan(tan(deg_to_rad(HIGH / 2.0)) * 16.0 / 9.0))
	world.add_child(camera)
	camera.look_at_from_position(eye, _spot("--look", LOOK))
	camera.current = true
	mirror(world, room.find_child("Mirror", true, false) as Node3D, eye)
	if flags.has("--panel"):
		var plate := ColorRect.new()
		plate.color = Color(0.55, 0.55, 0.57)
		var screen: Vector2 = root.get_visible_rect().size
		plate.size = Vector2(screen.x * 0.45, screen.y)
		plate.position.x = screen.x * 0.55
		root.add_child(plate)
	for n: int in 24:
		await process_frame
	await RenderingServer.frame_post_draw
	var shot: Image = root.get_texture().get_image()
	shot.save_png(_arg("--out", "/tmp/room/a.png"))
	print("draws %d, triangles %d" % [Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME), Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)])
	quit(0)
