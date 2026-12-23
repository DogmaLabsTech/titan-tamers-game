extends GameTest
## TitanModel loads a titan's GLB by id and plays idle; a titan without a model, or a bad id, gives
## an error code and a clear error_text instead of a crash. Also keeps each model inside the iPad
## budget from docs/how-it-works.md (25k triangles, 6 MB) with a skeleton, idle and a second move.

const MAX_TRIANGLES: int = 25000
const MAX_BYTES: int = 6 * 1024 * 1024
const MODELS_DIR: String = "res://assets/titans/"
## Models whose attack and hit end with the tail still swinging (built before tails settled); the
## others must end a move on its first pose. Only Diamondknite's still do.
const ENDS_OFF_REST: Array[String] = ["diamondknite"]


func run() -> void:
	var made: PackedStringArray = _made()
	check(made.has("diamondknite"), "Diamondknite's model is found in %s" % MODELS_DIR)
	for id: String in made:
		await _check_model(id)
	_check_unknown()
	await _check_failed_load_clears()
	await _check_back_to_idle()
	for id: String in ["bubbo", "blazehound", "drageen", "cinderpup", "emberclaw", "magmite", "magmaw", "coalcub",
			"driplet", "splashfin", "tsunamaw", "frostnip", "frostfang", "mossling", "thornbeast", "grovecolossus",
			"pebblump", "boulderback", "vinelet",
			"sparkit", "voltjaw", "stormzilla", "gustling", "galeforce", "zaplet"]:
		await _check_hold(id)
	_check_set_in_tree()


## Every titan: each <id>.glb in assets/titans/ (so a new one is checked without editing this).
func _made() -> PackedStringArray:
	var ids: PackedStringArray = []
	for file: String in DirAccess.get_files_at(MODELS_DIR):
		if file.get_extension() == "glb":
			ids.append(file.get_basename())
	return ids


func _check_model(id: String) -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(TitanModel.has_model(id), "%s has a model" % id)
	check(titan.load_titan(id) == OK, "%s loads (%s)" % [id, titan.error_text])
	check(titan.error_text.is_empty(), "%s: no error text after a good load" % id)
	var player: AnimationPlayer = titan.animation_player()
	check(player != null, "%s has an AnimationPlayer" % id)
	if player != null:
		await process_frame
		check(player.current_animation == TitanModel.IDLE and player.is_playing(), "%s plays idle" % id)
		check(player.get_animation(TitanModel.IDLE).loop_mode == Animation.LOOP_LINEAR, "%s idle loops" % id)
		if player.has_animation("walk"):
			check(player.get_animation("walk").loop_mode == Animation.LOOP_LINEAR, "%s walk loops" % id)
		if player.has_animation("hit"):
			check(player.get_animation("hit").loop_mode == Animation.LOOP_NONE, "%s hit plays once" % id)
		check(player.has_animation("attack"), "%s has attack (the menu and the dex play it)" % id)
		for clip: String in [TitanModel.IDLE, "walk", "attack", "hit"]:
			if player.has_animation(clip) and (clip in TitanModel.LOOPS or id not in ENDS_OFF_REST):
				var gap: float = _seam_degrees(player.get_animation(clip))
				check(gap < 0.5, "%s %s ends on its first pose (a loop meets itself; a move ends at rest): %.2f° apart" % [id, clip, gap])
				var moved: Vector2 = _seam_offsets(player.get_animation(clip))
				check(moved.x < 0.002 and moved.y < 0.005, "%s %s ends where it starts: bones %.1f mm apart, scale %.3f apart" % [id, clip, moved.x * 1000.0, moved.y])
		check(player.get_animation_list().size() >= 2, "%s has idle and one more move" % id)
	var skeletons: Array[Node] = titan.find_children("*", "Skeleton3D", true, false)
	check(not skeletons.is_empty() and (skeletons[0] as Skeleton3D).get_bone_count() >= 10, "%s has a skeleton" % id)
	var body: BaseMaterial3D = _body_material(titan)
	# titan_import.gd turns vertex colours on for every body, so the flag alone proves nothing: the body's
	# mesh must also carry colours, or a body with neither texture nor colours would pass and show white.
	var vertex_painted: bool = body != null and body.vertex_color_use_as_albedo and _body_has_colours(titan)
	check(body != null and (body.albedo_texture != null or vertex_painted), "%s body is painted: a colour texture, or vertex colours in its mesh (set import_script/path to titan_import.gd in its .glb.import)" % id)
	# A model that carries pictures must show its colour one (a JPEG Godot cannot read leaves the
	# texture out, and vertex colours alone would still pass above).
	if _has_pictures(id):
		check(body != null and body.albedo_texture != null, "%s body shows its baked colour texture (a JPEG Godot cannot read leaves it white)" % id)
	if body != null and body.albedo_texture != null:
		check(body.normal_enabled and body.normal_texture != null, "%s textured body has its baked normal map" % id)
	for tex: Texture2D in _textures(titan):  # its skin's, its glow, a part's own (Driplet's splash)
		check(_vram_compressed(tex), "%s: %s is VRAM-compressed (set compress/mode=2 in its .import)" % [id, tex.resource_path])
	check(_all_single_sided(titan), "%s materials are single-sided (back faces culled)" % id)
	var tris: int = _triangles(titan)
	check(tris > 1000 and tris < MAX_TRIANGLES, "%s triangles %d under %d" % [id, tris, MAX_TRIANGLES])
	var bytes: int = FileAccess.get_file_as_bytes(TitanModel.path_for(id)).size()
	check(bytes > 0 and bytes < MAX_BYTES, "%s file %d bytes under %d" % [id, bytes, MAX_BYTES])
	titan.free()


func _check_unknown() -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(not TitanModel.has_model("zorblax"), "zorblax has no model")
	check(titan.load_titan("zorblax") == ERR_FILE_NOT_FOUND, "unknown titan gives ERR_FILE_NOT_FOUND")
	check(titan.error_text.contains("zorblax"), "error text names the titan: " + titan.error_text)
	check(titan.get_node_or_null(TitanModel.MODEL_NODE) == null, "nothing loaded for an unknown titan")
	check(titan.animation_player() == null, "no AnimationPlayer for an unknown titan")
	check(not titan.play_once("attack"), "play_once does nothing without a model")
	for bad: String in ["../menu/menu-titan-standin", "", "Diamondknite", "diamondknite\n"]:
		check(titan.load_titan(bad) == ERR_INVALID_PARAMETER, "bad id '%s' is refused" % bad.c_escape())
	titan.free()


## A failed load after a good one leaves nothing on screen (the caller shows the card art).
func _check_failed_load_clears() -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(titan.load_titan("diamondknite") == OK, "diamondknite loads first")
	check(titan.load_titan("zorblax") == ERR_FILE_NOT_FOUND, "then zorblax fails")
	await process_frame
	check(titan.get_child_count() == 0, "the earlier model is gone after a failed load")
	check(titan.animation_player() == null, "no AnimationPlayer left after a failed load")
	check(not titan.play_once("attack"), "play_once does nothing after a failed load")
	check(titan.titan_id.is_empty(), "titan_id is empty after a failed load")
	titan.free()


func _check_back_to_idle() -> void:
	var titan := TitanModel.new()
	titan.titan_id = "diamondknite"
	root.add_child(titan)  # titan_id set: it loads on entering the tree
	var player: AnimationPlayer = titan.animation_player()
	check(player != null and player.current_animation == TitanModel.IDLE, "titan_id loads on ready")
	if player == null:
		titan.free()
		return
	check(titan.play_once("attack"), "attack plays")
	check(player.current_animation == "attack", "attack is the current move")
	check(not titan.play_once("dance"), "a move the model lacks is refused")
	player.advance(player.get_animation("attack").length + 0.1)
	await process_frame
	check(player.current_animation == TitanModel.IDLE, "back to idle after attack (now %s)" % player.current_animation)
	titan.free()


## hold() (the still pictures' freeze) shows the move itself at that moment and keeps it there: a
## blend from idle never advances while the player is stopped, so a still would show idle.
func _check_hold(id: String) -> void:
	if not TitanModel.has_model(id):
		check(false, "%s has a model" % id)
		return
	var titan := TitanModel.new()
	root.add_child(titan)
	titan.load_titan(id)
	await process_frame
	await process_frame
	check(titan.hold("attack", 0.45), "%s holds its attack" % id)
	check(not titan.hold("dance", 0.45), "%s refuses to hold a move it lacks" % id)
	await process_frame
	await process_frame
	var shown: Skeleton3D = titan.find_children("*", "Skeleton3D", true, false)[0]
	var alone: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(alone)
	var player: AnimationPlayer = alone.find_children("*", "AnimationPlayer", true, false)[0]
	var skeleton: Skeleton3D = alone.find_children("*", "Skeleton3D", true, false)[0]
	player.play("attack")
	player.seek(0.45, true)
	var worst := 0.0
	for bone: int in skeleton.get_bone_count():
		worst = maxf(worst, rad_to_deg(shown.get_bone_pose_rotation(bone).angle_to(skeleton.get_bone_pose_rotation(bone))))
		worst = maxf(worst, 100.0 * shown.get_bone_pose_position(bone).distance_to(skeleton.get_bone_pose_position(bone)))
	check(worst < 0.5, "%s held at 0.45 s of attack shows the attack there (off by %.1f, degrees or cm)" % [id, worst])
	titan.free()
	alone.free()


## True when the titan's GLB embeds pictures (its glTF text names "images").
func _has_pictures(id: String) -> bool:
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(TitanModel.path_for(id))
	if bytes.size() < 20:
		return false
	var json_length: int = bytes.decode_u32(12)
	return bytes.slice(20, 20 + json_length).get_string_from_utf8().contains("\"images\"")


## The biggest change of any bone between a clip's first and last key: x its position (metres),
## y its scale (the largest axis).
func _seam_offsets(anim: Animation) -> Vector2:
	var worst := Vector2.ZERO
	for t: int in anim.get_track_count():
		var kind: int = anim.track_get_type(t)
		var last: int = anim.track_get_key_count(t) - 1
		if last < 1:
			continue
		var change: Vector3 = (anim.track_get_key_value(t, last) as Vector3) - (anim.track_get_key_value(t, 0) as Vector3) \
			if kind in [Animation.TYPE_POSITION_3D, Animation.TYPE_SCALE_3D] else Vector3.ZERO
		if kind == Animation.TYPE_POSITION_3D:
			worst.x = maxf(worst.x, change.length())
		elif kind == Animation.TYPE_SCALE_3D:
			worst.y = maxf(worst.y, absf(change[change.abs().max_axis_index()]))
	return worst


## The biggest turn of any bone between a clip's first and last key, in degrees.
func _seam_degrees(anim: Animation) -> float:
	var worst := 0.0
	for t: int in anim.get_track_count():
		if anim.track_get_type(t) == Animation.TYPE_ROTATION_3D and anim.track_get_key_count(t) > 1:
			var first: Quaternion = anim.track_get_key_value(t, 0)
			var last: Quaternion = anim.track_get_key_value(t, anim.track_get_key_count(t) - 1)
			worst = maxf(worst, rad_to_deg(first.angle_to(last)))
	return worst


## True when a mesh surface drawn with M_Body carries vertex colours.
func _body_has_colours(node: Node) -> bool:
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (found as MeshInstance3D).mesh
		if mesh == null:
			continue
		for i: int in mesh.get_surface_count():
			var mat: Material = mesh.surface_get_material(i)
			if mat != null and mat.resource_name == "M_Body" and mesh is ArrayMesh \
					and (mesh as ArrayMesh).surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR:
				return true
	return false


## The body's material (M_Body), or null.
func _body_material(node: Node) -> BaseMaterial3D:
	for mat: BaseMaterial3D in _materials(node):
		if mat.resource_name == "M_Body":
			return mat
	return null


## Setting titan_id on a TitanModel already in the tree loads at once (the dex swaps titans this way).
func _check_set_in_tree() -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(titan.get_node_or_null(TitanModel.MODEL_NODE) == null, "an empty TitanModel shows nothing")
	titan.titan_id = "diamondknite"
	check(titan.get_node_or_null(TitanModel.MODEL_NODE) != null and titan.titan_id == "diamondknite", "setting titan_id in the tree loads it")
	check(titan.animation_player() != null and titan.animation_player().current_animation == TitanModel.IDLE, "and plays idle")
	var first: Node = titan.get_node_or_null(TitanModel.MODEL_NODE)
	titan.titan_id = "diamondknite"
	check(titan.get_node_or_null(TitanModel.MODEL_NODE) == first, "setting the same id again keeps the model")
	titan.titan_id = "zorblax"
	check(titan.animation_player() == null and titan.titan_id.is_empty() and titan.error_text.contains("zorblax"), "setting an id without a model clears it and says why")
	titan.titan_id = "diamondknite"
	titan.titan_id = ""
	check(titan.animation_player() == null and titan.error_text.is_empty(), "setting an empty id takes the model away")
	titan.free()


## True when no material draws back faces (every part is a closed solid: back faces are wasted work).
func _all_single_sided(node: Node) -> bool:
	for mat: BaseMaterial3D in _materials(node):
		if mat.cull_mode != BaseMaterial3D.CULL_BACK:
			return false
	return true


## Every picture file the model's materials show, each once.
func _textures(titan: Node) -> Array[Texture2D]:
	var found: Array[Texture2D] = []
	for node: Node in titan.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var mat := mesh.get_active_material(i) as BaseMaterial3D
			if mat == null:
				continue
			for tex: Texture2D in [mat.albedo_texture, mat.normal_texture, mat.emission_texture]:
				if tex != null and not found.has(tex):
					found.append(tex)
	return found


## True when the texture's import settings compress it for the graphics card (an uncompressed 2048
## texture costs about 21 MB of the iPad's memory, compressed about 4 MB).
func _vram_compressed(tex: Texture2D) -> bool:
	var settings: String = FileAccess.get_file_as_string(tex.resource_path + ".import")
	return settings.contains("\ncompress/mode=2\n")


func _materials(node: Node) -> Array[BaseMaterial3D]:
	var found: Array[BaseMaterial3D] = []
	for mesh_node: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mesh_node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var mat: BaseMaterial3D = mesh.surface_get_material(s) as BaseMaterial3D
			if mat != null:
				found.append(mat)
	return found


func _triangles(node: Node) -> int:
	var total: int = 0
	for mesh_node: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: Mesh = (mesh_node as MeshInstance3D).mesh
		for s: int in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(s)
			var indices: Variant = arrays[Mesh.ARRAY_INDEX]  # null on a surface without an index list
			var corners: int = (indices as PackedInt32Array).size() if indices != null else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			total += int(corners / 3.0)
	return total
