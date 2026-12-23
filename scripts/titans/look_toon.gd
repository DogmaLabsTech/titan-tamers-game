class_name LookToon
extends RefCounted
## The style's character shading (docs/art-style.md, "Toon shading"): puts the toon shader
## (assets/titans/look/look_toon.gdshader) on every person and titan model, keeping each one's
## painted texture, normal map, vertex colours and glow. Two soft tones with a warm shade, a warm
## blush on the light-to-shade edge and a thin rim. The look test calls apply() on the tamer and the
## titan; Story Mode, the fights, the dex and the menu call it on their models the same way.
## Materials that are see-through (glass, a crystal) or two-sided keep their own material.

const SHADER: String = "res://assets/titans/look/look_toon.gdshader"
## Where the titans' models are; the style's own props and the block-outs lie in folders under it.
const TITANS: String = "res://assets/titans/"
## The kit's painted eyes and flames (titan_kit.py: EYE_MATERIAL, EYE_STILL_MATERIAL, FLAME_MATERIAL), and
## the parts of the eyes built from separate layers.
const EYE: String = "M_EyePaint"
const EYE_STILL: String = "M_EyePaintStill"
const FLAME: String = "M_FlamePaint"
const EYE_PARTS: Array[String] = ["M_Eye", "M_Iris", "M_IrisRing", "M_BudIris", "M_Pupil", "M_Glint", "M_White",
	"M_EyeWhite", "M_EyeDark", "M_EyeBlack"]

static var _shader: Shader
## One toon material per model material, kept for the run and shared by every copy of that model.
## A copy's own toon materials would die with it, and the headless renderer (Dummy) logs
## `Parameter "material" is null` when a figure that was never drawn is freed with its materials.
static var _made: Dictionary[BaseMaterial3D, ShaderMaterial] = {}


## Swaps the toon shader onto every mesh surface under `root` (as a surface override, so the
## model's own resource stays as imported). Returns how many surfaces now use it.
static func apply(root: Node) -> int:
	if _shader == null:
		_shader = load(SHADER) as Shader
	var count: int = 0
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null:
			continue
		for s: int in mesh_node.mesh.get_surface_count():
			var old := mesh_node.get_active_material(s) as BaseMaterial3D
			if old == null or old.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED \
					or old.cull_mode != BaseMaterial3D.CULL_BACK:
				continue
			if not _made.has(old):
				_made[old] = toon_of(old)
			mesh_node.set_surface_override_material(s, _made[old])
			count += 1
	return count


## The toon material for a model's own material: its texture, colour, normal map, vertex colours,
## glow carried over, and a highlight for shiny parts.
static func toon_of(old: BaseMaterial3D) -> ShaderMaterial:
	if _shader == null:
		_shader = load(SHADER) as Shader
	var toon := ShaderMaterial.new()
	toon.shader = _shader
	toon.resource_name = "%s (toon)" % old.resource_name
	if old.albedo_texture != null:
		toon.set_shader_parameter(&"albedo_texture", old.albedo_texture)
	toon.set_shader_parameter(&"albedo_colour", old.albedo_color)
	toon.set_shader_parameter(&"use_vertex_colour", old.vertex_color_use_as_albedo)
	toon.set_shader_parameter(&"vertex_colour_srgb", old.vertex_color_is_srgb)
	toon.set_shader_parameter(&"uv_scale", old.uv1_scale)
	if old.uv1_triplanar or old.uv2_triplanar:
		var which: String = old.resource_name
		if which.is_empty():
			which = old.resource_path if not old.resource_path.is_empty() else str(old)
		var sets: String = "+".join(PackedStringArray(
			(["UV1"] if old.uv1_triplanar else []) + (["UV2"] if old.uv2_triplanar else [])))
		push_warning("LookToon: %s uses triplanar mapping (%s), which the toon shader does not do" % [which, sets])
	toon.set_shader_parameter(&"uv_offset", old.uv1_offset)
	if old.normal_enabled and old.normal_texture != null:
		toon.set_shader_parameter(&"normal_texture", old.normal_texture)
		toon.set_shader_parameter(&"use_normal_map", true)
	if old.emission_enabled:
		if old.emission_texture != null:
			toon.set_shader_parameter(&"emission_texture", old.emission_texture)
		toon.set_shader_parameter(&"emission_colour", old.emission)
		toon.set_shader_parameter(&"emission_energy", old.emission_energy_multiplier)
	# Shiny parts (metal, gems, a blade) get a small crisp highlight; matte skin and cloth none.
	toon.set_shader_parameter(&"shine", clamp((0.5 - old.roughness) * 2.5, 0.0, 1.0) * (0.5 + 0.5 * old.metallic))
	if is_titans(old):
		titan_skin(toon, old)
	return toon


## True for a material of a titan's own model (assets/titans/<id>.glb).
static func is_titans(material: Material) -> bool:
	return material.resource_path.begins_with(TITANS) and not material.resource_path.trim_prefix(TITANS).get_slice("::", 0).contains("/")


## The titan's side of the shading (look_titan.gdshaderinc): a softer edge, a shade that keeps the form, more of
## the baked fur and scales, gloss on wet skin, eyes that shine and blink, flames that glow.
static func titan_skin(toon: ShaderMaterial, old: BaseMaterial3D) -> void:
	var name: String = old.resource_name
	toon.set_shader_parameter(&"titan", 1.0)
	toon.set_shader_parameter(&"band_soft", 0.16)
	toon.set_shader_parameter(&"band_at", 0.08)
	toon.set_shader_parameter(&"form", 0.34)
	toon.set_shader_parameter(&"edge_amount", 0.3)
	toon.set_shader_parameter(&"rim_amount", 0.8)
	toon.set_shader_parameter(&"normal_depth", 0.85)
	toon.set_shader_parameter(&"gloss", clampf((0.55 - old.roughness) * 2.5, 0.0, 1.0))
	if old.metallic < 0.5:
		toon.set_shader_parameter(&"shine", 0.0)  # wet skin has its gloss; the plain toon's broad spot is for metal
	if name in [EYE, EYE_STILL, FLAME] or name in EYE_PARTS:
		toon.set_shader_parameter(&"edge_amount", 0.0)  # no blush where there is no hard edge
	if name in [EYE, EYE_STILL] or name in EYE_PARTS:
		toon.set_shader_parameter(&"eye", 1.0)
		toon.set_shader_parameter(&"gloss", 0.0)  # its catch lights are painted: the sun's own spot would wash it out
	if name == EYE and old.vertex_color_use_as_albedo:  # painted by the kit: its UVs say how it closes
		toon.set_shader_parameter(&"blink", 1.0)
		toon.set_shader_parameter(&"blink_phase", float(old.resource_path.hash() % 390) / 100.0)
	if name == FLAME:
		toon.set_shader_parameter(&"flame", 1.0)
