class_name HeroClothes
extends RefCounted
## Dresses the hero wherever he is drawn: the town (StoryScreen.dress_tamer), a fight (FightTamer) and the shop's mirror. A hat
## hangs on his head (HatFit), a hoodie or jacket goes over his shirt (TopFit); the colours of his shirt, trousers, shoes and backpack are numbers for his own shader
## (look_toon_hero.gdshader), so nothing is painted or loaded for them.
## What he wears is `outfit` (slot -> id, as Wardrobe.worn): the player's whose save is open. Party.open sets it.

const MASKS: Array[String] = ["res://assets/clothes/outfit/mask-a.png", "res://assets/clothes/outfit/mask-b.png"]
const TONES: String = "res://assets/clothes/outfit/tones.json"
## The pieces the masks tell apart, in their order (build_outfit_mask.py: NAMES).
const PARTS: Array[String] = ["shirt", "stripes", "trousers", "shoes", "bag", "straps", "roll"]

static var outfit: Dictionary[String, String] = {}
static var _tones: PackedFloat32Array = []


## Puts `clothes` on the hero whose model is under `look`. After LookToon.apply.
static func dress(look: Node, clothes: Dictionary[String, String] = outfit) -> void:
	TopFit.outfit(look, clothes.get("hat", ""), ClothesList.top(clothes.get("top", "")))
	dye(look, clothes)


## Only the colours: also for a copy of his looks (TitanFigure.in_full_light).
static func dye(look: Node, clothes: Dictionary[String, String] = outfit) -> void:
	for node: Node in look.find_children("*", "MeshInstance3D", true, false):
		var paint := (node as MeshInstance3D).get_surface_override_material(0) as ShaderMaterial if (node as MeshInstance3D).get_surface_override_material_count() > 0 else null
		if paint != null and paint.shader != null and paint.shader.resource_path == LookToon.HERO_SHADER:
			_set_dyes(paint, clothes)


static func _set_dyes(paint: ShaderMaterial, clothes: Dictionary[String, String]) -> void:
	var on := PackedFloat32Array()
	on.resize(8)
	var colours := PackedVector3Array()
	colours.resize(PARTS.size())
	for slot: String in ClothesList.DYES:
		var id: String = clothes.get(slot, "")
		if not ClothesList.has(id):
			continue
		var codes: Array = ClothesList.WARES[id][3]
		for i: int in codes.size():
			var part: int = PARTS.find(ClothesList.DYES[slot][i])
			var c: Color = Color(str(codes[i])).srgb_to_linear()
			on[part] = 1.0
			colours[part] = Vector3(c.r, c.g, c.b)
	paint.set_shader_parameter(&"mask_a", load(MASKS[0]))
	paint.set_shader_parameter(&"mask_b", load(MASKS[1]))
	paint.set_shader_parameter(&"tone", _tones_of())
	paint.set_shader_parameter(&"dye", colours)
	paint.set_shader_parameter(&"dyed_a", Vector4(on[0], on[1], on[2], on[3]))
	paint.set_shader_parameter(&"dyed_b", Vector4(on[4], on[5], on[6], 0.0))


static func _tones_of() -> PackedFloat32Array:
	if _tones.is_empty():
		var read: Variant = JSON.parse_string(FileAccess.get_file_as_string(TONES))
		for part: String in PARTS:
			_tones.append(maxf(float((read as Dictionary).get(part, 1.0)) if read is Dictionary else 1.0, 0.002))
	return _tones


## True when he has anything on that is not his own.
static func is_dressed_up() -> bool:
	return not outfit.is_empty()
