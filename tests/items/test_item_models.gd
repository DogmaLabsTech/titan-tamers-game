extends GameTest
## Every item model (assets/items/, made by scripts/items/blender/build_items.py and
## build_tamer_ball.py) loads through
## ItemModel, keeps to its budget (under 5000 triangles, at most 4 materials, its colour texture
## compressed for the iPad's memory), is painted with its own texture, stands on the ground with its
## front to the camera, and is about the size it should be. A missing model gives null, not a crash.

## Each item's tallest side in metres, give or take 25 % (the builder's sizes).
const SIZES: Dictionary[String, float] = {
	"tamer-ball": 0.18, "potion": 0.2, "big-potion": 0.28, "wake-up-berry": 0.17,
	"lucky-charm": 0.2, "coin": 0.07, "badge-1": 0.08,
}
const MAX_MATERIALS: int = 4
const TEXTURE_IMPORT_MODE: String = "compress/mode=2"


func run() -> void:
	for id: String in ItemModel.IDS:
		check(ItemModel.has_model(id), "%s has a model (%s)" % [id, ItemModel.path_for(id)])
		if ItemModel.has_model(id):
			one(id)
	check(ItemModel.make("no-such-item") == null, "an unknown item gives null")
	check(SIZES.size() == ItemModel.IDS.size(), "every item has a size here")
	the_ball_opens()


func one(id: String) -> void:
	var item: Node3D = ItemModel.make(id)
	check(item != null, "%s loads" % id)
	if item == null:
		return
	root.add_child(item)
	var tris: int = ItemModel.triangles(item)
	check(tris > 200 and tris < ItemModel.MAX_TRIANGLES, "%s: %d triangles, under %d" % [id, tris, ItemModel.MAX_TRIANGLES])
	var materials: Array = []
	var textured: int = 0
	for node: Node in item.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		for s: int in mesh_node.mesh.get_surface_count():
			var own: Material = mesh_node.mesh.surface_get_material(s)
			materials.append(own)
			var base := own as BaseMaterial3D
			if base != null and base.albedo_texture != null:
				textured += 1
				check(base.albedo_texture.get_width() >= 512, "%s: its texture is at least 512 px (%d)" % [id, base.albedo_texture.get_width()])
				var import_file: String = base.albedo_texture.resource_path + ".import"
				check(FileAccess.file_exists(import_file) and FileAccess.get_file_as_string(import_file).contains(TEXTURE_IMPORT_MODE),
					"%s: its texture is compressed for the GPU (%s)" % [id, import_file])
			if id == BallLook.ID:
				var look := mesh_node.get_surface_override_material(s) as ShaderMaterial
				check(look != null and look.shader.resource_path == BallLook.SHADER, "the ball's %s has the ball's own look" % mesh_node.name)
			elif mesh_node.get_surface_override_material(s) is ShaderMaterial:
				check(base != null and base.resource_name == ItemModel.PAINT_MATERIAL, "%s: only matte paint is toon-shaded" % id)
	check(materials.size() <= MAX_MATERIALS, "%s: %d materials, at most %d" % [id, materials.size(), MAX_MATERIALS])
	check(textured >= 1, "%s is painted with its own texture" % id)
	var box: AABB = ItemModel.bounds(item)
	var tall: float = maxf(box.size.x, maxf(box.size.y, box.size.z))
	check(absf(box.position.y) < 0.004, "%s stands on the ground (lowest point %.3f m)" % [id, box.position.y])
	check(absf(box.get_center().x) < 0.01 and absf(box.get_center().z) < 0.02, "%s stands round its origin" % id)
	check(absf(tall - SIZES[id]) <= SIZES[id] * 0.25, "%s is %.3f m (about %.2f)" % [id, tall, SIZES[id]])
	# Scaled for a scene: the tallest side is what was asked.
	var big: Node3D = ItemModel.make(id, 0.5)
	var big_box: AABB = ItemModel.bounds(big)
	check(absf(maxf(big_box.size.x, maxf(big_box.size.y, big_box.size.z)) - 0.5) < 0.005, "%s scales to a given size" % id)
	# Every copy of an item shares one toon material (two of their own make the headless renderer
	# log an error, which fails tests/check.sh).
	check(_toons(big) == _toons(item), "%s: copies share one toon material" % id)
	big.free()
	item.queue_free()


## The ball opens on its hinge and shuts again, its star shows only while it is open, and the thrown ball's
## light is its own: the balls in a shop do not glow with it.
func the_ball_opens() -> void:
	var item: Node3D = ItemModel.make(BallLook.ID)
	var lid: Node3D = item.find_child(BallLook.LID, true, false) as Node3D
	var star: Node3D = item.find_child(BallLook.STAR, true, false) as Node3D
	check(lid != null and star != null, "the ball has a lid and a star")
	if lid == null or star == null:
		item.free()
		return
	var shut: AABB = ItemModel.bounds(item)
	check(is_zero_approx(lid.rotation.x) and not star.visible, "it is shut, its star hidden")
	BallLook.open(item, 1.0)
	check(star.visible and ItemModel.bounds(item).size.y > shut.size.y * 1.1, "wide open it stands taller and shows its star")
	check(lid.position.z < -0.05 and absf(lid.position.y - shut.size.y / 2.0) < 0.02, "its hinge is at the back of its middle (%s)" % lid.position)
	BallLook.open(item, 0.0)
	check(ItemModel.bounds(item).is_equal_approx(shut) and not star.visible, "and it shuts as it was")
	var thrown: Node3D = ItemModel.make(BallLook.ID)
	BallLook.own(thrown).set_shader_parameter(&"glow", 1.0)
	check(_looks(thrown).size() == 1 and _looks(thrown)[0] != _looks(item)[0], "the thrown ball's light is its own")
	item.free()
	thrown.free()


func _looks(model: Node) -> Array[ShaderMaterial]:
	return _toons(model)


func _toons(model: Node) -> Array[ShaderMaterial]:
	var out: Array[ShaderMaterial] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node := node as MeshInstance3D
		for s: int in mesh_node.mesh.get_surface_count():
			var toon := mesh_node.get_surface_override_material(s) as ShaderMaterial
			if toon != null and not out.has(toon):
				out.append(toon)
	return out
