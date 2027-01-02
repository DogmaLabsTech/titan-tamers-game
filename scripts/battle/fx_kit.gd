class_name FxKit
extends RefCounted
## What the battle effects are painted with (FightFx, GrowthScene): each move type's three colours,
## the painted cards (assets/battle/fx/fx_sheet.png, painted by scripts/battle/fx_art/paint_fx.py), the
## solid pieces (fx_shapes.glb, made in Blender by scripts/battle/blender/build_fx_shapes.py) and the
## shaders that colour them. Nothing here moves by itself: FightFx drives it.

const DIR: String = "res://assets/battle/fx/"
## A move type's paint: [core, mid, edge]: the hot middle, the colour it reads as, its deep outline.
const PAINT: Dictionary[String, Array] = {
	"fire": [Color("fff1b0"), Color("ff9426"), Color("d8301a")],
	"water": [Color("f2fdff"), Color("58c2ff"), Color("1a5fd0")],
	"nature": [Color("f4ffb4"), Color("86d838"), Color("2a7a26")],
	"storm": [Color("fffde0"), Color("ffdc3a"), Color("ee8a12")],
	"cosmic": [Color("fff0ff"), Color("bd84ff"), Color("5a30c8")],
	"": [Color("fffdf2"), Color("ffe3a8"), Color("cf9450")],
	"heal": [Color("fbffd8"), Color("8df08a"), Color("2f9c58")],
	"guard": [Color("ffffff"), Color("9cd8ff"), Color("3f7fe0")],
	"gold": [Color("fffbe0"), Color("ffd84a"), Color("e8961c")],
	"smoke": [Color("f0dccb"), Color("c4a694"), Color("8a6f6c")],
	"dust": [Color("f6e4c0"), Color("dcbb8c"), Color("a88058")],
	"nightdust": [Color("5b2a86"), Color("2a1246"), Color("0c0616")],
	"nightglow": [Color("d9a0ff"), Color("9a35ff"), Color("4a10b0")],
	"mist": [Color("ffffff"), Color("d8f0fc"), Color("9ccbec")],
	"earth": [Color("d8a878"), Color("a4744c"), Color("6a4632")],
	"light": [Color("ffffff"), Color("fff6d8"), Color("ffdf96")],
}
## The sheet's cells: [the first, how many alike]. A "mote" is a soft round spark; "sparks" are motes and glints mixed.
const CELLS: Dictionary[String, Array] = {
	"flame": [0, 4], "puff": [4, 3], "mote": [8, 1], "glint": [9, 1], "sparks": [8, 2], "disc": [10, 1],
	"streak": [11, 1], "flash": [12, 1], "slash": [13, 1], "bubble": [14, 1], "splat": [15, 1], "splash": [7, 1],
}
## How a particle's size runs over its life, as [share of its life, size] pairs.
const SIZES: Dictionary[String, Array] = {
	"pop": [[0.0, 0.2], [0.15, 1.0], [0.6, 0.85], [1.0, 0.0]],
	"grow": [[0.0, 0.35], [0.35, 0.85], [1.0, 1.15]],
	"shrink": [[0.0, 1.0], [0.5, 0.8], [1.0, 0.0]],
	"hold": [[0.0, 0.0], [0.12, 1.0], [0.75, 1.0], [1.0, 0.0]],
}
const SHINE: StringName = &"fx_shine"

static var _pictures: Dictionary[String, Texture2D] = {}
static var _shaders: Dictionary[String, Shader] = {}
static var _materials: Dictionary[String, ShaderMaterial] = {}
static var _meshes: Dictionary[String, Mesh] = {}
static var _curves: Dictionary[String, Curve] = {}


static func paint(kind: String) -> Array:
	return PAINT.get(kind, PAINT[""])


## The paint nearest a plain colour (callers that only know a colour: a villain's purple, a gym's).
static func kind_of(colour: Color) -> String:
	for kind: String in FightScreenFx.TYPE_COLOURS:
		if (FightScreenFx.TYPE_COLOURS[kind] as Color).is_equal_approx(colour):
			return kind
	var best: String = ""
	var near: float = 0.35
	for kind: String in ["fire", "water", "nature", "storm", "cosmic", "heal"]:
		var mid: Color = PAINT[kind][1]
		var off: float = absf(angle_difference(mid.h * TAU, colour.h * TAU)) / PI + absf(mid.s - colour.s) * 0.3
		if off < near:
			near = off
			best = kind
	return best


static func shader(name: String) -> Shader:
	if not _shaders.has(name):
		_shaders[name] = load(DIR + name + ".gdshader") as Shader
	return _shaders[name]


## The shader written out in `code`, one for the whole game: a shader of one's own for each thing that wears it is made
## again by the graphics card for every fight, while the fight stands still.
static func shader_of(code: String) -> Shader:
	if not _shaders.has(code):
		var made := Shader.new()
		made.code = code
		_shaders[code] = made
	return _shaders[code]


static func picture(name: String) -> Texture2D:
	if not _pictures.has(name):
		_pictures[name] = load(DIR + name + ".png") as Texture2D
	return _pictures[name]


## A new material of `name`'s shader in `kind`'s paint, with `more` set on it.
static func material(name: String, kind: String, more: Dictionary = {}) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = shader(name)
	var c: Array = paint(kind)
	m.set_shader_parameter(&"core", c[0])
	m.set_shader_parameter(&"mid", c[1])
	m.set_shader_parameter(&"edge", c[2])
	if name == "fx_card":
		m.set_shader_parameter(&"sheet", picture("fx_sheet"))
	elif name != "fx_shape":
		m.set_shader_parameter(&"noise", picture("fx_noise"))
	for key: String in more:
		m.set_shader_parameter(key, more[key])
	return m


## The same, shared by everything that asks for the same look (particles: nobody changes it).
static func shared(name: String, kind: String, more: Dictionary = {}) -> ShaderMaterial:
	var key: String = "%s %s %s" % [name, kind, more]
	if not _materials.has(key):
		_materials[key] = material(name, kind, more)
	return _materials[key]


## One of the Blender-made pieces ("leaf", "rock_a", "star", "crown", ...).
static func shape(name: String) -> Mesh:
	if _meshes.is_empty():
		var made: Node = (load(DIR + "fx_shapes.glb") as PackedScene).instantiate()
		for node: Node in made.find_children("*", "MeshInstance3D", true, false):
			_meshes[str(node.name)] = (node as MeshInstance3D).mesh
		made.free()
	return _meshes.get(name)


static func size_curve(name: String) -> Curve:
	if not _curves.has(name):
		var curve := Curve.new()
		curve.max_value = 1.5
		for at: Array in SIZES[name]:
			curve.add_point(Vector2(at[0], at[1]), 0.0, 0.0, Curve.TANGENT_LINEAR, Curve.TANGENT_LINEAR)
		_curves[name] = curve
	return _curves[name]


## Particles, every one a painted card (`cell`) or a solid piece (`shape`), in `kind`'s paint. `o`:
## cell or shape, amount, life, size, sizes (SIZES), dir, spread, speed [least, most], gravity, spin
## (degrees a second), rooted (it stands on its foot and grows from there), reach (they start within it), ring (they start on a ring of it), once, along, look (shader settings).
static func puffs(kind: String, o: Dictionary) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.name = o.get("name", "Sparks")
	p.amount = o.get("amount", 12)
	p.lifetime = o.get("life", 0.6)
	p.randomness = 0.4
	p.lifetime_randomness = 0.35
	p.local_coords = o.get("local", false)
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.direction = o.get("dir", Vector3.UP)
	p.spread = o.get("spread", 180.0)
	var speed: Array = o.get("speed", [1.0, 2.4])
	p.initial_velocity_min = speed[0]
	p.initial_velocity_max = speed[1]
	p.gravity = Vector3(0.0, o.get("gravity", 0.0), 0.0)
	p.damping_min = o.get("damp", 0.0)
	p.damping_max = p.damping_min * 1.3
	p.scale_amount_min = 0.6
	p.scale_amount_max = 1.15
	p.scale_amount_curve = size_curve(o.get("sizes", "pop"))
	p.anim_offset_min = 0.0
	p.anim_offset_max = 1.0
	if o.has("ring"):
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
		p.emission_ring_axis = Vector3.UP
		p.emission_ring_radius = o["ring"]
		p.emission_ring_inner_radius = float(o["ring"]) * 0.8
		p.emission_ring_height = 0.05
	elif o.has("reach"):
		p.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE
		p.emission_sphere_radius = o["reach"]
	if o.get("once", true):
		p.one_shot = true
		p.explosiveness = o.get("burst", 0.95)
	var spin: float = o.get("spin", 0.0)
	var look: Dictionary = (o.get("look", {}) as Dictionary).duplicate()
	var size: float = o.get("size", 0.3)
	if o.has("shape"):
		p.mesh = shape(o["shape"])
		p.scale_amount_min *= size
		p.scale_amount_max *= size
		look["tumble"] = 0.0 if o.get("along", false) else 1.0
		p.material_override = shared("fx_shape", kind, look)
		# Solid pieces lie along their flight and tumble in it (fx_shape turns them by the angle).
		p.set_particle_flag(CPUParticles3D.PARTICLE_FLAG_ALIGN_Y_TO_VELOCITY, true)
		p.angle_min = -180.0
		p.angle_max = 180.0
		p.angular_velocity_min = -maxf(spin, 200.0)
		p.angular_velocity_max = maxf(spin, 200.0)
	else:
		var which: Array = CELLS[o.get("cell", "glint")]
		look["cell"] = which[0]
		look["cells"] = which[1]
		if o.get("cell", "") in ["mote", "sparks"]:
			look.get_or_add("pulse", 1.0)
		if o.get("along", false):
			look["along"] = true
			p.set_particle_flag(CPUParticles3D.PARTICLE_FLAG_ALIGN_Y_TO_VELOCITY, true)
		elif not o.get("upright", false):
			p.angle_min = -180.0
			p.angle_max = 180.0
			p.angular_velocity_min = -spin
			p.angular_velocity_max = spin
		else:
			p.angle_min = -14.0
			p.angle_max = 14.0
		var foot: bool = o.get("rooted", false)
		var quad: String = "card %.2f %.2f %s" % [size, o.get("long", 1.0), foot]
		if not _meshes.has(quad):
			shape("leaf")  # the Blender pieces first: they fill the same shelf
			var card_mesh := QuadMesh.new()
			card_mesh.size = Vector2(size, size * float(o.get("long", 1.0)))
			if foot:
				card_mesh.center_offset.y = card_mesh.size.y * 0.42
			_meshes[quad] = card_mesh
		p.mesh = _meshes[quad]
		p.material_override = shared("fx_card", kind, look)
	p.emitting = false
	return p


## One painted card on its own (the instant of a hit, a claw's crescent): its material's own_age,
## own_turn and fade are the caller's to move.
static func card(kind: String, cell: String, size: float, look: Dictionary = {}) -> MeshInstance3D:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * size
	var m: ShaderMaterial = material("fx_card", kind, look)
	m.set_shader_parameter(&"cell", CELLS[cell][0])
	m.set_shader_parameter(&"own_age", 0.0)
	return piece(quad, m)


static func piece(mesh: Mesh, m: Material) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return node


## A tube along `points`, `radii` thick at each (UV: round it, along it; UV2.x: its radius there, so
## the shaders can draw its ends to a point).
static func tube(points: PackedVector3Array, radii: PackedFloat32Array, sides: int = 7) -> ArrayMesh:
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var uvs := PackedVector2Array()
	var wide := PackedVector2Array()
	var tones := PackedColorArray()
	var index := PackedInt32Array()
	var last: int = points.size() - 1
	var side := Vector3.ZERO
	for i: int in points.size():
		var way: Vector3 = (points[mini(i + 1, last)] - points[maxi(i - 1, 0)]).normalized()
		# Carried along the tube, so it never twists.
		if side == Vector3.ZERO:
			side = way.cross(Vector3.UP if absf(way.y) < 0.9 else Vector3.RIGHT).normalized()
		else:
			side = (side - way * side.dot(way)).normalized()
		var over: Vector3 = way.cross(side)
		for k: int in sides + 1:
			var a: float = TAU * k / sides
			var n: Vector3 = side * cos(a) + over * sin(a)
			verts.append(points[i] + n * radii[i])
			normals.append(n)
			uvs.append(Vector2(float(k) / sides, float(i) / last))
			wide.append(Vector2(radii[i], 0.0))
			tones.append(Color(0.85, 0.85, 0.85))
			if i < last and k < sides:
				var at: int = i * (sides + 1) + k
				index.append_array([at, at + sides + 1, at + 1, at + 1, at + sides + 1, at + sides + 2])
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_TEX_UV2] = wide
	arrays[Mesh.ARRAY_COLOR] = tones
	arrays[Mesh.ARRAY_INDEX] = index
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# --- light on a titan ---------------------------------------------------------------------------

## The light laid over `figure`'s own paint (made the first time): set its level, rim and climb.
## Null for a flat stand-in, which has no shape to light.
static func shine(figure: TitanFigure) -> ShaderMaterial:
	if figure == null or figure.model == null:
		return null
	if figure.has_meta(SHINE):
		return figure.get_meta(SHINE)
	var m := ShaderMaterial.new()
	m.shader = shader("fx_shine")
	m.set_shader_parameter(&"noise", picture("fx_noise"))
	for node: Node in figure.model.find_children("*", "MeshInstance3D", true, false):
		if not node is TitanSurf:  # water moves by a shader of its own: a coat over it would lie where it does not
			(node as MeshInstance3D).material_overlay = m
	figure.set_meta(SHINE, m)
	return m


static func unshine(figure: TitanFigure) -> void:
	if figure == null or not figure.has_meta(SHINE):
		return
	figure.remove_meta(SHINE)
	for node: Node in figure.model.find_children("*", "MeshInstance3D", true, false):
		(node as MeshInstance3D).material_overlay = null


## Seconds from the last start of `bits` until every one of them is gone (a loose burst is still
## being born for a while).
static func lasting(bits: CPUParticles3D) -> float:
	return bits.lifetime * (2.1 - (bits.explosiveness if bits.one_shot else 1.0))
