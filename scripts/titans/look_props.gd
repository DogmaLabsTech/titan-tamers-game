class_name LookProps
extends RefCounted
## The look test's field props (docs/art-style.md, "Trees, rocks and flowers"): trees with soft
## leafy crowns, mossy rocks, patches of flowers in the grass and taller grass clumps here and
## there, so the field is not only grass. The pattern for the overworld. The models come from
## scripts/titans/blender/look_props.py (look_props.glb, look_leaves.png, look_bark.png); here they
## are placed on the drawn ground (LookGround.surface_height) and drawn many at once: one MultiMesh
## (one draw call) per kind, rocks and tall clumps; trees and flowers have a level of detail
## (LookLod): a near and a far copy per patch of ground, so far off a tree is the cheap far tree and
## fewer flowers are drawn. Trunks and rocks use the characters' toon shading
## (LookToon), the crowns look_leaves.gdshader, the flowers look_flowers.gdshader and the tall clumps
## the grass's own shader, so every prop shares the style's light and the field's wind.
## Trees and rocks stand at set spots (art-directed round the two models: framing the front view,
## and some behind the camera for the turntable); flowers and tall clumps are planted from a seed,
## so every run shows the same field. Nothing is planted on the bare earth or near a model's feet.

const MODEL: String = "res://assets/titans/look/look_props.glb"
const LEAVES_PICTURE: String = "res://assets/titans/look/look_leaves.png"
const BARK_PICTURE: String = "res://assets/titans/look/look_bark.png"
const UNSHADOWED_LEAVES_SHADER: String = "res://assets/titans/look/look_leaves_unshadowed.gdshader"
const LEAVES_SHADER: String = "res://assets/titans/look/look_leaves.gdshader"
const FLOWERS_SHADER: String = "res://assets/titans/look/look_flowers.gdshader"
## The trunks' toon shading with the level of detail (blends near to far by distance).
const TRUNK_SHADER: String = "res://assets/titans/look/look_toon_lod.gdshader"
## How a shader takes the shared wind.
const WIND_INCLUDE: String = '#include "res://assets/titans/look/look_wind.gdshaderinc"'

## Trees: (x, z, turn in degrees, size).
const TREES: Array[Vector4] = [Vector4(-4.6, -9.5, 0.0, 1.0), Vector4(5.0, -12.0, 70.0, 1.15),
	Vector4(-13.0, -19.0, 140.0, 1.3), Vector4(-0.5, -26.0, 250.0, 1.4), Vector4(10.0, -22.0, 300.0, 1.25),
	Vector4(11.0, 7.5, 200.0, 1.1), Vector4(-9.5, 6.5, 30.0, 0.9)]
## Rocks: (x, z, turn, size), the broad flat-topped boulder and the smaller stone.
const BIG_ROCKS: Array[Vector4] = [Vector4(3.6, -3.1, 20.0, 1.0), Vector4(-11.0, -6.0, 100.0, 1.4),
	Vector4(8.0, 3.5, 200.0, 0.8)]
const SMALL_ROCKS: Array[Vector4] = [Vector4(-3.1, -1.9, 0.0, 1.0), Vector4(3.0, 2.0, 50.0, 0.8),
	Vector4(4.4, -2.0, 120.0, 0.7), Vector4(-3.6, 2.7, 0.0, 1.1), Vector4(-6.0, -4.5, 90.0, 1.2),
	Vector4(1.4, -4.8, 10.0, 0.6)]
## Flower patches: (x, z, radius, how many) and each patch's colour (an index into FLOWER_COLOURS);
## flowers bunch towards a patch's middle.
const FLOWER_PATCHES: Array[Vector4] = [Vector4(-3.8, -2.4, 1.6, 420.0), Vector4(3.4, -2.2, 1.5, 360.0),
	Vector4(-0.2, -6.6, 1.6, 200.0), Vector4(6.0, -6.0, 2.2, 220.0), Vector4(-5.6, -5.2, 2.0, 180.0),
	Vector4(1.0, -11.0, 4.0, 160.0), Vector4(-8.0, 9.0, 3.0, 140.0), Vector4(9.0, -1.0, 3.0, 160.0),
	Vector4(-3.6, 3.2, 1.6, 150.0), Vector4(3.6, 3.6, 1.4, 120.0), Vector4(-1.3, 3.1, 1.0, 170.0),
	Vector4(1.5, 3.4, 0.9, 120.0)]
const PATCH_COLOURS: Array[int] = [0, 0, 2, 1, 1, 2, 0, 1, 0, 2, 0, 2]
## Pink, white and yellow, sRGB (as in docs/art-style.md); turned linear for the shader, since an
## instance's custom data is not converted.
const FLOWER_COLOURS: Array[Color] = [Color(0.96, 0.42, 0.68), Color(0.97, 0.96, 0.9), Color(1.0, 0.84, 0.25)]
## Flowers and tall clumps keep this far (m) from the bare earth and from a model's feet.
const EARTH_GAP: float = 0.2
const CLEAR: float = 0.5
## How far each kind's foot reaches out from its middle at size 1 (m, from look_props.glb: the
## boulder 0.93, the stone 0.32, the trunk's flare 0.45 inside its roots); no plant grows inside it.
const TRUNK_REACH: float = 0.45
const BIG_ROCK_REACH: float = 0.95
const SMALL_ROCK_REACH: float = 0.35
## Tall clumps: grass clumps (LookGrass's shape) this many times the field's size, in tufts
## of a few round each rock and tree foot (just outside it) and scattered over the field.
const TALL_SCALE: float = 2.3
const TALL_SCATTER: int = 70
const TALL_AROUND: int = 6
## How far into the ground a prop's foot sits (m), so none floats where the land curves.
const SINK: float = 0.05


## A Node3D named "Props": Trees and Flowers (Node3Ds of near and far patches, see trees() and
## flowers()), and BigRocks, SmallRocks and TallGrass, each a MultiMeshInstance3D.
## `tree_spots` (x, z, turn, size) puts the trees elsewhere (a fight's place has its own).
static func place(seed_value: int, clear: Array[Vector2], tree_spots: Array[Vector4] = TREES) -> Node3D:
	var props := Node3D.new()
	props.name = "Props"
	var stone: ShaderMaterial = _toon(null, true)
	props.add_child(trees("Trees", spot_transforms(tree_spots)))
	var meshes: Dictionary = meshes()
	props.add_child(_field("BigRocks", meshes.Rock_Big, spot_transforms(BIG_ROCKS), [], stone))
	props.add_child(_field("SmallRocks", meshes.Rock_Small, spot_transforms(SMALL_ROCKS), [], stone))
	var planted: Dictionary = LandCache.get_or_make(["plants", seed_value, clear, tree_spots], plants.bind(seed_value, clear, tree_spots))
	props.add_child(flowers("Flowers", planted.flowers, planted.flower_colours))
	var grass := ShaderMaterial.new()
	grass.shader = load(LookGrass.SHADER) as Shader
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value
	var tall: MultiMeshInstance3D = _field("TallGrass", LookGrass.clump_mesh(rng, LookGrass.NEAR_BLADES, true), planted.tall, [], grass,
		planted.tall_custom)
	tall.extra_cull_margin = 2.0
	tall.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	props.add_child(tall)
	return props


## Trees at `spots` with their level of detail (LookLod): a Node3D named `node_name` holding, per
## patch of ground k, "Trunks<k>" and "Crowns<k>" (the full tree, drawn up to the band's far end)
## and "FarTrunks<k>" and "FarCrowns<k>" (the cheap far tree, drawn from the band's near end), each
## a MultiMeshInstance3D. Only near trunks cast a shadow (crowns never do: their cut-out shadow costs
## 0.8 ms in the look test). With `fadable`, each copy can be faded on its own: its custom data's red
## is how faded it is (look_lod.gdshaderinc, fade_by_instance; Story Mode's StoryTrees sets it).
## With `crown_shadows`, each LookLod.SHADOW_CELL patch k has "CrownShadows<k>": the cheap far crown drawn only into
## the sun's shadow up to LookLod.SHADOW_TO, so a tree's shadow never changes at the band (seen from above, as in Story Mode, a tree with no
## crown shadow looks as if it floats; the far crown's 98 triangles cost far less than the full one's 448),
## and "TrunkShadows<k>": the cheap far trunk drawn only into the shadow in place of the near trunk's
## (its 616 triangles drawn into both shadow splits cost Story Mode about 0.3 ms a frame).
## `band` is where the near tree gives way to the far one (m from the camera, LookLod's by default).
## Without `near` (Story Mode, whose camera never comes nearer to a tree than the band would want),
## only the cheap far tree is drawn, at every distance: no "Trunks<k>" or "Crowns<k>", and the far
## rows blend with nothing (lod_role 0) and have no visibility range (`band` is then unused); without
## `crown_shadows` too, the far trunk casts the trees' shadow.
static func trees(node_name: String, spots: Array[Transform3D], fadable: bool = false, crown_shadows: bool = false,
		band: Vector2 = Vector2(LookLod.TREE_FROM, LookLod.TREE_TO), near: bool = true) -> Node3D:
	var meshes: Dictionary = meshes()
	var bark: ShaderMaterial = _toon(load(BARK_PICTURE) as Texture2D, false)
	bark.shader = load(TRUNK_SHADER) as Shader
	var leaves := ShaderMaterial.new()
	leaves.shader = load(LEAVES_SHADER) as Shader
	leaves.set_shader_parameter(&"leaves", load(LEAVES_PICTURE) as Texture2D)
	bark.set_shader_parameter(&"fade_by_instance", fadable)
	leaves.set_shader_parameter(&"fade_by_instance", fadable)
	# The crown shadows: never blended or faded (a faded tree keeps its shadow).
	var shadow_look: ShaderMaterial = leaves.duplicate() as ShaderMaterial
	shadow_look.set_shader_parameter(&"fade_by_instance", false)
	var trunk_shadow_look: ShaderMaterial = bark.duplicate() as ShaderMaterial
	trunk_shadow_look.set_shader_parameter(&"fade_by_instance", false)
	var looks: Array[ShaderMaterial] = []
	for role: int in [1, 2]:
		var drawn_as: int = role if near else 0
		looks.append(LookLod.role_material(bark, drawn_as, band.x, band.y))
		looks.append(LookLod.role_material(leaves, drawn_as, band.x, band.y))
	if crown_shadows:
		# Story Mode's far crowns take no cast shadow (look_leaves_unshadowed.gdshader).
		looks[3].shader = load(UNSHADOWED_LEAVES_SHADER) as Shader
	var node := Node3D.new()
	node.name = node_name
	var groups: Array[Array] = LookLod.cells(spots)
	for k: int in groups.size():
		var at: Array[Transform3D] = []
		var solid: Array[Color] = []
		for i: int in groups[k]:
			at.append(spots[i])
			if fadable:
				solid.append(Color(0.0, 0.0, 0.0, 0.0))
		var parts: Array[MultiMeshInstance3D] = [null, null,
			_field("FarTrunks%d" % k, meshes.Tree_FarTrunk, at, [], looks[2], solid),
			_field("FarCrowns%d" % k, meshes.Tree_FarCrown, at, [], looks[3], solid)]
		if near:
			parts[0] = _field("Trunks%d" % k, meshes.Tree_Trunk, at, [], looks[0], solid)
			parts[1] = _field("Crowns%d" % k, meshes.Tree_Crown, at, [], looks[1], solid)
		for p: int in parts.size():
			var part: MultiMeshInstance3D = parts[p]
			if part == null:
				continue
			var range_ends: Vector2 = LookLod.ranges(band.x, band.y, LookLod.reach(part.multimesh.mesh, at))
			if p < 2:
				part.visibility_range_end = range_ends.x
			elif near:
				part.visibility_range_begin = range_ends.y
			# The trunk that casts the shadow: the near one, or the far one when there is no near tree
			# and no shadow rows (else such trees would float with no shadow at all).
			var casts: bool = p == 0 or (p == 2 and not near and not crown_shadows)
			if not casts:
				part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			if p % 2 == 1:
				# Crowns sway: room so one at the screen's edge is not culled early.
				part.extra_cull_margin = 0.5
			node.add_child(part)
		if crown_shadows and parts[0] != null:
			parts[0].cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if crown_shadows:
		var shadow_groups: Array[Array] = LookLod.cells(spots, LookLod.SHADOW_CELL)
		for k: int in shadow_groups.size():
			var at: Array[Transform3D] = []
			for i: int in shadow_groups[k]:
				at.append(spots[i])
			for pair: Array in [["CrownShadows%d" % k, meshes.Tree_FarCrown, shadow_look],
					["TrunkShadows%d" % k, meshes.Tree_FarTrunk, trunk_shadow_look]]:
				var shade: MultiMeshInstance3D = _field(pair[0], pair[1], at, [], pair[2])
				shade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
				shade.visibility_range_end = LookLod.SHADOW_TO + LookLod.reach(pair[1], at)
				shade.extra_cull_margin = 0.5
				node.add_child(shade)
	return node


## Flowers at `spots` (each with its colour and wind phase in `custom`, as plants() gives them) with
## their level of detail (LookLod): a Node3D named `node_name` holding, per patch of ground k,
## "Near<k>" (every flower, drawn up to the band's far end; those the far copy leaves out shrink
## away over the band) and "Far<k>" (the flowers whose wind phase is under LookLod.FLOWER_KEEP,
## drawn from the band's far end on). They cast no shadow.
static func flowers(node_name: String, spots: Array[Transform3D], custom: Array[Color]) -> Node3D:
	var material := ShaderMaterial.new()
	material.shader = load(FLOWERS_SHADER) as Shader
	material.set_shader_parameter(&"far_keep", LookLod.FLOWER_KEEP)
	var near: ShaderMaterial = LookLod.role_material(material, 1, LookLod.FLOWER_FROM, LookLod.FLOWER_TO)
	var far: ShaderMaterial = LookLod.role_material(material, 2, LookLod.FLOWER_FROM, LookLod.FLOWER_TO)
	var node := Node3D.new()
	node.name = node_name
	var mesh: Mesh = meshes().Flower
	var groups: Array[Array] = LookLod.cells(spots, LookLod.FLOWER_CELL)
	for k: int in groups.size():
		var all: Array[Transform3D] = []
		var all_custom: Array[Color] = []
		var kept: Array[Transform3D] = []
		var kept_custom: Array[Color] = []
		for i: int in groups[k]:
			all.append(spots[i])
			all_custom.append(custom[i])
			if custom[i].a < LookLod.FLOWER_KEEP:
				kept.append(spots[i])
				kept_custom.append(custom[i])
		var near_field: MultiMeshInstance3D = _field("Near%d" % k, mesh, all, [], near, all_custom)
		# The far copy takes over only once every flower in the patch is past the band.
		near_field.visibility_range_end = LookLod.ranges(LookLod.FLOWER_FROM, LookLod.FLOWER_TO, LookLod.reach(mesh, all)).x
		node.add_child(near_field)
		if not kept.is_empty():
			var far_field: MultiMeshInstance3D = _field("Far%d" % k, mesh, kept, [], far, kept_custom)
			# The far row is on before the near row goes off (each range is measured to its own box's
			# middle): every flower it draws is past the band by then.
			far_field.visibility_range_begin = maxf(near_field.visibility_range_end
				- LookLod.middle_of(mesh, all).distance_to(LookLod.middle_of(mesh, kept)), 0.0)
			node.add_child(far_field)
	for field: Node in node.get_children():
		(field as MultiMeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# The heads sway in the wind: room so a patch at the screen's edge is not culled early.
		(field as MultiMeshInstance3D).extra_cull_margin = 0.5
	return node


## Where the trees, or the rocks, of `spots` stand: on the drawn ground, turned and sized.
static func spot_transforms(spots: Array[Vector4]) -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for s: Vector4 in spots:
		var at := Vector2(s.x, s.y)
		var basis := Basis(Vector3.UP, deg_to_rad(s.z)).scaled(Vector3.ONE * s.w)
		out.append(Transform3D(basis, Vector3(s.x, LookGround.surface_height(at) - SINK * s.w, s.y)))
	return out


## The planted props from the seed: {flowers, flower_colours, tall, tall_custom}. The same seed
## gives the same field; tests read it here (the headless renderer keeps no MultiMesh transforms).
static func plants(seed_value: int, clear: Array[Vector2], tree_spots: Array[Vector4] = TREES) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_value + 1
	var flowers: Array[Transform3D] = []
	var colours: Array[Color] = []
	var feet: Array[Vector3] = footprints(tree_spots)
	for p: int in FLOWER_PATCHES.size():
		var patch: Vector4 = FLOWER_PATCHES[p]
		var tint: Color = FLOWER_COLOURS[PATCH_COLOURS[p]]
		for i: int in int(patch.w):
			# Bunched towards the middle: the distance out is a square of a random share.
			var r: float = patch.z * rng.randf() * rng.randf()
			var a: float = rng.randf() * TAU
			var at := Vector2(patch.x, patch.y) + Vector2(cos(a), sin(a)) * r
			# One flower in eight takes another patch's colour, so patches mix at their edges.
			var colour: Color = FLOWER_COLOURS[rng.randi() % FLOWER_COLOURS.size()] if rng.randf() < 0.12 else tint
			var size: float = rng.randf_range(0.85, 1.25)
			var turn: float = rng.randf() * TAU
			var phase: float = rng.randf()
			if not _free(at, clear, feet):
				continue
			flowers.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size),
				Vector3(at.x, LookGround.surface_height(at) - 0.01, at.y)))
			var linear: Color = colour.srgb_to_linear()
			colours.append(Color(linear.r * rng.randf_range(0.92, 1.0), linear.g * rng.randf_range(0.92, 1.0), linear.b, phase))
	var tall: Array[Transform3D] = []
	var tall_custom: Array[Color] = []
	var spots: Array[Vector2] = []
	for foot: Vector3 in feet:
		for i: int in TALL_AROUND:
			var a: float = rng.randf() * TAU
			spots.append(Vector2(foot.x, foot.y) + Vector2(cos(a), sin(a)) * rng.randf_range(foot.z + 0.05, foot.z + 0.6))
	for i: int in TALL_SCATTER:
		var a: float = rng.randf() * TAU
		spots.append(Vector2(cos(a), sin(a)) * sqrt(lerpf(9.0, 196.0, rng.randf())))
	for at: Vector2 in spots:
		var size: float = TALL_SCALE * rng.randf_range(0.8, 1.15)
		var turn: float = rng.randf() * TAU
		var dry: float = clampf(rng.randf() * 1.4 - 0.5, 0.0, 1.0)
		var phase: float = rng.randf()
		if not _free(at, clear, feet):
			continue
		tall.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size),
			Vector3(at.x, LookGround.surface_height(at) - LookGrass.ROOT_SINK, at.y)))
		tall_custom.append(Color(dry, phase, 0.0, LookLand.field_tint(at)))
	return {"flowers": flowers, "flower_colours": colours, "tall": tall, "tall_custom": tall_custom}


## Each tree's and rock's foot: (x, z, how far it reaches out, m).
static func footprints(tree_spots: Array[Vector4] = TREES) -> Array[Vector3]:
	var out: Array[Vector3] = []
	for kind: Array in [[tree_spots, TRUNK_REACH], [BIG_ROCKS, BIG_ROCK_REACH], [SMALL_ROCKS, SMALL_ROCK_REACH]]:
		for s: Vector4 in kind[0]:
			out.append(Vector3(s.x, s.y, s.w * float(kind[1])))
	return out


## True when a plant may grow at `at`: off the bare earth, away from the models' feet and outside
## every tree's and rock's foot (`feet`, from footprints()).
static func _free(at: Vector2, clear: Array[Vector2], feet: Array[Vector3]) -> bool:
	if LookLand.bare_reach(at) < EARTH_GAP:
		return false
	for spot: Vector2 in clear:
		if at.distance_to(spot) < CLEAR:
			return false
	for foot: Vector3 in feet:
		if at.distance_to(Vector2(foot.x, foot.y)) < foot.z:
			return false
	return true


## Sets a wind setting (look_wind.gdshaderinc: gust, flutter or wind_way) on every material under
## `root` that sways in the shared wind (grass, tall clumps, flowers), so they always bend together.
## Returns how many materials it set (fields that share a material count once).
static func set_wind(root: Node, setting: StringName, value: Variant) -> int:
	var done: Dictionary = {}
	for node: Node in root.find_children("*", "GeometryInstance3D", true, false):
		var material: ShaderMaterial = (node as GeometryInstance3D).material_override as ShaderMaterial
		if material != null and material.shader != null and material.shader.code.contains(WIND_INCLUDE):
			material.set_shader_parameter(setting, value)
			done[material] = true
	return done.size()


## The props' meshes from look_props.glb, by name: Tree_Trunk, Tree_Crown, Tree_FarTrunk,
## Tree_FarCrown, Rock_Big, Rock_Small, Rock_BigLow, Rock_SmallLow, Flower. Loaded once.
static func meshes() -> Dictionary:
	if not _loaded.is_empty():
		return _loaded
	var scene: Node = (load(MODEL) as PackedScene).instantiate()
	for node: Node in scene.find_children("*", "MeshInstance3D", true, false):
		_loaded[String(node.name)] = (node as MeshInstance3D).mesh
	scene.free()
	return _loaded


static var _loaded: Dictionary = {}


## The toon shading with a picture (bark) or vertex colours (the rocks' paint).
static func _toon(picture: Texture2D, vertex_colour: bool) -> ShaderMaterial:
	var plain := StandardMaterial3D.new()
	plain.albedo_texture = picture
	plain.vertex_color_use_as_albedo = vertex_colour
	plain.roughness = 1.0
	return LookToon.toon_of(plain)


## One MultiMesh of `mesh` at `spots`, with a colour per instance (`colours`) and custom data
## (`custom`, the grass shader's) when given.
static func _field(field_name: String, mesh: Mesh, spots: Array[Transform3D], colours: Array[Color],
		material: Material, custom: Array[Color] = []) -> MultiMeshInstance3D:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = not colours.is_empty()
	multimesh.use_custom_data = not custom.is_empty()
	multimesh.mesh = mesh
	multimesh.instance_count = spots.size()
	for i: int in spots.size():
		multimesh.set_instance_transform(i, spots[i])
		if not colours.is_empty():
			multimesh.set_instance_color(i, colours[i])
		if not custom.is_empty():
			multimesh.set_instance_custom_data(i, custom[i])
	var node := MultiMeshInstance3D.new()
	node.name = field_name
	node.multimesh = multimesh
	node.material_override = material
	return node
