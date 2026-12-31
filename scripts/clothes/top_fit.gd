class_name TopFit
extends RefCounted
## Puts a hoodie or a jacket (scripts/clothes/blender/build_hoodie.py) on the hero over his shirt: his mesh is copied without the
## triangles that lie wholly under the top (its hold, assets/clothes/tops/holds/<top>.json: where those points are at rest), and the
## top is added to that copy as a second surface, on the same bones and with the same mesh shapes. So every move, breath and swing
## drives both, with nothing to run each frame.
## HatFit changes the same mesh and must find it as it was: the top comes off before a hat is changed and goes on after it. outfit()
## does both in that order; HatFit.wear() must not be called on its own while a top is on.

## Another colour of a top is a picture beside it, colours/<top>--<colour>.jpg, and `<top>--<colour>` is its id.
const TOPS: String = "res://assets/clothes/tops/"
const COLOUR: String = HatFit.COLOUR
const NODE: StringName = &"WornTop"
const OWN_MESH: StringName = &"own_mesh_under_top"
const WORN: StringName = &"worn_top"
## Which of the dressed hero's surfaces is the top.
const SURFACE: int = 1

## What was worked out once: the hero with a top on (by his mesh and the top), a top's parts, his triangles without those under it.
static var _dressed: Dictionary[String, ArrayMesh] = {}
static var _parts: Dictionary[String, Dictionary] = {}
static var _left: Dictionary[String, Dictionary] = {}
static var _painted: Dictionary[String, ShaderMaterial] = {}


## A hat and a top together (either may be ""), whatever he had on before. Changes only what is not on him yet.
static func outfit(look: Node, hat: String, top: String, hats: String = HatFit.HATS, tops: String = TOPS) -> void:
	var new_hat: bool = HatFit.worn_by(look) != hat
	if new_hat or worn_by(look) != top:
		take_off(look)
	if new_hat:
		HatFit.wear(look, hat, hats)
	if worn_by(look) != top:
		wear(look, top, tops)


## The top `id` on the hero under `look` ("": his shirt again).
static func wear(look: Node, id: String, tops: String = TOPS) -> void:
	take_off(look)
	if id.is_empty():
		return
	var body: MeshInstance3D = HatFit._body(look)
	var part: Dictionary = _part(id.get_slice(COLOUR, 0), tops)
	if body == null or part.is_empty():
		push_warning("TopFit: no top %s" % id)
		return
	var paint: ShaderMaterial = _paint(id, part, tops)
	var values: Array[float] = []
	for i: int in body.get_blend_shape_count():
		values.append(body.get_blend_shape_value(i))
	var over: Material = body.get_surface_override_material(0)
	# Kept on a node beside his body and not on it: a copy of that (Tamer.cheap_shadow) would copy the whole mesh too.
	var note := Node.new()
	note.name = NODE
	note.set_meta(OWN_MESH, body.mesh)
	note.set_meta(WORN, id)
	body.get_node(body.skeleton).add_child(note)
	body.mesh = _on(body, id.get_slice(COLOUR, 0), part)
	body.set_surface_override_material(0, over)
	body.set_surface_override_material(SURFACE, paint)
	for i: int in values.size():
		body.set_blend_shape_value(i, values[i])
	HatFit._shadow_too(body)


static func take_off(look: Node) -> void:
	var body: MeshInstance3D = HatFit._body(look)
	var note: Node = _note(body)
	if note == null:
		return
	var over: Material = body.get_surface_override_material(0)
	body.mesh = note.get_meta(OWN_MESH)
	body.set_surface_override_material(0, over)
	HatFit._shadow_too(body)
	note.get_parent().remove_child(note)
	note.queue_free()


static func _note(body: MeshInstance3D) -> Node:
	return body.get_node(body.skeleton).get_node_or_null(String(NODE)) if body != null else null


## The id of the top he has on ("": none).
static func worn_by(look: Node) -> String:
	var note: Node = _note(HatFit._body(look))
	return str(note.get_meta(WORN)) if note != null else ""


## The top he has on drawn in full light (TitanFigure.in_full_light), its colour kept.
static func in_full_light(look: Node) -> void:
	var body: MeshInstance3D = HatFit._body(look)
	if _note(body) != null:
		body.set_surface_override_material(SURFACE, TitanFigure.full_light_look(body.get_surface_override_material(SURFACE)))


## The ids of a top's other colours.
static func colours(top: String) -> PackedStringArray:
	var out := PackedStringArray()
	for file: String in ResourceLoader.list_directory(TOPS + "colours/"):
		if file.ends_with(".jpg") and file.begins_with(top + COLOUR):
			out.append(file.get_basename())
	return out


## The top's toon shading, in the colour asked for.
static func _paint(id: String, part: Dictionary, tops: String) -> ShaderMaterial:
	var own: ShaderMaterial = part["paint"]
	if not id.contains(COLOUR):
		return own
	if not _painted.has(id):
		var picture: Texture2D = null
		var path: String = "%scolours/%s.jpg" % [tops, id]
		if ResourceLoader.exists(path):
			picture = load(path) as Texture2D
		elif FileAccess.file_exists(path):  # a try-out straight from the builder
			var image: Image = Image.load_from_file(path)
			image.generate_mipmaps()
			picture = ImageTexture.create_from_image(image)
		if picture == null:
			push_warning("TopFit: no colour %s" % id)
			return own
		var other := own.duplicate() as ShaderMaterial
		other.set_shader_parameter(&"albedo_texture", picture)
		_painted[id] = other
	return _painted[id]


## A top as it is read once: its surface, its shapes, its lower details, the names of its bones, its paint and its hold.
static func _part(top: String, tops: String) -> Dictionary:
	if _parts.has(top):
		return _parts[top]
	var path: String = "%s%s.glb" % [tops, top]
	var hold: Variant = JSON.parse_string(FileAccess.get_file_as_string("%sholds/%s.json" % [tops, top]))
	var scene: Node = null
	if ResourceLoader.exists(path):
		scene = (load(path) as PackedScene).instantiate()
	elif FileAccess.file_exists(path):  # a try-out straight from the builder (tests/clothes/top_view.gd)
		var file := GLTFDocument.new()
		var state := GLTFState.new()
		if file.append_from_file(path, state) == OK:
			scene = file.generate_scene(state)
	if scene == null or hold is not Dictionary:
		return {}
	LookToon.apply(scene)
	var node := scene.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D
	var skeleton := node.get_node_or_null(node.skeleton) as Skeleton3D
	var bones := PackedStringArray()  # (a skin may name its bones by number only)
	for i: int in node.skin.get_bind_count():
		var bone: String = node.skin.get_bind_name(i)
		bones.append(bone if not bone.is_empty() else String(skeleton.get_bone_name(node.skin.get_bind_bone(i))))
	var source := node.mesh as ArrayMesh
	var shapes := PackedStringArray()
	for i: int in source.get_blend_shape_count():
		shapes.append(source.get_blend_shape_name(i))
	_parts[top] = {
		"cloth": source.surface_get_arrays(0), "held": source.surface_get_blend_shape_arrays(0), "shapes": shapes, "mode": source.blend_shape_mode,
		"lods": PeoplePaint._lods(source), "bones": bones, "paint": node.get_active_material(0), "hold": hold,
	}
	scene.free()
	return _parts[top]


static func _on(body: MeshInstance3D, top: String, part: Dictionary) -> ArrayMesh:
	var own := body.mesh as ArrayMesh
	# By where it was read from, as HatFit does; under a hat by that hat's mesh, which HatFit keeps.
	var key: String = "%s|%s" % [top, own.resource_path if not own.resource_path.is_empty() else str(own.get_rid().get_id())]
	if _dressed.has(key):
		return _dressed[key]
	var out := ArrayMesh.new()
	out.resource_name = own.resource_name
	for i: int in own.get_blend_shape_count():
		out.add_blend_shape(own.get_blend_shape_name(i))
	out.blend_shape_mode = own.blend_shape_mode
	# The hero, without what the top covers.
	var arrays: Array = own.surface_get_arrays(0)
	var left: Dictionary = _left_of(own, arrays, top, part["hold"])
	arrays[Mesh.ARRAY_INDEX] = left["near"]
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, own.surface_get_blend_shape_arrays(0), left["lods"], own.surface_get_format(0) & Mesh.ARRAY_FLAG_COMPRESS_ATTRIBUTES)
	out.surface_set_material(0, own.surface_get_material(0))
	# The top, on the hero's bones, with his shapes.
	var cloth: Array = (part["cloth"] as Array).duplicate()
	cloth[Mesh.ARRAY_BONES] = _on_bones(cloth[Mesh.ARRAY_BONES], part["bones"], body)
	var shapes: Array[Array] = []
	for i: int in own.get_blend_shape_count():
		var at: int = (part["shapes"] as PackedStringArray).find(own.get_blend_shape_name(i))
		var shape: Array = []
		shape.resize(Mesh.ARRAY_MAX)
		var spots: PackedVector3Array = (cloth[Mesh.ARRAY_VERTEX] as PackedVector3Array).duplicate()
		var ways: PackedVector3Array = (cloth[Mesh.ARRAY_NORMAL] as PackedVector3Array).duplicate()
		var along: PackedFloat32Array = (cloth[Mesh.ARRAY_TANGENT] as PackedFloat32Array).duplicate()
		if own.blend_shape_mode == Mesh.BLEND_SHAPE_MODE_RELATIVE:
			spots.fill(Vector3.ZERO)
			ways.fill(Vector3.ZERO)
			along.fill(0.0)
		if at >= 0 and part["mode"] == own.blend_shape_mode:
			spots = part["held"][at][Mesh.ARRAY_VERTEX]
		shape[Mesh.ARRAY_VERTEX] = spots
		shape[Mesh.ARRAY_NORMAL] = ways
		shape[Mesh.ARRAY_TANGENT] = along
		shapes.append(shape)
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, cloth, shapes, part["lods"])
	out.surface_set_material(SURFACE, part["paint"])
	_dressed[key] = out
	return out


## The hero's triangles that are not wholly under the top, near by ("near") and at his lower details ("lods"). A hat moves only
## his hair, so with or without one they are the same.
static func _left_of(own: ArrayMesh, arrays: Array, top: String, hold: Dictionary) -> Dictionary:
	var key: String = "%s|%d" % [top, (arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size()]
	if _left.has(key):
		return _left[key]
	var gone: PackedByteArray = _under(arrays[Mesh.ARRAY_VERTEX], hold)
	var lods: Dictionary = {}
	var own_lods: Dictionary = PeoplePaint._lods(own)
	for far: float in own_lods:
		var kept: PackedInt32Array = _kept(own_lods[far], gone)
		if not kept.is_empty():
			lods[far] = kept
	_left[key] = {"near": _kept(arrays[Mesh.ARRAY_INDEX], gone), "lods": lods}
	return _left[key]


## 1 for each of the hero's points that lies under the top.
static func _under(points: PackedVector3Array, hold: Dictionary) -> PackedByteArray:
	var grid: float = hold["grid"]
	var spots: Array = hold["under"]
	var known: Dictionary[Vector3i, bool] = {}
	for i: int in range(0, spots.size(), 3):
		known[Vector3i(int(spots[i]), int(spots[i + 1]), int(spots[i + 2]))] = true
	var gone := PackedByteArray()
	gone.resize(points.size())
	for i: int in points.size():
		var p: Vector3 = points[i] * grid
		# The import rounds a point a little: the next step on either side counts too.
		var low := Vector3i((p - Vector3(0.3, 0.3, 0.3)).round())
		var high := Vector3i((p + Vector3(0.3, 0.3, 0.3)).round())
		for x: int in range(low.x, high.x + 1):
			for y: int in range(low.y, high.y + 1):
				for z: int in range(low.z, high.z + 1):
					if known.has(Vector3i(x, y, z)):
						gone[i] = 1
	return gone


static func _kept(indices: PackedInt32Array, gone: PackedByteArray) -> PackedInt32Array:
	var out := PackedInt32Array()
	for i: int in range(0, indices.size(), 3):
		if gone[indices[i]] == 0 or gone[indices[i + 1]] == 0 or gone[indices[i + 2]] == 0:
			out.append(indices[i])
			out.append(indices[i + 1])
			out.append(indices[i + 2])
	return out


## The top's bone numbers, turned into those of the hero's own skin.
static func _on_bones(bones: PackedInt32Array, names: PackedStringArray, body: MeshInstance3D) -> PackedInt32Array:
	var skeleton := body.get_node(body.skeleton) as Skeleton3D
	var at: Dictionary[String, int] = {}
	for i: int in body.skin.get_bind_count():
		var bone: String = body.skin.get_bind_name(i)
		at[bone if not bone.is_empty() else String(skeleton.get_bone_name(body.skin.get_bind_bone(i)))] = i
	var out: PackedInt32Array = bones.duplicate()
	for i: int in out.size():
		out[i] = at.get(names[bones[i]], 0)
	return out
