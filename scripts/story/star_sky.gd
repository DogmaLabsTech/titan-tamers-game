class_name StarSky
extends Node3D
## The open sky all round a garden of islands (its "cosmos" key: {"at", the dome's middle from the place's; "figure", the
## constellation's stars on the northern sky [x, y] in degrees, and "lines", pairs of them}): stars and coloured dust above
## and below, and a constellation that is faint until the garden's last star joins it (StarTrail): then its lines run from
## star to star and stay.

const SHADER: String = "res://assets/story/places/star-garden/star_sky.gdshader"
const FIGURE_SHADER: String = "res://assets/story/places/star-garden/constellation.gdshader"
const FAR: float = 210.0
const WAKE_TIME: float = 3.4
## How big the figure's stars are (m, on the dome), and how wide its lines.
const STAR_WIDE: float = 11.0
const LINE_WIDE: float = 1.8

## 0 faint, 1 awake.
var awake: float = 0.0
var _wakes: bool = false
var _figure: ShaderMaterial


static func make(area: PlaceArea, given: Dictionary) -> StarSky:
	var sky := StarSky.new()
	sky.name = "Cosmos"
	sky.position = area.at(given["at"])
	sky._build(given)
	return sky


func _build(given: Dictionary) -> void:
	var ball := SphereMesh.new()
	ball.radius = FAR
	ball.height = FAR * 2.0
	ball.radial_segments = 48
	ball.rings = 24
	ball.flip_faces = true
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.render_priority = -10
	ball.material = look
	var dome := MeshInstance3D.new()
	dome.name = "Dome"
	dome.mesh = ball
	dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dome.gi_mode = GeometryInstance3D.GI_MODE_DISABLED
	add_child(dome)
	_figure = ShaderMaterial.new()
	_figure.shader = load(FIGURE_SHADER) as Shader
	_figure.render_priority = -9
	var made := SurfaceTool.new()
	made.begin(Mesh.PRIMITIVE_TRIANGLES)
	var spots: Array[Vector3] = []
	for star: Vector2 in given["figure"]:
		spots.append(on_dome(star))
	for i: int in spots.size():
		_quad(made, spots[i] - _across(spots[i]) * STAR_WIDE / 2.0, spots[i] + _across(spots[i]) * STAR_WIDE / 2.0, STAR_WIDE, Color(1.0, float(i) / spots.size(), 0.0))
	var lines: Array = given["lines"]
	for i: int in lines.size():
		_quad(made, spots[lines[i][0]], spots[lines[i][1]], LINE_WIDE, Color(0.0, float(i) / lines.size(), 1.0 / lines.size()))
	var drawn := MeshInstance3D.new()
	drawn.name = "Figure"
	drawn.mesh = made.commit()
	drawn.material_override = _figure
	drawn.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(drawn)


## Where on the dome (from its middle) a star at `degrees` stands: x to the east of north, y up from the horizon.
static func on_dome(degrees: Vector2) -> Vector3:
	var side: float = deg_to_rad(degrees.x)
	var up: float = deg_to_rad(degrees.y)
	return Vector3(sin(side) * cos(up), sin(up), -cos(side) * cos(up)) * (FAR - 6.0)


static func _across(spot: Vector3) -> Vector3:
	return spot.cross(Vector3.UP).normalized()


## A flat piece from `a` to `b`, `wide` across, facing the dome's middle (UV.x along it, UV.y across).
func _quad(made: SurfaceTool, a: Vector3, b: Vector3, wide: float, colour: Color) -> void:
	var side: Vector3 = (b - a).cross((a + b) / 2.0).normalized() * wide / 2.0
	for corner: Array in [[a - side, 0.0, 0.0], [a + side, 0.0, 1.0], [b + side, 1.0, 1.0], [a - side, 0.0, 0.0], [b + side, 1.0, 1.0], [b - side, 1.0, 0.0]]:
		made.set_color(colour)
		made.set_uv(Vector2(corner[1], corner[2]))
		made.add_vertex(corner[0])


## The constellation lights, line by line, or stands there at once.
func wake(at_once: bool = false) -> void:
	_wakes = true
	if at_once:
		awake = 1.0
		_figure.set_shader_parameter(&"awake", awake)


func _process(delta: float) -> void:
	if _wakes and awake < 1.0:
		awake = move_toward(awake, 1.0, delta / WAKE_TIME)
		_figure.set_shader_parameter(&"awake", awake)
