extends SceneTree
## Stills of the gym's models (assets/story/buildings/gym/, made by scripts/story/blender/build_gym.py)
## in the style's light (LookLight) with the toon shading (LookToon) and the tamer for scale, on a
## hidden screen. Not a test (the check does not run it). From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --script tests/story/capture_building_gym.gd -- \
##     --out <file.png> --view <view> [--frames <n>]
## Views: outside (the arena from the follow camera, the tamer at its door), inside (the leader's hall
## from the follow camera's angle, pulled in to fill the room: the tamer at the Counter spot, the
## leader at the Npc spot), outside-close and inside-close (lower, from the front right),
## door-open (the door swung open as HouseLife opens a house's, onto the dark hall).
## --frames: how many frames to let run before the shot (30 by default).

const FOLDER: String = "res://assets/story/buildings/gym/"
const TAMER: String = "res://assets/story/tamer/tamer.glb"
const FRAMES: int = 30
## The game's follow camera's field of view (scenes/story/story.tscn).
const FOV: float = 50.0
const GRASS: Color = Color("5f9a22")
const NIGHT_FLOOR: Color = Color("2a2233")


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var view: String = _arg("--view", "outside")
	if out.is_empty():
		push_error("capture_building_gym: give -- --out <file.png>")
		quit(1)
		return
	var world := Node3D.new()
	world.name = "World"
	root.add_child(world)
	LookLight.add_to(world)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "building.json"))
	var camera := Camera3D.new()
	camera.fov = FOV
	world.add_child(camera)
	match view:
		"outside", "outside-close", "door-open":
			_ground(world, GRASS)
			var arena: Node3D = _model(world, "outside.glb", Vector3.ZERO, 0.0)
			var door: Array = info["door"]
			var feet := Vector3(float(door[0]) + 0.6, 0.0, float(door[1]) + 0.9)
			_tamer(world, feet, 0.35)
			if view == "door-open":
				# As HouseLife opens a house's door: turned about its hinge into the dark hall.
				(arena.find_child("Door", true, false) as Node3D).rotation.y = deg_to_rad(HouseLife.OPEN_ANGLE)
				camera.look_at_from_position(feet + Vector3(1.5, 2.6, 4.5), feet + Vector3(-0.6, 1.2, -1.0))
			elif view == "outside":
				# The follow camera as it stands when the tamer is in the middle of the arena's front half,
				# so the whole building is in view (at the door the dome would be cut off at the top).
				camera.transform = FollowCamera.place_for(Vector3(float(door[0]), 0.0, 1.0))
			else:
				camera.look_at_from_position(Vector3(6.5, 3.6, 13.0), Vector3(-0.2, 2.2, 0.0))
		"inside", "inside-close":
			_ground(world, NIGHT_FLOOR)
			var hall: Node3D = _model(world, "inside.glb", Vector3.ZERO, 0.0)
			# The game shows the one mark of the gym's type (GymLife): here Hazel's.
			for type: String in GymLife.LOOKS:
				(hall.find_child(str(GymLife.LOOKS[type]["emblem"]), true, false) as Node3D).visible = type == "nature"
			var npc: Node3D = hall.find_child("Npc", true, false) as Node3D
			var leader: Node3D = (load(PeopleLooks.leader_path("hazel")) as PackedScene).instantiate() as Node3D
			leader.position = npc.global_position
			leader.rotation.y = PI
			world.add_child(leader)
			LookToon.apply(leader)
			var counter: Node3D = hall.find_child("Counter", true, false) as Node3D
			_tamer(world, counter.global_position, 0.0)
			if view == "inside":
				# The follow camera's angle (FollowCamera.OFFSET), pulled in so the room fills the view.
				var target := Vector3(0.0, 0.6, 0.35)
				camera.look_at_from_position(target + FollowCamera.OFFSET.normalized() * 13.4, target)
			else:
				camera.look_at_from_position(Vector3(2.6, 4.6, 8.4), Vector3(-0.3, 0.9, -0.8))
		_:
			push_error("capture_building_gym: unknown view %s" % view)
			quit(1)
			return
	camera.make_current()
	for i: int in int(_arg("--frames", str(FRAMES))):
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture_building_gym: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)


## A flat ground sheet of one colour, wide enough to fill the view.
func _ground(world: Node3D, colour: Color) -> void:
	var sheet := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(120.0, 120.0)
	sheet.mesh = plane
	var paint := StandardMaterial3D.new()
	paint.albedo_color = colour
	paint.roughness = 1.0
	sheet.material_override = paint
	sheet.position.y = -0.005
	world.add_child(sheet)


## Puts a model of the gym's folder at `at`, turned `turn` about up, toon-shaded like the people.
func _model(world: Node3D, file: String, at: Vector3, turn: float) -> Node3D:
	var model: Node3D = (load(FOLDER + file) as PackedScene).instantiate() as Node3D
	model.position = at
	model.rotation.y = turn
	world.add_child(model)
	LookToon.apply(model)
	return model


## The tamer standing at ease at `feet`, turned `turn` about up (0 faces north, into the view).
func _tamer(world: Node3D, feet: Vector3, turn: float) -> void:
	var tamer: Node3D = (load(TAMER) as PackedScene).instantiate() as Node3D
	tamer.position = feet
	tamer.rotation.y = turn
	world.add_child(tamer)
	LookToon.apply(tamer)
	var player: AnimationPlayer = tamer.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if player != null and player.has_animation(&"idle"):
		player.play(&"idle")
		player.seek(1.0, true)
