class_name GroundPaint
extends RefCounted
## The four small painted pictures the outdoors is drawn with (scripts/story/paint/make_ground_paint.py): a
## field of grass tufts, trodden earth, a wall of leaves, and ripples and foam. A shader that includes grass_paint,
## earth_paint, leaf_paint or water_paint.gdshaderinc must be given its picture when its material is made: call the function here. Without it
## the paint is plain white (tests/story/test_ground_paint.gd checks every outdoor material has its own).

const GRASS: String = "res://assets/story/ground/grass_paint.png"
const EARTH: String = "res://assets/story/ground/earth_paint.png"
const LEAVES: String = "res://assets/story/ground/leaf_paint.png"
const WATER: String = "res://assets/story/ground/water_paint.png"
## The towns' paving (scripts/story/paint/make_paving_paint.py): six painted tiles in one array.
const PAVING: String = "res://assets/story/ground/paving_paint.png"
const MARK_SHADER: String = "res://assets/story/shaders/painted_mark.gdshader"
## What a painted mark can be made of, by its number in painted_mark.gdshader.
const KINDS: Array[String] = ["plain", "pavers", "walk", "stone", "boards", "gravel", "earth", "grass"]


## The grass, for a ground (grass_ground, wild_ground, place_ground, earth_path), and its bare earth.
static func grass(material: ShaderMaterial) -> void:
	material.set_shader_parameter(&"grass_paint", load(GRASS) as Texture2D)
	material.set_shader_parameter(&"earth_paint", load(EARTH) as Texture2D)


## The paving, for a ground with paths laid on it (grass_ground, place_ground): bricks, slabs, boards, gravel, stone.
static func paving(material: ShaderMaterial) -> void:
	material.set_shader_parameter(&"paving_paint", load(PAVING) as TextureLayered)


## A picture laid on the ground (PlaceKit.marks()) with its grain painted in: `mark` as place.gd has it, its "paint" one
## of KINDS, or the file that says what each spot of it is made of.
static func mark(mark: Dictionary) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(MARK_SHADER) as Shader
	grass(look)
	paving(look)
	look.set_shader_parameter(&"picture", load(str(mark["texture"])) as Texture2D)
	look.set_shader_parameter(&"colour", mark.get("colour", Color.WHITE))
	var paint: String = str(mark["paint"])
	if paint.begins_with("res://"):
		look.set_shader_parameter(&"kinds", load(paint) as Texture2D)
		look.set_shader_parameter(&"has_kinds", true)
	else:
		if not KINDS.has(paint):
			push_warning("GroundPaint: no ground called '%s'; the mark is drawn as painted" % paint)
		look.set_shader_parameter(&"kind", maxi(KINDS.find(paint), 0))
	# Under the lamp pools and glows (PlaceKit.marks()).
	look.render_priority = -1
	return look


## The leaves, for a hedge (hedge_leaves).
static func leaves(material: ShaderMaterial) -> void:
	material.set_shader_parameter(&"leaf_paint", load(LEAVES) as Texture2D)


## The ripples and foam, for a pond or a river (pond_water, river_water).
static func water(material: ShaderMaterial) -> void:
	material.set_shader_parameter(&"water_paint", load(WATER) as Texture2D)
