class_name DexHome
extends ColorRect
## The painted place a titan of some type lives in (a sunset valley, a bay, a glade, a moor after the rain, a hill of
## crystals), in a round-cornered window: the pause menu's scene shader over assets/dex/home_<type>.webp.

var type: String = ""


## hill: where the ground starts; feet: where the titan stands (0 top, 1 bottom). big: with beams of light and dust.
## place: which part of the painting is seen, so no two cards look alike.
static func make(hill: float = 0.64, feet: float = 0.88, corner: float = 16.0, big: bool = false, place: int = 0) -> DexHome:
	var made := DexHome.new()
	made.name = "Home"
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var look := ShaderMaterial.new()
	look.shader = load(MenuScene.SHADER) as Shader
	look.set_shader_parameter(&"hill", hill)
	look.set_shader_parameter(&"feet", feet)
	look.set_shader_parameter(&"radius", corner)
	look.set_shader_parameter(&"big", 1.0 if big else 0.0)
	look.set_shader_parameter(&"shift", fposmod(place * 0.382, 1.0) - 0.5 if not big else 0.0)
	DexLook.wear(made, look)
	return made


func show_type(of: String) -> void:
	type = of if ResourceLoader.exists(DexLook.HOME % of) else "nature"
	(material as ShaderMaterial).set_shader_parameter(&"painting", load(DexLook.HOME % type) as Texture2D)
