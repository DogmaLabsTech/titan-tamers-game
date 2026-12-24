class_name LookLand
extends RefCounted
## The look test's land (docs/art-style.md, "Grass and ground"): its shape, where the bare earth is,
## and the light and dark patches of the field, all from one small tiling picture of soft noise
## (MAP). The land's height is worked out here once, at the start, for the ground's points
## (LookGround) and each grass clump's root (LookGrass), so the graphics card never does it per
## frame. The shaders read the same picture (land_noise_map) for their painting, and
## look_land.gdshaderinc repeats earth_reach and field_tint for them: test_look_test checks the
## shared numbers match.
## The picture is made from a fixed seed by make_image() and kept in the repo;
## scenes/titans/build_look_test.gd writes it when it is missing or differs (then run
## `godot --headless --path . --import` and the builder again), and test_look_test checks the two
## still match.
## p is a point on the ground (world x, z) in metres.

## Size (pixels) and how many noise features fit across it: one feature is one unit of noise
## space, so the picture tiles every FEATURES units.
const MAP: String = "res://assets/titans/look/land_noise.png"
const SIZE: int = 256
const FEATURES: float = 32.0
const SEED: int = 1202

## The bare earth: an oval patch under the two models, and a path from it off to the back left.
const PATCH_CENTRE: Vector2 = Vector2(0.0, 0.2)
const PATCH_HALF: Vector2 = Vector2(2.3, 1.45)
const PATH_HALF_WIDTH: float = 0.55
const PATH_FROM_Z: float = -0.6
## Flat within this many metres of the middle (where the models stand); gentle rolls out to
## ROLL_FULL metres; soft hills from HILLS_FROM to HILLS_FULL metres, up to HILLS_HEIGHT.
const FLAT_RADIUS: float = 3.2
const ROLL_FULL: float = 12.0
const ROLL_HEIGHT: float = 0.65
const HILLS_FROM: float = 55.0
const HILLS_FULL: float = 200.0
const HILLS_HEIGHT: float = 18.0
## How deep the path is worn into the land (m).
const PATH_SINK: float = 0.04

## The path's own way through the land, and a creek's (look_land.gdshaderinc says what each number is).
## The defaults are the look test's: a path winding off to the back left, no creek. `turn` is degrees;
## `kind` names what the path is made of (PATH_KINDS, look_ground.gdshader).
const PATH: Dictionary = {"turn": 0.0, "shift": -0.5, "slope": 0.22, "bend": 1.1, "wave": 0.16,
		"half": PATH_HALF_WIDTH, "through": false, "kind": "earth"}
const WATER: Dictionary = {"turn": 90.0, "shift": 7.0, "slope": 0.0, "bend": 0.8, "wave": 0.25, "half": 1.2}
const PATH_KINDS: Array[String] = ["earth", "asphalt", "slabs", "planks"]

## The land's shape now: {"path": PATH's keys, "water": WATER's keys, or {} for no creek}. A fight's
## stage sets its place's (set_shape) while it builds and puts the defaults back after.
static var _path: Dictionary = PATH
static var _water: Dictionary = {}

static var _pixels: PackedByteArray


## Shapes the land: `path` and `water` change what they name of PATH and WATER ({} for the default path
## and no creek). Everything planted and lifted after this follows it (LookGround, LookGrass, LookProps).
static func set_shape(path: Dictionary = {}, water: Dictionary = {}) -> void:
	_path = PATH.merged(path, true)
	_water = {} if water.is_empty() else WATER.merged(water, true)


## The land's shape as it is now (its path and creek), to tell one land from another (LandCache).
static func shape() -> Array:
	return [_path, _water]


## The noise picture as the shaders read it.
static func noise_map() -> Texture2D:
	return load(MAP) as Texture2D


## Gives `material` the noise picture (its shader includes look_land.gdshaderinc or is the sky).
static func paint(material: ShaderMaterial) -> ShaderMaterial:
	material.set_shader_parameter(&"land_noise_map", noise_map())
	return material


## Gives the ground's `material` the land's path and creek as they are now (set_shape).
static func paint_shape(material: ShaderMaterial) -> ShaderMaterial:
	material.set_shader_parameter(&"path_turn", _turn_of(_path))
	material.set_shader_parameter(&"path_line", _line_of(_path))
	material.set_shader_parameter(&"path_half", float(_path["half"]))
	material.set_shader_parameter(&"path_through", bool(_path["through"]))
	material.set_shader_parameter(&"path_kind", maxi(PATH_KINDS.find(str(_path["kind"])), 0))
	material.set_shader_parameter(&"water_half", 0.0 if _water.is_empty() else float(_water["half"]))
	if not _water.is_empty():
		material.set_shader_parameter(&"water_turn", _turn_of(_water))
		material.set_shader_parameter(&"water_line", _line_of(_water))
	return material


static func _turn_of(band: Dictionary) -> Vector2:
	return Vector2.from_angle(deg_to_rad(float(band["turn"])))


static func _line_of(band: Dictionary) -> Vector4:
	return Vector4(float(band["shift"]), float(band["slope"]), float(band["bend"]), float(band["wave"]))


## The picture MAP holds: soft simplex noise, tiling, one grey channel.
static func make_image() -> Image:
	var noise := FastNoiseLite.new()
	noise.seed = SEED
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.fractal_type = FastNoiseLite.FRACTAL_NONE
	noise.frequency = FEATURES / SIZE
	var image: Image = noise.get_seamless_image(SIZE, SIZE, false, false, 0.1, true)
	image.convert(Image.FORMAT_L8)
	return image


## Writes MAP from make_image() when it is missing or its pixels differ; true if it wrote it (the
## new picture needs importing before scenes can use it).
static func write_map() -> bool:
	var made: Image = make_image()
	var path: String = ProjectSettings.globalize_path(MAP)
	if FileAccess.file_exists(path):
		var kept: Image = Image.load_from_file(path)
		if kept != null:
			kept.convert(Image.FORMAT_L8)
			if kept.get_data() == made.get_data():
				return false
	made.save_png(path)
	return true


## Soft noise, 0 to 1, one feature per unit of p: the picture read the way the graphics card reads
## it (tiling, blended between its four nearest pixels).
static func noise(p: Vector2) -> float:
	if _pixels.is_empty():
		var image: Image = noise_map().get_image()
		image.decompress()
		image.clear_mipmaps()
		image.convert(Image.FORMAT_L8)
		_pixels = image.get_data()
	var at: Vector2 = p / FEATURES * SIZE - Vector2(0.5, 0.5)
	var x0: int = floori(at.x)
	var y0: int = floori(at.y)
	var fx: float = at.x - x0
	var fy: float = at.y - y0
	var a: float = _pixel(x0, y0)
	var b: float = _pixel(x0 + 1, y0)
	var c: float = _pixel(x0, y0 + 1)
	var d: float = _pixel(x0 + 1, y0 + 1)
	return lerpf(lerpf(a, b, fx), lerpf(c, d, fx), fy)


static func _pixel(x: int, y: int) -> float:
	return _pixels[posmod(y, SIZE) * SIZE + posmod(x, SIZE)] / 255.0


## Noise in layers, each turned and shifted, so the picture never shows its tiling (as land_soft in
## the shader).
static func soft(p: Vector2) -> float:
	var turn := Transform2D(Vector2(0.8, 0.6), Vector2(-0.6, 0.8), Vector2.ZERO)
	return noise(p) * 0.6 + noise(turn * (p * 2.03) + Vector2(5.2, 5.2)) * 0.3 \
		+ noise(turn * (turn * (p * 4.1)) + Vector2(1.3, 1.3)) * 0.1


## Metres from band `band`'s middle line to p, and how far along it p is (band_frame and band_across in
## the shader).
static func _across(p: Vector2, band: Dictionary) -> Vector2:
	var turn: Vector2 = _turn_of(band)
	var q := Vector2(turn.x * p.x - turn.y * p.y, turn.y * p.x + turn.x * p.y)
	var middle: float = float(band["shift"]) + float(band["slope"]) * q.y + float(band["bend"]) * sin(q.y * float(band["wave"]))
	return Vector2(absf(q.x - middle), q.y)


## Metres from the bare earth (the worn patch and the path); 0 or less is on it.
static func earth_reach(p: Vector2) -> float:
	var q: Vector2 = (p - PATCH_CENTRE) / PATCH_HALF
	var patch_edge: float = (q.length() - 1.0) * minf(PATCH_HALF.x, PATCH_HALF.y)
	var at: Vector2 = _across(p, _path)
	var path_edge: float = at.x - float(_path["half"])
	if not bool(_path["through"]):
		path_edge = maxf(path_edge, at.y - PATH_FROM_Z)
	return minf(patch_edge, path_edge)


## Metres from the creek's edge (0 or less is in it), INF without one.
static func water_reach(p: Vector2) -> float:
	return INF if _water.is_empty() else _across(p, _water).x - float(_water["half"])


## Metres from where nothing grows: the bare earth or the creek with its stony rim.
static func bare_reach(p: Vector2) -> float:
	return minf(earth_reach(p), water_reach(p) - 0.3)


## The land's height at p: flat where the models stand, gentle rolls round them, soft hills far
## off, and the path worn a little into it.
static func height(p: Vector2) -> float:
	var r: float = p.length()
	var near: float = smoothstep(FLAT_RADIUS, ROLL_FULL, r) * (noise(p * 0.11 + Vector2(3.7, 3.7)) - 0.35) * ROLL_HEIGHT
	var hills: float = smoothstep(HILLS_FROM, HILLS_FULL, r) * noise(p * 0.016 + Vector2(11.0, 11.0)) * HILLS_HEIGHT
	var worn: float = 1.0 - smoothstep(-0.2, 0.6, earth_reach(p))
	return near + hills - PATH_SINK * worn * smoothstep(FLAT_RADIUS, FLAT_RADIUS + 2.0, r)


## The land's normal at p, from its slope `e` metres either side.
static func normal(p: Vector2, e: float = 0.3) -> Vector3:
	var dx := Vector3(2.0 * e, height(p + Vector2(e, 0.0)) - height(p - Vector2(e, 0.0)), 0.0)
	var dz := Vector3(0.0, height(p + Vector2(0.0, e)) - height(p - Vector2(0.0, e)), 2.0 * e)
	return dz.cross(dx).normalized()


## 0 (deep green) to 1 (light, sunny): the field's patches (as field_tint in the shader).
static func field_tint(p: Vector2) -> float:
	return smoothstep(0.28, 0.78, soft(p * 0.075) * 0.65 + soft(p * 0.32 + Vector2(3.1, 3.1)) * 0.35)
