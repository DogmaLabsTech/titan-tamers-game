class_name DexGround
extends MeshInstance3D
## The dark, soft shadow under each foot of a titan on the Titan-dex's stage. A little camera under the ground looks up at
## the lowest part of it, and what it sees is the shadow (ground.gdshader). It moves with the feet and is gone while a titan jumps.

const PIXELS: int = 192
## How much of the titan's height counts as its feet.
const FOOT: float = 0.055
## The shadow is on a layer of its own, which its camera does not see.
const LAYER: int = 1 << 9
const SHADER: String = "res://assets/dex/ground.gdshader"

var _eye: Camera3D
var _slice: SubViewport


func _ready() -> void:
	name = "Ground"
	layers = LAYER
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_slice = SubViewport.new()
	_slice.name = "Slice"
	_slice.size = Vector2i(PIXELS, PIXELS)
	_slice.transparent_bg = true
	_slice.render_target_update_mode = SubViewport.UPDATE_WHEN_PARENT_VISIBLE
	add_child(_slice)
	_eye = Camera3D.new()
	_eye.projection = Camera3D.PROJECTION_ORTHOGONAL
	_eye.near = 0.01
	_eye.cull_mask &= ~LAYER
	_slice.add_child(_eye)
	mesh = PlaneMesh.new()
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter(&"slice", _slice.get_texture())
	material_override = look


## For a titan whose feet are at height `floor_at`, this tall, and that reaches `reach` from its middle as it turns.
func fit(floor_at: float, tall: float, reach: float) -> void:
	var wide: float = maxf(reach * 2.3, 0.01)
	(mesh as PlaneMesh).size = Vector2(wide, wide)
	position = Vector3(0.0, floor_at, 0.0)
	_eye.size = wide
	_eye.far = 0.5 + tall * FOOT
	# Looking straight up, the top of its picture towards the back of the stage.
	_eye.global_transform = Transform3D(Basis(Vector3.LEFT, Vector3.FORWARD, Vector3.DOWN), global_position - Vector3(0.0, 0.5, 0.0))


## The colour of the shade on this home's ground.
func tint(shade: Color) -> void:
	(material_override as ShaderMaterial).set_shader_parameter(&"shade", shade)
