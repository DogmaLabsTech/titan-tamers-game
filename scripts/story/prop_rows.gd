class_name PropRows
extends Node3D
## Draws small props where a layout puts them: the town's (fences, lamps, flower beds, signs, the
## well, benches; TownLayout), the wild area's (rocks, logs, flowers, reeds, the cliff, the bridge,
## bank stones, the forest edge's undergrowth and treeline; WildLayout)
## or the forest round the wild area (TownPieces' trees, scenery only). Every
## copy of one model is drawn in a single MultiMesh, so a whole row of fence pieces or lamps costs
## one draw call on the iPad (the forest's and BY_SIDE models' in up to three, one per side:
## forest_side()). What blocks the tamer is not here: the scene builder gives each
## blocking prop its own StaticBody3D under this node.
## A prop that may stand between the camera and the tamer (FADES) can be drawn see-through on its
## own (SeeThrough asks): its copy in the row is hidden and a see-through single copy shows instead,
## so the other lamps in the row stay solid.
## The lamp posts' glass glows at night (GLOWS): their row has its own glow material, and DayCycle
## sets how brightly it shines with set_glow (one setting for the whole row, no light per lamp).
## Low or far-off models whose shadow nobody would miss cast none (SHADOWLESS): fewer draws.

const TOWN: String = "town"
const WILD: String = "wild"
const FOREST: String = "forest"
const FOLDERS: Dictionary[String, String] = {
	TOWN: "res://assets/story/props/%s.glb",
	WILD: "res://assets/story/wild/%s.glb",
	FOREST: TownPieces.FOLDER,
}
## The models SeeThrough fades, per layout: tall enough to hide the tamer's feet or head.
const FADES: Dictionary[String, Array] = {
	TOWN: ["well", "lamp-post", "lamp-downtown", "lamp-banner", "water-tank", "stall-apples", "stall-flowers",
		"brick-planter", "crossbuck", "rose-arch", "notice-kiosk"],
	WILD: ["rock-big", "log"],
	FOREST: [],
}

## The models whose glass glows at night, per layout (DayCycle sets how brightly, set_glow).
const GLOWS: Dictionary[String, Array] = {
	TOWN: ["lamp-post", "lamp-downtown", "lamp-banner"],
	WILD: [],
	FOREST: [],
}
## The models that cast no shadow, per layout: the forest edge's undergrowth and far treeline, the
## river's bank stones and the reeds (small, and the reeds stand in the banks' shade anyway), and
## the wild flower clumps (ankle high: their shadow is a speck under each; drawing it costs about
## 1.5k triangles in Story Mode's busiest frame), and the town's flower beds (knee high, their flowers on top).
const SHADOWLESS: Dictionary[String, Array] = {
	TOWN: ["flower-bed"],
	WILD: ["undergrowth", "treeline", "bank-stones", "reeds", "flowers"],
	FOREST: [],
}
## The models drawn in a row per side (forest_side()) rather than one row, per layout; the forest's
## trees always are. They stand all round the wild area, so one row would always be drawn whole.
const BY_SIDE: Dictionary[String, Array] = {
	TOWN: [],
	WILD: ["undergrowth", "treeline"],
	FOREST: [],
}
## The tree that stands in every copy of a model, in the painted leaves (build_trees.py), as a row of its own.
const TREES: Dictionary[String, String] = {"brick-planter": "res://assets/story/plants/planter-redbud.glb"}
## Models drawn with the style's own model instead of their GLB (docs/art-style.md, "Trees, rocks and
## flowers"): the look test's rocks, one subdivision lighter (LookProps.meshes()), per layout: {model: mesh name}. Their
## blocking boxes stay WildLayout's (the style's rocks fit inside them).
const STYLE_MODELS: Dictionary[String, Dictionary] = {
	TOWN: {},
	WILD: {"rock-big": "Rock_BigLow", "rock-small": "Rock_SmallLow"},
	FOREST: {},
}
const DRESS: GDScript = preload("res://scripts/story/trim_dress.gd")
const TRIM_SHEET: String = "res://assets/story/paint/props.png"
const GLOW_SHADER: String = "res://assets/story/shaders/prop_glow.gdshader"
const GLOW_FADED_SHADER: String = "res://assets/story/shaders/prop_glow_faded.gdshader"
## A toon-shaded prop's see-through copy, and the settings DayCycle changes through the day that it
## takes from the rows' material.
const TOON_FADED_SHADER: String = "res://assets/titans/look/look_toon_faded.gdshader"
const TOON_LIGHT: Array[StringName] = [&"shade_light", &"back_light", &"back_way"]

## Which layout's props this node draws (TOWN or WILD); set by the scene builder.
@export var layout: String = TOWN
## Above 0 (Hearthfield's town props, set by the scene builder): every model that neither fades nor
## glows is merged, per square of this many metres, into one mesh (one draw, plus its shadow's,
## instead of one per model), named cell_name(); the faders and glowers keep their rows. A square's
## shadowless models (SHADOWLESS) make a mesh of their own that casts none.
## (In Hearthfield HearthScenery then merges every shadow here into the town's squares: shadow_copies().)
@export var cell_size: float = 0.0
## More models of this node that cast no shadow, beside SHADOWLESS (Hearthfield's ankle-high props, set
## by the scene builder: TownLayout.FLAT_PROPS).
@export var flat_models: PackedStringArray = PackedStringArray()

## One shared material: each model's colours are its vertex colours (build_props.py,
## build_wild_props.py), which the glTF import does not switch on by itself. Rows draw it with the
## style's toon shading (_toon); see-through copies use it as it is, made see-through.
static var _material: StandardMaterial3D
static var _toon: ShaderMaterial
static var _style_meshes: Dictionary[String, Mesh] = {}
static var _meshes: Dictionary[String, Mesh] = {}

## Where each copy stands, per model (read back from a MultiMesh, a hidden test screen gives
## nothing, so they are kept here).
var _spots: Dictionary[String, Array] = {}
## The see-through single copies, made the first time one is needed: {"model:index": MeshInstance3D}.
var _ghosts: Dictionary[String, MeshInstance3D] = {}
## How brightly the glowing models' glass shines now (0 off), and their rows' material.
var _glow: float = 0.0
var _glow_material: ShaderMaterial


func _ready() -> void:
	for spot: Array in spots():
		var model: String = spot[0]
		if not _spots.has(model):
			_spots[model] = []
		_spots[model].append(spot_transform(spot))
	if cell_size > 0.0:
		_add_cells()
	for model: String in _spots:
		if is_merged(model):
			continue
		if layout == FOREST or model in BY_SIDE[layout]:
			# set_faded() finds one row per model: a model split into side rows cannot fade.
			if model in FADES[layout]:
				push_error("PropRows: %s is in both FADES and a side-row layout; it would never fade" % model)
			_add_side_rows(model)
			continue
		var row: MultiMeshInstance3D = _row(model, _spots[model])
		if row != null:
			add_child(row)
		if TREES.has(model):
			add_child(_tree_row(model))


## The trees in `model`'s copies (TREES): each fades with its copy (set_faded), pixel by pixel as the town's trees do.
func _tree_row(model: String) -> MultiMeshInstance3D:
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	# White instance colours: the Compatibility renderer needs them (StoryTrees._add_kind_crowns).
	multi.use_colors = true
	multi.mesh = tree_mesh(model)
	multi.instance_count = _spots[model].size()
	for i: int in multi.instance_count:
		multi.set_instance_transform(i, _spots[model][i])
		multi.set_instance_color(i, Color.WHITE)
		multi.set_instance_custom_data(i, Color(0.0, 0.0, 0.0, 0.0))
	var row := MultiMeshInstance3D.new()
	row.name = row_name(model) + "Tree"
	row.multimesh = multi
	var look: ShaderMaterial = multi.mesh.surface_get_material(0).duplicate() as ShaderMaterial
	look.set_shader_parameter(&"fade_by_instance", true)
	row.material_override = look
	return row


## The mesh of the tree in `model` (TREES).
static func tree_mesh(model: String) -> Mesh:
	return ModelRows.parts_of(TREES[model])[0][0]


## True when `model`'s copies are drawn in the merged squares (cell_size), not a row of their own.
func is_merged(model: String) -> bool:
	return cell_size > 0.0 and layout != FOREST and not model in FADES[layout] and not model in GLOWS[layout] \
			and not model in BY_SIDE[layout]


## True when `model`'s copies cast no shadow here (SHADOWLESS, flat_models).
func casts_no_shadow(model: String) -> bool:
	return model in SHADOWLESS[layout] or flat_models.has(model)


## The name of the merged square at `cell` (whole squares from the town's middle): "Cell<x>_<z>", or
## "CellFlat<x>_<z>" for its shadowless models.
static func cell_name(cell: Vector2i, shadowless: bool) -> String:
	return "Cell%s%d_%d" % ["Flat" if shadowless else "", cell.x, cell.y]


## The square a copy standing at `at` is merged into.
func cell_of(at: Vector3) -> Vector2i:
	return Vector2i(floori(at.x / cell_size), floori(at.z / cell_size))


## The merged squares: each model that is_merged() goes, copy by copy, into its square's mesh.
func _add_cells() -> void:
	var tools: Dictionary[String, SurfaceTool] = {}
	var models: Array = _spots.keys()
	models.sort()
	for model: String in models:
		if not is_merged(model):
			continue
		var mesh: Mesh = model_mesh(model)
		if mesh == null:
			continue
		for at: Transform3D in _spots[model]:
			var key: String = cell_name(cell_of(at.origin), casts_no_shadow(model))
			if not tools.has(key):
				tools[key] = SurfaceTool.new()
			# Every surface (a prop is one surface of vertex colours; a second would draw in the same toon shading).
			for surface: int in mesh.get_surface_count():
				tools[key].append_from(mesh, surface, at)
	for key: String in tools:
		var node := MeshInstance3D.new()
		node.name = key
		node.mesh = tools[key].commit()
		node.material_override = toon_material()
		if key.begins_with("CellFlat"):
			node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)


## One model's copies in up to three rows, west, east and north of the wild area (a MultiMesh is
## culled as a whole: a view along one hedge then skips the other side's copies and their shadows).
func _add_side_rows(model: String) -> void:
	var sides: Dictionary[String, Array] = {}
	for at: Transform3D in _spots[model]:
		var side: String = forest_side(at.origin)
		if not sides.has(side):
			sides[side] = []
		sides[side].append(at)
	for side: String in sides:
		var row: MultiMeshInstance3D = _row(model, sides[side])
		if row != null:
			row.name = row_name(model) + side
			add_child(row)


## Which side's row a copy at `at` is drawn in: "West", "East" or "North" (between the hedges).
static func forest_side(at: Vector3) -> String:
	if at.x < -WildLayout.SIDE:
		return "West"
	if at.x > WildLayout.SIDE:
		return "East"
	return "North"


## The props this node draws, as [model, middle, turned (degrees), size (optional, 1 when left out)].
func spots() -> Array[Array]:
	match layout:
		WILD:
			return WildLayout.prop_spots()
		FOREST:
			return WildLayout.forest_spots()
	return TownLayout.prop_spots()


## The models of this layout that SeeThrough fades.
func fading_models() -> Array:
	return FADES[layout]


## The props here that cast a shadow of their own, as [mesh, where in the world]: every copy of each model
## that is not shadowless. HearthScenery merges them into the town's shadow squares.
func shadow_copies() -> Array[Array]:
	var out: Array[Array] = []
	for model: String in _spots:
		if casts_no_shadow(model):
			continue
		var mesh: Mesh = model_mesh(model)
		if mesh == null:
			continue
		for at: Transform3D in _spots[model]:
			out.append([mesh, global_transform * at])
			if TREES.has(model):
				out.append([tree_mesh(model), global_transform * at])
	return out


## The drawn squares and rows cast no shadow from now on (their shadows are merged elsewhere).
func drop_shadows() -> void:
	for child: Node in get_children():
		if child is GeometryInstance3D:
			(child as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## How many copies of `model` stand here.
func count_of(model: String) -> int:
	return (_spots.get(model, []) as Array).size()


## Where copy `index` of `model` stands.
func transform_of(model: String, index: int) -> Transform3D:
	return _spots[model][index]


## The box copy `index` of `model` takes up, in this node's space (its whole model).
func box_of(model: String, index: int) -> AABB:
	var box: AABB = model_mesh(model).get_aabb()
	if TREES.has(model):
		box = box.merge(tree_mesh(model).get_aabb())
	return transform_of(model, index) * box


## The place, turn and size of one spot.
static func spot_transform(spot: Array) -> Transform3D:
	var size: float = float(spot[3]) if spot.size() > 3 else 1.0
	return Transform3D(Basis(Vector3.UP, deg_to_rad(float(spot[2]))).scaled(Vector3.ONE * size), spot[1])


## Draws copy `index` of `model` `amount` see-through (0 solid, as in its row; 1 invisible).
func set_faded(model: String, index: int, amount: float) -> void:
	var row: MultiMeshInstance3D = get_node_or_null(row_name(model)) as MultiMeshInstance3D
	if row == null:
		return
	if TREES.has(model):
		(get_node(row_name(model) + "Tree") as MultiMeshInstance3D).multimesh.set_instance_custom_data(index, Color(amount, 0.0, 0.0, 0.0))
	var at: Transform3D = transform_of(model, index)
	var ghost: MeshInstance3D = _ghost(model, index, amount > 0.0)
	if amount <= 0.0:
		row.multimesh.set_instance_transform(index, at)
		if ghost != null:
			ghost.visible = false
		return
	row.multimesh.set_instance_transform(index, Transform3D(Basis.from_scale(Vector3.ZERO), at.origin))
	ghost.visible = true
	var look := ghost.material_override as ShaderMaterial
	look.set_shader_parameter("alpha", 1.0 - amount)
	_light_ghost(ghost)


## Brings the see-through copies' toon light up to the rows' (DayCycle calls this when it changes the
## time of day's light on the toon shading).
func refresh_ghost_light() -> void:
	for ghost: MeshInstance3D in _ghosts.values():
		if ghost.visible:
			_light_ghost(ghost)


func _light_ghost(ghost: MeshInstance3D) -> void:
	var look := ghost.material_override as ShaderMaterial
	if look.shader.resource_path != TOON_FADED_SHADER:
		return
	for key: StringName in TOON_LIGHT:
		look.set_shader_parameter(key, toon_material().get_shader_parameter(key))


## Lights the glowing models' glass `strength` bright (0 off; DayCycle calls this as the day goes),
## in their rows and in their see-through copies.
func set_glow(strength: float) -> void:
	_glow = strength
	if _glow_material != null:
		_glow_material.set_shader_parameter("glow", strength)
	for key: String in _ghosts:
		var look: ShaderMaterial = _ghosts[key].material_override as ShaderMaterial
		if look != null:
			look.set_shader_parameter("glow", strength)


## How brightly the glowing models' glass shines now (tests read this).
func glow() -> float:
	return _glow


## True for a vertex colour the glow shader lights (prop_glow.gdshaderinc's prop_glass: keep both
## the same): the lamp's warm glass.
static func is_glass(colour: Color) -> bool:
	return colour.r >= 0.9 and colour.g >= 0.7 and colour.b <= 0.6


## The see-through copy of `model` number `index` (null when there is none yet and `make` is false).
func ghost_of(model: String, index: int) -> MeshInstance3D:
	return _ghosts.get("%s:%d" % [model, index]) as MeshInstance3D


func _ghost(model: String, index: int, make: bool) -> MeshInstance3D:
	var found: MeshInstance3D = ghost_of(model, index)
	if found != null or not make:
		return found
	var ghost := MeshInstance3D.new()
	ghost.name = "Faded" + model.to_pascal_case() + str(index)
	ghost.mesh = model_mesh(model)
	ghost.transform = transform_of(model, index)
	# Its shadow is the row's (none where Hearthfield's merged shadows already hold it).
	var row: MultiMeshInstance3D = get_node_or_null(row_name(model)) as MultiMeshInstance3D
	if row != null:
		ghost.cast_shadow = row.cast_shadow
	if model in GLOWS[layout]:
		var glowing := ShaderMaterial.new()
		glowing.shader = load(GLOW_FADED_SHADER) as Shader
		glowing.set_shader_parameter("glow", _glow)
		ghost.material_override = glowing
	else:
		# The rows' toon shading, see-through (set_faded keeps its light the rows').
		var look: ShaderMaterial = toon_material().duplicate() as ShaderMaterial
		look.shader = load(TOON_FADED_SHADER) as Shader
		ghost.material_override = look
	add_child(ghost)
	_ghosts["%s:%d" % [model, index]] = ghost
	return ghost


## The style's mesh `name` (LookProps.meshes()) in the props' painted stone.
static func style_mesh(name: String) -> Mesh:
	if not _style_meshes.has(name):
		_style_meshes[name] = DRESS.dressed(LookProps.meshes()[name], "", true, true)
	return _style_meshes[name]


## The name of the row node that draws `model` ("lamp-post" is drawn by "RowLampPost").
static func row_name(model: String) -> String:
	return "Row" + model.to_pascal_case()


## The mesh this node draws for `model`: the style's (STYLE_MODELS) or the model's own GLB's.
func model_mesh(model: String) -> Mesh:
	var style: Dictionary = STYLE_MODELS[layout]
	if style.has(model):
		return style_mesh(style[model])
	return prop_mesh(model, layout)


## The rows' material: prop_material() in the style's toon shading (LookToon), shared by every row.
static func toon_material() -> ShaderMaterial:
	if _toon == null:
		_toon = LookToon.toon_of(prop_material())
	return _toon


static func prop_material() -> StandardMaterial3D:
	if _material == null:
		_material = StandardMaterial3D.new()
		_material.vertex_color_use_as_albedo = true
		_material.roughness = 0.85
		# The props' painted sheet (trim_dress.gd laid them on it; a mesh with no place on it draws its plain colours).
		_material.albedo_texture = load(TRIM_SHEET) as Texture2D
	return _material


## The mesh inside a prop's GLB (one mesh per prop), loaded once.
static func prop_mesh(model: String, from_layout: String = TOWN) -> Mesh:
	var file: String = FOLDERS[from_layout] % model
	if _meshes.has(file):
		return _meshes[file]
	var packed: PackedScene = load(file) as PackedScene
	if packed == null:
		push_error("PropRows: no model at %s" % file)
		return null
	var scene: Node = packed.instantiate()
	var found: Array[Node] = scene.find_children("*", "MeshInstance3D", true, false)
	var mesh: Mesh = (found[0] as MeshInstance3D).mesh if not found.is_empty() else null
	scene.free()
	if mesh == null:
		push_error("PropRows: %s has no mesh" % file)
		return null
	_meshes[file] = mesh
	return mesh


func _row(model: String, at: Array) -> MultiMeshInstance3D:
	var mesh: Mesh = model_mesh(model)
	if mesh == null:
		return null
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.mesh = mesh
	multi.instance_count = at.size()
	for i: int in at.size():
		multi.set_instance_transform(i, at[i])
	var node := MultiMeshInstance3D.new()
	node.name = row_name(model)
	node.multimesh = multi
	if casts_no_shadow(model):
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# The forest's trees keep their own material (piece_import.gd sets it up for town pieces).
	if model in GLOWS[layout]:
		node.material_override = _row_glow_material()
	elif layout != FOREST:
		node.material_override = toon_material()
	return node


## The glow material DayCycle lights with this node's lamps, for other warm glass drawn beside them
## (HearthScenery's string-light bulbs).
func glow_material() -> ShaderMaterial:
	return _row_glow_material()


## The glowing rows' material (one for every glowing row of this node, so one setting lights them).
func _row_glow_material() -> ShaderMaterial:
	if _glow_material == null:
		_glow_material = ShaderMaterial.new()
		_glow_material.shader = load(GLOW_SHADER) as Shader
		_glow_material.set_shader_parameter("glow", _glow)
	return _glow_material
