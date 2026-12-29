extends "res://tests/titans/test_titan_motion.gd"
## The seven drawn titans, in 3D (Rockcor, Diamond Head, Rock Ceen, Cristal
## Lord, Dark Lord, Hacker Lord and Hackeen; docs/titan-bar.md): each has a model with idle, attack,
## hit and walk, stands at the height it was built at, glows where it should, and, as the other
## titans, none goes below the ground in any frame and no bone snaps when a move starts or idle
## comes back (test_titan_motion.gd's checks).

const DRAWN: Array[String] = ["rockcor", "diamondhead", "rockceen", "cristallord", "darklord", "hackerlord", "hackeen"]
const MOVES: Array[String] = ["idle", "attack", "hit", "walk"]
## Each one's height at rest (metres, its model's bounds, flames and raised hands included), as built:
## a builder change that rescales one by more than HEIGHT_TOLERANCE fails here. All single stage;
## most of them are marked "big".
const HEIGHTS := {
	"rockcor": 0.97, "diamondhead": 1.25, "rockceen": 2.09, "cristallord": 1.65,
	"darklord": 2.38, "hackerlord": 1.52, "hackeen": 1.39,
}
const HEIGHT_TOLERANCE: float = 0.08
## The ones whose body glows with a baked glow picture (Cristal Lord's pink fists and mark, Rock Ceen's diamond fist).
const GLOWING: Array[String] = ["cristallord", "rockceen"]
## The brightest a glow picture's pixel must be (0..1): a broken bake leaves it black.
const GLOW_LEAST: float = 0.3


func run() -> void:
	for id: String in DRAWN:
		check(TitanModel.has_model(id), "%s has a model" % id)
		if not TitanModel.has_model(id):
			continue
		if not await _check_member(id):
			continue  # no moves to play: the ground and join checks would only crash
		await _check_ground(id)
		for move: String in ["attack", "hit", "walk"]:
			for idle_time: float in IDLE_BEFORE:
				await _check_joins(id, move, idle_time)


## Loads the model and checks its moves, its height and its glow. True when it has a skeleton and
## every move.
func _check_member(id: String) -> bool:
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var players: Array[Node] = model.find_children("*", "AnimationPlayer", true, false)
	var skeletons: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	check(not players.is_empty(), "%s has an AnimationPlayer" % id)
	check(not skeletons.is_empty(), "%s has a skeleton" % id)
	var ok: bool = not players.is_empty() and not skeletons.is_empty()
	if not players.is_empty():
		for move: String in MOVES:
			var has: bool = (players[0] as AnimationPlayer).has_animation(move)
			check(has, "%s has %s" % [id, move])
			ok = ok and has
	var box := AABB()
	var first := true
	var glow := false
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		var b: AABB = mesh.global_transform * mesh.get_aabb()
		box = b if first else box.merge(b)
		first = false
		for i: int in mesh.mesh.get_surface_count():
			var mat := mesh.get_active_material(i) as BaseMaterial3D
			if mat != null and mat.resource_name == "M_Body" and mat.emission_enabled and mat.emission_texture != null:
				glow = glow or _brightest(mat.emission_texture) > GLOW_LEAST
	var want: float = HEIGHTS[id]
	check(absf(box.size.y - want) <= want * HEIGHT_TOLERANCE,
		"%s stands %.2f m tall (built %.2f m, within %d %%)" % [id, box.size.y, want, roundi(HEIGHT_TOLERANCE * 100.0)])
	if id in GLOWING:
		check(glow, "%s's body glows with its baked glow picture (and the picture is not black)" % id)
	model.queue_free()
	await process_frame
	return ok


## The brightest pixel of a picture (0..1), every 8th pixel each way.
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
