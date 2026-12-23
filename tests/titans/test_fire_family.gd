extends "res://tests/titans/test_titan_motion.gd"
## The fire family in 3D (Cinderpup, Blazehound, Emberclaw, Magmite, Magmaw and Coalcub;
## docs/titan-bar.md): each has a model with idle, attack, hit and walk; each
## stage of an evolution line stands clearly taller than the one before it (every line in
## data/titans.json whose stages both have a model, so a new line is checked as its models
## arrive); the lava and ember titans carry their baked glow picture; and, as the titans with models, none goes below the ground in any frame and
## no bone snaps when a move starts or idle comes back (test_titan_motion.gd's checks).

const FIRE: Array[String] = ["cinderpup", "blazehound", "emberclaw", "magmite", "magmaw", "coalcub"]
## The ones whose motion is checked here (Blazehound's is checked by test_titan_motion.gd already).
const NEW: Array[String] = ["cinderpup", "emberclaw", "magmite", "magmaw", "coalcub"]
const MOVES: Array[String] = ["idle", "attack", "hit", "walk"]
## Titans whose skin glows (lava cracks, embers, bubbles): their body has the baked <id>-glow picture.
const GLOWING: Array[String] = ["cinderpup", "coalcub", "magmite", "magmaw", "emberclaw"]
## The brightest a glow picture's pixel must be (0..1): a broken bake leaves it black.
const GLOW_LEAST: float = 0.3
## How much taller (model height) each evolution stage must be than the stage before it.
const STAGE_GROWTH: float = 1.3


func run() -> void:
	var heights := {}
	for id: String in FIRE:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if TitanModel.has_model(id):
			heights[id] = await _check_family_member(id)
	for id: String in _ids():
		if not heights.has(id) and TitanModel.has_model(id):
			heights[id] = await _height(id)
	_check_stages(heights)
	for id: String in NEW:
		if TitanModel.has_model(id):
			await _check_ground(id)
			for move: String in ["attack", "hit", "walk"]:
				for idle_time: float in IDLE_BEFORE:
					await _check_joins(id, move, idle_time)


## Loads the model, checks its moves and glow, and returns its standing height (metres, at rest).
func _check_family_member(id: String) -> float:
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var players: Array[Node] = model.find_children("*", "AnimationPlayer", true, false)
	check(not players.is_empty(), "%s has an AnimationPlayer" % id)
	if not players.is_empty():
		var player := players[0] as AnimationPlayer
		for move: String in MOVES:
			check(player.has_animation(move), "%s has %s" % [id, move])
	var box := AABB()
	var first := true
	var glow := false
	var dark := false
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		var b: AABB = mesh.global_transform * mesh.get_aabb()
		box = b if first else box.merge(b)
		first = false
		for i: int in mesh.mesh.get_surface_count():
			var mat := mesh.get_active_material(i) as BaseMaterial3D
			if mat != null and mat.resource_name == "M_Body" and mat.emission_enabled and mat.emission_texture != null:
				var bright: bool = _brightest(mat.emission_texture) > GLOW_LEAST
				glow = glow or bright
				dark = dark or not bright
	if id in _glowing():
		check(glow and not dark, "%s's body glows with its baked glow picture (and no body glow picture is black)" % id)
	model.queue_free()
	await process_frame
	return box.size.y


## The titans of this family whose skin glows (a family test that extends this one gives its own).
func _glowing() -> Array[String]:
	return GLOWING


## Every titan id in data/titans.json.
func _ids() -> Array[String]:
	var out: Array[String] = []
	for titan: Dictionary in _titans():
		out.append(titan.get("id", ""))
	return out


func _titans() -> Array:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/titans.json"))
	return data.get("titans", [])


## A model's standing height (metres, at rest).
func _height(id: String) -> float:
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var box := AABB()
	var first := true
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		var b: AABB = mesh.global_transform * mesh.get_aabb()
		box = b if first else box.merge(b)
		first = false
	model.queue_free()
	await process_frame
	return box.size.y


## Each stage of a line is STAGE_GROWTH times taller than the one it evolves from.
func _check_stages(heights: Dictionary) -> void:
	var lines := 0
	for titan: Dictionary in _titans():
		var from: String = titan.get("id", "")
		var to: String = titan.get("evolves_to", "")
		if heights.has(from) and heights.has(to):
			if from in FIRE and to in FIRE:  # the fire family's own steps (other families' count elsewhere)
				lines += 1
			check(heights[to] >= heights[from] * STAGE_GROWTH,
				"%s (%.2f m) stands at least %.1fx as tall as %s (%.2f m), the stage before it" % [to, heights[to], STAGE_GROWTH, from, heights[from]])
	check(lines >= 3, "the fire family's three evolution steps were measured (%d)" % lines)


## The brightest channel over a grid of the picture's pixels (0..1).
func _brightest(texture: Texture2D) -> float:
	var image: Image = texture.get_image()
	if image == null:
		return 0.0
	if image.is_compressed():
		image.decompress()
	var most := 0.0
	for y: int in range(0, image.get_height(), 8):
		for x: int in range(0, image.get_width(), 8):
			var c: Color = image.get_pixel(x, y)
			most = maxf(most, maxf(c.r, maxf(c.g, c.b)))
	return most
