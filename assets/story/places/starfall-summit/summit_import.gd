@tool
extends "res://scripts/story/piece_import.gd"
## Runs when Godot imports one of Starfall Summit's models (each .import file here names it; imports.sh
## sets it). It does all the town pieces' import does (scripts/story/piece_import.gd: vertex colours,
## the "Glow" windows and lanterns, "Beam", the "Glass"), then gives Starfall Summit's misty and cloudy models their own:
## - MISTY models (the fog drifts): their "Glass" is thin mist (MIST_ALPHA), seen from both sides.
## - SUNLIT models (the cloud sea): their "Palette" takes no ambient light, only the sun's and the moon's,
##   so the clouds are white under the high sun and sink into the dark at night (with the sky's ambient
##   they glow paler than the lit town). A back light (CLOUD_BACKLIGHT) lets the sun through their
##   shaded sides, so at dawn and dusk the lee of each cloud stays soft, not black.
## - SHADOWLESS models cast no shadow: the fog and the sparks (theirs is not worth its cost), what lies flat or
##   low on the ground (the ground details, the trail, the gardens' boardwalk, the meadow's plants) and the cloud sea (its mounds have
##   their shade painted under them). The boardwalk's thin railings lose their shadow with it: that is the price. Each shadow pass would draw all their triangles again: without them the
##   wild's worst view stays well inside the budget (docs/world-kit.md).
## The stars' cold glow needs nothing here: their Glow surfaces are star blue, and DayCycle glows each surface
## its own strong colour (DayCycle.glow_colour_of). tests/story/test_summit_town.gd checks each list.

## How much the fog drifts cover (their "Glass" material's alpha).
const MIST_ALPHA: float = 0.12
## The light the cloud sea lets through from a sun or moon behind it.
const CLOUD_BACKLIGHT: Color = Color(0.55, 0.55, 0.62)
const MISTY: Array[String] = ["fog-drift"]
const SHADOWLESS: Array[String] = ["fog-drift", "star-sparks", "town-ground", "wild-ground", "trail", "garden-loop",
		"meadow-town", "meadow-wild", "cloud-bank", "cloud-sea-south", "cloud-sea-side", "cloud-sea-wild", "cloud-sea-far"]
const SUNLIT: Array[String] = ["cloud-sea-south", "cloud-sea-side", "cloud-sea-wild", "cloud-sea-far"]


func _post_import(scene: Node) -> Object:
	super(scene)
	var name: String = get_source_file().get_file().get_basename()
	for found: Node in scene.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := found as MeshInstance3D
		if SHADOWLESS.has(name):
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for i: int in mesh_node.mesh.get_surface_count():
			var material: BaseMaterial3D = mesh_node.mesh.surface_get_material(i) as BaseMaterial3D
			if material == null:
				continue
			if SUNLIT.has(name) and not _named(material, GLOW_NAME):
				material.disable_ambient_light = true
				material.backlight_enabled = true
				material.backlight = CLOUD_BACKLIGHT
			elif MISTY.has(name) and material.resource_name == GLASS_NAME:
				material.albedo_color.a = MIST_ALPHA
				material.roughness = 1.0
	return scene
