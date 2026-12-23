extends SceneBuilder
## Builds scenes/titans/showcase.tscn: the titan look test. A plain block-out stands on
## the left, the finished one (a TitanModel) on the right, each on a round stand, lit like a photo
## studio (a soft key light with shadows, a fill and a cool rim light). TitanShowcase turns them.
## Run: godot --headless --script scenes/titans/build_showcase.gd

const SCENE_PATH: String = "res://scenes/titans/showcase.tscn"
const OLD_MODEL: String = "res://assets/titans/compare/diamondknite-old.glb"
const TITAN_ID: String = "diamondknite"
## How far left and right of the middle the two stands are (metres).
const SPREAD: float = 1.25

const BACKDROP: Color = Color(0.13, 0.15, 0.22)
const STAND: Color = Color(0.34, 0.37, 0.45)
const LABEL: Color = Color(0.92, 0.94, 1.0)


func _initialize() -> void:
	var root := Node3D.new()
	root.name = "Showcase"
	root.set_script(load("res://scripts/titans/showcase.gd"))
	_add_environment(root)
	_add_lights(root)
	_add_stand(root, "OldPivot", -SPREAD, "Block-out")
	_add_stand(root, "NewPivot", SPREAD, "Finished")
	var old_model: Node3D = (load(OLD_MODEL) as PackedScene).instantiate() as Node3D
	old_model.name = "OldTitan"
	root.get_node("OldPivot").add_child(old_model)
	var titan := TitanModel.new()
	titan.name = "Titan"
	titan.titan_id = TITAN_ID
	root.get_node("NewPivot").add_child(titan)
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.fov = 30.0
	camera.position = Vector3(0, 1.35, 7.2)
	camera.rotation_degrees = Vector3(-5.0, 0, 0)
	camera.current = true
	root.add_child(camera)
	save_scene(root, SCENE_PATH)


func _add_environment(root: Node3D) -> void:
	var env_node := WorldEnvironment.new()
	env_node.name = "WorldEnvironment"
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = BACKDROP
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.62, 0.68, 0.85)
	env.ambient_light_energy = 0.4
	env.tonemap_mode = Environment.TONE_MAPPER_AGX
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_bloom = 0.05
	env.glow_hdr_threshold = 1.2
	env_node.environment = env
	root.add_child(env_node)


func _add_lights(root: Node3D) -> void:
	# name, direction (degrees x, y), colour, energy, shadow
	var lights: Array = [
		["KeyLight", Vector3(-38, -32, 0), Color(1.0, 0.96, 0.9), 1.6, true],
		["FillLight", Vector3(-15, 55, 0), Color(0.8, 0.86, 1.0), 0.45, false],
		["RimLight", Vector3(-30, 170, 0), Color(0.7, 0.85, 1.0), 1.4, false],
	]
	for spec: Array in lights:
		var light := DirectionalLight3D.new()
		light.name = spec[0]
		light.rotation_degrees = spec[1]
		light.light_color = spec[2]
		light.light_energy = spec[3]
		light.shadow_enabled = spec[4]
		if light.shadow_enabled:
			light.shadow_blur = 2.0
			light.light_angular_distance = 1.5
			light.directional_shadow_max_distance = 20.0
		root.add_child(light)


func _add_stand(root: Node3D, pivot_name: String, x: float, caption: String) -> void:
	var stand := MeshInstance3D.new()
	stand.name = pivot_name.replace("Pivot", "Stand")
	var disc := CylinderMesh.new()
	disc.top_radius = 0.95
	disc.bottom_radius = 1.0
	disc.height = 0.12
	disc.radial_segments = 64
	var mat := StandardMaterial3D.new()
	mat.albedo_color = STAND
	mat.roughness = 0.75
	disc.material = mat
	stand.mesh = disc
	stand.position = Vector3(x, -0.06, 0)
	root.add_child(stand)
	var pivot := Node3D.new()
	pivot.name = pivot_name
	pivot.position = Vector3(x, 0, 0)
	root.add_child(pivot)
	var label := Label3D.new()
	label.name = pivot_name.replace("Pivot", "Label")
	label.text = caption
	label.font_size = 64
	label.pixel_size = 0.003
	label.modulate = LABEL
	label.outline_size = 0
	label.position = Vector3(x, 0.02, 1.1)
	label.rotation_degrees = Vector3(-60, 0, 0)
	root.add_child(label)
