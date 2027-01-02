class_name HatFit
extends RefCounted
## Puts a hat (scripts/clothes/blender/build_hats.py) on the hero's head: the hat hangs on the head's bone, and the hair and
## scalp under it are tucked in, so nothing sticks through. The hat says how much room is in it, each way from the head's
## middle (its `hold`, assets/clothes/hats/holds/<id>.json): what lies further out is drawn in, in its own order, so the locks still
## lie over one another; below the rim the hair comes out again softly.
## It reads the model it is given, so a new hero model needs nothing here as long as the head is where it was.

## Another colour of a hat is a picture beside it, colours/<hat>--<colour>.jpg, and `<hat>--<colour>` is its id.
const HATS: String = "res://assets/clothes/hats/"
const COLOUR: String = "--"
const NODE: StringName = &"WornHat"
const WORN: StringName = &"worn_hat"
const OWN_MESH: StringName = &"own_mesh_under_hat"
## Metres kept free between the hat's inside and the hair, and how deep the drawn-in hair is packed under it.
const GAP: float = 0.006
const PACK: float = 0.016
## Below the rim the hair may stand out again by this much for each metre further down, starting BITE inside the rim.
const FLARE: float = 2.0
const BITE: float = 0.004
## Hair that a hat covers moves with the head and swings no more; this far under the rim (radians, seen from the head's middle) it
## swings as ever.
const LOOSE_AGAIN: float = 0.36
## The fringe is drawn up under a hat: this much of what hangs below the rim is left, all of it from FRINGE_ENDS (radians round from the front) on.
const FRINGE: float = 0.45
const FRINGE_FULL: float = 0.60
const FRINGE_ENDS: float = 1.15
## The middle of the head in a hat that is worn (Godot's axes).
const MIDDLE: Vector3 = Vector3(0.0, 1.50, 0.01)
## Only points this high (metres over the feet) are looked at.
const NECK: float = 1.40

static var _holds: Dictionary[String, Dictionary] = {}
static var _pressed: Dictionary[String, ArrayMesh] = {}
static var _painted: Dictionary[String, ShaderMaterial] = {}


## The hat `id` on the hero under `look` ("": bare-headed again). Returns the hat's node.
static func wear(look: Node, id: String, hats: String = HATS) -> Node3D:
	take_off(look)
	if id.is_empty():
		return null
	var hat: String = id.get_slice(COLOUR, 0)
	var hold: Dictionary = _hold(hat, hats)
	var model: Node3D = _model(hat, hats)
	var body: MeshInstance3D = _body(look)
	if hold.is_empty() or model == null or body == null:
		push_warning("HatFit: no hat %s" % id)
		return null
	var skeleton := body.get_node(body.skeleton) as Skeleton3D
	var own: Mesh = body.mesh
	var values: Array[float] = []
	for i: int in body.get_blend_shape_count():
		values.append(body.get_blend_shape_value(i))
	var over: Material = body.get_surface_override_material(0)
	body.mesh = _tucked(body.mesh, hat, hold, _names(body))
	body.set_surface_override_material(0, over)
	_shadow_too(body)
	for i: int in values.size():
		body.set_blend_shape_value(i, values[i])
	var on := BoneAttachment3D.new()
	on.name = NODE
	# Kept here and not on his body: a copy of that (Tamer.cheap_shadow) would copy the whole mesh too.
	on.set_meta(OWN_MESH, own)
	on.set_meta(WORN, id)
	on.bone_name = "head"
	skeleton.add_child(on)
	LookToon.apply(model)
	if id != hat:
		_paint(model, id, hats)
	on.add_child(model)
	model.transform = skeleton.get_bone_global_rest(skeleton.find_bone("head")).affine_inverse()
	var arms: HatArms = HatArms.make(skeleton, hold)
	if arms != null:
		skeleton.add_child(arms)
	return model


## The hat `id` by itself, in its colour and the style's shading: for a shelf or a picture. Its origin is where the hero's feet would be,
## its middle MIDDLE over that, its front -z.
static func show(id: String, hats: String = HATS) -> Node3D:
	var model: Node3D = _model(id.get_slice(COLOUR, 0), hats)
	if model == null:
		return null
	LookToon.apply(model)
	if id.contains(COLOUR):
		_paint(model, id, hats)
	return model


## The id of the hat he has on ("": none).
static func worn_by(look: Node) -> String:
	var on: Node = _on(_body(look))
	return str(on.get_meta(WORN)) if on != null else ""


## What holds the hat on his head, null when he is bare-headed.
static func _on(body: MeshInstance3D) -> Node:
	return body.get_node(body.skeleton).get_node_or_null(String(NODE)) if body != null else null


static func take_off(look: Node) -> void:
	var body: MeshInstance3D = _body(look)
	var on: Node = _on(body)
	if on == null:
		return
	var over: Material = body.get_surface_override_material(0)
	body.mesh = on.get_meta(OWN_MESH)
	body.set_surface_override_material(0, over)
	_shadow_too(body)
	var arms: Node = on.get_node_or_null("../HatArms")
	for node: Node in [on, arms] as Array[Node]:
		if node != null:
			node.get_parent().remove_child(node)
			node.queue_free()


## His shadow-only copy (Tamer.cheap_shadow) goes along.
static func _shadow_too(body: MeshInstance3D) -> void:
	var shadow := body.get_node_or_null("../%s_shadow" % body.name) as MeshInstance3D
	if shadow != null:
		shadow.mesh = body.mesh


## The ids of a hat's other colours.
static func colours(hat: String) -> PackedStringArray:
	var out := PackedStringArray()
	for file: String in ResourceLoader.list_directory(HATS + "colours/"):
		if file.ends_with(".jpg") and file.begins_with(hat + COLOUR):
			out.append(file.get_basename())
	return out


## The hat's own shading with another picture. LookToon's material belongs to every copy of the hat, so the colour gets one of its own.
static func _paint(model: Node3D, id: String, hats: String) -> void:
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		if not _painted.has(id):
			var path: String = "%scolours/%s.jpg" % [hats, id]
			var picture: Texture2D = null
			if ResourceLoader.exists(path):
				picture = load(path) as Texture2D
			elif FileAccess.file_exists(path):  # a try-out straight from the builder
				var image: Image = Image.load_from_file(path)
				image.generate_mipmaps()
				picture = ImageTexture.create_from_image(image)
			var own := mesh_node.get_surface_override_material(0) as ShaderMaterial
			if picture == null or own == null:
				push_warning("HatFit: no colour %s" % id)
				return
			var other := own.duplicate() as ShaderMaterial
			other.set_shader_parameter(&"albedo_texture", picture)
			_painted[id] = other
		mesh_node.set_surface_override_material(0, _painted[id])


## The hero's mesh: skinned, with a face that blinks.
static func _body(look: Node) -> MeshInstance3D:
	for found: Node in look.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := found as MeshInstance3D
		if mesh_node.skin != null and mesh_node.mesh is ArrayMesh and mesh_node.find_blend_shape_by_name(&"blink") >= 0:
			return mesh_node
	return null


static func _hold(id: String, hats: String) -> Dictionary:
	if not _holds.has(id):
		var read: Variant = JSON.parse_string(FileAccess.get_file_as_string("%sholds/%s.json" % [hats, id]))
		if read is not Dictionary:
			return {}
		var table: Dictionary = read
		table["reach"] = _reach(table)
		table["rim"] = _rim(table)
		_holds[id] = table
	return _holds[id]


static func _model(id: String, hats: String) -> Node3D:
	var path: String = "%s%s.glb" % [hats, id]
	if ResourceLoader.exists(path):
		return (load(path) as PackedScene).instantiate() as Node3D
	# A try-out straight from the builder (tests/clothes/hat_view.gd).
	var file := GLTFDocument.new()
	var state := GLTFState.new()
	return file.generate_scene(state) as Node3D if FileAccess.file_exists(path) and file.append_from_file(path, state) == OK else null


## For each way round and each row (from straight down to straight up) how far out the hair may be.
static func _reach(table: Dictionary) -> PackedFloat32Array:
	var turns: int = int(table["turns"])
	var rows: int = int(table["rows"])
	var hold: Array = table["hold"]
	var out := PackedFloat32Array()
	out.resize(turns * rows)
	for i: int in turns:
		var last: float = 0.0
		var last_high: float = 0.0
		for row: int in range(rows - 1, -1, -1):
			var high: float = (row + 0.5) / rows * PI - PI / 2.0
			var far: float = float(hold[row * turns + i])
			if far > 0.0 and (last == 0.0 or high > -0.6):
				last = far - GAP
				last_high = high
				out[row * turns + i] = last
			else:
				# Under the rim: freer the further down.
				out[row * turns + i] = last - BITE + FLARE * last * maxf(last_high - high - 0.03, 0.0) if last > 0.0 else 9.0
	# Where the hat slopes in, the closest of its neighbours counts: between two of them it is closer than their middle.
	var close: PackedFloat32Array = out.duplicate()
	for row: int in rows:
		for i: int in turns:
			for up: int in [maxi(row - 1, 0), row, mini(row + 1, rows - 1)]:
				for round: int in [-1, 0, 1]:
					var j: int = up * turns + posmod(i + round, turns)
					if float(hold[j]) > 0.0 and float(hold[row * turns + i]) > 0.0:
						close[row * turns + i] = minf(close[row * turns + i], out[j])
	return close


## How high the hat's rim is, for each way round (radians up from the head's middle).
static func _rim(table: Dictionary) -> PackedFloat32Array:
	var turns: int = int(table["turns"])
	var rows: int = int(table["rows"])
	var out := PackedFloat32Array()
	for i: int in turns:
		var low: float = PI / 2.0
		for row: int in range(rows - 1, -1, -1):
			var high: float = float(row) / rows * PI - PI / 2.0
			if float(table["hold"][row * turns + i]) <= 0.0 or high < -0.7:
				break
			low = high
		out.append(low)
	return out


## The hair's own bones give way to the head's where the hat holds the hair.
static func _held(points: PackedVector3Array, bones: PackedInt32Array, weights: PackedFloat32Array, hold: Dictionary, names: PackedStringArray) -> void:
	var m: Array = hold["middle"]
	var middle := Vector3(m[0], m[2], -float(m[1]))
	var rim: PackedFloat32Array = hold["rim"]
	var head: int = names.find("head")
	var per: int = bones.size() / points.size()
	var swings := PackedByteArray()
	for name: String in names:
		swings.append(1 if name == "cap" or name.begins_with("hair") else 0)
	for i: int in points.size():
		if points[i].y < NECK:
			continue
		var off: Vector3 = points[i] - middle
		var at: float = fposmod(atan2(-off.x, -off.z), TAU) / TAU * rim.size()
		var edge: float = PI / 2.0  # the lowest near by: hair beside an ear flap holds still too, or it would swing through it
		for n: int in range(-1, 3):
			edge = minf(edge, rim[posmod(int(at) + n, rim.size())])
		var share: float = 1.0 - smoothstep(0.06, LOOSE_AGAIN, edge - asin(clampf(off.y / maxf(off.length(), 0.001), -1.0, 1.0)))
		if share <= 0.0:
			continue
		var moved: float = 0.0
		var to: int = -1
		var spare: int = -1
		for k: int in per:
			var slot: int = i * per + k
			if weights[slot] > 0.0 and swings[bones[slot]] == 1:
				moved += weights[slot] * share
				weights[slot] *= 1.0 - share
			if weights[slot] > 0.0 and bones[slot] == head:
				to = slot
			elif weights[slot] <= 0.001:
				spare = slot
		if moved <= 0.0:
			continue
		if to < 0:
			to = spare
		if to < 0:  # no room for the head: the strongest of the hair's bones becomes it
			for k: int in per:
				var slot: int = i * per + k
				if swings[bones[slot]] == 1 and (to < 0 or weights[slot] > weights[to]):
					to = slot
		if bones[to] != head:
			bones[to] = head
		weights[to] += moved


static func _names(body: MeshInstance3D) -> PackedStringArray:
	var skeleton := body.get_node(body.skeleton) as Skeleton3D
	var out := PackedStringArray()
	for i: int in body.skin.get_bind_count():
		var called: String = body.skin.get_bind_name(i)
		out.append(called if not called.is_empty() else String(skeleton.get_bone_name(body.skin.get_bind_bone(i))))
	return out


## Which points are hair: every lock that anywhere swings on the hair's bones, up to its roots.
static func _hair(points: PackedVector3Array, bones: PackedInt32Array, weights: PackedFloat32Array, corners: PackedInt32Array, names: PackedStringArray) -> PackedByteArray:
	var out := PackedByteArray()
	out.resize(points.size())
	var per: int = bones.size() / points.size()
	for i: int in bones.size():
		if weights[i] > 0.02 and names[bones[i]].begins_with("hair"):
			out[i / per] = 1
	var near := PackedInt32Array()
	for t: int in range(0, corners.size(), 3):
		if points[corners[t]].y > NECK - 0.1:
			near.append(t)
	var more: bool = true
	while more:
		more = false
		for t: int in near:
			var n: int = out[corners[t]] + out[corners[t + 1]] + out[corners[t + 2]]
			if n == 1 or n == 2:
				out[corners[t]] = 1
				out[corners[t + 1]] = 1
				out[corners[t + 2]] = 1
				more = true
	return out


static func _tucked(own: Mesh, id: String, hold: Dictionary, names: PackedStringArray) -> ArrayMesh:
	# By where it was read from: the hero's model is let go and read again between a town and a fight.
	var key: String = "%s|%s" % [id, own.resource_path if not own.resource_path.is_empty() else str(own.get_rid().get_id())]
	if _pressed.has(key):
		return _pressed[key]
	var arrays: Array = own.surface_get_arrays(0)
	var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var bones: PackedInt32Array = arrays[Mesh.ARRAY_BONES]
	var weights: PackedFloat32Array = arrays[Mesh.ARRAY_WEIGHTS]
	var hair: PackedByteArray = _hair(points, bones, weights, arrays[Mesh.ARRAY_INDEX], names)
	_held(points, bones, weights, hold, names)
	arrays[Mesh.ARRAY_BONES] = bones
	arrays[Mesh.ARRAY_WEIGHTS] = weights
	var shift: Dictionary[int, Vector3] = _shifts(points, hold, hair)
	for i: int in shift:
		points[i] += shift[i]
	arrays[Mesh.ARRAY_VERTEX] = points
	var shapes: Array[Array] = own.surface_get_blend_shape_arrays(0)
	var source := own as ArrayMesh
	if source.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_NORMALIZED:
		for shape: Array in shapes:
			var held: PackedVector3Array = shape[Mesh.ARRAY_VERTEX]
			for i: int in shift:
				held[i] += shift[i]
			shape[Mesh.ARRAY_VERTEX] = held
	var out := ArrayMesh.new()
	out.resource_name = own.resource_name
	for i: int in source.get_blend_shape_count():
		out.add_blend_shape(source.get_blend_shape_name(i))
	out.blend_shape_mode = source.blend_shape_mode
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, shapes, PeoplePaint._lods(own), own.surface_get_format(0) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	out.surface_set_material(0, own.surface_get_material(0))
	_pressed[key] = out
	return out


## How far each point under the hat has to move (only those that do).
static func _shifts(points: PackedVector3Array, hold: Dictionary, hair: PackedByteArray) -> Dictionary[int, Vector3]:
	var m: Array = hold["middle"]
	var middle := Vector3(m[0], m[2], -float(m[1]))  # from Blender's axes
	var turns: int = int(hold["turns"])
	var rows: int = int(hold["rows"])
	var reach: PackedFloat32Array = hold["reach"]
	var rim: PackedFloat32Array = hold["rim"]
	var out: Dictionary[int, Vector3] = {}
	for i: int in points.size():
		var p: Vector3 = points[i]
		if p.y < NECK:
			continue
		var off: Vector3 = p - middle
		if hair[i] == 1:
			var turn: float = atan2(-off.x, -off.z)
			var short: float = (1.0 - FRINGE) * (1.0 - smoothstep(FRINGE_FULL, FRINGE_ENDS, absf(turn)))
			var under: float = Vector2(off.x, off.z).length() * tan(rim[roundi(fposmod(turn, TAU) / TAU * turns) % turns]) - off.y
			if under > 0.0 and short > 0.0:
				off.y += under * short
				out[i] = off - (p - middle)
		var far: float = off.length()
		if far < 0.05:
			continue
		var at: float = fposmod(atan2(-off.x, -off.z), TAU) / TAU * turns
		var up: float = clampf((asin(clampf(off.y / far, -1.0, 1.0)) + PI / 2.0) / PI * rows - 0.5, 0.0, rows - 1.001)
		var a: int = int(at) % turns
		var b: int = (a + 1) % turns
		var r: int = int(up)
		var most: float = lerpf(lerpf(reach[r * turns + a], reach[r * turns + b], fposmod(at, 1.0)),
				lerpf(reach[(r + 1) * turns + a], reach[(r + 1) * turns + b], fposmod(at, 1.0)), up - r)
		var free: float = most - PACK
		if far > free:
			var now: float = free + PACK * (1.0 - exp(-(far - free) / PACK))
			out[i] = off * (now / far) - (p - middle)
	return out
