@tool
extends "res://scripts/story/piece_import.gd"
## Runs when Godot imports a building made with house_kit.py (set in its .import as import_script/path): what every town
## piece's import does (piece_import.gd), then its pictures:
## - "Palette": the painted trim sheet and its relief (house_paint.py), tinted by the vertex colours, and multiplied over it on
##   the second UV the building's own baked soft shade, <model>-light.png, and at night the light its windows and lanterns
##   throw on it, <model>-night.png (DayCycle.NIGHT_LIGHT). A building with neon (House.neon: its "Palette" has an emissive
##   colour) keeps that picture in full colour, the neon's own shine among it; every other one's is the lamplight's strength,
## - "Glow": the window sheet; at night what shines through it (DayCycle raises the strength and gives the colour),
## - "Leaves": the leaf cards, cut out, seen from both sides,
## - "Glass": see-through panes, as piece_import.gd makes them, with a little warm light in them at night.

const PAINT: String = "res://assets/story/buildings/paint/house-%s.png"
## Lifts the colours by about what the sheet and the soft shade take away.
const LIFT: Color = Color(1.2, 1.2, 1.2)
const RELIEF: float = 0.8
const LEAF_LIFT: Color = Color(1.35, 1.32, 1.22)
const LEAF_GLOW: float = 0.035
## The sun through a leaf.
const LEAF_BACK: Color = Color(0.3, 0.38, 0.16)
## The lamplight's colour on the walls, and the mark DayCycle knows it by (a copy of DayCycle.NIGHT_LIGHT: this script
## reads no game class).
const LAMPLIGHT: Color = Color(1.0, 0.74, 0.38)
const NIGHT_LIGHT: StringName = &"night_light"
## How much a painted pane shines by day (a copy of DayCycle.DAY_SHARE's name): hardly, the sky lies on the glass.
const DAY_SHARE: StringName = &"day_share"
const NIGHT_SHARE: StringName = &"night_share"
const PANE_BY_DAY: float = 0.07
## The warm light in see-through panes at night (a glasshouse).
const GLASS_LIGHT: Color = Color(0.62, 0.5, 0.07)
## How strong the night picture of a building with neon shines (house_kit.NEON_GAIN: its walls are baked darker by as much).
const NEON_GAIN: float = 1.8


func has_own_paint() -> bool:
	return true


func _post_import(scene: Node) -> Object:
	super(scene)
	var own: String = get_source_file().get_basename()
	var light: Texture2D = _picture(own + "-light.png")
	var night: Texture2D = _picture(own + "-night.png")
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
			if material == null:
				continue
			material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			match material.resource_name:
				"Palette":
					if not material.has_meta(NIGHT_LIGHT):    # the body and the door share it: painted once
						paint(material, light, night)
				GLOW_NAME:
					material.albedo_texture = _picture(PAINT % "window")
					material.emission_texture = _picture(PAINT % "window-light")
					material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
					material.set_meta(DAY_SHARE, PANE_BY_DAY)
				"Leaves":
					leaves(material)
				GLASS_NAME:
					# A glasshouse is lit from inside: at night its panes hold a little of that light.
					material.emission_enabled = true
					material.emission = GLASS_LIGHT
					material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
					material.emission_texture = _picture(PAINT % "window-light")
					material.emission_energy_multiplier = 0.0
					material.set_meta(NIGHT_LIGHT, true)
					material.set_meta(DAY_SHARE, 0.0)
	return scene


## The trim sheet on `material`, and over it on the second UV `light`, the soft shade, and `night`, the lamplight.
static func paint(material: BaseMaterial3D, light: Texture2D, night: Texture2D) -> void:
	material.albedo_texture = _picture(PAINT % "colour")
	material.albedo_color = LIFT
	material.normal_enabled = true
	material.normal_texture = _picture(PAINT % "normal")
	material.normal_scale = RELIEF
	material.metallic_specular = 0.25
	if light != null:
		material.detail_enabled = true
		material.detail_uv_layer = BaseMaterial3D.DETAIL_UV_2
		material.detail_blend_mode = BaseMaterial3D.BLEND_MODE_MUL
		material.detail_albedo = light
	if night != null:
		var neon: bool = material.emission_enabled
		material.emission = Color.WHITE if neon else LAMPLIGHT
		material.emission_enabled = true
		material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
		material.emission_texture = night
		material.emission_on_uv2 = true
		material.emission_energy_multiplier = 0.0
		material.set_meta(NIGHT_LIGHT, true)
		material.set_meta(DAY_SHARE, 0.0)
		if neon:
			material.set_meta(NIGHT_SHARE, NEON_GAIN)


static func leaves(material: BaseMaterial3D) -> void:
	material.albedo_texture = _picture(PAINT % "leaves")
	material.albedo_color = LEAF_LIFT
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
	material.alpha_scissor_threshold = 0.4
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.metallic_specular = 0.1
	# A little of their own colour in the shade, where only the blue sky would light them.
	material.emission_enabled = true
	material.emission_texture = material.albedo_texture
	material.emission_operator = BaseMaterial3D.EMISSION_OP_MULTIPLY
	material.emission = Color.WHITE
	material.emission_energy_multiplier = LEAF_GLOW
	material.set_meta(NIGHT_LIGHT, true)
	material.set_meta(DAY_SHARE, LEAF_GLOW)
	material.set_meta(NIGHT_SHARE, 0.0)
	material.backlight_enabled = true
	material.backlight = LEAF_BACK


static func _picture(path: String) -> Texture2D:
	var picture: Texture2D = load(path) as Texture2D if ResourceLoader.exists(path) else null
	if picture == null:
		push_error("house_import: %s is missing (house_paint.py paints the shared ones, a building's builder bakes its own)" % path)
	return picture
