extends SceneBuilder
## Builds scenes/story/story.tscn: Story Mode's first town and, behind its gate, the wild area, with
## the tamer, the follow camera, the on-screen stick and Back. Where things stand comes from
## TownLayout (scripts/story/town_layout.gd) and WildLayout (scripts/story/wild_layout.gd); both are
## one scene, so walking through the open gate needs no loading.
## Run: godot --headless --script scenes/story/build_story.gd

const SCENE_PATH: String = "res://scenes/story/story.tscn"

const SHADERS: String = "res://assets/story/shaders/%s.gdshader"
## The tamer's look: model, skeleton and moves (made by scripts/story/blender/build_tamer.py), and
## its bike (scripts/story/blender/build_bike.py).
const TAMER_MODEL: String = "res://assets/story/tamer/tamer.glb"
const BIKE_MODEL: String = "res://assets/story/tamer/bike.glb"

## The tamer's size (a capsule 1.6 m tall).
const TAMER_RADIUS: float = 0.35
const TAMER_HEIGHT: float = 1.6
## On the bike it blocks with a longer shape lying along its way: a capsule this long and wide,
## held off the ground so kerbs and the paths' edges do not catch it.
const BIKE_LENGTH: float = 1.5
const BIKE_RADIUS: float = 0.32
const BIKE_SHAPE_HEIGHT: float = 0.62
## The dust puffs at a running tamer's feet.
const DUST_COLOR: Color = Color(0.72, 0.63, 0.5, 0.55)
## A hedge's mesh is divided this often along its length (m), for its rounded, lumpy shape.
const HEDGE_STEP: float = 2.5
## The bridge's walking surface is this many flat pieces along its arch.
const DECK_PIECES: int = 32


func _initialize() -> void:
	var root := Control.new()
	root.name = "Story"
	root.set_script(load("res://scripts/story/story.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "story"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var world := Node3D.new()
	world.name = "World"
	screen.add_child(world)
	_add_sky_and_sun(world)
	_add_ground(world)
	_add_hedges(world)
	_add_houses(world)
	_add_trees(world)
	_add_bushes(world)
	_add_gate(world)
	_add_landmarks(world)
	_add_props(world)
	_add_ground_cover(world)
	_add_hearth_scenery(world)
	_add_wild(world)
	_add_rooms(world)
	_add_tamer(world)
	_add_ground_marks(world)
	_add_camera(world)
	_add_sound(world)
	_add_hearth_sounds(world)
	var see_through := Node.new()
	see_through.name = "SeeThrough"
	see_through.set_script(load("res://scripts/story/see_through.gd"))
	screen.add_child(see_through)
	# Walking in and out of the buildings (BuildingDoors: the fade, the room camera).
	var doors := Node.new()
	doors.name = "Doors"
	doors.set_script(load("res://scripts/story/building_doors.gd"))
	screen.add_child(doors)
	# The rooms' people, the card wall and beds from the save, the shop counter (RoomLife).
	var room_life := Node.new()
	room_life.name = "RoomLife"
	room_life.set_script(load("res://scripts/story/room_life.gd"))
	screen.add_child(room_life)
	var stick := Control.new()
	stick.name = "TouchStick"
	stick.set_script(load("res://scripts/story/touch_stick.gd"))
	stick.set_anchors_preset(Control.PRESET_FULL_RECT)
	stick.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.add_child(stick)
	var ride := Control.new()
	ride.name = "RideButton"
	ride.set_script(load("res://scripts/story/ride_button.gd"))
	ride.set_anchors_preset(Control.PRESET_FULL_RECT)
	ride.mouse_filter = Control.MOUSE_FILTER_IGNORE
	screen.add_child(ride)
	# Every section shows its name at the top (tests/test_menu.gd checks it).
	screen.add_child(ScreenKit.title(GameRouter.TITLES["story"]))
	save_scene(screen, SCENE_PATH)


func _shaded(shader: String) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load(SHADERS % shader) as Shader
	return m


func _add_sky_and_sun(world: Node3D) -> void:
	var env_node := WorldEnvironment.new()
	env_node.name = "WorldEnvironment"
	var env := Environment.new()
	env.background_mode = Environment.BG_SKY
	var sky := Sky.new()
	sky.sky_material = _shaded("town_sky")
	# The sky changes once a second (DayCycle.SKY_STEPS): its light is redrawn then, spread over a
	# few frames, never every frame.
	sky.process_mode = Sky.PROCESS_MODE_INCREMENTAL
	sky.radiance_size = DayCycle.SKY_LIGHT_SIZE
	env.sky = sky
	# The shade's light: a colour DayCycle sets for the time of day (soft blue at noon, a calm blue at
	# night), most of it by direction from the sky's small light picture (DayCycle.SKY_SHADE).
	env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
	env.ambient_light_sky_contribution = DayCycle.SKY_SHADE
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	# The style's tonemap, haze and grade (LookLight, docs/art-style.md "Light and shadow"); DayCycle
	# sets the haze's colour, the exposure and the colourfulness for the time of day.
	LookLight.grade(env)
	# Without the look test's glow and the haze's aerial perspective (both barely seen from Story
	# Mode's camera): they cost about 0.1 to 0.2 ms a frame on the GTX 1060.
	env.glow_enabled = false
	env.fog_aerial_perspective = 0.0
	env.fog_depth_end = DayCycle.HAZE_END
	env_node.environment = env
	world.add_child(env_node)

	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.shadow_enabled = true
	# Two shadow splits that cover only what the camera sees (about 40 m), blended where they
	# meet; with the soft filter StoryScreen switches on, shadow edges stay smooth, not stair-stepped.
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 42.0
	sun.directional_shadow_split_1 = 0.45
	sun.directional_shadow_blend_splits = true
	sun.directional_shadow_fade_start = 0.9
	sun.shadow_blur = 2.4
	sun.light_angular_distance = LookLight.SUN_SIZE
	sun.shadow_bias = 0.06
	sun.shadow_normal_bias = 1.8
	# Where the sun stands and how it shines come from DayCycle (it moves through the day); the scene
	# starts at the time Story Mode opens with, so the first frame is already right.
	sun.transform = Transform3D(Basis.looking_at(-DayCycle.light_direction(DayCycle.START_TIME), Vector3.UP), Vector3.ZERO)
	world.add_child(sun)
	var opening: Dictionary = DayCycle.values_at(DayCycle.START_TIME)
	sun.light_energy = opening.energy
	sun.light_color = opening.light
	env.ambient_light_color = opening.ambient
	env.ambient_light_energy = opening.ambient_energy
	env.fog_light_color = opening.fog
	env.tonemap_exposure = opening.exposure
	env.adjustment_saturation = opening.saturation
	world.add_child(_day_cycle())


## The time of day (scripts/story/day_cycle.gd) and the small warm light it keeps over the tamer at
## night (no shadow; hidden by day).
func _day_cycle() -> Node:
	var day := Node.new()
	day.name = "DayCycle"
	day.set_script(load("res://scripts/story/day_cycle.gd"))
	var lamp := OmniLight3D.new()
	lamp.name = "NightLight"
	lamp.shadow_enabled = false
	lamp.light_color = DayCycle.NIGHT_LIGHT_COLOUR
	lamp.light_energy = 0.0
	lamp.omni_range = DayCycle.NIGHT_LIGHT_RANGE
	lamp.visible = false
	day.add_child(lamp)
	return day


func _box_body(name: String, middle: Vector3, size: Vector3, material: Material) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = name
	body.position = middle
	var mesh := MeshInstance3D.new()
	mesh.name = "Mesh"
	var box := BoxMesh.new()
	box.size = size
	box.material = material
	mesh.mesh = box
	body.add_child(mesh)
	body.add_child(_box_shape(size, Vector3.ZERO))
	return body


## A hedge: blocks as the box `size` round `middle`; looks like a soft, lumpy hedge
## (hedge_leaves.gdshader rounds the box's lightly divided mesh: one division every HEDGE_STEP m
## along it, two across, one up).
func _hedge(name: String, middle: Vector3, size: Vector3) -> StaticBody3D:
	var leaves: ShaderMaterial = _shaded("hedge_leaves")
	GroundPaint.leaves(leaves)
	leaves.set_shader_parameter("size", size)
	var body: StaticBody3D = _box_body(name, middle, size, leaves)
	var box: BoxMesh = (body.get_node("Mesh") as MeshInstance3D).mesh as BoxMesh
	box.subdivide_width = maxi(int(size.x / HEDGE_STEP), 2)
	box.subdivide_depth = maxi(int(size.z / HEDGE_STEP), 2)
	box.subdivide_height = 1
	# The clumps bulge past the box a little.
	(body.get_node("Mesh") as MeshInstance3D).extra_cull_margin = 0.3
	return body


func _box_shape(size: Vector3, offset: Vector3) -> CollisionShape3D:
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	shape.position = offset
	return shape


func _add_ground(world: Node3D) -> void:
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	var mesh := MeshInstance3D.new()
	mesh.name = "Grass"
	# From the north hedge (where the wild area's ground starts) to far south of the town.
	var depth: float = TownLayout.GROUND_SIZE / 2.0 - TownLayout.GROUND_NORTH
	var middle_z: float = TownLayout.GROUND_NORTH + depth / 2.0
	var plane := PlaneMesh.new()
	plane.size = Vector2(TownLayout.GROUND_SIZE, depth)
	# The cobbled paths are painted into the grass (PathEdge), with a broken, mossy edge.
	var look: ShaderMaterial = _shaded("grass_ground")
	GroundPaint.grass(look)
	GroundPaint.paving(look)
	PathEdge.apply(look)
	# Hearthfield's own paths and marks (HearthGround: brick, gravel and rail ties, kerbs, crosswalk).
	HearthGround.apply(look)
	plane.material = look
	mesh.mesh = plane
	mesh.position = Vector3(0.0, 0.0, middle_z)
	ground.add_child(mesh)
	# A thick slab, so nothing can sink through the grass.
	ground.add_child(_box_shape(Vector3(TownLayout.GROUND_SIZE, 2.0, depth), Vector3(0.0, -1.0, middle_z)))
	world.add_child(ground)


func _add_hedges(world: Node3D) -> void:
	var hedges := Node3D.new()
	hedges.name = "Hedges"
	world.add_child(hedges)
	var all: Array[Array] = TownLayout.hedges()
	for i: int in all.size():
		hedges.add_child(_hedge("Hedge%d" % i, all[i][0], all[i][1]))


func _piece(model: String) -> Node3D:
	var packed: PackedScene = load(TownPieces.path(model))
	var node: Node3D = packed.instantiate() as Node3D
	node.name = "Model"
	return node


func _add_houses(world: Node3D) -> void:
	var houses := Node3D.new()
	houses.name = "Houses"
	# Chimney smoke and the doors that open (HouseLife adds the smoke when the town opens).
	houses.set_script(load("res://scripts/story/house_life.gd"))
	world.add_child(houses)
	for i: int in TownLayout.HOUSES.size():
		var entry: Array = TownLayout.HOUSES[i]
		var body := StaticBody3D.new()
		body.name = "House%d" % i
		body.position = entry[1]
		body.rotation.y = deg_to_rad(float(entry[2]))
		var model: Node3D = (load(str(TownLayout.house_shape(i)["model"])) as PackedScene).instantiate() as Node3D
		model.name = "Model"
		body.add_child(model)
		# The footprint blocks in parts round the doorway; "Doorway" fills the doorway while the door
		# is shut (HouseLife opens it for a tamer on foot).
		var parts: Array[Array] = TownLayout.house_parts(i)
		for p: int in parts.size():
			var part: CollisionShape3D = _box_shape(parts[p][0], parts[p][1])
			part.name = "Shape%d" % p
			body.add_child(part)
		var pocket: Array = TownLayout.doorway_box(i)
		var doorway: CollisionShape3D = _box_shape(pocket[0], pocket[1])
		doorway.name = "Doorway"
		body.add_child(doorway)
		houses.add_child(body)


func _add_trees(world: Node3D) -> void:
	var trees := Node3D.new()
	trees.name = "Trees"
	world.add_child(trees)
	# What they look like is World/TreeRows (StoryTrees, every tree in the style); here only what
	# blocks: the trunk of each tree inside the hedge.
	for i: int in TownLayout.TREES.size():
		var body := StaticBody3D.new()
		body.name = "Tree%d" % i
		body.position = TownLayout.TREES[i]
		var shape := CollisionShape3D.new()
		shape.name = "Shape"
		var trunk := CylinderShape3D.new()
		trunk.radius = TownLayout.TREE_RADIUS
		trunk.height = 3.0
		shape.shape = trunk
		shape.position = Vector3(0.0, 1.5, 0.0)
		body.add_child(shape)
		trees.add_child(body)
	var rows := Node3D.new()
	rows.name = "TreeRows"
	rows.set_script(load("res://scripts/story/story_trees.gd"))
	world.add_child(rows)


## The free-standing bushes (TownPieces.BUSHES), each turned its own way; one taller than the
## tamer's knee blocks like a tree.
func _add_bushes(world: Node3D) -> void:
	var bushes := Node3D.new()
	bushes.name = "Bushes"
	world.add_child(bushes)
	for i: int in TownPieces.BUSHES.size():
		var spot: Array = TownPieces.BUSHES[i]
		var size: float = float(spot[1])
		var body := StaticBody3D.new()
		body.name = "Bush%d" % i
		body.position = spot[0]
		body.rotation.y = deg_to_rad(fposmod(i * 67.0, 360.0))
		var model: Node3D = _piece(TownPieces.BUSH)
		model.scale = Vector3.ONE * size
		body.add_child(model)
		var height: float = TownPieces.BUSH_HEIGHT * size
		if height > TownPieces.KNEE:
			var shape := CollisionShape3D.new()
			shape.name = "Shape"
			var blocker := CylinderShape3D.new()
			blocker.radius = TownPieces.BUSH_RADIUS * size * TownPieces.BUSH_BLOCK
			blocker.height = height
			shape.shape = blocker
			shape.position = Vector3(0.0, height / 2.0, 0.0)
			body.add_child(shape)
		bushes.add_child(body)


## The gate (scripts/story/gate.gd swings its doors): the posts always block, the "Doors" body
## blocks the doorway until the doors are open.
func _add_gate(world: Node3D) -> void:
	var gate := StaticBody3D.new()
	gate.name = "Gate"
	gate.set_script(load("res://scripts/story/gate.gd"))
	gate.position = TownLayout.GATE_POSITION
	# Hearthfield's deer arch (the same skeleton and posts as the plain gate), or the plain gate.
	var arch: String = HearthTown.model(HearthTown.GATE_MODEL)
	if ResourceLoader.exists(arch):
		var arch_model: Node3D = (load(arch) as PackedScene).instantiate() as Node3D
		arch_model.name = "Model"
		gate.add_child(arch_model)
	else:
		gate.add_child(_piece(TownPieces.GATE))
	var post: Vector3 = TownLayout.GATE_POST_SIZE
	for side: float in [-1.0, 1.0]:
		var shape: CollisionShape3D = _box_shape(post, Vector3(side * TownLayout.GATE_POST_X, post.y / 2.0, 0.0))
		shape.name = "PostLeft" if side < 0.0 else "PostRight"
		gate.add_child(shape)
	var doors := StaticBody3D.new()
	doors.name = "Doors"
	doors.add_child(_box_shape(Vector3(TownLayout.GATE_OPENING, 2.3, 0.3), Vector3(0.0, 1.15, 0.0)))
	gate.add_child(doors)
	world.add_child(gate)


## The small props: PropRows draws them at run time (one MultiMesh per model); each one that is
## placed gets its own StaticBody3D here, so it blocks the tamer.
func _add_props(world: Node3D) -> void:
	var props := Node3D.new()
	props.name = "Props"
	props.set_script(load("res://scripts/story/prop_rows.gd"))
	props.set("layout", PropRows.TOWN)
	props.set("cell_size", TownLayout.PROP_CELL)
	props.set("flat_models", TownLayout.FLAT_PROPS)
	world.add_child(props)
	var spots: Array[Array] = TownLayout.prop_spots()
	for i: int in spots.size():
		var spot: Array = spots[i]
		if not TownLayout.prop_blocks(spot[0]):
			continue
		var box: AABB = TownLayout.prop_box(spot[0], spot[1], spot[2])
		var body := StaticBody3D.new()
		body.name = "Block%d" % i
		body.position = box.get_center()
		body.add_child(_box_shape(box.size, Vector3.ZERO))
		props.add_child(body)


## Hearthfield's railway, creek and pool, string lights and backdrop (HearthScenery builds their meshes
## when the town opens); here what blocks: the rail bank, the creek either side of the footbridge, the pool.
func _add_hearth_scenery(world: Node3D) -> void:
	var scenery := Node3D.new()
	scenery.name = "HearthScenery"
	scenery.set_script(load("res://scripts/story/hearth_scenery.gd"))
	world.add_child(scenery)
	var edges := StaticBody3D.new()
	edges.name = "Edges"
	var boxes: Array[Array] = HearthScenery.blocks()
	for i: int in boxes.size():
		var shape: CollisionShape3D = _box_shape(boxes[i][1], boxes[i][0])
		shape.name = "Block%d" % i
		edges.add_child(shape)
	var pool: Array = HearthScenery.pool_block()
	var round_edge := CylinderShape3D.new()
	round_edge.radius = float(pool[1])
	round_edge.height = 1.2
	var pool_shape := CollisionShape3D.new()
	pool_shape.name = "Pool"
	pool_shape.shape = round_edge
	pool_shape.position = pool[0]
	edges.add_child(pool_shape)
	scenery.add_child(edges)


## Grass tufts and wild flowers, scattered at run time by GroundCover.
func _add_ground_cover(world: Node3D) -> void:
	var cover := Node3D.new()
	cover.name = "GroundCover"
	cover.set_script(load("res://scripts/story/ground_cover.gd"))
	world.add_child(cover)


## The wild area north of the gate: its rolling ground and pond, the river and its bridge, hedges,
## the cliff, props, big trees, the forest round it, short and tall grass.
func _add_wild(world: Node3D) -> void:
	var ground := StaticBody3D.new()
	ground.name = "WildGround"
	ground.set_script(load("res://scripts/story/wild_ground.gd"))
	world.add_child(ground)
	var edges := Node3D.new()
	edges.name = "WildEdges"
	world.add_child(edges)
	var hedges: Array[Array] = WildLayout.hedges()
	for i: int in hedges.size():
		edges.add_child(_hedge("Hedge%d" % i, hedges[i][0], hedges[i][1]))
	var cliff := StaticBody3D.new()
	cliff.name = "Cliff"
	var cliff_box: AABB = WildLayout.cliff_box()
	cliff.add_child(_box_shape(cliff_box.size, cliff_box.get_center()))
	edges.add_child(cliff)
	# The tamer stops at the water's edge.
	var pond := StaticBody3D.new()
	pond.name = "PondEdge"
	pond.position = Vector3(WildLayout.POND_MIDDLE.x, 0.0, WildLayout.POND_MIDDLE.z)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var round_edge := CylinderShape3D.new()
	round_edge.radius = WildLayout.POND_BLOCK
	round_edge.height = 4.0
	shape.shape = round_edge
	pond.add_child(shape)
	edges.add_child(pond)
	_add_river(world)
	_add_wild_props(world)
	_add_wild_trees(world)
	for part: Array in [["WildCover", "wild_cover"], ["TallGrass", "tall_grass"]]:
		var node := Node3D.new()
		node.name = part[0]
		node.set_script(load("res://scripts/story/%s.gd" % part[1]))
		world.add_child(node)


## The river (World/River): its flowing water (RiverWater makes the ribbon when Story Mode opens),
## the boxes that stop the tamer at its water's edge and the bridge's rails (Edges), and the
## bridge's deck the tamer walks and rides on (Deck: the arch WildLayout.deck_height() gives, the
## same numbers the bridge model is built to; PropRows draws the model, WildProps/RowBridge).
func _add_river(world: Node3D) -> void:
	var river := Node3D.new()
	river.name = "River"
	world.add_child(river)
	var water := MeshInstance3D.new()
	water.name = "Water"
	water.set_script(load("res://scripts/story/river_water.gd"))
	river.add_child(water)
	var edges := StaticBody3D.new()
	edges.name = "Edges"
	var boxes: Array[Array] = WildLayout.river_blocks()
	boxes.append_array(WildLayout.bridge_rails())
	for i: int in boxes.size():
		var box := BoxShape3D.new()
		box.size = boxes[i][1]
		var shape := CollisionShape3D.new()
		shape.name = "Block%d" % i
		shape.shape = box
		shape.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(float(boxes[i][2]))), boxes[i][0])
		edges.add_child(shape)
	river.add_child(edges)
	var deck := StaticBody3D.new()
	deck.name = "Deck"
	deck.position = Vector3(WildLayout.BRIDGE_MIDDLE.x, WildLayout.bridge_foot(), WildLayout.BRIDGE_MIDDLE.y)
	deck.rotation.y = deg_to_rad(WildLayout.bridge_turn())
	var surface := CollisionShape3D.new()
	surface.name = "Shape"
	surface.shape = _deck_shape()
	deck.add_child(surface)
	river.add_child(deck)


## The bridge's walking surface in the deck's own space (x across, -z along the bridge, y up from its
## ends): strips across, following the arch, out to the rails' middles, with a short level piece
## past each end lying on the ground. Faces wind like the ground's (one-sided, facing up).
func _deck_shape() -> ConcavePolygonShape3D:
	var half: float = WildLayout.BRIDGE_WIDTH / 2.0 + WildLayout.BRIDGE_RAIL / 2.0
	var ends: float = WildLayout.BRIDGE_LENGTH / 2.0
	var cuts: Array[float] = [-ends - 0.3]
	for k: int in DECK_PIECES + 1:
		cuts.append(lerpf(-ends, ends, float(k) / DECK_PIECES))
	cuts.append(ends + 0.3)
	var faces := PackedVector3Array()
	for k: int in cuts.size() - 1:
		var a0: float = cuts[k]
		var a1: float = cuts[k + 1]
		var y0: float = WildLayout.deck_height(a0) - WildLayout.bridge_foot()
		var y1: float = WildLayout.deck_height(a1) - WildLayout.bridge_foot()
		var p00 := Vector3(-half, y0, -a0)
		var p10 := Vector3(half, y0, -a0)
		var p01 := Vector3(-half, y1, -a1)
		var p11 := Vector3(half, y1, -a1)
		faces.append_array([p00, p01, p10, p10, p01, p11])
	var shape := ConcavePolygonShape3D.new()
	shape.set_faces(faces)
	return shape


## The wild props (PropRows draws them; the forest round the area is StoryTrees', World/TreeRows);
## each blocking prop gets a StaticBody3D turned like the prop.
func _add_wild_props(world: Node3D) -> void:
	var props := Node3D.new()
	props.name = "WildProps"
	props.set_script(load("res://scripts/story/prop_rows.gd"))
	props.set("layout", PropRows.WILD)
	world.add_child(props)
	var spots: Array[Array] = WildLayout.prop_spots()
	for i: int in spots.size():
		var block: Array = WildLayout.prop_block(spots[i])
		if block.is_empty():
			continue
		var body := StaticBody3D.new()
		body.name = "Block%d" % i
		body.position = block[0]
		body.rotation.y = deg_to_rad(float(block[2]))
		body.add_child(_box_shape(block[1], Vector3.ZERO))
		props.add_child(body)


## The big trees inside the wild area's edges: like the town's, they block at the trunk (StoryTrees
## draws them, and SeeThrough fades them).
func _add_wild_trees(world: Node3D) -> void:
	var trees := Node3D.new()
	trees.name = "WildTrees"
	world.add_child(trees)
	var feet: Array[Vector3] = WildLayout.tree_feet()
	for i: int in feet.size():
		var body := StaticBody3D.new()
		body.name = "Tree%d" % i
		body.position = feet[i]
		var shape := CollisionShape3D.new()
		shape.name = "Shape"
		var trunk := CylinderShape3D.new()
		trunk.radius = WildLayout.TREE_RADIUS
		trunk.height = 3.0
		shape.shape = trunk
		shape.position = Vector3(0.0, 1.5, 0.0)
		body.add_child(shape)
		trees.add_child(body)


## The rooms inside the buildings (BuildingList), far south of the town: each its model (or, when
## it has none, a plain placeholder: floor, back and side walls, a box per block), the walls
## and blocks that stop the tamer, a lamp, and the empty spots the game fills at run time. Under them all
## a dark floor, so nothing past a room's walls shows.
func _add_rooms(world: Node3D) -> void:
	var rooms := Node3D.new()
	rooms.name = "Rooms"
	world.add_child(rooms)
	var span: float = BuildingList.NAMES.size() * BuildingList.ROOM_SPACING + 40.0
	var middle_x: float = BuildingList.FIRST_ROOM_X + (BuildingList.NAMES.size() - 1) * BuildingList.ROOM_SPACING / 2.0
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	ground.position = Vector3(middle_x, 0.0, BuildingList.ROOMS_Z)
	var dark := MeshInstance3D.new()
	dark.name = "Mesh"
	var plane := PlaneMesh.new()
	plane.size = Vector2(span, 60.0)
	# Unshaded: the same dusk round every room by day and night.
	var dusk: StandardMaterial3D = _flat(ROOM_DARK)
	dusk.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	plane.material = dusk
	dark.mesh = plane
	# A hair under the rooms' floors, so the two never flicker.
	dark.position = Vector3(0.0, -0.02, 0.0)
	ground.add_child(dark)
	ground.add_child(_box_shape(Vector3(span, 2.0, 60.0), Vector3(0.0, -1.0, 0.0)))
	rooms.add_child(ground)
	for name: String in BuildingList.NAMES:
		rooms.add_child(_room(BuildingList.building(name)))


## The dusk round the rooms (their backdrop), and each placeholder room's colours:
## [floor, walls, furniture].
const ROOM_DARK: Color = Color(0.165, 0.13, 0.196)
const ROOM_COLOURS: Dictionary[String, Array] = {
	"home": [Color(0.62, 0.45, 0.3), Color(0.93, 0.86, 0.72), Color(0.45, 0.32, 0.22)],
	"shop": [Color(0.58, 0.44, 0.32), Color(0.62, 0.84, 0.82), Color(0.36, 0.5, 0.55)],
	"medical": [Color(0.86, 0.84, 0.8), Color(0.96, 0.9, 0.9), Color(0.8, 0.3, 0.3)],
	"gym": [Color(0.4, 0.36, 0.34), Color(0.2, 0.25, 0.42), Color(0.82, 0.66, 0.28)],
}
## A rounded block's straight parts thinner than this (metres) are left out: its corners meet.
const ROUND_SLIVER: float = 0.001
## How high a placeholder block stands.
const BLOCK_HEIGHT: float = 1.0
## The room's lamp: height over the floor, reach and strength (no shadow); a deeper room than
## BuildingList.ROOM (the gym's hall) has one for each such stretch, evenly down its middle.
const ROOM_LAMP_HEIGHT: float = 2.6
const ROOM_LAMP_RANGE: float = 9.0
const ROOM_LAMP_ENERGY: float = 0.8
const ROOM_LAMP_COLOUR: Color = Color(1.0, 0.86, 0.66)
const WALL_THICKNESS: float = 0.3


func _flat(colour: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = colour
	m.roughness = 1.0
	return m


func _room(building: Dictionary) -> Node3D:
	var name: String = building["name"]
	var room := Node3D.new()
	room.name = name.capitalize()
	room.position = BuildingList.room_origin(name)
	var size: Vector2 = BuildingList.room_size(name)
	var half: Vector2 = size / 2.0
	var h: float = BuildingList.WALL_HEIGHT
	var t: float = WALL_THICKNESS
	var gap: float = BuildingList.DOOR_GAP / 2.0
	var side_front: float = half.x - gap
	# [size, middle] of each wall, outside the floor's edge: back, left, right, and the front either
	# side of the door gap (no front wall in the model, so the front only blocks).
	var walls: Array[Array] = [
		[Vector3(size.x + 2.0 * t, h, t), Vector3(0.0, h / 2.0, -half.y - t / 2.0)],
		[Vector3(t, h, size.y), Vector3(-half.x - t / 2.0, h / 2.0, 0.0)],
		[Vector3(t, h, size.y), Vector3(half.x + t / 2.0, h / 2.0, 0.0)],
		[Vector3(side_front + t, h, t), Vector3(-(gap + side_front / 2.0) - t / 2.0, h / 2.0, half.y + t / 2.0)],
		[Vector3(side_front + t, h, t), Vector3(gap + side_front / 2.0 + t / 2.0, h / 2.0, half.y + t / 2.0)],
	]
	var wall_body := StaticBody3D.new()
	wall_body.name = "Walls"
	for i: int in walls.size():
		var shape: CollisionShape3D = _box_shape(walls[i][0], walls[i][1])
		shape.name = "Wall%d" % i
		wall_body.add_child(shape)
	room.add_child(wall_body)
	var blocks: Array[Rect2] = BuildingList.blocks(name)
	var corners: PackedFloat32Array = BuildingList.corners(name)
	var block_body := StaticBody3D.new()
	block_body.name = "Blocks"
	for i: int in blocks.size():
		var parts: Array[CollisionShape3D] = _block_shapes(blocks[i], corners[i])
		for k: int in parts.size():
			parts[k].name = "Block%d" % i if parts.size() == 1 else "Block%dPart%d" % [i, k]
			block_body.add_child(parts[k])
	room.add_child(block_body)
	if str(building["inside"]).is_empty():
		room.add_child(_placeholder_room(name, size, walls.slice(0, 3), blocks))
	else:
		var model: Node3D = (load(str(building["inside"])) as PackedScene).instantiate() as Node3D
		model.name = "Model"
		room.add_child(model)
	var lamps: int = maxi(1, roundi(size.y / BuildingList.ROOM.y))
	for i: int in lamps:
		var lamp := OmniLight3D.new()
		lamp.name = "Lamp" if i == 0 else "Lamp%d" % (i + 1)
		lamp.position = Vector3(0.0, ROOM_LAMP_HEIGHT, size.y * ((i + 0.5) / lamps - 0.5))
		lamp.omni_range = ROOM_LAMP_RANGE
		lamp.light_energy = ROOM_LAMP_ENERGY
		lamp.light_color = ROOM_LAMP_COLOUR
		lamp.shadow_enabled = false
		room.add_child(lamp)
	var spots: Dictionary = building["spots"]
	for spot: String in ["npc", "counter"]:
		if room.find_child(spot.capitalize(), true, false) != null:
			continue
		var marker := Marker3D.new()
		marker.name = spot.capitalize()
		marker.position = Vector3(float(spots[spot][0]), 0.0, float(spots[spot][1]))
		room.add_child(marker)
	return room


## The collision of one furniture block: a box, or with rounded corners a box along each way and a
## standing cylinder in each corner (one cylinder when the block is round).
func _block_shapes(r: Rect2, corner: float) -> Array[CollisionShape3D]:
	var middle := Vector3(r.get_center().x, BLOCK_HEIGHT, r.get_center().y)
	var tall: float = BLOCK_HEIGHT * 2.0
	if corner <= 0.0:
		return [_box_shape(Vector3(r.size.x, tall, r.size.y), middle)]
	corner = minf(corner, minf(r.size.x, r.size.y) / 2.0)
	var inner: Vector2 = r.size / 2.0 - Vector2(corner, corner)
	# A round block's middle (its float rounding aside) is one spot, so it gets one cylinder.
	inner = Vector2(0.0 if inner.x < ROUND_SLIVER else inner.x, 0.0 if inner.y < ROUND_SLIVER else inner.y)
	var parts: Array[CollisionShape3D] = []
	for size: Vector2 in [Vector2(r.size.x, r.size.y - 2.0 * corner), Vector2(r.size.x - 2.0 * corner, r.size.y)]:
		if size.x > ROUND_SLIVER and size.y > ROUND_SLIVER:
			parts.append(_box_shape(Vector3(size.x, tall, size.y), middle))
	var spots: Array[Vector2] = []
	for sx: float in [-1.0, 1.0]:
		for sz: float in [-1.0, 1.0]:
			var at := Vector2(inner.x * sx, inner.y * sz)
			if not spots.has(at):
				spots.append(at)
	for at: Vector2 in spots:
		var shape := CollisionShape3D.new()
		var cylinder := CylinderShape3D.new()
		cylinder.radius = corner
		cylinder.height = tall
		shape.shape = cylinder
		shape.position = middle + Vector3(at.x, 0.0, at.y)
		parts.append(shape)
	return parts


## A plain stand-in room in the building's colours: the floor, the back and side walls and a box per
## block, all one mesh with one material per colour. A rounded block is drawn square (a stand-in only,
## for a building without a model of its own).
func _placeholder_room(name: String, size: Vector2, walls: Array[Array], blocks: Array[Rect2]) -> MeshInstance3D:
	var colours: Array = ROOM_COLOURS[name]
	var mesh := ArrayMesh.new()
	var floor_tool := SurfaceTool.new()
	floor_tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	_add_box(floor_tool, Vector3(size.x, 0.1, size.y), Vector3(0.0, -0.05, 0.0))
	floor_tool.set_material(_flat(colours[0]))
	floor_tool.commit(mesh)
	var wall_tool := SurfaceTool.new()
	wall_tool.begin(Mesh.PRIMITIVE_TRIANGLES)
	for wall: Array in walls:
		_add_box(wall_tool, wall[0], wall[1])
	wall_tool.set_material(_flat(colours[1]))
	wall_tool.commit(mesh)
	if not blocks.is_empty():
		var block_tool := SurfaceTool.new()
		block_tool.begin(Mesh.PRIMITIVE_TRIANGLES)
		for r: Rect2 in blocks:
			_add_box(block_tool, Vector3(r.size.x, BLOCK_HEIGHT, r.size.y), Vector3(r.get_center().x, BLOCK_HEIGHT / 2.0, r.get_center().y))
		block_tool.set_material(_flat(colours[2]))
		block_tool.commit(mesh)
	var shown := MeshInstance3D.new()
	shown.name = "Placeholder"
	shown.mesh = mesh
	return shown


## A box `size` round `middle` into `tool`, faces outwards with flat normals.
func _add_box(tool: SurfaceTool, size: Vector3, middle: Vector3) -> void:
	var box := BoxMesh.new()
	box.size = size
	var arrays: Array = box.get_mesh_arrays()
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
	var order: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	for i: int in order:
		tool.set_normal(normals[i])
		tool.add_vertex(points[i] + middle)


func _add_tamer(world: Node3D) -> void:
	var tamer := CharacterBody3D.new()
	tamer.name = "Tamer"
	tamer.set_script(load("res://scripts/story/tamer.gd"))
	tamer.position = TownLayout.START
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var capsule := CapsuleShape3D.new()
	capsule.radius = TAMER_RADIUS
	capsule.height = TAMER_HEIGHT
	shape.shape = capsule
	shape.position = Vector3(0.0, TAMER_HEIGHT / 2.0, 0.0)
	tamer.add_child(shape)
	# What you see. Drawn on its own (top level) so Tamer can place it between physics steps.
	var look := Node3D.new()
	look.name = "Look"
	look.top_level = true
	look.position = TownLayout.START
	tamer.add_child(look)

	# The model faces -z (Godot's forward), feet on the ground at the Look's origin.
	var model: Node3D = (load(TAMER_MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	look.add_child(model)
	_add_bike(tamer, look)
	look.add_child(_dust())
	world.add_child(tamer)


## The bike under the tamer's look (hidden until it gets on) and its longer blocking shape.
func _add_bike(tamer: CharacterBody3D, look: Node3D) -> void:
	var bike := Node3D.new()
	bike.name = "Bike"
	bike.set_script(load("res://scripts/story/bike.gd"))
	bike.visible = false
	var model: Node3D = (load(BIKE_MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	bike.add_child(model)
	look.add_child(bike)
	var shape := CollisionShape3D.new()
	shape.name = "BikeShape"
	var capsule := CapsuleShape3D.new()
	capsule.radius = BIKE_RADIUS
	capsule.height = BIKE_LENGTH
	shape.shape = capsule
	# Lying along z (the way the bike faces).
	shape.transform = Transform3D(Basis(Vector3.RIGHT, PI / 2.0), Vector3(0.0, BIKE_SHAPE_HEIGHT, 0.0))
	shape.disabled = true
	tamer.add_child(shape)


## Small puffs of dust left behind a running tamer's feet (a few cheap particles, in the world).
func _dust() -> CPUParticles3D:
	var dust := CPUParticles3D.new()
	dust.name = "Dust"
	dust.emitting = false
	dust.amount = 14
	dust.lifetime = 0.6
	# Every puff is born at once the first time: one not born yet is drawn as a black dot at the feet.
	dust.preprocess = 0.6
	dust.local_coords = false
	dust.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	dust.emission_box_extents = Vector3(0.15, 0.02, 0.15)
	# Behind the heels, and as high as a puff is round, so neither the shoes nor the ground cut into it.
	dust.position = Vector3(0.0, 0.12, 0.24)
	dust.direction = Vector3(0.0, 1.0, 0.4)
	dust.spread = 35.0
	dust.initial_velocity_min = 0.3
	dust.initial_velocity_max = 0.7
	dust.gravity = Vector3(0.0, 0.3, 0.0)
	dust.damping_min = 1.0
	dust.damping_max = 2.0
	dust.scale_amount_min = 0.6
	dust.scale_amount_max = 1.0
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.4))
	grow.add_point(Vector2(1.0, 1.0))
	dust.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.set_color(0, DUST_COLOR)
	fade.set_color(1, Color(DUST_COLOR, 0.0))
	dust.color_ramp = fade
	var puff := QuadMesh.new()
	puff.size = Vector2(0.24, 0.24)
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.vertex_color_use_as_albedo = true
	look.albedo_texture = _puff_texture()
	puff.material = look
	dust.mesh = puff
	return dust


## A soft round spot (white in the middle, clear at the edge), so a puff is no square.
func _puff_texture() -> GradientTexture2D:
	var soft := Gradient.new()
	soft.set_color(0, Color.WHITE)
	soft.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	var spot := GradientTexture2D.new()
	spot.gradient = soft
	spot.fill = GradientTexture2D.FILL_RADIAL
	spot.fill_from = Vector2(0.5, 0.5)
	spot.fill_to = Vector2(1.0, 0.5)
	spot.width = 32
	spot.height = 32
	return spot


## Footprints, tyre tracks and step dust (GroundMarks makes its two MultiMeshes when the town opens).
## After the tamer, so each physics step it reads the tamer's step just taken.
func _add_ground_marks(world: Node3D) -> void:
	var marks := Node3D.new()
	marks.name = "GroundMarks"
	marks.set_script(load("res://scripts/story/ground_marks.gd"))
	world.add_child(marks)


func _add_camera(world: Node3D) -> void:
	var cam := FollowCamera.new()
	cam.name = "Camera"
	cam.current = true
	cam.fov = 50.0
	# Placed where it follows from, so the first frame is already framed.
	cam.transform = FollowCamera.place_for(TownLayout.START)
	world.add_child(cam)


## Footsteps, the bike, the ambient bed, doors and the gate (StorySound makes its players when the
## town opens).
func _add_sound(world: Node3D) -> void:
	var sound := Node3D.new()
	sound.name = "Sound"
	sound.set_script(load("res://scripts/story/story_sound.gd"))
	world.add_child(sound)


## Hearthfield's landmarks (HearthTown: the depot, the caboose, the clock tower, the mural wall, the
## footbridge and culvert; in Whisper Meadow the dock, the picnic shelter, the deer lookout and the
## fossil dig): each a StaticBody3D at its middle, turned, its model and the boxes it blocks.
## LandmarkLife stands the wild parts on the ground, turns the clock's hands and makes cheap shadows.
func _add_landmarks(world: Node3D) -> void:
	var landmarks := Node3D.new()
	landmarks.name = "Landmarks"
	landmarks.set_script(load("res://scripts/story/landmark_life.gd"))
	world.add_child(landmarks)
	for entry: Array in HearthTown.all():
		var name: String = str(entry[0])
		var path: String = HearthTown.model(name)
		if not ResourceLoader.exists(path):
			push_warning("build_story: %s is not made yet (scripts/story/blender/build_hearth_landmarks.py)" % path)
			continue
		var body := StaticBody3D.new()
		body.name = name.to_pascal_case()
		body.position = HearthTown.middle(entry)
		body.rotation.y = deg_to_rad(float(entry[2]))
		var model: Node3D = (load(path) as PackedScene).instantiate() as Node3D
		model.name = "Model"
		body.add_child(model)
		var blocks: Array = entry[3]
		for i: int in blocks.size():
			var shape: CollisionShape3D = _box_shape(blocks[i][0], HearthTown.block_offset(entry, i))
			shape.name = "Shape%d" % i
			body.add_child(shape)
		landmarks.add_child(body)


## Hearthfield's own small sounds and the crossing's lights (HearthSounds makes its players when the
## town opens).
func _add_hearth_sounds(world: Node3D) -> void:
	var sounds := Node3D.new()
	sounds.name = "HearthSounds"
	sounds.set_script(load("res://scripts/story/hearth_sounds.gd"))
	world.add_child(sounds)
	# What moves in town and park (the train, pigeons, flags, ducks, deer): HearthLife listens to the train's horn.
	var life := Node3D.new()
	life.name = "HearthLife"
	life.set_script(load("res://scripts/story/hearth_life.gd"))
	world.add_child(life)
