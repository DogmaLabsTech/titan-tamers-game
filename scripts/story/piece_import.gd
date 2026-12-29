@tool
extends EditorScenePostImport
## Runs when Godot imports a town piece (assets/story/*.glb, set in each file's .import as
## import_script/path). The pieces carry their colours as vertex colours under one "Palette"
## material (scripts/story/blender/build_town_pieces.py); Godot's glTF import keeps the colours but
## does not use them as the base colour, so this turns that on. A house's window glass and lantern
## use the "Glow" material instead: the same colours, plus a soft warm light at its daytime strength
## (DAY_GLOW); DayCycle raises it from dusk to dawn, and gives each glow surface its own colour when
## that is strong and bright (DayCycle.glow_colour_of; GLOW_COLOUR stays for pale glass). This script reads no game class (it runs while
## Godot imports, maybe before it knows them): DayCycle keeps copies of GLOW_NAME and DAY_GLOW, and
## tests/story/test_day_cycle.gd checks they match.

## The light in the windows and the lantern, and how bright it is by day.
const GLOW_NAME: String = "Glow"
## Light shafts (DayCycle.BEAM_NAME): set up at import too, unseen (BEAM_ALPHA) until DayCycle sets
## them by the time of day (night only). A fight stage has no night, so they stay unseen there.
const BEAM_NAME: String = "Beam"
const BEAM_ALPHA: float = 0.0
const GLOW_COLOUR: Color = Color(1.0, 0.8, 0.45)
const DAY_GLOW: float = 0.35
## Hearthfield's Greenhouse panes (scripts/story/blender/hearth_kit.py): the same vertex colours,
## alpha-blended at this much cover. The town's one see-through material.
const GLASS_NAME: String = "Glass"
const GLASS_ALPHA: float = 0.42
## Dresses the props' "Palette" in the towns' painted sheet (its header says how).
const DRESS: GDScript = preload("res://scripts/story/trim_dress.gd")
const PALETTE_NAME: String = "Palette"


## True for a model whose own import paints it (house_import.gd): the props' sheet stays off it.
func has_own_paint() -> bool:
	return false


func _post_import(scene: Node) -> Object:
	var coloured: int = 0
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
			if material != null and mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
				coloured += 1
				material.vertex_color_use_as_albedo = true
				# Godot hands the glTF's (linear) vertex colours to the shader as sRGB; read as linear,
				# every piece looks washed out (seen with Godot 4.7.2 and
				# Blender 5.2; no test checks the rendered colour.)
				material.vertex_color_is_srgb = true
				if _named(material, GLOW_NAME):
					material.emission_enabled = true
					material.emission = GLOW_COLOUR
					material.emission_energy_multiplier = DAY_GLOW
				elif material.resource_name == GLASS_NAME:
					material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
					material.albedo_color.a = GLASS_ALPHA
					material.cull_mode = BaseMaterial3D.CULL_DISABLED
					material.roughness = 0.2
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i: int in mesh.get_surface_count():
			var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
			if material != null and _named(material, BEAM_NAME):
				_make_beam(material)
	if DRESS.wears(get_source_file()) and not has_own_paint():
		for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
			var shown := found as MeshInstance3D
			if shown.mesh != null:
				shown.mesh = DRESS.dressed(shown.mesh, PALETTE_NAME, DRESS.stands(get_source_file()), false, DRESS.rolls(get_source_file()), DRESS.grew(get_source_file()))
	if coloured == 0:
		push_error("piece_import: %s has no vertex-coloured surface, so it will draw white (re-export it with build_town_pieces.py)" % get_source_file())
	return scene


## True for a material named `name`, or `name` and a suffix (".001", "-pink", "_cyan"): DayCycle.is_glow
## and is_beam use the same rule (tests/story/test_fx_common.gd checks they agree).
static func _named(material: Material, name: String) -> bool:
	var own: String = material.resource_name
	return own == name or (own.begins_with(name) and own.substr(name.length(), 1) in [".", "-", "_"])


## A light shaft as DayCycle.make_beam makes it (the fight stage has no DayCycle): added, unlit,
## two-sided, no depth, its vertex colour, at BEAM_ALPHA.
static func _make_beam(material: BaseMaterial3D) -> void:
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	material.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	material.vertex_color_use_as_albedo = true
	material.emission_enabled = false
	material.albedo_color.a = BEAM_ALPHA
