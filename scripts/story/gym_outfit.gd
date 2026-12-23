class_name GymOutfit
extends RefCounted
## Clothes in colours of their own for the gyms' people. The people models (PeoplePaint) are simply dressed
## in them. A model without parts gets a second pass (assets/story/gym_outfit.gdshader) that paints the
## clothes anew and leaves skin, hair and eyes alone, where StoryFigure.tint_model washes the whole model.

const SHADER: String = "res://assets/story/gym_outfit.gdshader"
## The clothes end this far over the neck's joint and start this far under the hips' (m).
const NECK_OVER: float = 0.05
const HIPS_UNDER: float = 0.42

## One material per model paint and colours, kept for the run (as LookToon's: the headless renderer
## logs an error when a figure that was never drawn is freed with its materials).
static var _made: Dictionary[String, ShaderMaterial] = {}


## Dresses every mesh of `person` in `top` and `bottom` (shorts or skirt, and a cap), a people model in `more`
## too ({part: Color}). Returns how many.
static func wear(person: Node, top: Color, bottom: Color, more: Dictionary = {}) -> int:
	if not PeoplePaint.meshes_of(person).is_empty():
		return PeoplePaint.dress(person, PeoplePaint.worn(person).merged({"top": top, "bottom": bottom}.merged(more), true))
	var count: int = 0
	for found: Node in person.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		var own := mesh.mesh.surface_get_material(0) as BaseMaterial3D if mesh.mesh != null else null
		if own == null or own.albedo_texture == null or mesh.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		mesh.material_overlay = _cloth(own.albedo_texture, top, bottom, mesh.get_node_or_null(mesh.skeleton) as Skeleton3D)
		count += 1
	return count


## Takes them off again: the model in its own clothes.
static func take_off(person: Node) -> void:
	PeoplePaint.undress(person)
	for found: Node in person.find_children("*", "MeshInstance3D", true, false):
		(found as MeshInstance3D).material_overlay = null


static func _cloth(paint: Texture2D, top: Color, bottom: Color, bones: Skeleton3D) -> ShaderMaterial:
	var key: String = "%s %s %s" % [paint.get_rid().get_id(), top.to_html(), bottom.to_html()]
	if _made.has(key):
		return _made[key]
	var cloth := ShaderMaterial.new()
	cloth.shader = load(SHADER) as Shader
	cloth.resource_name = "GymOutfit"
	cloth.set_shader_parameter(&"paint", paint)
	cloth.set_shader_parameter(&"top_colour", top)
	cloth.set_shader_parameter(&"bottom_colour", bottom)
	var neck: int = bones.find_bone("neck") if bones != null else -1
	var hips: int = bones.find_bone("hips") if bones != null else -1
	if neck >= 0 and hips >= 0:
		cloth.set_shader_parameter(&"neck", bones.get_bone_global_rest(neck).origin.y + NECK_OVER)
		cloth.set_shader_parameter(&"knee", bones.get_bone_global_rest(hips).origin.y - HIPS_UNDER)
	_made[key] = cloth
	return cloth
