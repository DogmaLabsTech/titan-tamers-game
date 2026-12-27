class_name SeeThrough
extends Node
## Fades whatever stands between the camera and the tamer, so the player never loses sight of the
## tamer (the camera looks down from the south, so a house, tree crown, the well, a lamp or the gate
## just south of the tamer can cover it). Each blocker is a box round its model; it fades out while
## the line from the camera to the tamer's feet or head passes through that box, and back in once
## it is clear.
## Houses, landmarks and the gate fade as a cutaway (see_through.gdshaderinc): what stands higher than
## CUT_HEIGHT over the tamer's feet goes altogether, the walls below stay solid but for a soft hole
## round the tamer, pixels left out in a fine pattern, never drawn as a see-through sheet. Each
## surface is drawn by a faded twin of its own material (_see_through_copies) while it fades; a
## swaying bush's wind material by its own twin, piece_wind_faded, which sways the same.
## Trees (StoryTrees, World/TreeRows) fade one copy at a time through StoryTrees.set_faded, leaving
## out that share of their pixels.
## Props drawn many to a MultiMesh (the well, lamps, big rocks, logs) fade one copy at a time
## through PropRows.set_faded.

## How faded a blocker gets (0 solid). A tree or prop leaves out this share of its pixels; a house or
## landmark is fully cut away then (_show_faded).
const FADED: float = 0.7
## A cut-away model's walls up to this far over the tamer's feet stay (m; cut_height in the shader).
const CUT_HEIGHT: float = 2.2
## How fast it fades in and out (per second).
const FADE_RATE: float = 10.0
## The points on the tamer that must stay in view, from its feet.
const TAMER_POINTS: Array[Vector3] = [Vector3(0.0, 0.3, 0.0), Vector3(0.0, 1.5, 0.0)]
## The space a house's model takes up round its footprint (walls, roof overhang, chimney).
const HOUSE_MARGIN: float = 0.3
const HOUSE_TOP: float = 4.7
## A house's box ends this far in front of its front wall (the eaves over the door) when its footprint
## reaches further: a deep front step (the home's) holds nothing over the tamer, so standing on it
## must not fade the house.
const WALL_REACH: float = 0.4
## How far an open gate door reaches out of the gate's line (build_gate.py: 1.6 m doors).
const DOOR_REACH: float = 1.6
## The trees it watches (StoryTrees under the world node), and the nodes of the trees that block
## (a tree's blocker is that node, so tests can ask by it), in StoryTrees' order.
const TREE_ROWS: String = "TreeRows"
const BLOCKING_TREES: Array[Array] = [["Trees", "town"], ["WildTrees", "wild"]]
## The props it watches (PropRows nodes under the world node).
const PROP_GROUPS: Array[String] = ["Props", "WildProps"]
const WIND_FADED_SHADER: String = "res://assets/story/shaders/piece_wind_faded.gdshader"
const FADED_SHADER: String = "res://assets/story/shaders/see_through.gdshader"
const TWO_SIDED_SHADER: String = "res://assets/story/shaders/see_through_two_sided.gdshader"
const GLASS_SHADER: String = "res://assets/story/shaders/see_through_glass.gdshader"
const SHADOW_SHADER: String = "res://assets/story/shaders/see_through_shadow.gdshader"
## Hearthfield's still shadows, merged into a few shadow-only meshes: these nodes under this one.
const SHADOWS_HOLDER: String = "HearthScenery"
const SHADOWS_PREFIX: String = "TownShadows"
## How many cut-away models at once lose their share of the merged shadows (the arrays in SHADOW_SHADER).
const SHADOW_CUTS: int = 4
## How far a model's shadow copy may reach past the model as shown (m; the copy is a coarser mesh).
const SHADOW_MARGIN: float = 0.15
## How faded a house is when its smoke, and the words over its door, hide.
const SMOKE_HIDES: float = 0.35
## Where a faded twin keeps the material it copies (its glow follows the time of day, so a
## copy reads the strength from it each time).
const OWN_MATERIAL: StringName = &"own_material"

## One thing that can fade.
class Blocker:
	## Its box in the world.
	var box: AABB
	## How faded it is now.
	var now: float = 0.0
	## The node it belongs to (tests ask by node), and for a prop which copy.
	var owner: Node
	var model: String = ""
	var index: int = -1
	## Draws it `amount` see-through.
	var show: Callable
	## Brings its windows' glow and the hole round the tamer up to date while it stays faded (houses,
	## landmarks and the gate only).
	var glow: Callable
	## The box round the model itself when its shadow is part of the town's merged ones (no size otherwise).
	var shadow_box: AABB

	func _init(at: AABB, of: Node, draw: Callable) -> void:
		box = at
		owner = of
		show = draw


var camera: Camera3D
var tamer: Tamer
var _blockers: Array[Blocker] = []
## The blockers of the other place the tamer is in (watch_place), let go when it leaves.
var _place_blockers: Array[Blocker] = []
## Per mesh: [its see-through materials, its own override materials to put back], one per surface.
var _copies: Dictionary[MeshInstance3D, Array] = {}
## Hearthfield's merged shadow meshes, and what draws them while something is cut away.
var _town_shadows: Array[MeshInstance3D] = []
var _shadow_look: ShaderMaterial


## `box` (house `index`'s, in the town) cut back on its door's side to WALL_REACH in front of the
## front wall, when it reached further.
static func house_front_trimmed(index: int, box: AABB) -> AABB:
	return front_trimmed(box, TownLayout.door_of(index))


## `box` cut back on the side of `door` ([its doorway in the world, the way out]) to WALL_REACH in
## front of it, when it reached further.
static func front_trimmed(box: AABB, door: Array[Vector3]) -> AABB:
	var out: Vector3 = door[1]
	var front: float = (door[0] as Vector3).dot(out) + WALL_REACH
	if absf(out.z) > 0.5:
		if out.z > 0.0 and box.end.z > front:
			box.size.z = front - box.position.z
		elif out.z < 0.0 and -box.position.z > front:
			box.size.z = box.end.z + front
			box.position.z = -front
	elif out.x > 0.0 and box.end.x > front:
		box.size.x = front - box.position.x
	elif out.x < 0.0 and -box.position.x > front:
		box.size.x = box.end.x + front
		box.position.x = -front
	return box


## Collects the houses, trees, the gate and the fading props under `world` (StoryScreen calls this once).
func watch(world: Node3D) -> void:
	# The other place's, when Story Mode opened in one (coming back from the pack screen), stay.
	_blockers = _place_blockers.duplicate()
	_copies.clear()
	var houses: Node = world.get_node("Houses")
	for index: int in houses.get_child_count():
		var house: Node3D = houses.get_child(index) as Node3D
		var footprint: AABB = TownLayout.house_box(index).grow(HOUSE_MARGIN)
		var box := AABB(Vector3(footprint.position.x, house.global_position.y, footprint.position.z), Vector3(footprint.size.x, maxf(HOUSE_TOP, footprint.size.y + HOUSE_MARGIN), footprint.size.z))
		_watch_meshes(house_front_trimmed(index, box), house)
	var tree_rows: StoryTrees = world.get_node_or_null(TREE_ROWS) as StoryTrees
	if tree_rows != null:
		_watch_trees(world, tree_rows)
	var gate: Node3D = world.get_node_or_null("Gate") as Node3D
	if gate != null:
		# The closed gate, grown by a door's length both ways (its doors swing open north or south).
		var size: Vector3 = TownLayout.GATE_SIZE + Vector3(0.0, 0.4, 2.0 * DOOR_REACH)
		# Hearthfield's deer arch rises above GATE_SIZE: the box reaches its deer's wings.
		size.y = maxf(size.y, model_box(gate).end.y - gate.global_position.y + 0.1)
		_watch_meshes(AABB(gate.global_position - Vector3(size.x / 2.0, 0.0, size.z / 2.0), size), gate)
	for group: String in PROP_GROUPS:
		var rows: PropRows = world.get_node_or_null(group) as PropRows
		if rows != null:
			_watch_props(rows)
	# Hearthfield's landmarks (the clock tower, the depot's canopy, the caboose...): each fades as a
	# house does, its box the one round its model; the low ones the tamer walks on never fade, and one
	# with loose parts (the fossil dig's tent and mastodon) fades part by part, its pit never.
	var landmarks: Node = world.get_node_or_null("Landmarks")
	if landmarks != null:
		var low: Array[StringName] = []
		for low_name: String in HearthTown.LOW:
			low.append(StringName(low_name.to_pascal_case()))
		for landmark: Node in landmarks.get_children():
			if low.has(landmark.name):
				continue
			var parts: Array[Node] = landmark.find_children(LandmarkLife.PART_PREFIX + "*", "MeshInstance3D", true, false)
			if parts.is_empty():
				_watch_meshes(model_box(landmark), landmark)
			for part: Node in parts:
				_watch_meshes(model_box(part), part)
	_watch_town_shadows(world)


## Finds the town's merged shadow meshes, and the models whose shadows are in them: the houses and
## landmarks (HearthScenery._merge_shadows; the gate throws its own).
func _watch_town_shadows(world: Node3D) -> void:
	_town_shadows.clear()
	var holder: Node = world.get_node_or_null(SHADOWS_HOLDER)
	if holder == null:
		return
	for child: Node in holder.get_children():
		if child is MeshInstance3D and String(child.name).begins_with(SHADOWS_PREFIX):
			_town_shadows.append(child as MeshInstance3D)
	var merged: Array[Node] = [world.get_node_or_null("Houses"), world.get_node_or_null("Landmarks")]
	for blocker: Blocker in _blockers:
		if blocker.glow.is_valid() and merged.any(func(of: Node) -> bool: return of != null and of.is_ancestor_of(blocker.owner)):
			blocker.shadow_box = model_box(blocker.owner).grow(SHADOW_MARGIN)


## Cuts the faded models' roofs out of the town's merged shadows; with none faded they are drawn plain.
func _cut_town_shadows() -> void:
	if _town_shadows.is_empty():
		return
	var ground := PackedVector4Array()
	var share := PackedFloat32Array()
	for blocker: Blocker in _blockers:
		if blocker.now > 0.0 and blocker.shadow_box.has_volume() and share.size() < SHADOW_CUTS:
			var box: AABB = blocker.shadow_box
			ground.append(Vector4(box.position.x, box.position.z, box.end.x, box.end.z))
			share.append(clampf(blocker.now / FADED, 0.0, 1.0))
	var look: ShaderMaterial = null
	if not share.is_empty():
		if _shadow_look == null:
			_shadow_look = ShaderMaterial.new()
			_shadow_look.shader = load(SHADOW_SHADER) as Shader
			_shadow_look.set_shader_parameter(&"cut_height", CUT_HEIGHT)
		look = _shadow_look
		ground.resize(SHADOW_CUTS)
		share.resize(SHADOW_CUTS)
		look.set_shader_parameter(&"cut_ground", ground)
		look.set_shader_parameter(&"cut_share", share)
		look.set_shader_parameter(&"tamer_at", tamer.drawn_position())
	for shadows: MeshInstance3D in _town_shadows:
		if shadows.material_override != look:
			shadows.material_override = look


## The box round every mesh of `node` and under it (not its shadow-only copies), in the world.
static func model_box(node: Node) -> AABB:
	var box := AABB()
	var first: bool = true
	var all: Array[Node] = [node]
	all.append_array(node.find_children("*", "MeshInstance3D", true, false))
	for found: Node in all:
		if not found is MeshInstance3D:
			continue
		var mesh: MeshInstance3D = found as MeshInstance3D
		if mesh.name == BuildingList.SHADOW_NODE or mesh.mesh == null:
			continue
		var part: AABB = mesh.global_transform * mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box


## Watches another place's buildings, trees and props as the town's (PlaceTravel calls this on each
## trip; null back in Hearthfield). The last place's are let go.
func watch_place(place: PlaceArea) -> void:
	for blocker: Blocker in _place_blockers:
		_blockers.erase(blocker)
	_place_blockers.clear()
	for mesh: MeshInstance3D in _copies.keys():
		if not is_instance_valid(mesh) or not mesh.is_inside_tree():
			_copies.erase(mesh)
	if place == null:
		return
	var first: int = _blockers.size()
	var houses: HouseLife = place.houses
	for index: int in houses.get_child_count():
		var house: Node3D = houses.get_child(index) as Node3D
		var size: Vector3 = houses.shapes[index]["size"]
		var foot: Vector3 = house.global_position
		var box := AABB(Vector3(foot.x - size.x / 2.0 - HOUSE_MARGIN, foot.y, foot.z - size.z / 2.0 - HOUSE_MARGIN),
				Vector3(size.x + 2.0 * HOUSE_MARGIN, maxf(HOUSE_TOP, size.y + HOUSE_MARGIN), size.z + 2.0 * HOUSE_MARGIN))
		_watch_meshes(front_trimmed(box, houses.door_of(index)), house)
	for mark: Array in place.landmark_boxes():
		_watch_meshes(mark[0], mark[1])
	if place.gate != null:
		_watch_meshes(place.gate.arch_box(), place.gate.arch())
	var trunks: Node = place.get_node_or_null("Trees")
	for index: int in place.tree_count():
		var tree: int = index
		var blocker := Blocker.new(place.crown_box(index), trunks.get_child(index) if trunks != null else place,
			func(amount: float) -> void: place.set_tree_faded(tree, amount))
		blocker.model = "tree"
		_blockers.append(blocker)
	for group: String in PROP_GROUPS:
		var rows: PropRows = place.get_node_or_null(group) as PropRows
		if rows != null:
			_watch_props(rows)
	_place_blockers = _blockers.slice(first)


func _watch_meshes(box: AABB, node: Node) -> void:
	var meshes: Array[GeometryInstance3D] = _meshes(node)
	var blocker := Blocker.new(box, node, _show_faded.bind(meshes))
	blocker.glow = _refresh_copies.bind(meshes)
	_blockers.append(blocker)


func _watch_trees(world: Node3D, rows: StoryTrees) -> void:
	var owners: Dictionary[int, Node] = {}
	for group: Array in BLOCKING_TREES:
		var bodies: Node = world.get_node_or_null(str(group[0]))
		var first: int = StoryTrees.group_range(str(group[1])).x
		if bodies != null:
			for i: int in bodies.get_child_count():
				owners[first + i] = bodies.get_child(i)
	for i: int in StoryTrees.spots().size():
		var index: int = i
		var blocker := Blocker.new(rows.global_transform * StoryTrees.crown_box(i), owners.get(i, rows),
			func(amount: float) -> void: rows.set_faded(index, amount))
		blocker.model = "tree"
		# A tree with a body of its own is asked for by that node (fade_of); the others by index.
		blocker.index = -1 if owners.has(i) else i
		_blockers.append(blocker)


func _watch_props(rows: PropRows) -> void:
	for model: String in rows.fading_models():
		for i: int in rows.count_of(model):
			var box: AABB = rows.global_transform * rows.box_of(model, i)
			var index: int = i
			var blocker := Blocker.new(box, rows, func(amount: float) -> void: rows.set_faded(model, index, amount))
			blocker.model = model
			blocker.index = i
			_blockers.append(blocker)


## How faded the house, tree or gate `node` (or a part inside it) is (tests read this).
## A landmark that fades part by part (the fossil dig) gives its most faded part.
func fade_of(node: Node) -> float:
	var most: float = 0.0
	for blocker: Blocker in _blockers:
		var holder: Node = blocker.owner
		if blocker.index < 0 and (holder == node or node.is_ancestor_of(holder) or holder.is_ancestor_of(node)):
			most = maxf(most, blocker.now)
	return most


## How faded copy `index` of prop `model` is (tests read this).
func fade_of_prop(model: String, index: int, rows: PropRows) -> float:
	for blocker: Blocker in _blockers:
		if blocker.owner == rows and blocker.model == model and blocker.index == index:
			return blocker.now
	return 0.0


## True when the box hides part of the tamer from the camera.
func hides_tamer(box: AABB) -> bool:
	var eye: Vector3 = camera.global_position
	for point: Vector3 in TAMER_POINTS:
		if box.intersects_segment(eye, tamer.drawn_position() + point):
			return true
	return false


## Whether the tamer stands under `box` and the camera is up by its roof or over it.
func _roofed(box: AABB) -> bool:
	var feet: Vector3 = tamer.global_position
	return Rect2(box.position.x, box.position.z, box.size.x, box.size.z).has_point(Vector2(feet.x, feet.z)) and camera.global_position.y > box.end.y - 1.2


func _process(delta: float) -> void:
	if camera == null or tamer == null:
		return
	var follows: FollowCamera = camera as FollowCamera
	var keep_whole: bool = follows != null and follows.keeps_houses_whole()
	var blend: float = 1.0 - exp(-FADE_RATE * delta)
	for blocker: Blocker in _blockers:
		# The low camera comes closer rather than cut a house or landmark open (they alone have `glow`).
		# But not a roof the tamer stands under while the camera looks down on it: nothing solid is in its way there.
		var whole: bool = keep_whole and blocker.glow.is_valid() and not _roofed(blocker.box)
		# With the low camera only the style trees are its business: ClearView opens everything else.
		whole = whole or (keep_whole and blocker.model != "tree")
		var goal: float = FADED if not whole and hides_tamer(blocker.box) else 0.0
		var now: float = lerpf(blocker.now, goal, blend)
		if absf(now - goal) < 0.01:
			now = goal
		if now == blocker.now:
			# Held faded, only its windows' glow (it follows the time of day) and where the tamer stands
			# change (a faded prop's copy gets its glow from PropRows).
			if now > 0.0 and blocker.glow.is_valid():
				blocker.glow.call(now)
			continue
		blocker.now = now
		blocker.show.call(now)
	_cut_town_shadows()


## Draws `meshes` `amount` see-through (0 puts their own materials back).
func _show_faded(amount: float, meshes: Array[GeometryInstance3D]) -> void:
	for mesh: GeometryInstance3D in meshes:
		# A house's chimney smoke cannot fade with it (its puffs share one material), so it hides
		# while the house is mostly see-through, or it would cover the tamer.
		if mesh is CPUParticles3D:
			mesh.visible = amount < SMOKE_HIDES
			continue
		# The words over a door have no wall left to hang on once the cut takes it. (Their layers, not
		# `visible`: a door's bubble shows and hides itself by that.)
		if mesh is Label3D:
			var cut: bool = tamer != null and mesh.global_position.y - tamer.drawn_position().y > CUT_HEIGHT
			mesh.layers = 0 if cut and amount >= SMOKE_HIDES else 1
			continue
		var shape: MeshInstance3D = mesh as MeshInstance3D
		if shape == null or shape.mesh == null:
			continue
		if not _copies.has(shape):
			_copies[shape] = [_see_through_copies(shape), _own_overrides(shape)]
		var materials: Array[Material] = _copies[shape][0]
		if amount == 0.0:
			var own: Array[Material] = _copies[shape][1]
			for i: int in own.size():
				shape.set_surface_override_material(i, own[i])
			continue
		for i: int in materials.size():
			if materials[i] != null:
				_light_copy(materials[i], amount)
				shape.set_surface_override_material(i, materials[i])


## Brings the faded twin `copy` up to date: how faded it is, where the tamer stands, and its own
## material's glow now (DayCycle changes it through the day).
func _light_copy(copy: Material, amount: float) -> void:
	var share: float = clampf(amount / FADED, 0.0, 1.0)
	var own: BaseMaterial3D = copy.get_meta(OWN_MATERIAL, null) as BaseMaterial3D
	if copy is BaseMaterial3D:
		# A light shaft: it dims whole, from its own strength now.
		(copy as BaseMaterial3D).albedo_color.a = (own.albedo_color.a if own != null else 1.0) * (1.0 - share)
		return
	var look: ShaderMaterial = copy as ShaderMaterial
	look.set_shader_parameter(&"fade", share)
	if tamer != null:
		look.set_shader_parameter(&"tamer_at", tamer.drawn_position())
	if own != null and own.emission_enabled:
		look.set_shader_parameter(&"emission_energy", own.emission_energy_multiplier)


## Brings the faded twins of `meshes` up to date (they stay `amount` faded).
func _refresh_copies(amount: float, meshes: Array[GeometryInstance3D]) -> void:
	for mesh: GeometryInstance3D in meshes:
		var shape: MeshInstance3D = mesh as MeshInstance3D
		if shape == null or not _copies.has(shape):
			continue
		for m: Material in _copies[shape][0]:
			if m != null:
				_light_copy(m, amount)


func _own_overrides(shape: MeshInstance3D) -> Array[Material]:
	var out: Array[Material] = []
	for i: int in shape.mesh.get_surface_count():
		out.append(shape.get_surface_override_material(i))
	return out


## One faded twin per surface; null for a surface whose material is neither a BaseMaterial3D nor the
## wind material (another shader, or none): that surface stays solid rather than turn a plain white.
func _see_through_copies(shape: MeshInstance3D) -> Array[Material]:
	var out: Array[Material] = []
	for i: int in shape.mesh.get_surface_count():
		var own: Material = shape.get_active_material(i)
		if own is BaseMaterial3D:
			out.append(_faded_twin(own as BaseMaterial3D))
		elif own is ShaderMaterial and (own as ShaderMaterial).shader != null and (own as ShaderMaterial).shader.resource_path == TownPieces.WIND_SHADER:
			out.append(_faded_wind(own as ShaderMaterial))
		else:
			out.append(null)
	return out


## The faded twin of `own`: its colour, picture, vertex colours, roughness, metal and glow, drawn by the
## cutaway shader for its kind (one-sided, two-sided or glass). An added light shaft has no body to cut
## away: a plain copy, dimmed whole.
static func _faded_twin(own: BaseMaterial3D) -> Material:
	if own.blend_mode != BaseMaterial3D.BLEND_MODE_MIX:
		var shaft: BaseMaterial3D = own.duplicate() as BaseMaterial3D
		shaft.set_meta(OWN_MATERIAL, own)
		return shaft
	var copy := ShaderMaterial.new()
	var glass: bool = own.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA or own.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_DEPTH_PRE_PASS
	var path: String = GLASS_SHADER if glass else (FADED_SHADER if own.cull_mode == BaseMaterial3D.CULL_BACK else TWO_SIDED_SHADER)
	copy.shader = load(path) as Shader
	copy.resource_name = own.resource_name
	var same: Dictionary[StringName, Variant] = {&"albedo_colour": own.albedo_color, &"albedo_texture": own.albedo_texture,
			&"uv_scale": own.uv1_scale, &"uv_offset": own.uv1_offset, &"use_vertex_colour": own.vertex_color_use_as_albedo,
			&"vertex_colour_srgb": own.vertex_color_is_srgb, &"roughness": own.roughness, &"metallic": own.metallic,
			&"specular": own.metallic_specular, &"emission_colour": own.emission, &"cut_height": CUT_HEIGHT}
	for key: StringName in same:
		copy.set_shader_parameter(key, same[key])
	if own.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR:
		copy.set_shader_parameter(&"alpha_cut", own.alpha_scissor_threshold)
	copy.set_meta(OWN_MATERIAL, own)
	return copy


## The see-through twin of a wind material, with the same sway settings.
func _faded_wind(own: ShaderMaterial) -> ShaderMaterial:
	var copy := ShaderMaterial.new()
	copy.shader = load(WIND_FADED_SHADER) as Shader
	for uniform: Dictionary in own.shader.get_shader_uniform_list():
		var key: StringName = uniform["name"]
		copy.set_shader_parameter(key, own.get_shader_parameter(key))
	copy.set_shader_parameter(&"cut_height", CUT_HEIGHT)
	return copy


## The meshes that fade with `node`, its shadow-only copies too (BuildingList.cheap_shadows): a roof cut
## away throws no shadow on the tamer.
func _meshes(node: Node) -> Array[GeometryInstance3D]:
	var found: Array[GeometryInstance3D] = []
	if node is GeometryInstance3D:
		found.append(node as GeometryInstance3D)
	for child: Node in node.get_children():
		found.append_array(_meshes(child))
	return found
