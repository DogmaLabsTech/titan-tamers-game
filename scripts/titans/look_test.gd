class_name LookTest
extends Node3D
## The look test: the tamer and Diamondknite side by side on a patch of the
## style's ground and grass, under the style's light (LookLight), to judge the whole look in one small scene. Built by
## scenes/titans/build_look_test.gd; stills, the turntable video and the speed profile come from
## tests/titans/capture_look_test.gd and tests/titans/profile_look_test.gd.

## The ground (LookGround) is made and the grass and props planted at start, from this seed
## (LookGrass, LookProps), so every run shows the same field.
const GRASS_SEED: int = 1202
## Spots kept clear of grass, from each model's feet (its own space: the tamer's feet, the titan's
## feet and tail tip), so no blade pokes through a shoe or a claw.
const TAMER_FEET: Array[Vector3] = [Vector3(-0.1, 0.0, 0.0), Vector3(0.1, 0.0, 0.0)]
const TITAN_FEET: Array[Vector3] = [Vector3(-0.28, 0.0, 0.1), Vector3(0.28, 0.0, 0.1), Vector3(0.1, 0.0, -0.55)]

## Degrees a second the camera circles the two (0 holds it still), and where it is now.
@export var orbit_speed: float = 0.0
@export var orbit_angle: float = 0.0


func _ready() -> void:
	(get_node("Sun") as DirectionalLight3D).light_energy = LookLight.SUN_ENERGY * LookLight.sun_share()
	add_child(LookGround.make())
	add_child(LookGrass.plant(GRASS_SEED, clear_spots()))
	add_child(LookProps.place(GRASS_SEED, clear_spots()))
	LookToon.apply(get_node("Tamer"))
	LookToon.apply(titan())
	var tamer: AnimationPlayer = tamer_player()
	if tamer != null and tamer.has_animation(&"idle"):
		tamer.play(&"idle")
	_apply_orbit()


func _process(delta: float) -> void:
	if orbit_speed != 0.0:
		orbit_angle = fmod(orbit_angle + orbit_speed * delta, 360.0)
		_apply_orbit()


## Where on the ground the grass keeps away from.
func clear_spots() -> Array[Vector2]:
	var out: Array[Vector2] = []
	for pair: Array in [[get_node("Tamer") as Node3D, TAMER_FEET], [get_node("Titan") as Node3D, TITAN_FEET]]:
		var model: Node3D = pair[0]
		for foot: Vector3 in pair[1]:
			var at: Vector3 = model.transform * foot
			out.append(Vector2(at.x, at.z))
	return out


func tamer_player() -> AnimationPlayer:
	return get_node_or_null("Tamer/AnimationPlayer") as AnimationPlayer


func titan() -> TitanModel:
	return get_node("Titan") as TitanModel


## Plays one of the tamer's moves (its loops repeat; a one-shot holds its last pose).
func play_tamer(move: StringName) -> bool:
	var player: AnimationPlayer = tamer_player()
	if player == null or not player.has_animation(move):
		return false
	player.play(move)
	return true


## Turns the camera round the two to `degrees` (0 is the front view).
func set_orbit(degrees: float) -> void:
	orbit_angle = degrees
	_apply_orbit()


func _apply_orbit() -> void:
	var pivot: Node3D = get_node_or_null("CameraPivot") as Node3D
	if pivot != null:
		pivot.rotation_degrees.y = orbit_angle
