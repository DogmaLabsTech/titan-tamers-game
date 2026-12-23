class_name PlaceTerrain
extends RefCounted
## The world kit's "terrain" key (docs/world-kit.md): shapes that make a place's ground more than a
## flat square, built by PlaceArea. The ground the tamer walks on stays flat (y = 0), so each of
## these blocks the tamer where it rises, and they belong at the edges and in the wild area:
##   hills: [{at, size (x, z across), height, colour, block (true)}]: low round mounds;
##   banks: [{at, size (Vector3), turn, colour}]: raised earth or stone strips (a river bank, a terrace);
##   steps: [{at, size (width, rise of one step, depth of one step), count, turn, colour}]: a flight
##          of steps going up northwards (-z), to look at;
##   rivers: [{points (from the place's origin), width}]: flowing water (river_water.gdshader), the
##          tamer stops WATER_BLOCK inside its edge;
##   ponds: [{at, radius}]: still water (pond_water.gdshader), as the "water" key's but with the
##          wild area's water look.
## GroundKind reads rivers and ponds as water (is_water).

const RIVER_SHADER: String = "res://assets/story/shaders/river_water.gdshader"
## A river's ribbon lies this far over the ground; a pond's disc this far.
const WATER_LIFT: float = 0.025
## A hill's mound has this many sides round and rings up.
const HILL_SIDES: int = 24
const HILL_RINGS: int = 6
## A hill blocks the tamer inside this share of its smaller half size (its gentle foot is walkable).
const HILL_BLOCK: float = 0.8


## The terrain of `area`, or null when it has none.
static func build(area: PlaceArea) -> Node3D:
	var terrain: Dictionary = area.data.get("terrain", {})
	if terrain.is_empty():
		return null
	var node := Node3D.new()
	node.name = "Terrain"
	var hills: Array = terrain.get("hills", [])
	for i: int in hills.size():
		node.add_child(_hill(area, hills[i], i))
	var banks: Array = terrain.get("banks", [])
	for i: int in banks.size():
		node.add_child(_bank(area, banks[i], i))
	var steps: Array = terrain.get("steps", [])
	for i: int in steps.size():
		node.add_child(_steps(area, steps[i], i))
	var rivers: Array = terrain.get("rivers", [])
	for i: int in rivers.size():
		node.add_child(_river(area, rivers[i], i))
	var ponds: Array = terrain.get("ponds", [])
	for i: int in ponds.size():
		node.add_child(_pond(area, ponds[i], i))
	return node


static func _earth_material(area: PlaceArea, given: Variant) -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.albedo_color = PlaceKit.earth(area, given)
	look.roughness = 1.0
	return look


static func _hill(area: PlaceArea, hill: Dictionary, index: int) -> StaticBody3D:
	var size: Vector2 = hill.get("size", Vector2(8.0, 8.0))
	var height: float = float(hill.get("height", 1.5))
	var body := StaticBody3D.new()
	body.name = "Hill%d" % index
	body.position = area.at(hill["at"])
	var mesh := MeshInstance3D.new()
	mesh.name = "Mesh"
	mesh.mesh = mound_mesh(size, height)
	mesh.material_override = _earth_material(area, hill.get("colour"))
	body.add_child(mesh)
	if bool(hill.get("block", true)):
		var shape := CollisionShape3D.new()
		shape.name = "Shape"
		var round_shape := CylinderShape3D.new()
		round_shape.radius = minf(size.x, size.y) / 2.0 * HILL_BLOCK
		round_shape.height = height * 2.0
		shape.shape = round_shape
		body.add_child(shape)
	return body


## A low round mound `size` across and `height` tall: a smooth bump (cosine profile) whose foot meets
## the ground with no edge.
static func mound_mesh(size: Vector2, height: float) -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for ring: int in HILL_RINGS:
		for side: int in HILL_SIDES:
			var corners: Array[Vector3] = []
			for c: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				corners.append(_mound_point(size, height, ring + c.y, side + c.x))
			# Clockwise seen from outside: Godot's front face.
			for corner: Vector3 in corners:
				surface.add_vertex(corner)
	surface.generate_normals()
	return surface.commit()


static func _mound_point(size: Vector2, height: float, ring: int, side: int) -> Vector3:
	var out: float = 1.0 - float(ring) / HILL_RINGS
	var angle: float = TAU * side / HILL_SIDES
	var y: float = height * (0.5 + 0.5 * cos(PI * out))
	return Vector3(cos(angle) * out * size.x / 2.0, y, sin(angle) * out * size.y / 2.0)


static func _bank(area: PlaceArea, bank: Dictionary, index: int) -> StaticBody3D:
	var size: Vector3 = bank.get("size", Vector3(6.0, 0.8, 1.5))
	var body := StaticBody3D.new()
	body.name = "Bank%d" % index
	body.position = area.at(bank["at"])
	body.rotation.y = deg_to_rad(float(bank.get("turn", 0.0)))
	var box := BoxMesh.new()
	box.size = size
	box.material = _earth_material(area, bank.get("colour"))
	var mesh := MeshInstance3D.new()
	mesh.name = "Mesh"
	mesh.mesh = box
	mesh.position.y = size.y / 2.0
	body.add_child(mesh)
	body.add_child(PlaceKit.box_shape(size, Vector3(0.0, size.y / 2.0, 0.0)))
	return body


static func _steps(area: PlaceArea, flight: Dictionary, index: int) -> StaticBody3D:
	var size: Vector3 = flight.get("size", Vector3(3.0, 0.2, 0.4))
	var count: int = int(flight.get("count", 4))
	var body := StaticBody3D.new()
	body.name = "Steps%d" % index
	body.position = area.at(flight["at"])
	body.rotation.y = deg_to_rad(float(flight.get("turn", 0.0)))
	var look: StandardMaterial3D = _earth_material(area, flight.get("colour", Color(0.72, 0.7, 0.66)))
	for k: int in count:
		var box := BoxMesh.new()
		box.size = Vector3(size.x, size.y * (k + 1), size.z)
		box.material = look
		var mesh := MeshInstance3D.new()
		mesh.name = "Step%d" % k
		mesh.mesh = box
		mesh.position = Vector3(0.0, size.y * (k + 1) / 2.0, -size.z * k)
		body.add_child(mesh)
	var depth: float = size.z * count
	body.add_child(PlaceKit.box_shape(Vector3(size.x, size.y * count, depth), Vector3(0.0, size.y * count / 2.0, -depth / 2.0 + size.z / 2.0)))
	return body


static func _river(area: PlaceArea, river: Dictionary, index: int) -> Node3D:
	var points: Array = river["points"]
	var width: float = float(river.get("width", 3.0))
	var node := Node3D.new()
	node.name = "River%d" % index
	var mesh := MeshInstance3D.new()
	mesh.name = "Water"
	var world: PackedVector2Array = []
	for p: Vector2 in points:
		var w: Vector3 = area.at(p)
		world.append(Vector2(w.x, w.z))
	mesh.mesh = ribbon_mesh(world, width)
	var look := ShaderMaterial.new()
	look.shader = load(RIVER_SHADER) as Shader
	GroundPaint.water(look)
	look.set_shader_parameter("half_width", width / 2.0)
	look.set_shader_parameter("flow_cycle", RiverWater.FLOW_CYCLE)
	look.set_shader_parameter("flow_rate", RiverWater.flow_rate())
	mesh.material_override = look
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(mesh)
	for k: int in world.size() - 1:
		var a: Vector2 = world[k]
		var b: Vector2 = world[k + 1]
		var edge := StaticBody3D.new()
		edge.name = "Edge%d" % k
		edge.position = Vector3((a.x + b.x) / 2.0, 0.0, (a.y + b.y) / 2.0)
		edge.rotation.y = atan2(b.x - a.x, b.y - a.y)
		var block: float = maxf(width - 2.0 * PlaceMaps.WATER_BLOCK, 0.2)
		edge.add_child(PlaceKit.box_shape(Vector3(block, 4.0, a.distance_to(b) + block), Vector3.ZERO))
		node.add_child(edge)
	return node


## A flat ribbon `width` wide along `line` (the world's x, z), UV in metres (x across from the middle
## line, y along it) and the way it flows in the vertex colour, as RiverWater's.
static func ribbon_mesh(line: PackedVector2Array, width: float) -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	var along: float = 0.0
	var rows: Array[Array] = []
	for k: int in line.size():
		var before: Vector2 = line[maxi(k - 1, 0)]
		var after: Vector2 = line[mini(k + 1, line.size() - 1)]
		var flow: Vector2 = (after - before).normalized()
		var across := Vector2(-flow.y, flow.x)
		if k > 0:
			along += line[k].distance_to(line[k - 1])
		var row: Array = []
		for side: float in [-1.0, 1.0]:
			var at: Vector2 = line[k] + across * side * width / 2.0
			row.append([Vector3(at.x, WATER_LIFT, at.y), Vector2(side * width / 2.0, along),
					Color(flow.x * 0.5 + 0.5, flow.y * 0.5 + 0.5, 0.0, 1.0)])
		rows.append(row)
	for k: int in rows.size() - 1:
		var quad: Array = [rows[k][0], rows[k][1], rows[k + 1][1], rows[k][0], rows[k + 1][1], rows[k + 1][0]]
		var up: bool = ((quad[1][0] as Vector3) - (quad[0][0] as Vector3)).cross((quad[2][0] as Vector3) - (quad[0][0] as Vector3)).y < 0.0
		for t: int in 2:
			var order: Array = [0, 1, 2] if up else [0, 2, 1]
			for o: int in order:
				var v: Array = quad[t * 3 + o]
				surface.set_normal(Vector3.UP)
				surface.set_uv(v[1])
				surface.set_color(v[2])
				surface.add_vertex(v[0])
	return surface.commit()


static func _pond(area: PlaceArea, pond: Dictionary, index: int) -> Node3D:
	var radius: float = float(pond.get("radius", 3.0))
	var middle: Vector3 = area.at(pond["at"])
	var node := StaticBody3D.new()
	node.name = "Pond%d" % index
	node.position = middle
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
	var mesh := MeshInstance3D.new()
	mesh.name = "Water"
	mesh.mesh = disc
	mesh.position.y = WATER_LIFT
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(mesh)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var round_edge := CylinderShape3D.new()
	round_edge.radius = maxf(radius - PlaceMaps.WATER_BLOCK, 0.2)
	round_edge.height = 4.0
	shape.shape = round_edge
	node.add_child(shape)
	return node


## True when `spot` (from place `data`'s origin) is on a river's or a terrain pond's water.
static func is_water(data: Dictionary, spot: Vector2) -> bool:
	var terrain: Dictionary = data.get("terrain", {})
	for pond: Dictionary in terrain.get("ponds", []):
		if spot.distance_to(pond["at"]) < float(pond.get("radius", 3.0)):
			return true
	for river: Dictionary in terrain.get("rivers", []):
		var points: Array = river["points"]
		for k: int in points.size() - 1:
			var near: Vector2 = Geometry2D.get_closest_point_to_segment(spot, points[k], points[k + 1])
			if spot.distance_to(near) < float(river.get("width", 3.0)) / 2.0:
				return true
	return false
