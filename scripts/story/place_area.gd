class_name PlaceArea
extends Node3D
## One of the island's other places (PlaceMaps: Shellport, Cinder Hollow, Galecrest, Starfall
## Summit), built at run time from its data when the tamer travels there (PlaceTravel) and freed
## when it leaves: flat ground in the place's colours with the town's cobbled paths painted in
## (grass_ground.gdshader, as Hearthfield's), hedges or rock walls, the four buildings (their own
## models, their doors opening as Hearthfield's, HouseLife) with a sign over each door, the town's
## props, trees, ponds, the wild area's dirt path, rocks, tall grass and its wild titans (WildLife),
## and the signpost back. Everything is placed in the world's own space (this node stays at the
## world's middle), so the spots in tests and saves are the world's.
## Nothing here is saved in a scene: it reuses the town's and wild area's models and shaders.
## The world kit (docs/world-kit.md, PlaceKit, PlaceTerrain) adds what a place's optional keys ask
## for: its own buildings, landmarks, own props and trees, ground, painted marks, terrain, sounds
## (and, through PlaceTravel, its sky, light and music; StoryLife its people's looks). Without them
## the place is built from the shared pieces alone.

const PATH_SHADER: String = "res://assets/story/shaders/earth_path.gdshader"
## The most corners a wild path can have (the size of earth_path.gdshader's `points`).
const PATH_POINTS: int = 8
const GROUND_SHADER: String = "res://assets/story/shaders/grass_ground.gdshader"
const HEDGE_SHADER: String = "res://assets/story/shaders/hedge_leaves.gdshader"
const GRASS_SHADER: String = "res://assets/story/shaders/tall_grass.gdshader"
const SIGN_MODEL: String = "res://assets/story/props/sign.glb"
## A hedge's mesh is divided this often along its length (m), as build_story.gd's.
const HEDGE_STEP: float = 2.5
## A rock wall: one big rock every ROCK_STEP metres along it, this big, turned its own way.
const ROCK_STEP: float = 1.5
const ROCK_SIZE: float = 1.15
## The wild path and ponds lie this far over the ground, so they never flicker into it.
const LIFT: float = 0.02
const SEA: Color = Color(0.14, 0.38, 0.66)
## The trees' size (the style tree is 6 m tall), as StoryTrees' town trees.
const TREE_SIZE: float = 0.8
## The tall grass: one clump per cell this big, as TallGrass's.
const GRASS_SPACING: float = 0.32
## The words over each building's door (the Medical Center's model has its own sign).
const DOOR_SIGNS: Dictionary[String, String] = {"home": "Inn", "shop": "Shop", "gym": "Gym"}
const DOOR_SIGN_HEIGHT: float = 3.4

var id: String = ""
var data: Dictionary = {}
var tamer: Tamer
var houses: HouseLife
var wild: WildLife
var _grass_material: ShaderMaterial
## The trees as drawn (StoryTrees' way: each copy can fade, SeeThrough), and where each tree's copy
## sits in them ([patch, copy]).
var _tree_spots: Array[Transform3D] = []
var _tree_rows: Node3D
var _tree_where: Array[Vector2i] = []
## The world kit's parts (null when the place has none): landmarks (and their spin and clocks),
## own-model props and trees, the terrain and the place's own sounds.
var landmarks: Node3D
var motion: LandmarkMotion
var own_props: ModelRows
var own_trees: ModelRows
var terrain: Node3D
var sounds: PlaceSounds
## The star gate here, if any, and what there is to do in a place behind one (null elsewhere).
var gate: StarGate
var lanterns: HollowLanterns
var shells: TideShells
var crystals: PushCrystals
var stars: StarTrail
var cosmos: StarSky
var winds: WindStones


## Builds place `place_id` for `walker` (not yet in the tree: add it to the World).
static func make(place_id: String, walker: Tamer, titans: GameTitans) -> PlaceArea:
	var area := PlaceArea.new()
	area.name = "Place" + place_id.to_pascal_case().replace("-", "")
	area.id = place_id
	area.data = PlaceMaps.of(place_id)
	area.tamer = walker
	area._build(titans)
	return area


func _build(titans: GameTitans) -> void:
	_add_ground()
	_add_kit(PlaceKit.marks(self))
	_add_sea()
	_add_edges()
	_add_houses()
	landmarks = _add_kit(PlaceKit.landmarks(self))
	motion = _add_kit(PlaceKit.landmark_motion(self)) as LandmarkMotion
	_add_props()
	_add_trees()
	_add_water()
	terrain = _add_kit(PlaceTerrain.build(self))
	_add_wild_path()
	_add_grass()
	if not PlaceMaps.is_pocket(id):
		_add_sign()
	_add_wild(titans)
	if data.has("gate"):
		gate = StarGate.make(id, at(data["gate"]["at"]), str(data["gate"]["to"]))
		add_child(gate)
	if data.has("lanterns"):
		lanterns = HollowLanterns.make(self)
		add_child(lanterns)
	if data.has("shells"):
		shells = TideShells.make(self)
		add_child(shells)
	if data.has("winds"):
		winds = WindStones.make(self)
		add_child(winds)
	if data.has("crystals"):
		crystals = PushCrystals.make(self)
		add_child(crystals)
	if data.has("cosmos"):
		cosmos = StarSky.make(self, data["cosmos"])
		add_child(cosmos)
	if data.has("stars"):
		stars = StarTrail.make(self)
		add_child(stars)
	if data.has("moon"):
		add_child(MoonPool.make(self, data["moon"]))
	if data.has("storm"):
		add_child(StormClouds.make(self, data["storm"]))
	sounds = _add_kit(PlaceKit.ambient(self)) as PlaceSounds
	_add_kit(TownAnimals.make(self))


## Adds a kit part when the place has it (null: nothing is added) and gives it back.
func _add_kit(part: Node) -> Node:
	if part != null:
		add_child(part)
	return part


func _process(_delta: float) -> void:
	if tamer != null and _grass_material != null:
		_grass_material.set_shader_parameter("tamer_position", tamer.drawn_position())


func at(spot: Vector2) -> Vector3:
	return PlaceMaps.world(id, spot)


func _flat(spot: Vector2) -> Vector2:
	var w: Vector3 = at(spot)
	return Vector2(w.x, w.z)


func _box_shape(size: Vector3, middle: Vector3) -> CollisionShape3D:
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = middle
	return shape


## The ground: one flat slab under the whole place, the grass in the place's colours with its town's
## cobbled paths painted in (as Hearthfield's, PathEdge's edge numbers).
func _add_ground() -> void:
	var rect: Rect2 = PlaceMaps.ground_rect(id)
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	var mesh := MeshInstance3D.new()
	mesh.name = "Grass"
	var plane := PlaneMesh.new()
	plane.size = rect.size
	var isles: Array = data.get("isles", [])
	var paths: Array[Vector4] = []
	for path: Array in PlaceMaps.paths(id):
		var middle: Vector2 = _flat(path[0])
		var half: Vector2 = (path[1] as Vector2) / 2.0
		paths.append(Vector4(middle.x, middle.y, half.x, half.y))
	var look: ShaderMaterial = PlaceKit.ground_material(data, paths) if data.has("ground") else _grass_look(paths)
	var middle3 := Vector3(rect.get_center().x, 0.0, rect.get_center().y)
	if isles.is_empty():
		plane.material = look
		mesh.mesh = plane
		mesh.position = middle3
		# Flat and under everything, so its shadow falls on nothing; drawing it cost Galecrest a tenth of its frame.
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	else:
		mesh.mesh = PlaceIsles.tops(id, isles)
		mesh.material_override = look
		add_child(PlaceIsles.walls(id, isles, data.has("stars")))
		add_child(PlaceIsles.cliffs(id, isles, str(data["isle_model"])))
	ground.add_child(mesh)
	ground.add_child(_box_shape(Vector3(rect.size.x, 2.0, rect.size.y), middle3 + Vector3(0.0, -1.0, 0.0)))
	add_child(ground)


## Hearthfield's grass and cobbles in the place's colours (grass_ground.gdshader).
func _grass_look(paths: Array[Vector4]) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(GROUND_SHADER) as Shader
	GroundPaint.grass(look)
	GroundPaint.paving(look)
	var colours: Array = data["look"]["grass"]
	look.set_shader_parameter("grass_dark", colours[0])
	look.set_shader_parameter("grass_light", colours[1])
	look.set_shader_parameter("grass_dry", colours[2])
	look.set_shader_parameter("paths", paths.slice(0, PathEdge.SHADER_PATHS))
	look.set_shader_parameter("path_count", mini(paths.size(), PathEdge.SHADER_PATHS))
	look.set_shader_parameter("edge_base", PathEdge.EDGE_BASE)
	look.set_shader_parameter("edge_reach", PathEdge.EDGE_REACH)
	look.set_shader_parameter("edge_share", PathEdge.EDGE_SHARE)
	return look


## Shellport's sea past its south hedge (only to look at: the hedge keeps the tamer in).
func _add_sea() -> void:
	var sea: Array = data.get("sea", [])
	if sea.is_empty():
		return
	var mesh := MeshInstance3D.new()
	mesh.name = "Sea"
	var plane := PlaneMesh.new()
	plane.size = sea[1]
	var look := StandardMaterial3D.new()
	look.albedo_color = SEA
	look.roughness = 0.15
	look.metallic_specular = 0.8
	plane.material = look
	mesh.mesh = plane
	mesh.position = at(sea[0]) + Vector3(0.0, LIFT * 2.0, 0.0)
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mesh)


## Hedges in the place's leaf colours, walls of big rocks ("edge": "rock"), nothing drawn ("none"),
## or the place's own model laid along each line ("edge": {model, step, height}: ModelRows,
## PlaceKit.edge_copies). Every kind blocks with the hedge's own box.
func _add_edges() -> void:
	var edges := Node3D.new()
	edges.name = "Edges"
	add_child(edges)
	var kind: String = PlaceKit.edge_kind(data)
	var all: Array[Array] = PlaceMaps.hedges_of(id)
	var rocks: Array[Array] = []
	var own: Array[Array] = []
	for i: int in all.size():
		var middle: Vector3 = PlaceMaps.origin(id) + (all[i][0] as Vector3)
		var size: Vector3 = all[i][1]
		var body := StaticBody3D.new()
		body.name = "Edge%d" % i
		body.position = middle
		body.add_child(_box_shape(size, Vector3.ZERO))
		edges.add_child(body)
		match kind:
			"rock":
				rocks.append_array(_rock_row(middle, size, i))
			"model":
				own.append_array(PlaceKit.edge_copies(data["edge"], middle, size))
			"hedge":
				body.add_child(_hedge_mesh(size))
	if not rocks.is_empty():
		edges.add_child(_props(PropRows.WILD, rocks, "Rocks"))
	if not own.is_empty():
		var walls := ModelRows.new()
		walls.name = "Walls"
		walls.toon = bool((data["edge"] as Dictionary).get("toon", true))
		walls.copies = own
		if PlaceMaps.is_pocket(id):
			walls.cuts = row_cuts()  # Its thickets are heavier than a wall's pieces.
		walls.shadowless = data.get("no_shadow", [])
		edges.add_child(walls)


func _hedge_mesh(size: Vector3) -> MeshInstance3D:
	var leaves := ShaderMaterial.new()
	leaves.shader = load(HEDGE_SHADER) as Shader
	GroundPaint.leaves(leaves)
	leaves.set_shader_parameter("size", size)
	var colours: Array = data["look"]["leaves"]
	leaves.set_shader_parameter("leaf_dark", colours[0])
	leaves.set_shader_parameter("leaf_light", colours[1])
	leaves.set_shader_parameter("leaf_sun", colours[2])
	var box := BoxMesh.new()
	box.size = size
	box.material = leaves
	box.subdivide_width = maxi(int(size.x / HEDGE_STEP), 2)
	box.subdivide_depth = maxi(int(size.z / HEDGE_STEP), 2)
	box.subdivide_height = 1
	var mesh := MeshInstance3D.new()
	mesh.name = "Mesh"
	mesh.mesh = box
	mesh.extra_cull_margin = 0.3
	return mesh


## Big rocks along a wall's line, each turned and sized a little its own way.
func _rock_row(middle: Vector3, size: Vector3, salt: int) -> Array[Array]:
	var along: Vector3 = Vector3.RIGHT if size.x > size.z else Vector3.BACK
	var length: float = maxf(size.x, size.z)
	var count: int = maxi(int(length / ROCK_STEP), 1)
	var out: Array[Array] = []
	for k: int in count + 1:
		var spot: Vector3 = middle + along * (-length / 2.0 + length * k / count)
		spot.y = 0.0
		var wobble: float = sin(k * 2.3 + salt * 1.7)
		out.append(["rock-big", spot, fmod(k * 77.0 + salt * 31.0, 360.0), ROCK_SIZE * (1.0 + 0.15 * wobble)])
	return out


func _props(layout: String, spots: Array[Array], node_name: String) -> PlaceProps:
	var rows := PlaceProps.new()
	rows.name = node_name
	rows.layout = layout
	rows.place_spots = spots
	return rows


## The four buildings: each its model (the shared one, or the place's own: PlaceMaps.building_shape),
## blocking round its doorway as Hearthfield's (TownLayout's parts and Doorway), the doors opened by
## HouseLife, and the building's name over the door (or the place's own words and sign model).
func _add_houses() -> void:
	houses = HouseLife.new()
	houses.name = "Houses"
	houses.tamer = tamer
	for house: Array in (data["houses"] as Array) + (data.get("turned_houses", []) as Array):
		var building: String = house[0]
		var shape: Dictionary = PlaceMaps.building_shape(id, building)
		houses.shapes.append(shape)
		houses.buildings.append(building)
		var body := StaticBody3D.new()
		body.name = "House%s" % building.capitalize()
		body.position = at(house[1])
		body.rotation.y = deg_to_rad(float(house[2])) if house.size() > 2 else 0.0
		var model: Node3D = (load(str(shape["model"])) as PackedScene).instantiate() as Node3D
		model.name = "Model"
		if shape.has("scale"):
			model.scale = Vector3.ONE * float(shape["scale"])
		body.add_child(model)
		var parts: Array[Array] = TownLayout.house_parts_of(shape)
		for p: int in parts.size():
			var part: CollisionShape3D = _box_shape(parts[p][0], parts[p][1])
			part.name = "Shape%d" % p
			body.add_child(part)
		var pocket: Array = TownLayout.doorway_box_of(shape)
		var doorway: CollisionShape3D = _box_shape(pocket[0], pocket[1])
		doorway.name = "Doorway"
		body.add_child(doorway)
		_add_door_sign(body, building, shape)
		houses.add_child(body)
	add_child(houses)


## The words over a building's door (DOOR_SIGNS, or the place's own "sign"; "" for none) and the
## place's own sign model ("sign_model", at "sign_at" from the building's middle: over the door when
## left out).
func _add_door_sign(body: Node3D, building: String, shape: Dictionary) -> void:
	var over_door := Vector3(float(shape["door_x"]), DOOR_SIGN_HEIGHT, float(shape["front"]) + 0.2)
	var text: String = str(shape.get("sign", DOOR_SIGNS.get(building, "")))
	if not text.is_empty():
		var words := _label(text, int(shape.get("sign_size", 64)))
		words.name = "DoorSign"
		words.position = shape.get("sign_at", over_door)
		body.add_child(words)
	if shape.has("sign_model"):
		var path: String = str(shape["sign_model"])
		if not ResourceLoader.exists(path):
			push_warning("PlaceArea: no sign model at %s" % path)
			return
		var board: Node3D = (load(path) as PackedScene).instantiate() as Node3D
		board.name = "SignModel"
		board.position = shape.get("sign_at", over_door) - Vector3(0.0, 0.0, 0.05)
		body.add_child(board)


func _label(text: String, size: int) -> Label3D:
	var words := Label3D.new()
	words.text = text
	words.font_size = size
	words.pixel_size = 0.006
	words.outline_size = 16
	words.modulate = Color(1.0, 0.97, 0.88)
	words.outline_modulate = Color(0.16, 0.12, 0.2)
	words.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	return words


## The town's props (PropRows' TOWN models) and the wild area's rocks, logs, flowers and reeds, each
## blocking as Hearthfield's do (TownLayout.PROP_BLOCKS, WildLayout.PROP_BLOCKS).
func _add_props() -> void:
	var town: Array[Array] = []
	var own: Array[Array] = []
	var blocks := Node3D.new()
	blocks.name = "PropBlocks"
	add_child(blocks)
	for entry: Variant in data["props"]:
		var prop: Dictionary = PlaceKit.prop_spec(entry)
		var middle: Vector3 = at(prop["at"])
		var turned: float = prop["turn"]
		var size: float = prop["scale"]
		if PlaceKit.is_shared_prop(prop):
			town.append([prop["model"], middle, turned] if is_equal_approx(size, 1.0) else [prop["model"], middle, turned, size])
		else:
			var path: String = str(prop["model"])
			if not path.begins_with("res://"):
				path = PropRows.FOLDERS[PropRows.TOWN] % path
			own.append([path, PropRows.spot_transform([path, middle, turned, size]), prop["tint"]])
		_block_prop(blocks, prop, middle)
	if not own.is_empty():
		own_props = ModelRows.new()
		own_props.name = "OwnProps"
		own_props.copies = own
		own_props.cuts = row_cuts()
		own_props.shadowless = data.get("no_shadow", [])
		add_child(own_props)
	if not PlaceMaps.is_pocket(id):
		town.append(["sign", PlaceMaps.sign(id), 0.0])
		var sign_box: AABB = TownLayout.prop_box("sign", PlaceMaps.sign(id), 0.0)
		_block(blocks, sign_box.get_center(), sign_box.size, 0.0)
	add_child(_props(PropRows.TOWN, town, "Props"))
	var wild: Array[Array] = []
	for rock: Array in data["rocks"]:
		var foot: Vector3 = at(rock[1])
		var turned: float = float(rock[2])
		var size: float = float(rock[3])
		wild.append([rock[0], foot, turned, size])
		if WildLayout.PROP_BLOCKS.has(rock[0]):
			var block: Array = WildLayout.PROP_BLOCKS[rock[0]]
			var offset: Vector3 = (block[1] as Vector3) * size
			_block(blocks, foot + offset, (block[0] as Vector3) * size, deg_to_rad(turned))
	add_child(_props(PropRows.WILD, wild, "WildProps"))


## The place's "cuts" (z from its middle) in this node's space, for its rows of own props and trees.
func row_cuts() -> Array[float]:
	var out: Array[float] = []
	for z: Variant in data.get("cuts", []):
		out.append(at(Vector2(0.0, float(z))).z)
	return out


## The box prop `prop` blocks: its own "block" (size, its middle "block_at" from the foot, turned
## with it), or a shared model's (TownLayout.PROP_BLOCKS, sized with it); none for an own model
## without one.
func _block_prop(blocks: Node3D, prop: Dictionary, middle: Vector3) -> void:
	var size: float = prop["scale"]
	var turned: float = prop["turn"]
	var own_box: Vector3 = prop["block"]
	if own_box != Vector3.ZERO:
		var offset: Vector3 = prop["block_at"] if prop["block_at"] != Vector3.INF else Vector3(0.0, own_box.y / 2.0, 0.0)
		_block(blocks, middle + offset.rotated(Vector3.UP, deg_to_rad(turned)), own_box, deg_to_rad(turned))
		return
	if not TownLayout.PROP_BLOCKS.has(str(prop["model"])):
		return
	var box: AABB = TownLayout.prop_box(str(prop["model"]), middle, turned)
	if is_equal_approx(size, 1.0):
		_block(blocks, box.get_center(), box.size, 0.0)
	else:
		var foot := Vector3(middle.x, 0.0, middle.z)
		_block(blocks, foot + (box.get_center() - foot) * size, box.size * size, 0.0)


func _block(parent: Node3D, middle: Vector3, size: Vector3, turned: float) -> void:
	var body := StaticBody3D.new()
	body.name = "Block%d" % parent.get_child_count()
	body.position = middle
	body.rotation.y = turned
	body.add_child(_box_shape(size, Vector3.ZERO))
	parent.add_child(body)


## The trees, in the style (LookProps' far tree, as StoryTrees'), each blocking at its trunk.
## The place's own kinds of tree (the world kit's tree entries with a "kind": a shared tree, bush
## or model of its own) are drawn by ModelRows (OwnTrees), their trunks under OwnTreeTrunks; the
## style trees keep Trees' bodies in their own order (SeeThrough fades them by index).
func _add_trees() -> void:
	var spots: Array[Transform3D] = []
	var trunks := Node3D.new()
	trunks.name = "Trees"
	add_child(trunks)
	var own: Array[Array] = []
	var own_trunks: Node3D = null
	var trees: Array = data["trees"]
	for i: int in trees.size():
		var tree: Dictionary = PlaceKit.tree_spec(trees[i], i)
		var foot: Vector3 = at(tree["at"])
		var kind: String = str(tree["kind"])
		var turn: Basis = Basis(Vector3.UP, deg_to_rad(float(tree["turn"])))
		if kind == "style":
			var size: float = float(tree["size"]) if float(tree["size"]) > 0.0 else TREE_SIZE * (1.0 + 0.1 * sin(i * 1.9))
			spots.append(Transform3D(turn.scaled(Vector3.ONE * size), foot - Vector3(0.0, LookProps.SINK * size, 0.0)))
			# Every style tree has its body, in order (SeeThrough finds tree i's at child i); one that
			# does not block has its shape off.
			var body: StaticBody3D = _trunk("Tree%d" % trunks.get_child_count(), foot, float(tree["radius"]))
			(body.get_child(0) as CollisionShape3D).disabled = not bool(tree["block"])
			trunks.add_child(body)
			continue
		var grow: float = float(tree["size"]) if float(tree["size"]) > 0.0 else 1.0
		own.append([PlaceKit.tree_model(kind), Transform3D(turn.scaled(Vector3.ONE * grow), foot), Color.WHITE])
		if bool(tree["block"]):
			if own_trunks == null:
				own_trunks = Node3D.new()
				own_trunks.name = "OwnTreeTrunks"
				add_child(own_trunks)
			own_trunks.add_child(_trunk("Tree%d" % own_trunks.get_child_count(), foot, float(tree["radius"])))
	if not own.is_empty():
		own_trees = ModelRows.new()
		own_trees.name = "OwnTrees"
		own_trees.toon = false
		own_trees.copies = own
		own_trees.cuts = row_cuts()
		own_trees.shadowless = data.get("no_shadow", [])
		add_child(own_trees)
	if spots.is_empty():
		return
	_tree_spots = spots
	_tree_rows = LookProps.trees("TreeRows", spots, true, true, Vector2.ZERO, false)
	add_child(_tree_rows)
	_tree_where.resize(spots.size())
	var groups: Array[Array] = LookLod.cells(spots)
	for k: int in groups.size():
		for j: int in (groups[k] as Array).size():
			_tree_where[groups[k][j]] = Vector2i(k, j)


func _trunk(node_name: String, foot: Vector3, radius: float) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = node_name
	body.position = foot
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var trunk := CylinderShape3D.new()
	trunk.radius = radius
	trunk.height = 3.0
	shape.shape = trunk
	shape.position = Vector3(0.0, 1.5, 0.0)
	body.add_child(shape)
	return body


## The landmarks that block, each as [its box in the world, its node] (SeeThrough fades them).
func landmark_boxes() -> Array[Array]:
	var out: Array[Array] = []
	if landmarks == null:
		return out
	var list: Array = data.get("landmarks", [])
	for i: int in landmarks.get_child_count():
		var mark: Dictionary = list[i]
		if not mark.has("block"):
			continue
		var node: Node3D = landmarks.get_child(i) as Node3D
		var size: Vector3 = mark["block"]
		var middle: Vector3 = mark.get("block_at", Vector3(0.0, size.y / 2.0, 0.0))
		out.append([node.global_transform * AABB(middle - size / 2.0, size), node])
	return out


func tree_count() -> int:
	return _tree_spots.size()


## The box round tree `index`'s drawn crown, in the world (what SeeThrough watches).
func crown_box(index: int) -> AABB:
	return _tree_spots[index] * (LookProps.meshes().Tree_FarCrown as Mesh).get_aabb()


## Draws tree `index` `amount` see-through (0 solid), as StoryTrees.set_faded.
func set_tree_faded(index: int, amount: float) -> void:
	var at: Vector2i = _tree_where[index]
	for kind: String in ["FarTrunks", "FarCrowns"]:
		var row: MultiMeshInstance3D = _tree_rows.get_node_or_null("%s%d" % [kind, at.x]) as MultiMeshInstance3D
		if row != null:
			row.multimesh.set_instance_custom_data(at.y, Color(amount, 0.0, 0.0, 0.0))


## Ponds: still water the tamer stops at.
func _add_water() -> void:
	for i: int in (data["water"] as Array).size():
		var pond: Array = data["water"][i]
		var middle: Vector3 = at(pond[0])
		var radius: float = pond[1]
		var mesh := MeshInstance3D.new()
		mesh.name = "Pond%d" % i
		var disc := CylinderMesh.new()
		disc.top_radius = radius
		disc.bottom_radius = radius
		disc.height = 0.02
		disc.radial_segments = 40
		var look := ShaderMaterial.new()
		look.shader = load(PlaceKit.POND_SHADER) as Shader
		GroundPaint.water(look)
		look.set_shader_parameter("pond_middle", Vector2(middle.x, middle.z))
		look.set_shader_parameter("shore_radius", radius)
		disc.material = look
		mesh.mesh = disc
		mesh.position = middle + Vector3(0.0, LIFT, 0.0)
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mesh)
		var edge := StaticBody3D.new()
		edge.name = "PondEdge%d" % i
		edge.position = middle
		var shape := CollisionShape3D.new()
		shape.name = "Shape"
		var round_edge := CylinderShape3D.new()
		round_edge.radius = radius - PlaceMaps.WATER_BLOCK
		round_edge.height = 4.0
		shape.shape = round_edge
		edge.add_child(shape)
		add_child(edge)


## The wild area's dirt path: a flat strip along each stretch, round at the corners (nothing on sand, which keeps no path,
## nothing where the ground is islands in the air, and nothing where the place's own marks paint it: "ground" "trail" false).
func _add_wild_path() -> void:
	var ground: Dictionary = data.get("ground", {})
	if data.has("isles") or bool(ground.get("sand", false)) or not bool(ground.get("trail", true)):
		return
	var corners: Array = data["wild_path"]
	var line := PackedVector2Array()
	for corner: Vector2 in corners:
		line.append(_flat(corner))
	if line.size() > PATH_POINTS:
		push_error("PlaceArea: %s's wild path has %d corners, earth_path.gdshader holds %d; the rest is not painted" % [data.get("id", "?"), line.size(), PATH_POINTS])
		line.resize(PATH_POINTS)
	var look := ShaderMaterial.new()
	look.shader = load(PATH_SHADER) as Shader
	GroundPaint.grass(look)
	look.set_shader_parameter("points", line)
	look.set_shader_parameter("point_count", line.size())
	look.set_shader_parameter("half_width", PlaceMaps.WILD_PATH_WIDTH / 2.0)
	look.set_shader_parameter("dirt", data["look"]["dirt"])
	# The painted edge wanders up to this far past the path's own width (earth_path.gdshader).
	var room: float = 0.5
	var path := Node3D.new()
	path.name = "WildPath"
	add_child(path)
	for i: int in corners.size() - 1:
		var a: Vector3 = at(corners[i])
		var b: Vector3 = at(corners[i + 1])
		var strip := MeshInstance3D.new()
		strip.name = "Stretch%d" % i
		var plane := PlaneMesh.new()
		plane.size = Vector2(PlaceMaps.WILD_PATH_WIDTH + room * 2.0, a.distance_to(b))
		plane.material = look
		strip.mesh = plane
		strip.position = (a + b) / 2.0 + Vector3(0.0, LIFT, 0.0)
		strip.rotation.y = atan2(b.x - a.x, b.z - a.z)
		strip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		path.add_child(strip)
		var corner := MeshInstance3D.new()
		corner.name = "Corner%d" % i
		var disc := CylinderMesh.new()
		disc.top_radius = PlaceMaps.WILD_PATH_WIDTH / 2.0 + room
		disc.bottom_radius = PlaceMaps.WILD_PATH_WIDTH / 2.0 + room
		disc.height = 0.01
		disc.material = look
		corner.mesh = disc
		corner.position = b + Vector3(0.0, LIFT, 0.0)
		corner.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		path.add_child(corner)


## The tall grass patches: TallGrass's clumps and shader, on flat ground, bending away from the tamer.
func _add_grass() -> void:
	_grass_material = ShaderMaterial.new()
	_grass_material.shader = load(GRASS_SHADER) as Shader
	_grass_material.set_shader_parameter("bend_radius", TallGrass.BEND_RADIUS)
	_grass_material.set_shader_parameter("bend_strength", TallGrass.BEND_STRENGTH)
	var clump: ArrayMesh = TallGrass.clump_mesh()
	var node := Node3D.new()
	node.name = "TallGrass"
	add_child(node)
	var patches: Array = data["grass"]
	var tint: Color = data["look"].get("tall_grass", Color.WHITE)
	for i: int in patches.size():
		var spots: Array[Transform3D] = grass_spots(_flat(patches[i][0]), patches[i][1], i)
		var multi := MultiMesh.new()
		multi.transform_format = MultiMesh.TRANSFORM_3D
		multi.use_custom_data = true
		# White instance colours: the Compatibility renderer (opengl3) reads the vertex colour as black
		# when custom data is on and instance colours are off, and the grass goes black.
		multi.use_colors = true
		multi.mesh = clump
		multi.instance_count = spots.size()
		for k: int in spots.size():
			multi.set_instance_transform(k, spots[k])
			multi.set_instance_color(k, Color.WHITE)
			var light: float = 0.86 + 0.26 * fposmod(sin(k * 12.9898) * 43758.5453, 1.0)
			var warm: float = fposmod(sin(k * 78.233 + 1.3) * 43758.5453, 1.0)
			multi.set_instance_custom_data(k, Color(light * tint.r * (0.94 + 0.12 * warm), light * tint.g, light * tint.b * (0.88 + 0.14 * (1.0 - warm))))
		var patch := MultiMeshInstance3D.new()
		patch.name = "Patch%d" % i
		patch.multimesh = multi
		patch.material_override = _grass_material
		patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(patch)


## Where the clumps of a patch round `middle` (the world's x, z) and `size` stand: one per cell,
## moved about in it, thinning out towards a rounded edge (TallGrass.outline_distance).
static func grass_spots(middle: Vector2, size: Vector2, salt: int) -> Array[Transform3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = TallGrass.SEED + salt * 131
	var out: Array[Transform3D] = []
	var columns: int = maxi(roundi(size.x / GRASS_SPACING), 1)
	var rows: int = maxi(roundi(size.y / GRASS_SPACING), 1)
	var cell := Vector2(size.x / columns, size.y / rows)
	for row: int in rows:
		for col: int in columns:
			var x: float = middle.x - size.x / 2.0 + (col + rng.randf()) * cell.x
			var z: float = middle.y - size.y / 2.0 + (row + rng.randf()) * cell.y
			var turn: float = rng.randf() * TAU
			var grow: float = rng.randf_range(0.8, 1.2)
			var inside: float = -TallGrass.outline_distance(Vector2(x, z), middle, size / 2.0)
			if rng.randf() > smoothstep(0.0, TallGrass.FRAY, inside):
				continue
			out.append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * grow), Vector3(x, 0.0, z)))
	return out


## The words over the signpost: where it goes, and the place's own words under it ("signpost":
## {"words": [...]}).
func _add_sign() -> void:
	var lines: Array = ["Signpost"] + ((data.get("signpost", {}) as Dictionary).get("words", []) as Array)
	var words := _label("\n".join(lines), 56)
	words.name = "SignWords"
	# Turned to the camera whole (it looks down steeply: an upright label is squashed until its lines run into
	# each other), the lines spaced and growing upward from the post.
	words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	words.line_spacing = 10.0
	words.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	words.position = PlaceMaps.sign(id) + Vector3(0.0, 2.0, 0.0)
	add_child(words)


## The wild titans: the place's own pool, levels, homes and tall grass (WildLife, on flat ground).
func _add_wild(titans: GameTitans) -> void:
	wild = WildLife.new()
	wild.place = id
	wild.tamer = tamer
	wild.titans = titans
	for home: Vector2 in data["homes"]:
		wild.homes.append(_flat(home))
	for species: String in data["pool"]:
		wild.pool.append(species)
	wild.levels = data["levels"]
	for patch: Array in data["grass"]:
		wild.grass.append([_flat(patch[0]), patch[1]])
	var o: Vector3 = PlaceMaps.origin(id)
	if PlaceMaps.is_pocket(id):
		var walk: Rect2 = data["walk"]
		wild.bounds = Rect2(walk.position + Vector2(o.x, o.z), walk.size)
		add_child(wild)
		return
	wild.bounds = Rect2(o.x - PlaceMaps.WILD_HALF, o.z + PlaceMaps.WILD_NORTH, 2.0 * PlaceMaps.WILD_HALF,
			-PlaceMaps.WILD_NORTH - PlaceMaps.TOWN_HALF)
	add_child(wild)
