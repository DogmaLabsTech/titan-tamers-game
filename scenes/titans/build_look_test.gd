extends SceneBuilder
## Builds scenes/titans/look_test.tscn: the look test (LookTest, scripts/titans/look_test.gd). The
## tamer stands on the left and Diamondknite on the right, turned a little towards each other, on a
## patch of the style's land under the style's light (LookLight.add_to). The ground (LookGround) and
## the grass (LookGrass) are made when the scene starts. The camera hangs on a pivot that LookTest
## turns for the turntable.
## Run: godot --headless --script scenes/titans/build_look_test.gd

const SCENE_PATH: String = "res://scenes/titans/look_test.tscn"
const TAMER_MODEL: String = "res://assets/story/tamer/tamer.glb"
const TITAN_ID: String = "diamondknite"
## Where each stands and which way it faces (degrees about y; the tamer's model faces -z, a titan's +z).
const TAMER_AT: Vector3 = Vector3(-0.8, 0.0, 0.15)
const TAMER_TURN: float = 160.0
const TITAN_AT: Vector3 = Vector3(0.85, 0.0, 0.0)
const TITAN_TURN: float = -18.0
## The camera: from the front, a little above eye height, looking at the two's middle.
const CAMERA_AT: Vector3 = Vector3(0.0, 1.3, 5.4)
const CAMERA_LOOK: Vector3 = Vector3(0.0, 0.85, 0.0)
const CAMERA_FOV: float = 34.0


func _initialize() -> void:
	if LookLand.write_map():
		push_error("build_look_test: wrote %s; import it (godot --headless --path . --import), then build again" % LookLand.MAP)
		quit(1)
		return
	var root := Node3D.new()
	root.name = "LookTest"
	root.set_script(load("res://scripts/titans/look_test.gd"))
	LookLight.add_to(root)
	var tamer: Node3D = (load(TAMER_MODEL) as PackedScene).instantiate() as Node3D
	tamer.name = "Tamer"
	tamer.position = TAMER_AT
	tamer.rotation_degrees = Vector3(0.0, TAMER_TURN, 0.0)
	root.add_child(tamer)
	var titan := TitanModel.new()
	titan.name = "Titan"
	titan.titan_id = TITAN_ID
	titan.position = TITAN_AT
	titan.rotation_degrees = Vector3(0.0, TITAN_TURN, 0.0)
	root.add_child(titan)
	var pivot := Node3D.new()
	pivot.name = "CameraPivot"
	root.add_child(pivot)
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.fov = CAMERA_FOV
	camera.current = true
	camera.transform = Transform3D(Basis.looking_at(CAMERA_LOOK - CAMERA_AT), CAMERA_AT)
	pivot.add_child(camera)
	save_scene(root, SCENE_PATH)

