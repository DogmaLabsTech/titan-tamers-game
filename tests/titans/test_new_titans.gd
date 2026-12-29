extends "res://tests/titans/test_titan_motion.gd"
## The titans of data/new_titans.json: each has a model with its four moves, within the budget
## (docs/titan-bar.md), that ends each move where it began, stands on the ground, glows where it should, and is taller than the one
## it grew from; the moves come in without a snap; its card, photo, outline, map picture and cry are there; and it has a dark side at night.

const MOVES: Array[String] = ["idle", "attack", "hit", "walk"]
## Titans whose skin glows (the spots in Trisnap's mouths do too, but are too small to show in GLOW_LEAST's little picture).
const GLOWING: Array[String] = ["chugbug", "boilhorn", "fossiblaze", "fizzfawn", "thundeer",
	"nibula", "cometooth", "galaxodon", "gillagrin"]
const GLOW_LEAST: float = 0.3
const MOST_TRIANGLES: int = 25000
## How much taller each one is than the one it grew from.
const STAGE_GROWTH: float = 1.3
const PICTURES: Array[String] = ["res://assets/dex/photos/%s.webp", "res://assets/dex/shapes/%s.webp", "res://assets/audio/game/cries/%s.ogg"]


func run() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var tall: Dictionary[String, float] = {}
	var found: Array = (JSON.parse_string(FileAccess.get_file_as_string(GameTitans.NEW_PATH)) as Dictionary)["titans"]
	for entry: Dictionary in found:
		var t: GameTitans.Titan = titans.get_titan(str(entry["id"]))
		check(TitanModel.has_model(t.id), "%s has a model" % t.id)
		for file: String in PICTURES:
			check(ResourceLoader.exists(file % t.id), "%s is there" % (file % t.id))
		check(MapLook.has_titan(t.id), "%s has a picture on the map" % t.id)
		check(HudArt.FACES.has(t.id), "%s's face is cut out for the team strip" % t.id)
		tall[t.id] = await _look_at(t.id)
		_goes_dark(t.id)
		await _check_ground(t.id)
		for move: String in ["attack", "hit", "walk"]:
			for idle_time: float in IDLE_BEFORE:
				await _check_joins(t.id, move, idle_time)
	for id: String in tall:
		var next: String = titans.get_titan(id).evolves_to
		if tall.has(next):
			check(tall[next] >= tall[id] * STAGE_GROWTH, "%s (%.2f m) stands well over %s (%.2f m)" % [next, tall[next], id, tall[id]])


## Its moves, its triangles and its glow; returns how tall it stands (metres).
func _look_at(id: String) -> float:
	var model: Node3D = (load(TitanModel.path_for(id)) as PackedScene).instantiate()
	root.add_child(model)
	await process_frame
	var player: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false).front()
	for move: String in MOVES:
		check(player.has_animation(move), "%s has %s" % [id, move])
	var box := AABB()
	var triangles: int = 0
	var glow: float = 0.0
	for mesh: MeshInstance3D in model.find_children("*", "MeshInstance3D", true, false):
		var its: AABB = mesh.global_transform * mesh.get_aabb()
		box = its if box.size == Vector3.ZERO else box.merge(its)
		for i: int in mesh.mesh.get_surface_count():
			triangles += (mesh.mesh as ArrayMesh).surface_get_array_index_len(i) / 3
			var paint := mesh.get_active_material(i) as BaseMaterial3D
			if paint != null and paint.emission_enabled and paint.emission_texture != null:
				var picture: Image = paint.emission_texture.get_image()
				picture.decompress()
				picture.clear_mipmaps()
				picture.resize(64, 64, Image.INTERPOLATE_LANCZOS)
				for y: int in 64:
					for x: int in 64:
						glow = maxf(glow, picture.get_pixel(x, y).get_luminance())
	check(triangles > 1000 and triangles <= MOST_TRIANGLES, "%s has at most %d triangles (%d)" % [id, MOST_TRIANGLES, triangles])
	check(not id in GLOWING or glow > GLOW_LEAST, "%s glows (%.2f)" % [id, glow])
	model.free()
	return box.size.y


## The dust of the night lies on all of it, and it has eyes that can burn.
func _goes_dark(id: String) -> void:
	var titan := TitanModel.new()
	root.add_child(titan)
	check(titan.load_titan(id) == OK, "%s is read" % id)
	LookToon.apply(titan)
	check(NightDust.put_on(titan) > 0, "%s has a dark side" % id)
	var eyes: int = 0
	for mesh: MeshInstance3D in titan.find_children("*", "MeshInstance3D", true, false):
		for i: int in mesh.get_surface_override_material_count():
			var toon := mesh.get_surface_override_material(i) as ShaderMaterial
			eyes += 1 if toon != null and toon.get_shader_parameter(&"eye") == 1.0 else 0
	check(eyes > 0 or not titan.find_children("RedEyes", "", true, false).is_empty(), "%s has eyes that burn at night" % id)
	titan.free()
