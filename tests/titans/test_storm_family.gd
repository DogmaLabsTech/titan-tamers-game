extends "res://tests/titans/test_fire_family.gd"
## The storm family in 3D (Sparkit, Voltjaw, Stormzilla, Gustling, Galeforce and Zaplet;
## docs/titan-bar.md): each has a model with idle, attack, hit and walk;
## each stage of the storm lines (Sparkit to Voltjaw to Stormzilla, Gustling to Galeforce) stands
## at least STAGE_GROWTH times as tall as the one before it; Voltjaw's and Stormzilla's skins carry their baked glow
## pictures; and none goes below the ground in any frame, nor snaps a bone when a move starts or idle
## comes back (test_titan_motion.gd's checks). Reuses the fire family test's helpers.

const STORM: Array[String] = ["sparkit", "voltjaw", "stormzilla", "gustling", "galeforce", "zaplet"]
## The storm evolution steps, as data/titans.json has them: [from, to].
const STORM_LINES: Array = [["sparkit", "voltjaw"], ["voltjaw", "stormzilla"], ["gustling", "galeforce"]]
## Storm titans whose skin glows (Voltjaw's cyan jaws and lime plates, the lightning over Stormzilla's hide): the baked <id>-glow picture.
const STORM_GLOWING: Array[String] = ["voltjaw", "stormzilla"]


func run() -> void:
	var heights := {}
	for id: String in STORM:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if TitanModel.has_model(id):
			heights[id] = await _check_family_member(id)
			if id in STORM_GLOWING:
				check(await _glows(id), "%s's body glows with its baked glow picture (and the picture is not black)" % id)
	for id: String in STORM:  # a storm evolution added to the data must be added here too
		var next: String = _evolves_to(id)
		if next != "":
			check(STORM_LINES.has([id, next]), "%s evolves to %s in data/titans.json: add it to STORM_LINES" % [id, next])
	for line: Array in STORM_LINES:
		var from: String = line[0]
		var to: String = line[1]
		check(_evolves_to(from) == to, "data/titans.json still has %s evolving to %s" % [from, to])
		if heights.has(from) and heights.has(to):
			check(heights[to] >= heights[from] * STAGE_GROWTH,
				"%s (%.2f m) stands at least %.1fx as tall as %s (%.2f m), the stage before it" % [to, heights[to], STAGE_GROWTH, from, heights[from]])
	for id: String in STORM:
		if TitanModel.has_model(id):
			await _check_ground(id)
			for move: String in ["attack", "hit", "walk"]:
				for idle_time: float in IDLE_BEFORE:
					await _check_joins(id, move, idle_time)


## Whether the model's body material has an emission picture that is not black.
func _glows(id: String) -> bool:
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var glow := false
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			var mat := mesh.get_active_material(i) as BaseMaterial3D
			if mat != null and mat.resource_name == "M_Body" and mat.emission_enabled and mat.emission_texture != null:
				glow = glow or _brightest(mat.emission_texture) > GLOW_LEAST
	model.queue_free()
	await process_frame
	return glow


## The id a titan evolves to in data/titans.json ("" for none).
func _evolves_to(id: String) -> String:
	for titan: Dictionary in _titans():
		if titan.get("id", "") == id:
			return titan.get("evolves_to", "")
	return ""
