extends SceneTree
## Looks at Galecrest's models on their own: lines up the GLBs named on the command line on a plain
## ground in daylight and saves one still from the game camera's angle (or straight on). A
## builder's tool; the game never runs it. From the repo root, on a hidden screen:
##   xvfb-run -a godot --path . --audio-driver Dummy --resolution 1920x1080 \
##     --script res://assets/story/places/galecrest/view_models.gd -- --out <file.png> [--front] [--night] a.glb b.glb ...

const MODELS: String = "res://assets/story/places/galecrest/models/"
const GAP: float = 1.5


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var out: String = ""
	var names: Array[String] = []
	var i: int = 0
	while i < args.size():
		if args[i] == "--out":
			out = args[i + 1]
			i += 1
		elif not args[i].begins_with("--"):
			names.append(args[i])
		i += 1
	var night: bool = "--night" in args
	var world := Node3D.new()
	root.add_child(world)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color("1a1c33") if night else Color("9fd6f0")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color("3a3d6e") if night else Color("a9b8d8")
	env.environment.ambient_light_energy = 0.6 if night else 1.0
	env.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.environment.glow_enabled = night
	world.add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, -30, 0)
	sun.light_energy = 0.3 if night else 1.6
	sun.light_color = Color("7d86d8") if night else Color("fff4e0")
	sun.shadow_enabled = true
	world.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(200, 200)
	ground.mesh = plane
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color("9c5f45")
	ground.material_override = mat
	world.add_child(ground)
	var x: float = 0.0
	var widths: Array[float] = []
	var made: Array[Node3D] = []
	for n: String in names:
		var path: String = n if n.begins_with("res://") else MODELS + n
		var scene: PackedScene = load(path) as PackedScene
		if scene == null:
			push_error("view_models: cannot load %s" % path)
			continue
		var node: Node3D = scene.instantiate() as Node3D
		world.add_child(node)
		var box := AABB()
		var first: bool = true
		for m: Node in node.find_children("*", "MeshInstance3D", true, false):
			var mi := m as MeshInstance3D
			var b: AABB = mi.transform * mi.get_aabb()
			box = b if first else box.merge(b)
			first = false
		widths.append(box.size.x)
		made.append(node)
		if night:
			for m: Node in node.find_children("*", "MeshInstance3D", true, false):
				var mesh: Mesh = (m as MeshInstance3D).mesh
				for s: int in mesh.get_surface_count():
					var sm := mesh.surface_get_material(s) as BaseMaterial3D
					if sm != null and sm.emission_enabled:
						sm.emission_energy_multiplier = 2.5
	var total: float = 0.0
	for w: float in widths:
		total += w + GAP
	x = -total / 2.0
	for k: int in made.size():
		made[k].position.x = x + widths[k] / 2.0
		x += widths[k] + GAP
	var cam := Camera3D.new()
	cam.fov = 50.0
	var span: float = maxf(total, 8.0)
	if "--front" in args:
		cam.position = Vector3(0, 3.0, span * 0.95)
		cam.look_at_from_position(cam.position, Vector3(0, 2.6, 0))
	else:
		cam.position = Vector3(0, span * 0.62, span * 0.42 + 2.0)
		cam.look_at_from_position(cam.position, Vector3(0, 1.5, 0))
	world.add_child(cam)
	cam.current = true
	for f: int in 12:
		await process_frame
	var img: Image = root.get_texture().get_image()
	img.save_png(out)
	print("view_models: saved %s" % out)
	quit(0)
