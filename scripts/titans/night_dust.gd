class_name NightDust
extends RefCounted
## The dark titans of the night: black and purple dust lies all over them and their eyes burn red. The look goes over
## whatever model a titan has (its toon materials with look_toon_titan_dust.gdshader in place of the plain one), so a titan
## that is built again keeps its dark side. Which titan is dark says GameTitans.Titan.dark (GameTitans.dark_of).

## What stands before a dark titan's name.
const NAME: String = "Nightdust %s"
const SHADER: String = "res://assets/titans/look/look_toon_titan_dust.gdshader"
## The dusty copy of a toon material hangs on it, so both go together (LookToon.let_go).
const COPY: StringName = &"nightdust"
const COAT: Color = Color(0.62, 0.36, 1.0)
## How much deeper a dark titan's cry sounds (GameAudio.cry).
const CRY: float = 0.8
## The light it comes out of in a fight (FightFx.pop_in).
const LIGHT: Color = Color(0.50, 0.14, 1.0)
## The kinds the night turns dark in the wild. Any titan can wear the look; these are one or two for each place.
const KINDS: Array[String] = ["driplet", "mossling", "frostfang", "cinderpup", "voltjaw", "abyssa"]
## It is night enough for them from this share of a full night on (DayCycle.night()).
const FROM: float = 0.95
## How many of the titans that hide in the grass at night are dark ones, and how many levels a dark one is above the others.
const SHARE: float = 0.3
const LEVELS_UP: int = 2
## A wanderer's dust falls so long after nightfall, and after the last dark one there was has gone (s).
const FIRST: float = 2.0
const NEXT: float = 25.0
## What a flat picture (a card's cut-out in the fight's bars) turns to, from its darkest to its lightest parts.
const PICTURE: Array[Color] = [Color(0.03, 0.015, 0.07), Color(0.17, 0.05, 0.34), Color(0.44, 0.17, 0.78), Color(0.86, 0.66, 1.0)]

static var _shader: Shader


## Loads the look's shader ahead (LookToon.apply does it with its own, behind the loading screen).
static func get_ready() -> void:
	if _shader == null:
		_shader = load(SHADER) as Shader


## Lays the dust on every toon material under `root` (after LookToon.apply). Returns how many surfaces have it.
static func put_on(root: Node) -> int:
	get_ready()
	var count: int = 0
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for s: int in mesh.get_surface_override_material_count():
			var toon := mesh.get_surface_override_material(s) as ShaderMaterial
			if toon == null or toon.shader == null or not toon.shader.resource_path in [LookToon.TITAN_SHADER, LookToon.FLAME_SHADER]:
				continue
			mesh.set_surface_override_material(s, _dusty(toon, mesh.mesh))
			count += 1
	return count


## `picture` in black and purple: a dark titan's card in the fight.
static func dusty_picture(picture: Texture2D) -> Texture2D:
	var image: Image = picture.get_image()
	image.clear_mipmaps()
	image.convert(Image.FORMAT_RGBA8)
	var bytes: PackedByteArray = image.get_data()
	var turned: PackedByteArray = []
	for light: int in 256:
		var at: float = light / 255.0 * (PICTURE.size() - 1)
		var c: Color = PICTURE[int(at)].lerp(PICTURE[mini(int(at) + 1, PICTURE.size() - 1)], fmod(at, 1.0))
		turned.append_array([c.r8, c.g8, c.b8])
	for i: int in range(0, bytes.size(), 4):
		if bytes[i + 3] > 0:
			var light: int = (bytes[i] * 77 + bytes[i + 1] * 140 + bytes[i + 2] * 39) >> 8
			bytes[i] = turned[light * 3]
			bytes[i + 1] = turned[light * 3 + 1]
			bytes[i + 2] = turned[light * 3 + 2]
	image = Image.create_from_data(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8, bytes)
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)


static func _dusty(toon: ShaderMaterial, mesh: Mesh) -> ShaderMaterial:
	if toon.has_meta(COPY):
		return toon.get_meta(COPY)
	var own := toon.duplicate() as ShaderMaterial
	if toon.shader.resource_path == LookToon.FLAME_SHADER:
		own.set_shader_parameter(&"dust", 1.0)
		own.set_shader_parameter(&"heart_colour", Color(0.93, 0.72, 1.0))
	else:
		own.shader = _shader
		own.set_shader_parameter(&"dust_size", LookToon.water_size(mesh))
		own.set_shader_parameter(&"coat_colour", Vector3(COAT.r, COAT.g, COAT.b))
	toon.set_meta(COPY, own)
	return own
