extends SceneTree
## Stills of the player's home models (assets/story/buildings/home/, built by
## scripts/story/blender/build_home.py) on a hidden screen. Not a test (the
## check does not run it). Each still is taken from the follow camera's angle (FollowCamera.OFFSET
## and LOOK_AT from the tamer's feet, its 50 degree view), in the style's light (LookLight) with the
## toon shader on the building and the tamer (LookToon), the tamer standing there for scale.
## From the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --script tests/story/capture_building_home.gd -- \
##     --view outside --out <file.png>
## Views: outside (the cottage, the tamer in front of its porch step), inside (the tamer's base,
## the tamer on the rug, inside the room).

const HOME: String = "res://assets/story/buildings/home/"
const TAMER_MODEL: String = "res://assets/story/tamer/tamer.glb"
const FRAMES: int = 40
## Where the tamer stands in each view (feet, from the model's origin) and which way it faces
## (degrees about y; 0 faces +z, towards the camera).
const SPOTS: Dictionary[String, Array] = {
	"outside": [Vector3(0.7, 0.0, 2.9), 20.0],
	"inside": [Vector3(-0.6, 0.0, 1.6), 200.0],
}
## The ground round the cottage and under the room (sRGB: the yard and the backdrop).
const GRASS: Color = Color("7cae26")
const BACKDROP: Color = Color("2a2233")


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out: String = _arg("--out", "")
	var view: String = _arg("--view", "outside")
	if out.is_empty() or not SPOTS.has(view):
		push_error("capture_building_home: give -- --view outside|inside --out <file.png>")
		quit(1)
		return
	var world := Node3D.new()
	root.add_child(world)
	LookLight.add_to(world)
	var building: Node3D = (load(HOME + view + ".glb") as PackedScene).instantiate() as Node3D
	world.add_child(building)
	LookToon.apply(building)
	world.add_child(_ground(view))
	var tamer: Node3D = (load(TAMER_MODEL) as PackedScene).instantiate() as Node3D
	world.add_child(tamer)
	LookToon.apply(tamer)
	var feet: Vector3 = SPOTS[view][0]
	tamer.position = feet
	tamer.rotation_degrees.y = SPOTS[view][1]
	var player: AnimationPlayer = tamer.find_child("AnimationPlayer", true, false) as AnimationPlayer
	if player != null and player.has_animation(&"idle"):
		player.play(&"idle")
	var cam := Camera3D.new()
	cam.fov = 50.0
	world.add_child(cam)
	cam.look_at_from_position(feet + FollowCamera.OFFSET, feet + FollowCamera.LOOK_AT)
	cam.make_current()
	for i: int in FRAMES:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	if err != OK:
		push_error("capture_building_home: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)


## A wide flat ground: grass round the cottage, a dark backdrop under the room.
func _ground(view: String) -> MeshInstance3D:
	var plane := PlaneMesh.new()
	plane.size = Vector2(80.0, 80.0)
	var paint := StandardMaterial3D.new()
	paint.albedo_color = GRASS if view == "outside" else BACKDROP
	paint.roughness = 1.0
	plane.material = paint
	var ground := MeshInstance3D.new()
	ground.mesh = plane
	# The room's floor slab reaches 0.29 m down; the backdrop sits under it.
	ground.position.y = 0.0 if view == "outside" else -0.32
	return ground
