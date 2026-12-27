class_name CrestsGlow
extends Node3D
## The ending's moment: the five crests shine together. Five glowing balls in the crests' colours
## (the gyms' types) rise round the tamer into a ring high above, each with its own light, then a
## soft white flash over the screen and they fade. Plain shapes and lights, no new art. Placed
## round the camera's target; says `finished` after SECONDS and frees itself. StoryLife shows it.

signal finished

## The crests, in gym order: their types' colours (GameTheme.TYPE_COLORS).
const TYPES: Array[String] = ["nature", "water", "fire", "storm", "cosmic"]
const SECONDS: float = 4.0
## The ring's radius and how high the crests rise (m).
const RING: float = 2.4
const RISE: float = 4.0
const BALL: float = 0.35
## The low camera stands close behind the tamer: a smaller, lower ring, so all five are in its picture.
const LOW_RING: float = 1.3
const LOW_RISE: float = 2.3
const LOW_BALL: float = 0.2
## When the flash starts and how long it takes (s).
const FLASH_AT: float = 2.6
const FLASH_TIME: float = 0.8

var balls: Array[MeshInstance3D] = []
var lights: Array[OmniLight3D] = []
var flash: ColorRect
var time: float = 0.0
var ring: float = RING
var rise: float = RISE
var size: float = BALL
var _done: bool = false


## Round the place `camera` follows (its target, else in front of it).
static func make(camera: FollowCamera) -> CrestsGlow:
	var glow := CrestsGlow.new()
	glow.name = "CrestsGlow"
	var middle: Vector3 = camera.global_position + -camera.global_transform.basis.z * 6.0
	if camera.target != null:
		middle = camera.target.global_position
	glow.position = middle
	if camera.rig != null:
		glow.ring = LOW_RING
		glow.rise = LOW_RISE
		glow.size = LOW_BALL
		camera.rig.look_level()
	glow._build()
	return glow


func _build() -> void:
	for i: int in TYPES.size():
		var colour: Color = GameTheme.TYPE_COLORS.get(TYPES[i], GameTheme.SUN)
		var ball := MeshInstance3D.new()
		ball.name = "Crest%d" % (i + 1)
		var shape := SphereMesh.new()
		shape.radius = size
		shape.height = size * 2.0
		ball.mesh = shape
		var shine := StandardMaterial3D.new()
		shine.albedo_color = colour
		shine.emission_enabled = true
		shine.emission = colour
		shine.emission_energy_multiplier = 3.0
		shine.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		ball.material_override = shine
		ball.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(ball)
		balls.append(ball)
		var light := OmniLight3D.new()
		light.light_color = colour
		light.omni_range = 5.0
		light.light_energy = 0.0
		ball.add_child(light)
		lights.append(light)
	var layer := CanvasLayer.new()
	layer.layer = 13
	add_child(layer)
	flash = ColorRect.new()
	flash.name = "Flash"
	flash.color = Color(1.0, 1.0, 1.0, 0.0)
	flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(flash)
	_pose()


## Where the crests stand at `time`: rising and turning into the ring, the flash in and out.
func _pose() -> void:
	var share: float = clampf(time / FLASH_AT, 0.0, 1.0)
	var eased: float = ease(share, -2.0)
	for i: int in balls.size():
		var angle: float = TAU * float(i) / float(balls.size()) + eased * PI
		var reach: float = lerpf(ring * 1.6, ring, eased)
		balls[i].position = Vector3(cos(angle) * reach, lerpf(0.4, rise, eased), sin(angle) * reach)
		lights[i].light_energy = 2.5 * eased
	var into: float = (time - FLASH_AT) / FLASH_TIME
	flash.color.a = clampf(1.0 - absf(into * 2.0 - 1.0), 0.0, 1.0) * 0.85 if into > 0.0 and into < 1.0 else 0.0


func _process(delta: float) -> void:
	time += delta
	_pose()
	if time >= SECONDS and not _done:
		_done = true
		finished.emit()
		queue_free()
