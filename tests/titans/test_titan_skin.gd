extends GameTest
## The titan's side of the toon shading (LookToon.titan_skin, look_titan.gdshaderinc): on for every surface
## of every titan's model and off for people and props; the kit's painted eyes and flames (titan_kit.py) come
## in with their colours, are drawn as eyes and flames, and their UVs are laid the way the shader
## reads them (an eye closes along its v, a flame's tip is at v 0).

const KIT_BUILT: Array[String] = ["cinderpup", "driplet", "vinelet"]  # built with the painted eyes
## A person, a prop of the towns and the style's own props (these last lie under assets/titans/).
const OTHERS: Array[String] = ["res://assets/story/tamer/tamer.glb", "res://assets/story/props/well.glb", "res://assets/titans/look/look_props.glb"]
const SKIN: Array[StringName] = [&"titan", &"gloss", &"eye", &"blink", &"flame"]


func run() -> void:
	for file: String in DirAccess.get_files_at(LookToon.TITANS):
		if file.get_extension() == "glb":
			_check_titan(file.get_basename())
	for id: String in KIT_BUILT:
		_check_eyes(id)
	_check_flames("cinderpup")
	_check_others()


func _surfaces(id: String) -> Array[Array]:
	var model: Node = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	LookToon.apply(model)
	var out: Array[Array] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		for s: int in mesh_node.mesh.get_surface_count():
			out.append([mesh_node.mesh.surface_get_material(s), mesh_node.get_surface_override_material(s), mesh_node.mesh, s])
	model.free()
	return out


func _check_titan(id: String) -> void:
	var on: int = 0
	var painted: int = 0
	var coloured: int = 0
	var surfaces: Array[Array] = _surfaces(id)
	for row: Array in surfaces:
		var own := row[0] as BaseMaterial3D
		var drawn := row[1] as ShaderMaterial
		if drawn != null and drawn.get_shader_parameter(&"titan") == 1.0:
			on += 1
		if (row[2] as ArrayMesh).surface_get_format(row[3]) & Mesh.ARRAY_FORMAT_COLOR:
			painted += 1
			coloured += int(own.vertex_color_use_as_albedo)
	check(not surfaces.is_empty() and on == surfaces.size(), "%s: every surface is drawn as titan skin (%d of %d)" % [id, on, surfaces.size()])
	check(painted == surfaces.size() or id not in KIT_BUILT, "%s: every surface came in with its painted colours (%d of %d)" % [id, painted, surfaces.size()])
	check(coloured == painted, "%s: every surface with vertex colours shows them (%d of %d)" % [id, coloured, painted])
	for row: Array in surfaces:
		var drawn := row[1] as ShaderMaterial
		if drawn != null and (drawn.get_shader_parameter(&"blink") == 1.0 or drawn.get_shader_parameter(&"flame") == 1.0):
			_check_moving(id, row)


## Only a part the kit painted may move in the shader: it has colours, and UVs the shader can read (an eye's are
## metres from its middle at 0.5). An older model's eye would tear apart at every blink.
func _check_moving(id: String, row: Array) -> void:
	var what: String = (row[0] as Material).resource_name
	var arrays: Array = (row[2] as Mesh).surface_get_arrays(row[3])
	check(arrays[Mesh.ARRAY_COLOR] != null, "%s: %s, which moves in the shader, was painted by the kit" % [id, what])
	if (row[1] as ShaderMaterial).get_shader_parameter(&"blink") != 1.0:
		return
	var far: float = 0.0
	for uv: Vector2 in arrays[Mesh.ARRAY_TEX_UV] as PackedVector2Array:
		far = maxf(far, maxf(absf(uv.x - 0.5), absf(uv.y - 0.5)))
	check(far < 0.25, "%s: the eyes' UVs are metres from their middle (at most %.2f)" % [id, far])


## The eyes: one material, blinking, both eyes' points close towards their middle and never past it.
func _check_eyes(id: String) -> void:
	var eyes: Array[Array] = _surfaces(id).filter(func(row: Array) -> bool: return (row[0] as Material).resource_name == LookToon.EYE)
	check(eyes.size() == 1, "%s has painted eyes in one material (%d)" % [id, eyes.size()])
	for row: Array in eyes:
		var drawn := row[1] as ShaderMaterial
		check(drawn.get_shader_parameter(&"eye") == 1.0 and drawn.get_shader_parameter(&"blink") == 1.0, "%s: the eyes shine and blink" % id)
		var arrays: Array = (row[2] as Mesh).surface_get_arrays(row[3])
		var at: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
		var way: PackedFloat32Array = arrays[Mesh.ARRAY_TANGENT]
		var normal: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
		var least_up: float = 1.0
		var open := Vector2(INF, -INF)  # the eyes' lowest and highest point, open and shut
		var shut := Vector2(INF, -INF)
		for i: int in at.size():
			# As the shader closes it (titan_move): along the binormal, onto the closing line.
			var up: Vector3 = normal[i].cross(Vector3(way[i * 4], way[i * 4 + 1], way[i * 4 + 2])) * way[i * 4 + 3]
			var line: float = 3.0 * (uv[i].x - 0.5) * (uv[i].x - 0.5) - 0.012
			var closed: Vector3 = at[i] - up * (0.5 - uv[i].y - line) * 0.92
			least_up = minf(least_up, up.y)
			open = Vector2(minf(open.x, at[i].y), maxf(open.y, at[i].y))
			shut = Vector2(minf(shut.x, closed.y), maxf(shut.y, closed.y))
		check(least_up > 0.5, "%s: every point of the eyes knows which way is up (%.2f)" % [id, least_up])
		check(shut.y - shut.x < 0.4 * (open.y - open.x), "%s: the eyes close to a line (%.3f m open, %.3f shut)" % [id, open.y - open.x, shut.y - shut.x])


func _check_flames(id: String) -> void:
	var flames: Array[Array] = _surfaces(id).filter(func(row: Array) -> bool: return (row[0] as Material).resource_name == LookToon.FLAME)
	check(flames.size() == 1, "%s has painted flames in one material (%d)" % [id, flames.size()])
	for row: Array in flames:
		check((row[1] as ShaderMaterial).get_shader_parameter(&"flame") == 1.0, "%s: the flames glow and lick" % id)
		check((row[0] as BaseMaterial3D).shading_mode == BaseMaterial3D.SHADING_MODE_UNSHADED, "%s: the flames glow without the toon shader too" % id)
		var arrays: Array = (row[2] as Mesh).surface_get_arrays(row[3])
		var uv: PackedVector2Array = arrays[Mesh.ARRAY_TEX_UV]
		var colour: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
		var tip := Vector2.ZERO  # green (yellow has it, red has none) at the tips and at the roots: sum, count
		var root := Vector2.ZERO
		for i: int in uv.size():
			if uv[i].y < 0.1:
				tip += Vector2(colour[i].g, 1.0)
			elif uv[i].y > 0.9:
				root += Vector2(colour[i].g, 1.0)
		check(tip.y > 0.0 and root.y > 0.0 and tip.x / tip.y > root.x / root.y + 0.15,
			"%s: the flames grow more yellow from v 1 (the root) to v 0 (the tip)" % id)


## A material that is no titan's own draws as before.
func _check_others() -> void:
	for path: String in OTHERS:
		var model: Node = (load(path) as PackedScene).instantiate()
		var meshes: Array[Node] = model.find_children("*", "MeshInstance3D", true, false)
		if model is MeshInstance3D:  # a prop of one mesh is its scene's root
			meshes.append(model)
		var toon: int = 0
		var skin: int = 0
		for node: Node in meshes:
			for s: int in (node as MeshInstance3D).mesh.get_surface_count():
				var own := (node as MeshInstance3D).mesh.surface_get_material(s) as BaseMaterial3D
				if own == null:
					continue
				toon += 1
				var drawn: ShaderMaterial = LookToon.toon_of(own)
				for part: StringName in SKIN:
					var value: Variant = drawn.get_shader_parameter(part)
					skin += int(value != null and value != 0.0)
		check(toon > 0 and skin == 0, "%s: %d toon materials, none with any titan skin (%d)" % [path.get_file(), toon, skin])
		model.free()
	var plain := StandardMaterial3D.new()
	check(LookToon.toon_of(plain).get_shader_parameter(&"titan") == null, "a prop's or a person's paint is no titan skin")
	plain.resource_path = LookToon.TITANS + "look/some_prop.glb::StandardMaterial3D_1"
	check(not LookToon.is_titans(plain), "the style's own props under assets/titans/look are no titans")
	plain.resource_path = LookToon.TITANS + "some_titan.glb::StandardMaterial3D_1"
	check(LookToon.is_titans(plain), "a titan's own material is")
