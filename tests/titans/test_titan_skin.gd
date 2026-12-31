extends GameTest
## The titan's side of the toon shading (LookToon.titan_skin, look_titan.gdshaderinc): on for every surface
## of every titan's model and off for people and props; the kit's painted eyes and flames (titan_kit.py) come
## in with their colours, are drawn as eyes and flames, and their UVs are laid the way the shader
## reads them (an eye closes along its v, a flame's tip is at v 0).

const KIT_BUILT: Array[String] = ["cinderpup", "driplet", "vinelet"]  # built with the painted eyes
## A person, a prop of the towns and the style's own props (these last lie under assets/titans/).
const OTHERS: Array[String] = ["res://assets/story/tamer/tamer.glb", "res://assets/story/props/well.glb", "res://assets/titans/look/look_props.glb"]
const SKIN: Array[StringName] = [&"gloss", &"eye", &"blink", &"flame"]


func run() -> void:
	for file: String in DirAccess.get_files_at(LookToon.TITANS):
		if file.get_extension() == "glb":
			_check_titan(file.get_basename())
	for id: String in KIT_BUILT:
		_check_eyes(id)
	_check_flames("cinderpup")
	_check_others()
	_check_hours()
	_check_new_stuff()
	await _check_let_go()


## The hour's light finds a titan's shaders by name (DayCycle): one left out would stay as bright as noon all night.
func _check_hours() -> void:
	check(LookToon.TITAN_SHADER in DayCycle.SHADE_SHADERS and LookToon.TITAN_SHADER in DayCycle.BACK_SHADERS, "the titan shader follows the hour (DayCycle)")
	check(LookToon.FLAME_SHADER in DayCycle.SHADE_SHADERS and LookToon.FLAME_SHADER in DayCycle.BACK_SHADERS, "the root of a titan's fire follows the hour (DayCycle)")
	# A shader that moves its points costs a shadow pass of its own: only the titans' may.
	var plain: String = (load(LookToon.SHADER) as Shader).code
	check(not plain.contains("define LOOK_TITAN"), "people's and props' toon shading has no titan part")
	var shared: String = FileAccess.get_file_as_string("res://assets/titans/look/look_toon.gdshaderinc")
	var titans_only: bool = false
	for line: String in shared.split("\n"):
		if line.begins_with("#ifdef LOOK_TITAN"):
			titans_only = true
		elif line.begins_with("#endif") or line.begins_with("#else"):
			titans_only = false
		elif line.contains("VERTEX =") or line.contains("VERTEX +=") or line.contains("titan_move("):
			check(titans_only, "only a titan's points move (%s)" % line.strip_edges())


## A skin whose picture says spot by spot how it takes the light, and fire, on materials made here, so that it is
## checked whatever the models wear. A shader with a mistake in it knows no parameters.
func _check_new_stuff() -> void:
	for asked: Array in [[LookToon.SHADER, "shade_light"], [LookToon.TITAN_SHADER, "use_surface"], [LookToon.TITAN_SHADER, "water_size"], [LookToon.TITAN_SHADER, "shade_light"],
			[LookToon.FLAME_SHADER, "heart_colour"], [LookToon.FLAME_SHADER, "shade_light"], [LookToon.FLAME_SHADER, "back_light"], [LookToon.FLAME_SHADER, "albedo_colour"]]:
		var names: Array = (load(asked[0]) as Shader).get_shader_uniform_list().map(func(one: Dictionary) -> String: return one["name"])
		check(asked[1] in names, "%s is read without a mistake and has %s" % [(asked[0] as String).get_file(), asked[1]])
	var skin := StandardMaterial3D.new()
	skin.resource_path = LookToon.TITANS + "newer_titan.glb::StandardMaterial3D_1"
	skin.roughness = 1.0
	skin.metallic = 1.0  # as Godot reads a glTF material with such a picture
	check(LookToon.toon_of(skin).get_shader_parameter(&"use_surface") != true, "a skin without a surface picture is drawn with one even gloss")
	var picture := GradientTexture2D.new()
	skin.roughness_texture = picture
	var drawn: ShaderMaterial = LookToon.toon_of(skin)
	var big := BoxMesh.new()
	big.size = Vector3(1.0, 0.77 * 3.0, 1.0)
	big.material = skin
	var whale := Node3D.new()
	var body := MeshInstance3D.new()
	body.mesh = big
	whale.add_child(body)
	root.add_child(whale)
	LookToon.apply(whale)
	var worn: Variant = (body.get_surface_override_material(0) as ShaderMaterial).get_shader_parameter(&"water_size")
	check(worn != null and is_equal_approx(worn, 3.0), "the light in the water of a titan three times Driplet's height is three times as big (%s)" % [worn])
	whale.free()
	check(drawn.get_shader_parameter(&"use_surface") == true and drawn.get_shader_parameter(&"surface_texture") == picture, "a skin's surface picture reaches the shader")
	check(drawn.get_shader_parameter(&"shine") == 0.0, "and it is not taken for metal")
	skin.metallic = 0.0  # as the kit makes it: no metal in the picture
	check(LookToon.toon_of(skin).get_shader_parameter(&"shine") == 0.0, "nor without the metal")
	var fire := StandardMaterial3D.new()
	fire.resource_path = LookToon.TITANS + "newer_titan.glb::StandardMaterial3D_2"
	fire.resource_name = LookToon.FIRE + "Blue"
	fire.emission_enabled = true
	fire.emission = Color(0.4, 0.7, 1.0)
	drawn = LookToon.toon_of(fire)
	check(drawn.shader.resource_path == LookToon.FLAME_SHADER and drawn.get_shader_parameter(&"heart_colour") == fire.emission, "a titan's fire burns with the flame shader, its heart in its own colour")
	fire.emission_enabled = false  # as Godot reads it from the GLB: a material that takes no light keeps no glow
	fire.albedo_color = Color(1.0, 0.77, 0.92)
	check(LookToon.toon_of(fire).get_shader_parameter(&"heart_colour") == fire.albedo_color, "without a glow its heart is the material's own colour")
	fire.resource_path = "res://assets/story/props/some_prop.glb::StandardMaterial3D_2"
	check(LookToon.toon_of(fire).shader.resource_path == LookToon.SHADER, "a prop's fire does not")


## The toon looks of titans that are gone are let go of; those of one that stands there stay.
func _check_let_go() -> void:
	LookToon.let_go()
	var here := TitanModel.new()
	root.add_child(here)
	here.load_titan("bubbo")
	LookToon.apply(here)
	var gone := TitanModel.new()
	root.add_child(gone)
	gone.load_titan("coalcub")
	var worn: int = LookToon.apply(gone)
	check(LookToon.let_go() == 0, "looks that are worn stay")
	var person: Node = (load(OTHERS[0]) as PackedScene).instantiate()
	var props: int = LookToon.apply(person)
	person.free()
	check(props > 0 and LookToon.let_go() == 0, "a person's looks are never let go of (%d)" % props)
	gone.free()
	await process_frame
	var went: int = LookToon.let_go()
	check(went > 0 and went <= worn, "a titan that left takes its looks along (%d of %d)" % [went, worn])
	var mesh := here.find_children("*", "MeshInstance3D", true, false).front() as MeshInstance3D
	check((mesh.get_surface_override_material(0) as ShaderMaterial).shader != null, "the one that stayed keeps its look")
	here.free()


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
		var fire: bool = own.resource_name.begins_with(LookToon.FIRE)
		if drawn != null and drawn.shader.resource_path == (LookToon.FLAME_SHADER if fire else LookToon.TITAN_SHADER):
			on += 1
		if (row[2] as ArrayMesh).surface_get_format(row[3]) & Mesh.ARRAY_FORMAT_COLOR:
			painted += 1
			coloured += int(own.vertex_color_use_as_albedo)
	check(not surfaces.is_empty() and on == surfaces.size(), "%s: every surface is drawn as titan skin, or as fire (%d of %d)" % [id, on, surfaces.size()])
	check(painted == surfaces.size() or id not in KIT_BUILT, "%s: every surface came in with its painted colours (%d of %d)" % [id, painted, surfaces.size()])
	check(coloured == painted, "%s: every surface with vertex colours shows them (%d of %d)" % [id, coloured, painted])
	for row: Array in surfaces:
		var drawn := row[1] as ShaderMaterial
		if drawn != null and (drawn.get_shader_parameter(&"blink") == 1.0 or drawn.get_shader_parameter(&"flame") == 1.0):
			_check_moving(id, row)


## Only a part the kit painted may move in the shader: it has colours, and UVs the shader can read (an eye's are
## metres from its middle at 0.5). An eye without them would tear apart at every blink.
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
	if flames.is_empty():  # its fire is fire_kit.py's
		var fires: Array[Array] = _surfaces(id).filter(func(row: Array) -> bool: return (row[0] as Material).resource_name.begins_with(LookToon.FIRE))
		check(not fires.is_empty(), "%s has fire" % id)
		for row: Array in fires:
			var laid: PackedVector2Array = (row[2] as Mesh).surface_get_arrays(row[3])[Mesh.ARRAY_TEX_UV]
			check(laid[0].x >= 1.0 and laid[0].x < 100.0, "%s: the fire's UVs say how wide a lick is (%.1f)" % [id, laid[0].x])
		return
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


## A material that is no titan's own has none of the titan's skin.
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
				skin += int(drawn.shader.resource_path not in [LookToon.SHADER, LookToon.HERO_SHADER])
				for part: StringName in SKIN:
					var value: Variant = drawn.get_shader_parameter(part)
					skin += int(value != null and value != 0.0)
		check(toon > 0 and skin == 0, "%s: %d toon materials, none with any titan skin (%d)" % [path.get_file(), toon, skin])
		model.free()
	var plain := StandardMaterial3D.new()
	check(LookToon.toon_of(plain).shader.resource_path == LookToon.SHADER, "a prop's or a person's paint is no titan skin")
	plain.resource_path = LookToon.TITANS + "look/some_prop.glb::StandardMaterial3D_1"
	check(not LookToon.is_titans(plain), "the style's own props under assets/titans/look are no titans")
	plain.resource_path = LookToon.TITANS + "some_titan.glb::StandardMaterial3D_1"
	check(LookToon.is_titans(plain), "a titan's own material is")
