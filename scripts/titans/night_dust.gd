class_name NightDust
extends RefCounted
## The dark titans of the night: black and purple dust lies all over them and their eyes burn red. The look goes over
## whatever model a titan has (its toon materials with look_toon_titan_dust.gdshader in place of the plain one), so a titan
## that is built again keeps its dark side. Which titan is dark says GameTitans.Titan.dark (GameTitans.dark_of).

## What stands before a dark titan's name.
const NAME: String = "Nightdust %s"
const SHADER: String = "res://assets/titans/look/look_toon_titan_dust.gdshader"
const SURF_SHADER: String = "res://assets/titans/look/look_toon_surf_dust.gdshader"
## The dusty copy of a toon material hangs on it, so both go together (LookToon.let_go).
const COPY: StringName = &"nightdust"
const COAT: Color = Color(0.62, 0.36, 1.0)
## How much deeper a dark titan's cry sounds (GameAudio.cry).
const CRY: float = 0.8
## The light it comes out of in a fight (FightFx.pop_in).
const LIGHT: Color = Color(0.50, 0.14, 1.0)
## It is night enough for them from this share of a full night on (DayCycle.night()).
const FROM: float = 0.95
## How many of the titans that hide in the grass at night are dark ones, of whatever kind, and how many levels a dark one is above the others.
const SHARE: float = 0.3
const LEVELS_UP: int = 2
## A wanderer's dust falls so long after nightfall, and after the last dark one there was has gone (s).
const FIRST: float = 2.0
const NEXT: float = 25.0
## What a flat picture (a card's cut-out in the fight's bars) turns to, from its darkest to its lightest parts.
const PICTURE: Array[Color] = [Color(0.03, 0.015, 0.07), Color(0.17, 0.05, 0.34), Color(0.44, 0.17, 0.78), Color(0.86, 0.66, 1.0)]

## The parts of a titan's model that are black eyes (or dark glasses): they burn red all over.
const BLACK_EYES: Array[String] = ["M_EyeBlack", "M_EyeDark", "M_Shades"]
## Titans whose eyes are painted so dark that hardly any red showed: how light their paint must be to start burning and to
## burn in full (look_dust.gdshaderinc).
const EYES_FROM: Dictionary[String, Vector2] = {
	"drageen": Vector2(0.004, 0.06), "gnashor": Vector2(0.004, 0.06), "briarjaw": Vector2(0.004, 0.06), "cristallord": Vector2(0.004, 0.09), "tsunamaw": Vector2(0.004, 0.06),
	"diamondhead": Vector2(0.006, 0.07),
}
## Titans whose eyes nobody sees (Dark Lord's are under its fringe): two red ones burn through. Where, in the model's own
## space at rest: the right one's middle and its half size, and how far it slants (radians). The left one mirrors it. A model
## that is built again with eyes of its own keeps those.
const EYES_UNSEEN: Dictionary[String, Array] = {"darklord": [Vector3(0.105, 1.585, 0.187), Vector3(0.056, 0.033, 0.030), 0.35]}
const HEAD: String = "head"

static var _shader: Shader
static var _surf_shader: Shader
static var _red: ShaderMaterial


## Loads the look's shader ahead (LookToon.apply does it with its own, behind the loading screen).
static func get_ready() -> void:
	if _shader == null:
		_shader = load(SHADER) as Shader
		_surf_shader = load(SURF_SHADER) as Shader


## Lays the dust on every toon material under `root` (after LookToon.apply). Returns how many surfaces have it.
static func put_on(root: Node) -> int:
	get_ready()
	var count: int = 0
	var sees: bool = false
	var id: String = ""
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for s: int in mesh.get_surface_override_material_count():
			var toon := mesh.get_surface_override_material(s) as ShaderMaterial
			if toon == null or toon.shader == null or not toon.shader.resource_path in [LookToon.TITAN_SHADER, LookToon.FLAME_SHADER, LookToon.SURF_SHADER]:
				continue
			var own: Material = mesh.mesh.surface_get_material(s)
			id = own.resource_path.get_file().get_slice(".", 0)
			mesh.set_surface_override_material(s, _dusty(toon, mesh.mesh, id, own.resource_name))
			sees = sees or toon.get_shader_parameter(&"eye") == 1.0 or own.resource_name in BLACK_EYES
			count += 1
	if EYES_UNSEEN.has(id) and not sees:
		_give_eyes(root, EYES_UNSEEN[id])
	return count


## Two red eyes on the head of a titan that shows none of its own (EYES_UNSEEN).
static func _give_eyes(root: Node, eyes: Array) -> void:
	var found: Array[Node] = root.find_children("*", "Skeleton3D", true, false)
	var skeleton: Skeleton3D = found.front() as Skeleton3D if not found.is_empty() else null
	var head: int = skeleton.find_bone(HEAD) if skeleton != null else -1
	if head < 0:
		return
	var before: Node = skeleton.get_node_or_null(^"RedEyes")  # put on again after its materials were taken off (LandTitan)
	if before != null:
		before.free()
	if _red == null:
		_red = ShaderMaterial.new()
		_red.shader = _shader
		_red.set_shader_parameter(&"eye", 1.0)
		_red.set_shader_parameter(&"dust_eyes_all", 1.0)
		_red.set_shader_parameter(&"albedo_colour", Color.BLACK)
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 16
	ball.rings = 8
	var on_head := BoneAttachment3D.new()
	on_head.name = "RedEyes"
	skeleton.add_child(on_head)
	on_head.bone_idx = head
	on_head.transform = skeleton.get_bone_global_rest(head)  # until the skeleton moves it: the figure measures itself first
	for side: float in [1.0, -1.0]:
		var eye := MeshInstance3D.new()
		eye.mesh = ball
		eye.set_surface_override_material(0, _red)
		eye.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var at: Vector3 = eyes[0]
		var turn := Basis(Vector3.BACK, float(eyes[2]) * side) * Basis.from_scale(eyes[1])
		eye.transform = skeleton.get_bone_global_rest(head).affine_inverse() * Transform3D(turn, Vector3(at.x * side, at.y, at.z))
		on_head.add_child(eye)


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


static func _dusty(toon: ShaderMaterial, mesh: Mesh, id: String, part: String) -> ShaderMaterial:
	if toon.has_meta(COPY):
		return toon.get_meta(COPY)
	var own := toon.duplicate() as ShaderMaterial
	if toon.shader.resource_path == LookToon.FLAME_SHADER:
		own.set_shader_parameter(&"dust", 1.0)
		own.set_shader_parameter(&"heart_colour", Color(0.93, 0.72, 1.0))
	else:
		own.shader = _surf_shader if toon.shader.resource_path == LookToon.SURF_SHADER else _shader
		own.set_shader_parameter(&"dust_size", LookToon.water_size(mesh))
		own.set_shader_parameter(&"coat_colour", Vector3(COAT.r, COAT.g, COAT.b))
		if part in BLACK_EYES:
			own.set_shader_parameter(&"eye", 1.0)
			own.set_shader_parameter(&"dust_eyes_all", 1.0)
		elif EYES_FROM.has(id):
			own.set_shader_parameter(&"dust_eyes_from", EYES_FROM[id])
	toon.set_meta(COPY, own)
	return own
