class_name ClothesStage
extends Node3D
## The clothing shop's inside, as its screen shows it (ClothesShop): assets/clothes/shop-room.glb (built by
## scripts/clothes/blender/build_shop_room.py) with its light, a hat on every stand, the hero on the round stand in the middle, and
## a mirror that really shows him. wear() dresses him at once; look_at_shelf() brings the camera to what the shelf is about.

const MODEL: String = "res://assets/clothes/shop-room.glb"
## Which hat stands on which of the room's stands (Hat1 to Hat8): only low ones over the mirror, where the picture ends.
const ON_STANDS: Array[String] = ["ranger-felt", "trail-cap", "sun-straw", "cinderpup-hood", "starfall-hat", "pond-bucket", "sky-goggles", "snow-beanie"]
const STAND_TOP: float = 0.16
## How he stands to begin with (radians): a little towards the menu.
const TURN: float = PI + 0.22
## shelf -> [the camera's eye, the point it looks at, how he is turned].
const SHOTS: Dictionary[String, Array] = {
	"": [Vector3(0.95, 1.45, 4.7), Vector3(0.95, 1.02, 0.0), TURN],
	"hat": [Vector3(0.52, 1.72, 2.55), Vector3(0.52, 1.52, 0.0), TURN],
	"top": [Vector3(0.74, 1.35, 3.65), Vector3(0.74, 1.12, 0.0), TURN],
	"shirt": [Vector3(0.74, 1.35, 3.65), Vector3(0.74, 1.12, 0.0), TURN],
	"trousers": [Vector3(0.80, 1.20, 3.9), Vector3(0.80, 0.93, 0.0), TURN],
	"shoes": [Vector3(0.38, 0.78, 2.0), Vector3(0.38, 0.40, 0.0), TURN + 0.35],
	"pack": [Vector3(0.74, 1.45, 3.65), Vector3(0.74, 1.12, 0.0), TURN - 2.45],
}
## The picture's width in degrees: the same on every screen (at 16:9 it is 34 degrees high).
const WIDE: float = 57.0
const GLIDE: float = 0.55
## How fast the stick turns him (radians a second), and a finger (radians for the screen's whole width).
const STICK_TURN: float = 3.2
const DRAG_TURN: float = 5.0
const GLASS: Vector2 = Vector2(1.0, 1.85)
const GLASS_PIXELS: int = 640
## What the mirror's own picture leaves out: its glass.
const GLASS_LAYER: int = 1 << 9
const IDLE: StringName = &"idle"
## The longest a move of his goes on (s): some would never end.
const ACT_TIME: float = 2.0

var camera: Camera3D
var room: Node3D
var hero: Node3D
var player: AnimationPlayer
var shelf: String = ""
## What he has on here.
var wearing: Dictionary[String, String] = {}
var _mirror: SubViewport
var _mirror_eye: Camera3D
var _glass: Transform3D
var _eye: Vector3 = SHOTS[""][0]
var _look: Vector3 = SHOTS[""][1]
var _shot: Tween
var _turned: Tween
var _acts_on: float = 0.0
var _face: TamerFace
var _pose: TamerPose
var _life: TamerLife
var _hair: TamerHair


static func make() -> ClothesStage:
	var stage := ClothesStage.new()
	stage.name = "Stage"
	return stage


func _ready() -> void:
	light(self)
	room = (load(MODEL) as PackedScene).instantiate() as Node3D
	room.name = "Room"
	add_child(room)
	paint_room(room)
	_stand_hats()
	_bring_hero()
	camera = Camera3D.new()
	camera.name = "Camera"
	camera.keep_aspect = Camera3D.KEEP_WIDTH
	camera.fov = WIDE
	camera.near = 0.1
	camera.far = 30.0
	add_child(camera)
	camera.current = true
	_hang_mirror()
	_place_camera()


## A soft warm light from the front left that throws the shadows, a small cool one from behind for the outlines, warm lamps by the
## hero's shoulder, over the cutting table and in the left corner.
static func light(parent: Node3D) -> void:
	var world := WorldEnvironment.new()
	world.name = "Air"
	var env := Environment.new()
	LookLight.grade(env)
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.10, 0.06, 0.05)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.90, 0.85, 0.88)
	env.ambient_light_energy = 0.54
	env.fog_enabled = false
	env.glow_intensity = 0.7
	env.glow_bloom = 0.02
	env.glow_hdr_threshold = 1.0
	world.environment = env
	parent.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-42.0, -34.0, 0.0)
	sun.light_color = Color(1.0, 0.90, 0.76)
	sun.light_energy = 1.35 * LookLight.sun_share()
	sun.light_angular_distance = 2.0
	sun.shadow_enabled = true
	sun.shadow_blur = 2.6
	sun.shadow_opacity = 0.75
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	sun.directional_shadow_max_distance = 13.0
	parent.add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.name = "RimLight"
	rim.rotation_degrees = LookLight.RIM_ROTATION
	rim.light_color = Color(0.80, 0.88, 1.0)
	rim.light_energy = 0.5
	rim.light_specular = LookLight.RIM_SHINE
	parent.add_child(rim)
	for lamp: Array in [
		["ShoulderLamp", Vector3(0.42, 1.78, -2.12), Color(1.0, 0.66, 0.34), 2.2, 2.2],
		["TableLamp", Vector3(1.25, 2.5, -0.9), Color(1.0, 0.76, 0.48), 0.6, 3.0],
		["CornerLamp", Vector3(-2.3, 2.55, -1.55), Color(1.0, 0.70, 0.40), 1.0, 3.0],
	]:
		var glow := OmniLight3D.new()
		glow.name = lamp[0]
		glow.position = lamp[1]
		glow.light_color = lamp[2]
		glow.light_energy = lamp[3]
		glow.omni_range = lamp[4]
		glow.omni_attenuation = 1.3
		glow.light_specular = 0.3
		parent.add_child(glow)


## The model's materials as the game draws them (FusionLab.painted); the roof throws no shadow, or no sun would come in.
static func paint_room(of: Node3D) -> void:
	var made: Dictionary[String, StandardMaterial3D] = {}
	for node: Node in of.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh.name.begins_with("Ceiling"):
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for s: int in mesh.mesh.get_surface_count():
			var called: String = mesh.mesh.surface_get_material(s).resource_name
			if not made.has(called):
				made[called] = FusionLab.painted(called)
				if called == "GlowLamp":  # brighter than white: the picture's own glow comes from it
					made[called].albedo_color = Color(2.1, 1.25, 0.75)
			mesh.set_surface_override_material(s, made[called])


func _stand_hats() -> void:
	for i: int in ON_STANDS.size():
		var stand := room.find_child("Hat%d" % (i + 1), true, false) as Node3D
		var hat: Node3D = HatFit.show(ON_STANDS[i])
		if stand == null or hat == null:
			continue
		hat.name = "Shown_" + ON_STANDS[i]
		add_child(hat)
		TitanFigure.in_full_light(hat)
		var about := Basis(Vector3.UP, PI)
		hat.transform = stand.transform.orthonormalized() * Transform3D(about, about * -HatFit.MIDDLE)


func _bring_hero() -> void:
	hero = (load(FightTamer.MODEL) as PackedScene).instantiate() as Node3D
	hero.name = "Hero"
	add_child(hero)
	hero.position.y = STAND_TOP
	hero.rotation.y = TURN
	LookToon.apply(hero)
	var skeleton := hero.find_child("Skeleton3D", true, false) as Skeleton3D
	Tamer.soften(skeleton)
	# In the shop's own light: the hour in the town (DayCycle) is written on the looks he shares with himself out there.
	TitanFigure.in_full_light(hero)
	player = hero.find_children("*", "AnimationPlayer", true, false)[0] as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	player.deterministic = true
	_pose = TamerPose.new(skeleton)
	_face = TamerFace.new(skeleton)
	_life = TamerLife.new(skeleton)
	_hair = TamerHair.new(skeleton)
	player.play(IDLE)


## Puts `clothes` (slot -> id) on him.
func wear(clothes: Dictionary[String, String]) -> void:
	wearing = clothes.duplicate()
	HeroClothes.dress(hero, wearing)
	var hat: Node = hero.find_child(HatFit.NODE, true, false)
	if hat != null:
		TitanFigure.in_full_light(hat)
	TopFit.in_full_light(hero)


## Every hat, hoodie and jacket has been on him once, so putting one on later takes no time (HatFit and TopFit keep what they worked out). Behind the
## router's veil.
func get_ready_to_show() -> void:
	var on: Dictionary[String, String] = wearing.duplicate()
	for ware: String in ClothesList.on_shelf("hat") + ClothesList.on_shelf("top"):
		var tried: Dictionary[String, String] = {"top": on.get("top", "")}
		tried[ClothesList.slot(ware)] = ware
		wear(tried)
		await get_tree().process_frame
	wear(on)
	await get_tree().process_frame


func _process(delta: float) -> void:
	var stick: float = 0.0
	for pad: int in Input.get_connected_joypads():
		stick += Input.get_joy_axis(pad, JOY_AXIS_RIGHT_X)
	if absf(stick) > 0.25:
		turn_by(stick * STICK_TURN * delta)
	advance(minf(delta, 0.05))
	_place_camera()


func advance(step: float) -> void:
	player.advance(step)
	_pose.carry_over(step)
	if _acts_on > 0.0:
		_acts_on -= step
		if _acts_on <= 0.0:
			player.play(IDLE, 0.35)
	_pose.shoulders()
	_face.step(step)
	_pose.blink(step, _face.shut(), _face.holds_eyes())
	_life.step(step, 0.0, false, 0.0)
	_hair.step(step)


func turn_by(radians: float) -> void:
	if _turned != null:
		_turned.kill()
	hero.rotation.y = wrapf(hero.rotation.y + radians, 0.0, TAU)


## A move for a moment (glad, nodding), then he stands again.
func act(move: StringName) -> void:
	if player.has_animation(move):
		player.play(move, 0.12)
		_acts_on = minf(player.get_animation(move).length, ACT_TIME)


## The camera goes to where `slot` is seen best ("": all of him), and he turns for it.
func look_at_shelf(slot: String, at_once: bool = false) -> void:
	shelf = slot if SHOTS.has(slot) else ""
	var shot: Array = SHOTS[shelf]
	for tween: Tween in [_shot, _turned]:
		if tween != null:
			tween.kill()
	var to: float = hero.rotation.y + angle_difference(hero.rotation.y, float(shot[2]))
	if at_once or not is_inside_tree():
		_eye = shot[0]
		_look = shot[1]
		hero.rotation.y = to
		return
	_shot = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_shot.tween_property(self, "_eye", shot[0], GLIDE)
	_shot.tween_property(self, "_look", shot[1], GLIDE)
	_turned = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	_turned.tween_property(hero, "rotation:y", to, GLIDE * 1.2)


func _place_camera() -> void:
	camera.look_at_from_position(_eye, _look, Vector3.UP)
	# The mirror's eye: this one's place behind the glass, looking out through it; its near plane is the glass.
	var seen: Vector3 = _glass.affine_inverse() * _eye
	_mirror_eye.global_transform = global_transform * _glass * Transform3D(Basis(Vector3.UP, PI), Vector3(seen.x, seen.y, -seen.z))
	_mirror_eye.set_frustum(GLASS.y, Vector2(seen.x, -seen.y), seen.z, 30.0)


func _hang_mirror() -> void:
	_glass = (room.find_child("Mirror", true, false) as Node3D).transform.orthonormalized()
	_mirror = SubViewport.new()
	_mirror.name = "MirrorView"
	_mirror.size = Vector2i(int(GLASS_PIXELS * GLASS.x / GLASS.y), GLASS_PIXELS)
	_mirror.msaa_3d = Viewport.MSAA_2X
	_mirror.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE
	add_child(_mirror)
	_mirror_eye = Camera3D.new()
	_mirror_eye.cull_mask = 0xFFFFF & ~GLASS_LAYER
	_mirror.add_child(_mirror_eye)
	_mirror_eye.current = true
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
	m.albedo_texture = _mirror.get_texture()
	m.albedo_color = Color(0.93, 0.97, 0.98)
	m.uv1_scale = Vector3(-1.0, 1.0, 1.0)
	m.uv1_offset = Vector3(1.0, 0.0, 0.0)
	glass.material_override = m
	add_child(glass)
	glass.transform = _glass
