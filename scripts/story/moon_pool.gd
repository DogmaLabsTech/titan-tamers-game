class_name MoonPool
extends Node3D
## The full moon looking into a cave place through the hole in its side (the "moon" key: "face", where it hangs, and how
## "wide" it is; "at" and "radius", the pool its light falls on): the moon itself, its picture lying on the water, a pale
## shaft from the hole to the pool, and its light on the ground around.

const FACE: String = "res://assets/story/places/moonwater-cove/moon_face.gdshader"
const SHAFT: String = "res://assets/story/places/moonwater-cove/moon_shaft.gdshader"
const PALE: Color = Color(0.62, 0.8, 1.0)
## How far up its way to the moon the shaft is drawn (m), and how wide it is over the pool's own width.
const LONG: float = 17.0
const WIDE: float = 1.5


static func make(area: PlaceArea, given: Dictionary) -> MoonPool:
	var radius: float = given["radius"]
	var moon := MoonPool.new()
	moon.name = "Moon"
	moon.position = area.at(given["at"])
	moon.add_child(StarGate.pool_mesh("Mirror", _face(0.12), radius * 1.6, Vector3(0.0, 0.06, 0.0)))
	moon.add_child(StarGate.pool_mesh("Pool", StarGate.pool_material(PALE, 0.22), radius * 5.0, Vector3(0.0, 0.07, 0.0)))
	var spot: Vector3 = given["face"]
	var up: Vector3 = PlaceMaps.origin(area.id) + spot - moon.position
	var disc: MeshInstance3D = StarGate.pool_mesh("Face", _face(0.0), float(given["wide"]), up)
	disc.rotation.x = PI / 2.0
	moon.add_child(disc)
	var light := ShaderMaterial.new()
	light.shader = load(SHAFT) as Shader
	for turn: int in 2:
		var quad := QuadMesh.new()
		quad.size = Vector2(radius * 2.0 * WIDE, LONG)
		quad.center_offset = Vector3(0.0, LONG / 2.0, 0.0)
		quad.material = light
		var pane := MeshInstance3D.new()
		pane.name = "Shaft%d" % turn
		pane.mesh = quad
		pane.basis = Basis(Vector3.RIGHT, -atan2(-up.z, up.y)) * Basis(Vector3.UP, 0.0 if turn == 0 else PI / 2.5)
		pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		moon.add_child(pane)
	return moon


## The moon's face; `ripple`: how much water bends it.
static func _face(ripple: float) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(FACE) as Shader
	GroundPaint.water(look)
	look.set_shader_parameter(&"ripple", ripple)
	look.set_shader_parameter(&"strength", 1.0 if ripple == 0.0 else 0.32)
	return look
