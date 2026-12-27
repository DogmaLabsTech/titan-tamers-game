class_name FusionLab
extends Node3D
## The Fusion Lab's room, as its screen shows it (scripts/fusion/fusion.gd): assets/fusion/lab.glb (built by
## scripts/fusion/blender/build_lab.py), its lights, its camera, and the three places where titans stand: a glass pod on
## either side and the plate in front of the great ring. A titan the player does not have is there as a dark shape
## (lab_shape.gdshader). The show of a fusion (FusionShow) moves the lamps, the glass, the lever and the camera from here.

const MODEL: String = "res://assets/fusion/lab.glb"
const GLASS: String = "res://assets/fusion/lab_glass.gdshader"
const SHAPE: String = "res://assets/fusion/lab_shape.gdshader"
const WHIRL: String = "res://assets/fusion/lab_whirl.gdshader"
enum { LEFT, RIGHT, CORE }
## Where each one stands.
const SPOTS: Array[Vector3] = [Vector3(-3.15, 0.25, 0.25), Vector3(3.15, 0.25, 0.25), Vector3(0.0, 0.31, -0.5)]
## What fits there: how tall a titan may be and how far it may reach from the middle (m).
const ROOM: Array[Vector2] = [Vector2(1.95, 0.98), Vector2(1.95, 0.98), Vector2(2.1, 1.45)]
## A long titan stands on the plate a little sideways (radians), so all of it is seen.
const SIDEWAYS: float = -0.62
## The titans keep their real sizes against each other, but none is smaller than this (m).
const LEAST_TALL: float = 1.25
## The great ring's middle.
const RING_AT: Vector3 = Vector3(0.0, 1.72, -1.52)
## The camera at rest: it always sees the lab from pod to pod, whatever the screen's shape.
const EYE: Vector3 = Vector3(0.0, 2.35, 9.4)
const LOOK: Vector3 = Vector3(0.0, 1.30, 0.0)
const WIDE: float = 58.0
const SUN: float = 1.2
const AMBIENT: float = 0.75
const IDLE: Color = Color(0.45, 0.85, 1.0)

var camera: Camera3D
var room: Node3D
var lever: Node3D
## Who stands in the three places (null: nobody), and whether it is only a shape.
var figures: Array[TitanFigure] = [null, null, null]
var unknown: Array[bool] = [false, false, false]
## The paint kind (FxKit.PAINT) of the left and the right.
var kinds: Array[String] = ["water", "fire"]
var glass: Array[ShaderMaterial] = [null, null]
var lights: Array[OmniLight3D] = [null, null, null]
var _glows: Array[StandardMaterial3D] = [null, null, null]
var _shapes: Array[ShaderMaterial] = [null, null, null]
var _bubbles: Array[CPUParticles3D] = [null, null]
var clock: float = 0.0
## A show is on: it moves everything itself.
var busy: bool = false
var sun: DirectionalLight3D
var air: Environment
## The slow whirl of light in the great ring.
var whirl: ShaderMaterial


static func make() -> FusionLab:
	var lab := FusionLab.new()
	lab.name = "Lab"
	return lab


func _ready() -> void:
	room = (load(MODEL) as PackedScene).instantiate() as Node3D
	room.name = "Room"
	add_child(room)
	_paint_room()
	_light_room()
	camera = Camera3D.new()
	camera.name = "Camera"
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.fov = WIDE
	camera.near = 0.1
	camera.far = 40.0
	add_child(camera)
	rest_camera()
	camera.current = true
	for side: int in [LEFT, RIGHT]:
		var bits: CPUParticles3D = FxKit.puffs("light", {"cell": "bubble", "amount": 9, "life": 2.6, "size": 0.09, "reach": 0.5, "dir": Vector3.UP, "spread": 6.0,
			"speed": [0.5, 0.9], "once": false, "sizes": "hold", "look": {"gain": 0.8}})
		bits.name = "Bubbles%d" % side
		bits.position = SPOTS[side] + Vector3(0.0, 0.35, 0.0)
		add_child(bits)
		bits.emitting = true
		_bubbles[side] = bits


## build_lab.py's own materials as the game draws them: the paint is in the mesh's corners, and walls and faces of dials are
## seen from either side. (`metal` shines a little.) LabDoor's house uses them too.
static func painted(called: String) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.resource_name = called
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = false
	m.roughness = 0.85
	if called == "Metal":
		m.roughness = 0.34
		m.metallic_specular = 0.6
	elif called.begins_with("Glow"):
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	else:
		m.cull_mode = BaseMaterial3D.CULL_DISABLED
	return m


## The model's materials, by the names build_lab.py gives them.
func _paint_room() -> void:
	var made: Dictionary[String, StandardMaterial3D] = {}
	lever = room.find_child("Lever", true, false) as Node3D
	for node: Node in room.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for s: int in mesh.mesh.get_surface_count():
			var old := mesh.mesh.surface_get_material(s) as BaseMaterial3D
			var called: String = old.resource_name if old != null else ""
			if called == "Glass":
				mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				var side: int = LEFT if str(mesh.name).contains("Left") else RIGHT
				var clear := ShaderMaterial.new()
				clear.shader = load(GLASS) as Shader
				clear.render_priority = 2
				glass[side] = clear
				mesh.set_surface_override_material(s, clear)
			elif called in ["GlowLeft", "GlowRight", "GlowCore"]:
				mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				var glow := StandardMaterial3D.new()
				glow.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
				_glows[["GlowLeft", "GlowRight", "GlowCore"].find(called)] = glow
				mesh.set_surface_override_material(s, glow)
			else:
				if not made.has(called):
					made[called] = painted(called)
				mesh.set_surface_override_material(s, made[called])


func _light_room() -> void:
	var world := WorldEnvironment.new()
	world.name = "Air"
	var env := Environment.new()
	LookLight.grade(env)
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.035, 0.05, 0.12)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.56, 0.62, 0.86)
	env.ambient_light_energy = AMBIENT
	env.fog_enabled = false
	env.glow_intensity = 0.7
	world.environment = env
	air = env
	add_child(world)
	sun = DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-46.0, -28.0, 0.0)
	sun.light_color = LookLight.SUN_COLOUR
	sun.light_energy = SUN * LookLight.sun_share()
	sun.shadow_enabled = true
	sun.shadow_blur = 2.4
	sun.shadow_opacity = 0.7
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 22.0
	add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.name = "RimLight"
	rim.rotation_degrees = LookLight.RIM_ROTATION
	rim.light_color = LookLight.RIM_COLOUR
	rim.light_energy = 0.55
	rim.light_specular = LookLight.RIM_SHINE
	add_child(rim)
	whirl = ShaderMaterial.new()
	whirl.shader = load(WHIRL) as Shader
	var disc := QuadMesh.new()
	disc.size = Vector2.ONE * 2.94
	var gate: MeshInstance3D = FxKit.piece(disc, whirl)
	gate.name = "Whirl"
	gate.position = RING_AT
	add_child(gate)
	for i: int in 3:
		var lamp := OmniLight3D.new()
		lamp.name = "Glow%d" % i
		lamp.omni_range = 4.2 if i < CORE else 5.0
		lamp.omni_attenuation = 1.4
		lamp.position = SPOTS[i] + (Vector3(0.0, 1.9, 1.0) if i < CORE else Vector3(0.0, 1.6, 1.1))
		add_child(lamp)
		lights[i] = lamp


## Puts the camera where it looks at the whole lab from.
func rest_camera() -> void:
	camera.transform = Transform3D(Basis(), EYE).looking_at(LOOK, Vector3.UP)


## How much of the picture's foot the screen's own cards cover (a share of its height): the lab moves up by half of it.
func leave_room(share: float, aspect: float) -> void:
	# KEEP_WIDTH: half the picture's height, in the camera's own units, follows from its width.
	var half_high: float = tan(deg_to_rad(WIDE) / 2.0) / aspect
	camera.v_offset = -share * half_high * (EYE - LOOK).length()


## Shows `mix` in the lab: its two parents in the pods, itself on the plate. `there` says who is really there; the others are
## shapes of light.
func show_mix(titans: GameTitans, mix: GameTitans.Titan, there: Array[bool]) -> void:
	var parents: Array[GameTitans.Titan] = [titans.get_titan(mix.fused_from[0]), titans.get_titan(mix.fused_from[1])]
	kinds = [parents[0].type, parents[1].type]
	stand(LEFT, parents[0], not there[LEFT])
	stand(RIGHT, parents[1], not there[RIGHT])
	stand(CORE, mix, not there[CORE])
	pose_rest()


## Stands `species` in place `spot`, as itself or as a shape.
func stand(spot: int, species: GameTitans.Titan, as_shape: bool) -> TitanFigure:
	clear(spot)
	var figure: TitanFigure = TitanFigure.make(species, height_for(spot, species))
	figure.name = ["LeftTitan", "RightTitan", "MixTitan"][spot]
	# On their marks they look a little towards the middle; the mix looks at the player.
	figure.position = SPOTS[spot]
	figure.rotation.y = [0.42, -0.42, SIDEWAYS if figure.is_long() else 0.0][spot]
	add_child(figure)
	figure.stand_on_ground(false)
	# In the lab's own light: the hour in the town (DayCycle) is written on the looks it shares with the titans out there.
	TitanFigure.in_full_light(figure)
	figures[spot] = figure
	unknown[spot] = as_shape
	if as_shape:
		_as_shape(spot, figure)
	else:
		for node: Node in figure.find_children("*", "MeshInstance3D", true, false):
			if node != figure.contact:
				(node as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
	return figure


func clear(spot: int) -> void:
	if figures[spot] != null:
		remove_child(figures[spot])
		figures[spot].queue_free()
	figures[spot] = null
	unknown[spot] = false
	_shapes[spot] = null


## As tall as it is next to the others (BattleScreen.tall_of), but never out of its glass.
func height_for(spot: int, species: GameTitans.Titan) -> float:
	var tall: float = maxf(BattleScreen.tall_of(species), LEAST_TALL)
	var trial: TitanFigure = TitanFigure.make(species, tall)
	var reach: float = trial.reach()
	trial.free()
	return minf(minf(tall, ROOM[spot].x), tall * ROOM[spot].y / maxf(reach, 0.01))


func _as_shape(spot: int, figure: TitanFigure) -> void:
	var m := ShaderMaterial.new()
	m.shader = load(SHAPE) as Shader
	var two: Array[Color] = [colour_of(LEFT), colour_of(RIGHT)]
	m.set_shader_parameter(&"left", two[LEFT] if spot != RIGHT else two[RIGHT])
	m.set_shader_parameter(&"right", two[RIGHT] if spot != LEFT else two[LEFT])
	m.set_shader_parameter(&"middle", SPOTS[spot].x)
	m.render_priority = 1
	_shapes[spot] = m
	for node: Node in figure.find_children("*", "MeshInstance3D", true, false):
		if node != figure.contact:
			(node as MeshInstance3D).material_override = m
	if figure.picture != null:
		figure.picture.modulate = Color(0.10, 0.16, 0.36, 0.8)
	if figure.contact != null:
		figure.contact.visible = false


func colour_of(side: int) -> Color:
	return FxKit.paint(kinds[side])[1]


## The light of place `spot`: its lamps in `colour`, `level` bright (1: as on a quiet day).
func glow(spot: int, colour: Color, level: float) -> void:
	if _glows[spot] != null:
		_glows[spot].albedo_color = Color(colour.r, colour.g, colour.b) * (0.75 + 0.75 * level)
	lights[spot].light_color = colour
	lights[spot].light_energy = 0.9 * level


## The light in a pod: how high it has risen (0 to 1).
func fill(side: int, level: float) -> void:
	glass[side].set_shader_parameter(&"fill", level)


## How much of place `spot`'s shape is to be seen (1: all of it).
func fade_shape(spot: int, share: float) -> void:
	if _shapes[spot] != null:
		_shapes[spot].set_shader_parameter(&"show", share)
		figures[spot].visible = share > 0.01


## How bright the room is (1: as on a quiet day).
func dim(share: float) -> void:
	sun.light_energy = SUN * LookLight.sun_share() * share
	air.ambient_light_energy = AMBIENT * lerpf(0.35, 1.0, share)


## The lab with nothing going on, `clock` seconds in.
func pose_rest() -> void:
	for side: int in [LEFT, RIGHT]:
		glass[side].set_shader_parameter(&"colour", colour_of(side))
		fill(side, 0.0)
		glow(side, colour_of(side).lerp(Color.WHITE, 0.15), 1.0 + 0.18 * sin(clock * 1.6 + side * PI))
	whirl.set_shader_parameter(&"left", colour_of(LEFT))
	whirl.set_shader_parameter(&"right", colour_of(RIGHT))
	whirl.set_shader_parameter(&"strength", 0.32)
	glow(CORE, IDLE.lerp(Color.WHITE, 0.3), 0.9 + 0.12 * sin(clock * 1.1))
	if lever != null:
		lever.rotation.x = -0.5


func _process(delta: float) -> void:
	clock += delta
	for m: ShaderMaterial in _shapes + glass + ([whirl] as Array[ShaderMaterial]):
		if m != null:
			m.set_shader_parameter(&"clock", clock)
	if busy:
		return
	pose_rest()
	# A shape turns slowly, so it can be guessed at from every side.
	for spot: int in 3:
		if unknown[spot] and figures[spot] != null and spot == CORE:
			figures[spot].rotation.y = (SIDEWAYS if figures[spot].is_long() else 0.0) + 0.4 * sin(clock * 0.7)
