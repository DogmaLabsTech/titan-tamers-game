class_name DoorHint
extends Sprite3D
## Shows that a building can be gone into: a small arrow that floats before the top of its door, pointing down at the way in.
## It comes up as the tamer gets near and goes out as the door opens. HouseLife gives every door one, at the middle of the
## footprint's front edge; it draws nothing from further away. No words, so it needs no reading. (A sprite, not a mesh: what fades or opens a house's
## meshes leaves it alone, SeeThrough and ClearView.)

## How big it is and where it floats (m): over the head of a tamer at the door, a little out from the front edge.
const SIZE: float = 0.5
const AT: Vector3 = Vector3(0.0, 2.0, 0.6)
## All there from this near the door (m), gone from this far; and how fast it comes and goes (per second).
const NEAR: float = 7.0
const FAR: float = 10.0
const RATE: float = 6.0

## The plain sheet the shader draws on.
const PIXELS: int = 8

static var _sheet: Texture2D
static var _shader: Shader

var _look: ShaderMaterial
## How much of it shows now (0 to 1).
var shown: float = 0.0


func _ready() -> void:
	if _sheet == null:
		var plain: Image = Image.create_empty(PIXELS, PIXELS, false, Image.FORMAT_RGB8)
		plain.fill(Color.WHITE)
		_sheet = ImageTexture.create_from_image(plain)
		_shader = load("res://assets/story/shaders/door_hint.gdshader") as Shader
	texture = _sheet
	pixel_size = SIZE / PIXELS
	position += AT
	_look = ShaderMaterial.new()
	_look.shader = _shader
	material_override = _look
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visible = false


## For a tamer at `local` in the house's own space, the door `open` (0 to 1).
func show_to(local: Vector3, open: float, delta: float) -> void:
	var out: float = local.z - position.z + AT.z
	var away: float = Vector2(local.x - position.x, out).length() if local.is_finite() else INF
	var wanted: float = (1.0 - smoothstep(NEAR, FAR, away)) if open <= 0.0 and out > 0.0 else 0.0
	shown = move_toward(shown, wanted, RATE * delta)
	visible = shown > 0.0
	if visible:
		_look.set_shader_parameter(&"shown", shown)
