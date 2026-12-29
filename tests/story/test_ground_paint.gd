extends GameTest
## The outdoors' painted pictures (GroundPaint, scripts/story/paint/make_ground_paint.py): every ground, path, hedge,
## pond and river in Story Mode and in every other place has the pictures its shader reads (without one it draws plain
## white), and the pictures are brought in as they must be: tiling at every size (smaller copies made, so nothing
## shimmers), and their colour channels untouched where the fourth channel is 0 (it is paint, not see-through).

const PICTURES: Dictionary[String, String] = {
	"grass_paint": GroundPaint.GRASS, "earth_paint": GroundPaint.EARTH, "leaf_paint": GroundPaint.LEAVES,
	"water_paint": GroundPaint.WATER,
}
const SHADERS: String = "res://assets/story/shaders/"
## The mean light of the grass, the earth and the leaves: far off they shrink to it, so it must be the middle.
const MIDDLE: float = 0.5
const MIDDLE_ROOM: float = 0.04
const PAVING_TILES: int = 6

var _seen: Dictionary[String, int] = {}


func run() -> void:
	pictures_are_brought_in_right()
	paving_is_brought_in_right()
	pictures_keep_the_middle_light()
	await every_outdoor_material_has_its_pictures()


func pictures_are_brought_in_right() -> void:
	for name: String in PICTURES:
		var how := ConfigFile.new()
		check(how.load(PICTURES[name] + ".import") == OK, "%s has import settings" % name)
		check(how.get_value("params", "mipmaps/generate", false) == true, "%s has its smaller copies (no shimmer far off)" % name)
		check(how.get_value("params", "process/fix_alpha_border", true) == false, "%s keeps its colours where its fourth channel is 0" % name)
		check(int(how.get_value("params", "compress/mode", -1)) == 0, "%s is not squeezed (its channels are numbers, not a photo)" % name)
		check(int(how.get_value("params", "detect_3d/compress_to", -1)) == 0, "%s stays unsqueezed when used in 3D" % name)


## The towns' paving is one array of six tiles: smaller copies made, and light in the middle, layer by layer.
func paving_is_brought_in_right() -> void:
	var how := ConfigFile.new()
	check(how.load(GroundPaint.PAVING + ".import") == OK and how.get_value("params", "mipmaps/generate", false) == true,
			"the paving has its smaller copies (no shimmer far off)")
	check(how.get_value("params", "compress/mode", 0) == 2 and how.get_value("params", "compress/high_quality", true) == false,
			"the paving is packed the light way (the high quality one took towns up to twice as long without a graphics chip)")
	var paving: TextureLayered = load(GroundPaint.PAVING) as TextureLayered
	check(paving != null and paving.get_layers() == PAVING_TILES, "the paving has its %d tiles" % PAVING_TILES)
	if paving == null:
		return
	# From the picture itself: a test's screen keeps no textures to read back.
	var sheet: Image = Image.load_from_file(ProjectSettings.globalize_path(GroundPaint.PAVING))
	var side: int = sheet.get_width()
	check(sheet.get_height() == side * PAVING_TILES, "the paving's tiles are square, one under the other")
	for k: int in PAVING_TILES:
		var total: float = 0.0
		var count: int = 0
		for y: int in range(0, side, 8):
			for x: int in range(0, side, 8):
				total += sheet.get_pixel(x, k * side + y).r
				count += 1
		check(absf(total / count - MIDDLE) < MIDDLE_ROOM, "paving tile %d's light is middling (%.2f)" % [k, total / count])


func pictures_keep_the_middle_light() -> void:
	for name: String in ["grass_paint", "earth_paint", "leaf_paint"]:
		var small: Image = (load(PICTURES[name]) as Texture2D).get_image()
		var total: float = 0.0
		var count: int = 0
		for y: int in range(0, small.get_height(), 16):
			for x: int in range(0, small.get_width(), 16):
				total += small.get_pixel(x, y).r
				count += 1
		check(absf(total / count - MIDDLE) < MIDDLE_ROOM, "%s's light is middling (%.2f)" % [name, total / count])


func every_outdoor_material_has_its_pictures() -> void:
	var town: Node = (load("res://scenes/story/story.tscn") as PackedScene).instantiate()
	root.add_child(town)
	await process_frame
	look_over(town, "Story Mode")
	town.free()
	for id: String in PlaceMaps.PLACES:
		var place: PlaceArea = PlaceArea.make(id, null, null)
		look_over(place, id)
		place.free()
	for shader: String in ["grass_ground", "wild_ground", "place_ground", "earth_path", "painted_mark", "hedge_leaves", "pond_water", "river_water"]:
		check(_seen.get(shader, 0) > 0, "%s is drawn somewhere" % shader)


## Checks every material under `top` that uses one of the painted shaders.
func look_over(top: Node, where: String) -> void:
	for node: Node in top.find_children("*", "GeometryInstance3D", true, false):
		var looks: Array[Material] = [(node as GeometryInstance3D).material_override]
		if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
			for i: int in (node as MeshInstance3D).mesh.get_surface_count():
				looks.append((node as MeshInstance3D).get_active_material(i))
		for look: Material in looks:
			var painted: ShaderMaterial = look as ShaderMaterial
			if painted == null or painted.shader == null or not painted.shader.resource_path.begins_with(SHADERS):
				continue
			var shader: String = painted.shader.resource_path.get_file().get_basename()
			_seen[shader] = _seen.get(shader, 0) + 1
			for uniform: Dictionary in painted.shader.get_shader_uniform_list():
				if uniform.name == "paving_paint":
					var paving: TextureLayered = painted.get_shader_parameter(uniform.name) as TextureLayered
					check(paving != null and paving.resource_path == GroundPaint.PAVING, "%s: %s (%s) has its paving" % [where, node.name, shader])
				if PICTURES.has(uniform.name):
					var picture: Texture2D = painted.get_shader_parameter(uniform.name) as Texture2D
					check(picture != null and picture.resource_path == PICTURES[uniform.name], "%s: %s (%s) has its %s" % [where, node.name, shader, uniform.name])
