extends GameTest
## The outdoors in one standard look: the town's props
## and the wild area's log are smooth-shaded (docs/art-style.md, "Smooth surfaces, no facets"), so
## their points are shared between faces, not one set per flat face; and the rock cliff runs the
## whole width of the ground, past the side hedges, so the climb to the plateau never shows bare;
## and the tall grass patches have soft outlines (round corners, a frayed edge), not hard blocks.

## A flat-shaded mesh needs its own points for every face: at least about 1.7 points a triangle
## (flat-shaded props measure 1.68 to 2.93). A smooth one shares them: these measure about 0.6 to 1.45
## (the fence's flat pickets and the bench's slim iron bars keep crisp flat faces, so they sit near
## the limit).
const MOST_POINTS_PER_TRIANGLE: float = 1.5
const SMOOTH_MODELS: Array[String] = [
	"res://assets/story/props/fence.glb",
	"res://assets/story/props/lamp-post.glb",
	"res://assets/story/props/flower-bed.glb",
	"res://assets/story/props/sign.glb",
	"res://assets/story/props/well.glb",
	"res://assets/story/props/bench.glb",
	"res://assets/story/wild/log.glb",
]


func run() -> void:
	props_are_smooth()
	cliff_spans_the_ground()
	tall_grass_has_soft_outlines()
	tufts_fill_the_tall_grass_edge()
	corners_light_with_their_faces()
	well_roof_is_closed()
	well_posts_meet_the_roof()
	flowers_stand_up()


## The first mesh in a model's scene.
func _mesh_of(node: Node) -> Mesh:
	if node is MeshInstance3D:
		return (node as MeshInstance3D).mesh
	for child: Node in node.get_children():
		var found: Mesh = _mesh_of(child)
		if found != null:
			return found
	return null


func props_are_smooth() -> void:
	for path: String in SMOOTH_MODELS:
		var scene := load(path) as PackedScene
		check(scene != null, "%s loads" % path)
		if scene == null:
			continue
		var model: Node = scene.instantiate()
		var mesh: Mesh = _mesh_of(model)
		model.free()
		check(mesh != null, "%s has a mesh" % path)
		if mesh == null:
			continue
		var points: int = 0
		var triangles: int = 0
		for s: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(s)
			var surface_points: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			# Points that light alike are one: a prop's painted sheet (trim_dress.gd) may part them, its shading not.
			var alike: Dictionary[Vector3i, Dictionary] = {}
			for i: int in surface_points:
				var at := Vector3i(((arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array)[i] * 2000.0).round())
				if not alike.has(at):
					alike[at] = {}
				alike[at][Vector3i(((arrays[Mesh.ARRAY_NORMAL] as PackedVector3Array)[i] * 50.0).round())] = true
			for at: Vector3i in alike:
				points += alike[at].size()
			# Null on a surface with no index list (tests/titans/test_titan_model.gd does the same).
			var indices: Variant = arrays[Mesh.ARRAY_INDEX]
			var has_indices: bool = indices != null and (indices as PackedInt32Array).size() > 0
			triangles += (indices as PackedInt32Array).size() / 3 if has_indices else surface_points / 3
		var per: float = float(points) / maxf(float(triangles), 1.0)
		check(per <= MOST_POINTS_PER_TRIANGLE, "%s is smooth-shaded: %.2f points a triangle (flat faces need about 1.7 or more; at most %.1f)" % [path.get_file(), per, MOST_POINTS_PER_TRIANGLE])


func cliff_spans_the_ground() -> void:
	var spots: Array[Array] = WildLayout.cliff_spots()
	var west: float = INF
	var east: float = -INF
	for spot: Array in spots:
		var foot: Vector3 = spot[1]
		var reach: float = WildLayout.CLIFF_LENGTH / 2.0 * float(spot[3])
		west = minf(west, foot.x - reach)
		east = maxf(east, foot.x + reach)
	var edge: float = WildLayout.GROUND_HALF_WIDTH
	check(west <= -edge and east >= edge, "the cliff runs from %.1f to %.1f m, the whole ground's width (to %.1f either side)" % [west, east, edge])
	check(WildLayout.cliff_box().size.x >= 2.0 * edge, "the cliff blocks across the whole width (%.1f m)" % WildLayout.cliff_box().size.x)


func tall_grass_has_soft_outlines() -> void:
	for i: int in WildLayout.TALL_GRASS.size():
		var middle: Vector2 = WildLayout.TALL_GRASS[i][0]
		var half: Vector2 = (WildLayout.TALL_GRASS[i][1] as Vector2) / 2.0
		var outside: int = 0
		var in_corners: int = 0
		var edge: int = 0
		var deep: int = 0
		for spot: Transform3D in TallGrass.patch_spots(i):
			var at := Vector2(spot.origin.x, spot.origin.z)
			var inside: float = -TallGrass.outline_distance(at, middle, half)
			if inside < 0.0:
				outside += 1
			var from_corner: Vector2 = half - (at - middle).abs()
			if from_corner.x < 0.35 and from_corner.y < 0.35:
				in_corners += 1
			if inside < TallGrass.FRAY * 0.5:
				edge += 1
			elif inside > TallGrass.FRAY * 2.0:
				deep += 1
		check(outside == 0, "patch %d: no grass outside its rounded outline (%d clumps)" % [i, outside])
		check(in_corners == 0, "patch %d: its corners are rounded, no grass in the rectangle's corners (%d clumps)" % [i, in_corners])
		# Frayed: the outermost band holds far fewer clumps a square metre than the patch's middle.
		var edge_area: float = 2.0 * (half.x + half.y) * 2.0 * TallGrass.FRAY * 0.5
		var deep_area: float = maxf((half.x - TallGrass.FRAY * 2.0) * (half.y - TallGrass.FRAY * 2.0) * 4.0, 1.0)
		check(float(edge) / edge_area < 0.6 * float(deep) / deep_area, "patch %d: its edge thins out (%.1f clumps a square metre at the edge, %.1f inside)" % [i, float(edge) / edge_area, float(deep) / deep_area])


## The short grass tufts reach into the tall grass's rounded corners and frayed edge (kept off
## the whole rectangle, they would leave the cut-off corners bare), but not into the dense middle.
func tufts_fill_the_tall_grass_edge() -> void:
	var in_edge: int = 0
	var in_middle: int = 0
	for spot: Transform3D in WildCover.scatter():
		var at := Vector2(spot.origin.x, spot.origin.z)
		for i: int in WildLayout.TALL_GRASS.size():
			var patch: Array = WildLayout.TALL_GRASS[i]
			var half: Vector2 = (patch[1] as Vector2) / 2.0
			if not Rect2((patch[0] as Vector2) - half, half * 2.0).has_point(at):
				continue
			var inside: float = -TallGrass.outline_distance(at, patch[0], half)
			if inside <= TallGrass.fray_at(at, i):
				in_edge += 1
			else:
				in_middle += 1
	check(in_edge > 20, "short grass grows in the tall grass's rounded corners and frayed edge (%d tufts)" % in_edge)
	check(in_middle == 0, "short grass keeps out of the tall grass's dense middle (%d tufts)" % in_middle)


## Every corner of every triangle is lit roughly the way its face points. On an un-bevelled
## pyramid with area-weighted normals (a lamp's roof, a sign's cap) the big bottom face turns the
## corners' normals downwards and the slopes render dark and smeared.
const LEAST_CORNER_FACING: float = 0.2


func corners_light_with_their_faces() -> void:
	for path: String in SMOOTH_MODELS:
		var mesh: Mesh = _load_mesh(path)
		if mesh == null:
			continue
		var worst: float = 1.0
		for s: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
			var order: PackedInt32Array = _triangle_order(arrays)
			for t: int in range(0, order.size(), 3):
				var a: Vector3 = points[order[t]]
				var b: Vector3 = points[order[t + 1]]
				var c: Vector3 = points[order[t + 2]]
				var cross: Vector3 = (b - a).cross(c - a)
				if cross.length() < 1e-9:
					continue
				# Godot's front faces wind clockwise: the face points along -cross.
				var face: Vector3 = -cross.normalized()
				for k: int in 3:
					worst = minf(worst, normals[order[t + k]].dot(face))
		check(worst >= LEAST_CORNER_FACING, "%s: every corner's normal leans with its face (worst %.2f, at least %.1f)" % [path.get_file(), worst, LEAST_CORNER_FACING])


## The well's roof is shut along its ridge: straight down from above, every spot under the roof's
## width meets the roof (no slit on either side of the ridge beam).
func well_roof_is_closed() -> void:
	var mesh: Mesh = _load_mesh("res://assets/story/props/well.glb")
	if mesh == null:
		return
	var triangles: Array[PackedVector3Array] = []
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var order: PackedInt32Array = _triangle_order(arrays)
		for t: int in range(0, order.size(), 3):
			triangles.append(PackedVector3Array([points[order[t]], points[order[t + 1]], points[order[t + 2]]]))
	var open: Array[String] = []
	# The roof spans about 1.56 m across the ridge (Godot's z, to 0.78 m either side) and 1.92 to
	# 1.95 m along it (x): from the ridge to the eaves, near both gable ends and in the middle.
	for x: float in [-0.9, -0.6, 0.0, 0.6, 0.9]:
		for i: int in range(-38, 39):
			var z: float = i * 0.02
			var hit: bool = false
			for tri: PackedVector3Array in triangles:
				var at: Variant = Geometry3D.ray_intersects_triangle(Vector3(x, 5.0, z), Vector3.DOWN, tri[0], tri[1], tri[2])
				if at != null and (at as Vector3).y > 2.0:
					hit = true
					break
			if not hit:
				open.append("(%.2f, %.2f)" % [x, z])
	check(open.is_empty(), "the well's roof has no gap seen from above (%d open spots: %s)" % [open.size(), ", ".join(open.slice(0, 6))])


func _load_mesh(path: String) -> Mesh:
	var scene := load(path) as PackedScene
	if scene == null:
		check(false, "%s loads" % path)
		return null
	var model: Node = scene.instantiate()
	var mesh: Mesh = _mesh_of(model)
	model.free()
	return mesh


## A surface's triangles as point numbers, three a triangle (in order when it has no index list).
func _triangle_order(arrays: Array) -> PackedInt32Array:
	var indices: Variant = arrays[Mesh.ARRAY_INDEX]
	if indices != null and (indices as PackedInt32Array).size() > 0:
		return indices
	var order := PackedInt32Array()
	for i: int in (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size():
		order.append(i)
	return order


## The well's two posts run up into the ridge beam: looking along the ridge from either gable end,
## at every height from under the top shingles to the beam, the first thing met is a post (with posts
## that stop short of it the roof floats over them).
func well_posts_meet_the_roof() -> void:
	var triangles: Array[PackedVector3Array] = _triangles_of("res://assets/story/props/well.glb")
	var gaps: Array[String] = []
	for side: float in [1.0, -1.0]:
		for i: int in range(0, 19):
			var height: float = 2.30 + i * 0.01
			var nearest: float = INF
			for tri: PackedVector3Array in triangles:
				var at: Variant = Geometry3D.ray_intersects_triangle(Vector3(side * 3.0, height, 0.0), Vector3(-side, 0.0, 0.0), tri[0], tri[1], tri[2])
				if at != null:
					nearest = minf(nearest, absf(3.0 - side * (at as Vector3).x))
			# The posts' outer faces are 0.775 m from the middle: met within 2.25 m of x = +-3.
			if nearest > 2.3:
				gaps.append("%s%.2f" % ["+" if side > 0.0 else "-", height])
	check(gaps.is_empty(), "the well's posts reach its roof, no gap under the ridge (%d open heights: %s)" % [gaps.size(), ", ".join(gaps.slice(0, 6))])


## The flower bed's flowers stand up on stems with raised blooms (lying flat in the soil they
## would barely show from the game camera): all twelve blooms stand clear of the
## soil, each one a separate head well above it.
const FLOWERS: int = 12
## A bloom with its heart has 75 triangles; any lean keeps most of them above this height.
const BLOOM_HEIGHT: float = 0.35


func flowers_stand_up() -> void:
	var raised: Array[Vector3] = []
	for tri: PackedVector3Array in _triangles_of("res://assets/story/props/flower-bed.glb"):
		if tri[0].y > BLOOM_HEIGHT and tri[1].y > BLOOM_HEIGHT and tri[2].y > BLOOM_HEIGHT:
			raised.append((tri[0] + tri[1] + tri[2]) / 3.0)
	# The raised triangles, grouped by the flower they belong to (blooms stand 0.25 m or more apart).
	var heads: Array[Vector3] = []
	for at: Vector3 in raised:
		var found: bool = false
		for head: Vector3 in heads:
			if Vector2(at.x - head.x, at.z - head.z).length() < 0.15:
				found = true
				break
		if not found:
			heads.append(at)
	check(heads.size() == FLOWERS, "all %d flower-bed blooms stand on stems above %.2f m (%d do, from %d raised triangles)" % [FLOWERS, BLOOM_HEIGHT, heads.size(), raised.size()])


func _triangles_of(path: String) -> Array[PackedVector3Array]:
	var triangles: Array[PackedVector3Array] = []
	var mesh: Mesh = _load_mesh(path)
	if mesh == null:
		return triangles
	for s: int in mesh.get_surface_count():
		var arrays: Array = mesh.surface_get_arrays(s)
		var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var order: PackedInt32Array = _triangle_order(arrays)
		for t: int in range(0, order.size(), 3):
			triangles.append(PackedVector3Array([points[order[t]], points[order[t + 1]], points[order[t + 2]]]))
	return triangles
