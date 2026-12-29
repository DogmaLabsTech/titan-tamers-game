extends GameTest
## Nothing keeps noon's shade at night (docs/art-style.md, "Titan skin": a shader with a shade of its own must be named in
## DayCycle.SHADE_SHADERS): in every town and behind every star gate, each material that draws its shade itself has the hour's
## shade light, by day and at night, also the plants whose leaves are in their mesh (Shellport's banks and forests) and what the
## tamer holds up. The bag's picture of the same item keeps its own light.

const FILE: String = "user://tests/look-hours.json"
const SAVE: String = '{"version": 1, "titans": [], "badges": ["first", "tide", "ember", "gale", "star"], "flags": ["game_complete"]}'
const NOON: float = 0.5
const NIGHT: float = 0.92
## A faded twin of a listed shader follows its rows' (PropRows.refresh_ghost_light), not the list.
const TWINS: Array[String] = ["look_toon_faded.gdshader"]


func run() -> void:
	every_shader_with_a_shade_of_its_own_is_listed()
	DirAccess.make_dir_recursive_absolute(FILE.get_base_dir())
	var file: FileAccess = FileAccess.open(FILE, FileAccess.WRITE)
	file.store_string(SAVE)
	file.close()
	GameSave.of(root).use_file(FILE)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await settle()
	day().held = true
	await a_held_item_has_the_hours_light()
	var travel: PlaceTravel = screen().get_node("PlaceTravel") as PlaceTravel
	for place: String in GamePlaces.ORDER + GamePlaces.BEYOND.keys():
		if place != GamePlaces.HEARTHFIELD:
			travel.go_now(place)
		await settle()
		for time: float in [NIGHT, NOON]:
			day().time = time
			day().apply()
			await process_frame
			var left: PackedStringArray = left_behind()
			check(left.is_empty(), "%s at %.2f: all of it has the hour's shade light (not: %s)" % [place, time, ", ".join(left.slice(0, 5))])


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func day() -> DayCycle:
	return screen().get_node("World/DayCycle") as DayCycle


func every_shader_with_a_shade_of_its_own_is_listed() -> void:
	for name: String in DirAccess.get_files_at("res://assets/titans/look"):
		if name.get_extension() != "gdshader" or name in TWINS:
			continue
		var path: String = "res://assets/titans/look/" + name
		var own: bool = (load(path) as Shader).get_shader_uniform_list().any(func(u: Dictionary) -> bool: return u["name"] == "shade_light")
		check(own == DayCycle.SHADE_SHADERS.has(path), "%s: has a shade light of its own (%s), and DayCycle.SHADE_SHADERS names it (%s)" % [name, own, DayCycle.SHADE_SHADERS.has(path)])


## What under World draws its shade itself and has another hour's light.
func left_behind() -> PackedStringArray:
	var now: Vector3 = Vector3.ONE if day().indoors else day()._shade_now
	var out: PackedStringArray = []
	for node: Node in screen().get_node("World").find_children("*", "GeometryInstance3D", true, false):
		var drawn := node as GeometryInstance3D
		if not drawn.is_visible_in_tree():
			continue
		for material: Material in materials_of(drawn):
			var look := material as ShaderMaterial
			if look != null and look.shader != null and look.shader.resource_path in DayCycle.SHADE_SHADERS and shade_of(look).distance_to(now) > 0.03:
				out.append(str(drawn.get_path()).get_slice("World/", 1))
	return out


func materials_of(drawn: GeometryInstance3D) -> Array[Material]:
	if drawn.material_override != null:
		return [drawn.material_override]
	var out: Array[Material] = []
	var mesh: Mesh = null
	if drawn is MeshInstance3D:
		mesh = (drawn as MeshInstance3D).mesh
	elif drawn is MultiMeshInstance3D and (drawn as MultiMeshInstance3D).multimesh != null:
		mesh = (drawn as MultiMeshInstance3D).multimesh.mesh
	for i: int in (mesh.get_surface_count() if mesh != null else 0):
		out.append((drawn as MeshInstance3D).get_active_material(i) if drawn is MeshInstance3D else mesh.surface_get_material(i))
	return out


func shade_of(look: ShaderMaterial) -> Vector3:
	var given: Variant = look.get_shader_parameter(&"shade_light")
	return given if given is Vector3 else Vector3.ONE


func a_held_item_has_the_hours_light() -> void:
	day().time = NIGHT
	day().apply()
	screen().tamer().act(Tamer.HOLD_UP, "wake-up-berry")
	for i: int in 40:
		await physics_frame
	var things: Array[Node] = screen().tamer().find_children("Thing", "Node3D", true, false)
	check(things.size() == 1 and (things[0] as Node3D).visible, "the tamer holds the berry up")
	if things.is_empty():
		return
	var toon: int = 0
	for node: Node in things[0].find_children("*", "MeshInstance3D", true, false):
		for material: Material in materials_of(node as MeshInstance3D):
			var look := material as ShaderMaterial
			if look != null and look.shader.resource_path in DayCycle.SHADE_SHADERS:
				toon += 1
				check(shade_of(look).distance_to(day()._shade_now) < 0.03, "the berry in its hand has the night's shade (%s, the night's %s)" % [shade_of(look), day()._shade_now])
	check(toon > 0, "the berry has toon paint")
	var in_bag: Node3D = ItemModel.make("wake-up-berry")
	for node: Node in in_bag.find_children("*", "MeshInstance3D", true, false):
		for material: Material in materials_of(node as MeshInstance3D):
			if material is ShaderMaterial and (material as ShaderMaterial).shader.resource_path in DayCycle.SHADE_SHADERS:
				check(shade_of(material as ShaderMaterial).is_equal_approx(Vector3.ONE), "the bag's berry keeps its own light")
	in_bag.free()
	screen().tamer().end_act()
	for i: int in 30:  # gone from its hand
		await physics_frame
