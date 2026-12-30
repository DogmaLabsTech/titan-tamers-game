extends SceneTree
## Stills of the Medical Center's models (assets/story/buildings/medical/) at the follow camera's
## angle (FollowCamera.OFFSET and LOOK_AT from the tamer's feet, the game's 50° view), under the
## style's light (LookLight) with the toon shading (LookToon) and the tamer for scale, on a hidden
## screen. Not a test (the check does not run it). From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --script tests/story/capture_building_medical.gd -- \
##     --out <file.png> --view outside|inside|outside-close|inside-close|outside-door
## outside: the dome on the style's land, the tamer on the path in front of the door.
## inside: the nursery ward in the dark, the tamer by the rug, the healer (in its rest pose) on the Npc spot and
## three titans on their beds (the TitanSpot nodes; the game fills them later).
## The -close views stand lower and to the side; outside-door looks
## at the doorway from just in front.

const FOLDER: String = "res://assets/story/buildings/medical/"
const TAMER_MODEL: String = "res://assets/story/tamer/tamer.glb"
## The game's view (scenes/story/build_story.gd sets the follow camera's field of view).
const FOV: float = 50.0
const SETTLE_FRAMES: int = 45
## Where the tamer stands (feet) and which way it faces (degrees about up; the model faces -z).
const TAMER: Dictionary[String, Array] = {
	"outside": [Vector3(0.3, 0.0, 4.3), 8.0],
	"inside": [Vector3(-0.9, 0.0, 0.6), 70.0],
}
## The titans shown on the beds (empty names leave a bed free), and their size there.
const BED_TITANS: Array[String] = ["bubbo", "blazehound", "", "drageen"]
const BED_TITAN_SCALE: float = 0.42


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var view: String = _arg("--view", "outside")
	if out.is_empty() or not view in ["outside", "inside", "outside-close", "inside-close", "outside-door"]:
		push_error("capture_building_medical: give -- --out <file.png> --view outside|inside|outside-close|inside-close|outside-door")
		quit(1)
		return
	var inside: bool = view.begins_with("inside")
	var world := Node3D.new()
	world.name = "World"
	root.add_child(world)
	LookLight.add_to(world)
	var building: Node3D = (load(FOLDER + ("inside.glb" if inside else "outside.glb")) as PackedScene).instantiate() as Node3D
	world.add_child(building)
	LookToon.apply(building)
	var spot: Array = TAMER["inside" if inside else "outside"]
	var feet: Vector3 = spot[0]
	var tamer: Node3D = (load(TAMER_MODEL) as PackedScene).instantiate() as Node3D
	tamer.position = feet
	tamer.rotation_degrees.y = spot[1]
	world.add_child(tamer)
	LookToon.apply(tamer)
	var player: AnimationPlayer = tamer.get_node_or_null("AnimationPlayer") as AnimationPlayer
	if player != null and player.has_animation(&"idle"):
		player.play(&"idle")
	if inside:
		_furnish(world, building)
	else:
		_land(world)
	var camera := Camera3D.new()
	camera.fov = FOV
	world.add_child(camera)
	var eye: Vector3 = feet + FollowCamera.OFFSET
	var aim: Vector3 = feet + FollowCamera.LOOK_AT
	if view == "outside-door":
		eye = Vector3(1.6, 1.8, 7.0)
		aim = Vector3(0.0, 1.4, 2.9)
		camera.fov = 30.0
	elif view.ends_with("-close"):
		eye = Vector3(6.5, 3.6, 12.5) if not inside else Vector3(3.0, 5.2, 8.8)
		aim = Vector3(-0.2, 2.0, 0.0) if not inside else Vector3(-0.3, 0.9, -0.9)
		camera.fov = 36.0
	camera.look_at_from_position(eye, aim)
	camera.current = true
	for i: int in SETTLE_FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture_building_medical: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)


## The style's land and grass round the outside, the grass kept off the building's footprint.
func _land(world: Node3D) -> void:
	world.add_child(LookGround.make())
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + "building.json"))
	var size: Array = info["footprint"]
	var clear: Array[Vector2] = []
	var x: float = -float(size[0]) / 2.0
	while x <= float(size[0]) / 2.0:
		var z: float = -float(size[2]) / 2.0
		while z <= float(size[2]) / 2.0 + 1.2:
			clear.append(Vector2(x, z))
			z += 0.4
		x += 0.4
	world.add_child(LookGrass.plant(7, clear))


## A dark floor round the room, the healer on the Npc spot and titans on the beds.
func _furnish(world: Node3D, building: Node3D) -> void:
	var void_floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(60.0, 60.0)
	var dark := StandardMaterial3D.new()
	dark.albedo_color = Color("2a2233")
	plane.material = dark
	void_floor.mesh = plane
	void_floor.position.y = -0.3
	world.add_child(void_floor)
	var healer: Node3D = (load(PeopleLooks.DIR + PeopleLooks.HEALER + ".glb") as PackedScene).instantiate() as Node3D
	healer.position = (building.find_child("Npc", true, false) as Node3D).position
	healer.rotation.y = PI
	world.add_child(healer)
	LookToon.apply(healer)
	for i: int in BED_TITANS.size():
		if BED_TITANS[i].is_empty():
			continue
		var titan := TitanModel.new()
		titan.titan_id = BED_TITANS[i]
		titan.position = (building.find_child("TitanSpot%d" % (i + 1), true, false) as Node3D).position
		titan.scale = Vector3.ONE * BED_TITAN_SCALE
		world.add_child(titan)
		LookToon.apply(titan)
