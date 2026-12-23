class_name MenuScene
extends ColorRect
## The painted place a menu picture stands in (assets/game/menu/scene.gdshader over the paintings that
## scripts/game/paint_menu_art.py makes), dyed in its card's colour where the painting lets it. It follows its
## own size: the ground's edge stays where it is asked for, and nothing is stretched.

## Another place was painted.
signal painted

const SHADER: String = "res://assets/game/menu/scene.gdshader"
const PAINTING: String = "res://assets/game/menu/painted/scene_%s.webp"

## What is painted: a meadow under a summer sky, a sandy clearing under a wide sky, a gym's stage, or a table in a small room (maps, books, cards, tools).
enum Kind { MEADOW, SKY, STAGE, STUDY, LIBRARY, HOBBY, WORKSHOP }
const NAMES: Dictionary[Kind, String] = {
	Kind.MEADOW: "meadow", Kind.SKY: "sky", Kind.STAGE: "stage", Kind.STUDY: "study", Kind.LIBRARY: "library",
	Kind.HOBBY: "hobby", Kind.WORKSHOP: "workshop",
}

var kind: Kind = Kind.MEADOW


## hill: where the ground starts; feet: where the thing stands (0 top, 1 bottom). big: the large picture of a
## page, with flowers, beams of light and drifting dust. seed: which part of the painting is seen.
static func make(tint: Color, hill: float = 0.68, corner: float = 20.0, big: bool = false, seed: float = 0.0, feet: float = 0.88) -> MenuScene:
	var made := MenuScene.new()
	made.name = "Scene"
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	made.material = look
	made._set_look(&"hill", hill)
	made._set_look(&"feet", feet)
	made._set_look(&"radius", corner)
	made._set_look(&"big", 1.0 if big else 0.0)
	made._set_look(&"shift", fposmod(seed * 0.382, 1.0) - 0.5)
	made.tint(tint)
	made.paint(Kind.MEADOW)
	made.resized.connect(made._fit)
	return made


func _set_look(what: StringName, value: Variant) -> void:
	(material as ShaderMaterial).set_shader_parameter(what, value)


func tint(colour: Color) -> void:
	_set_look(&"tint", colour)


## Which painting, and its second colour (the flowers, the trim of the stage's step).
func paint(what: Kind, accent: Color = Color(1.0, 0.84, 0.42)) -> void:
	kind = what
	_set_look(&"painting", load(PAINTING % NAMES[kind]) as Texture2D)
	_set_look(&"step_on", kind == Kind.STAGE)
	_set_look(&"flowers", kind == Kind.MEADOW)
	_set_look(&"accent", accent)
	painted.emit()


## Washed out (none left, not won yet).
func grey(on: bool) -> void:
	_set_look(&"grey", 1.0 if on else 0.0)


func _fit() -> void:
	_set_look(&"size", size)
