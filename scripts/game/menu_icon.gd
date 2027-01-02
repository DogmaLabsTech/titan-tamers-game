class_name MenuIcon
extends TextureRect
## A 3D model as a picture on the pause menu's paper: an item (ItemModel) or one of the menu's own
## models (assets/game/menu/<id>.glb, made by scripts/game/blender/build_menu_icons.py: the pages'
## pictures and the five badges, badge-first in place of ItemModel's badge-1). Lit from the left with a soft light round its back,
## a shadow on the ground under it. Still, it is drawn once and costs nothing; lively(true) rocks it from side
## to side (the picked card's), and pop() makes it jump.
##   var icon: MenuIcon = MenuIcon.make("potion", 120)

## How smooth the edges of a picture are.
const EDGES: Viewport.MSAA = Viewport.MSAA_4X
const PATH: String = "res://assets/game/menu/%s.glb"
const SHADER: String = "res://assets/game/menu/picture.gdshader"
const STONE: String = "res://assets/game/menu/stone.gdshader"
## The items' shiny materials (scripts/items/blender/item_kit.py) and what the menu draws them with: its own
## light is a small studio, where the world's gold and gems would look flat.
const SHINY: Dictionary[String, String] = {
	"M_Glass": "res://assets/game/menu/glass.gdshader",
	"M_Gold": "res://assets/game/menu/gold.gdshader",
	"M_Gem": "res://assets/game/menu/gem.gdshader",
}
## Things whose gem is a cut crystal: its facets are drawn sharp.
const CUT: Array[String] = ["TamerBall"]
## The share of the picture the model's tallest or widest side fills.
const FILL: float = 0.8
## Where a thing with a shadow stands in its picture (0 top, 1 bottom).
const FEET: float = 0.89
const ROCK: float = 0.45
const ROCK_SPEED: float = 2.1
const SETTLE_SPEED: float = 7.0
## Drawn this much finer than its size on the page, so a sharp screen (the iPad) shows no blur.
const FINER: float = 1.6

static var _shared_room: Environment
## A model's own material -> the menu's, shared by every copy of that model.
static var _shiny: Dictionary[Material, ShaderMaterial] = {}

var id: String = ""
var view: SubViewport
var model: Node3D
var _alive: bool = false
var _drained: bool = false
var _bottle: MenuBottle
var _time: float = 0.0
var _pop: Tween


static func has_model(of_id: String) -> bool:
	return ItemModel.has_model(of_id) or ResourceLoader.exists(PATH % of_id)


static func make(of_id: String, pixels: int, shadow: float = 0.34) -> MenuIcon:
	var icon := MenuIcon.new()
	icon.name = "Icon"
	icon.id = of_id
	icon.custom_minimum_size = Vector2(pixels, pixels)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.model = make_model(of_id)
	icon.view = make_view(roundi(pixels * FINER))
	icon.add_child(icon.view)
	if icon.model != null:
		icon.view.add_child(icon.model)
	add_camera(icon.view, icon.model, FILL, FEET if shadow > 0.0 else 0.0)
	icon.view.render_target_update_mode = SubViewport.UPDATE_ONCE
	icon.texture = icon.view.get_texture()
	icon.material = picture_look(shadow)
	return icon


## The material that puts a make_view() picture on the page.
static func picture_look(shadow: float) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(SHADER) as Shader
	look.set_shader_parameter(&"shadow", shadow)
	look.set_shader_parameter(&"linear_light", linear_views())
	return look


## True when the views are drawn in linear light with a fine see-through edge (use_hdr_2d); the Compatibility
## renderer has no such thing, and needs none.
static func linear_views() -> bool:
	return RenderingServer.get_current_rendering_method() != "gl_compatibility"


## The file picture `of_id` is made from.
static func path_for(of_id: String) -> String:
	return ItemModel.path_for(of_id) if ItemModel.has_model(of_id) else PATH % of_id


## The model on its own, its tallest side 1 m, standing on its bottom middle. Null when there is none.
static func make_model(of_id: String) -> Node3D:
	if ItemModel.has_model(of_id):
		return _polish(ItemModel.make(of_id, 1.0))
	if not ResourceLoader.exists(PATH % of_id):
		push_warning("MenuIcon: no model for '%s'" % of_id)
		return null
	var holder := Node3D.new()
	holder.name = of_id.to_pascal_case()
	var made: Node3D = (load(PATH % of_id) as PackedScene).instantiate() as Node3D
	made.name = ItemModel.MODEL_NODE
	holder.add_child(made)
	ItemModel.toon_paint(made)
	var size: Vector3 = ItemModel.bounds(made).size
	var most: float = maxf(size.x, maxf(size.y, size.z))
	if most > 0.0:
		made.scale = Vector3.ONE / most
	return _polish(holder)


## One of the menu's own shiny looks by itself (a key of SHINY), for a shape made by script.
static func shiny(of: String) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(SHINY[of]) as Shader
	return look


## Puts the menu's own gold, gems and glass (SHINY) on a model's shiny parts.
static func _polish(of_model: Node3D) -> Node3D:
	if of_model == null:
		return null
	for node: Node in of_model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		for s: int in part.mesh.get_surface_count() if part.mesh != null else 0:
			var own := part.get_active_material(s) as BaseMaterial3D
			if own == null or not SHINY.has(own.resource_name):
				continue
			if not _shiny.has(own):
				var look := ShaderMaterial.new()
				look.shader = load(SHINY[own.resource_name]) as Shader
				look.set_shader_parameter(&"paint", own.albedo_texture)
				if own.resource_name == "M_Gem":
					look.set_shader_parameter(&"cut", CUT.has(String(of_model.name)))
				look.resource_name = own.resource_name
				_shiny[own] = look
			part.set_surface_override_material(s, _shiny[own])
	return of_model


## A see-through SubViewport with the menu's light: the sun warm from the upper left, a cool light
## round the back on the right.
static func make_view(pixels: int) -> SubViewport:
	var made := SubViewport.new()
	made.name = "View"
	made.own_world_3d = true
	made.transparent_bg = true
	# The Mobile renderer's plain see-through views know four steps of see-through; these know them all.
	made.use_hdr_2d = linear_views()
	made.msaa_3d = EDGES
	made.gui_disable_input = true
	made.size = Vector2i(pixels, pixels)
	var sun := DirectionalLight3D.new()
	sun.name = "Sun"
	sun.rotation_degrees = Vector3(-42.0, -34.0, 0.0)
	sun.light_color = Color(1.0, 0.95, 0.86)
	sun.light_energy = 1.45
	made.add_child(sun)
	var rim := DirectionalLight3D.new()
	rim.name = "Rim"
	rim.rotation_degrees = Vector3(-20.0, 152.0, 0.0)
	rim.light_color = Color(0.78, 0.87, 1.0)
	rim.light_energy = 0.75
	made.add_child(rim)
	var world := WorldEnvironment.new()
	world.environment = _room()
	made.add_child(world)
	return made


## A soft light from the front, low, for faces: no hard shade under a titan's chin.
static func add_fill(to_view: SubViewport) -> void:
	var fill := DirectionalLight3D.new()
	fill.name = "Fill"
	fill.rotation_degrees = Vector3(8.0, 18.0, 0.0)
	fill.light_color = Color(1.0, 0.93, 0.84)
	fill.light_energy = 0.42
	fill.light_specular = 0.0
	to_view.add_child(fill)


## The room round every menu model, shared by all: black and see-through, so a model's soft edges carry no
## colour of it, with a soft light from everywhere. Gold and gems paint their own mirrorings.
static func _room() -> Environment:
	if _shared_room != null:
		return _shared_room
	var room := Environment.new()
	room.background_mode = Environment.BG_COLOR
	room.background_color = Color.BLACK
	room.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	room.ambient_light_color = Color(0.82, 0.84, 0.92)
	room.ambient_light_energy = 0.75
	_shared_room = room
	return room


## A flat (orthogonal) camera a little above, with the whole of `of_model` in the picture.
static func add_camera(to_view: SubViewport, of_model: Node3D, fill: float, feet: float = 0.0) -> Camera3D:
	var box := AABB(Vector3(-0.5, 0.0, -0.5), Vector3.ONE)
	if of_model != null:
		var found: AABB = ItemModel.bounds(of_model)
		if found.size.y > 0.0:
			box = found
	var middle := Vector3(0.0, box.position.y + box.size.y / 2.0, 0.0)
	var camera := Camera3D.new()
	camera.name = "Camera"
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = maxf(maxf(box.size.x, box.size.z * 0.8), box.size.y + box.size.z * 0.28) / fill
	var eye: Vector3 = middle + Vector3(0.0, 0.92, 3.0)
	camera.transform = Transform3D(Basis.looking_at(middle - eye), eye)
	if feet > 0.0:
		# A wide thing stands as low as a tall one, on its shadow.
		camera.position += camera.basis.y * (feet - 0.5 - box.size.y / 2.0 * camera.basis.y.y / camera.size) * camera.size
	to_view.add_child(camera)
	return camera


## Bigger in its picture: its tallest or widest side fills `share` of it.
func fill_more(share: float) -> void:
	if model == null:
		return
	view.get_node("Camera").free()
	add_camera(view, model, share, FEET)


## Moving (the card is picked) or still. Going still it turns back to the front, then stops drawing.
func lively(on: bool) -> void:
	if on == _alive or model == null:
		return
	_alive = on
	if on:
		_time = 0.0
		view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		pop(1.1)


## In a meadow a few blades of grass stand before its feet.
func stand_in_grass(on: bool) -> void:
	(material as ShaderMaterial).set_shader_parameter(&"blades", 15.0 if on else 0.0)


## Not won yet: carved in stone, with a breath of the badge's own colour.
func lock(on: bool, tint: Color = Color.WHITE) -> void:
	carve(model, on, tint)
	if view.render_target_update_mode != SubViewport.UPDATE_ALWAYS:
		view.render_target_update_mode = SubViewport.UPDATE_ONCE


## Makes a whole model of stone, the enamel deeper than the metal, or gives it its own materials back.
static func carve(of_model: Node3D, on: bool, tint: Color) -> void:
	if of_model == null:
		return
	for node: Node in of_model.find_children("*", "MeshInstance3D", true, false):
		var part := node as MeshInstance3D
		if part.has_meta(&"carved") == on:
			continue
		if not on:
			var own: Array = part.get_meta(&"carved")
			for s: int in own.size():
				part.set_surface_override_material(s, own[s] as Material)
			part.remove_meta(&"carved")
			continue
		var before: Array[Material] = []
		for s: int in part.mesh.get_surface_count():
			before.append(part.get_surface_override_material(s))
			var made_of: Material = part.get_active_material(s)
			wear(part, s, stone(tint, made_of != null and made_of.resource_name == "M_Gem"))
		part.set_meta(&"carved", before)


## Gives surface `s` of `part` a material of its own (s -1: all of it). It is kept with the part to the very end:
## one that goes before its part makes the engine report an error as the part is freed.
static func wear(part: MeshInstance3D, s: int, look: Material) -> void:
	if s < 0:
		part.material_override = look
	else:
		part.set_surface_override_material(s, look)
	part.set_meta(StringName("worn_%d" % (s + 1)), look)


## Stone with a breath of `tint`; deep: the darker one, for what lies behind.
static func stone(tint: Color, deep: bool) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(STONE) as Shader
	look.set_shader_parameter(&"tone", (Color(0.60, 0.59, 0.60) if deep else Color(0.84, 0.81, 0.76)).lerp(tint, 0.14 if deep else 0.03))
	return look


## None left: pale, a potion's bottle empty.
func drain(on: bool) -> void:
	(material as ShaderMaterial).set_shader_parameter(&"empty", 1.0 if on else 0.0)
	if on == _drained or model == null or not id.ends_with("potion"):
		return
	_drained = on
	if _bottle == null:
		_bottle = MenuBottle.open_up(model)
	if _bottle != null:
		_bottle.liquid.visible = not on
	if view.render_target_update_mode != SubViewport.UPDATE_ALWAYS:
		view.render_target_update_mode = SubViewport.UPDATE_ONCE


func _process(delta: float) -> void:
	if model == null or view.render_target_update_mode != SubViewport.UPDATE_ALWAYS:
		return
	if _alive:
		_time += delta
		model.rotation.y = lerp_angle(model.rotation.y, sin(_time * ROCK_SPEED) * ROCK, minf(1.0, delta * SETTLE_SPEED * 2.0))
		return
	model.rotation.y = move_toward(model.rotation.y, 0.0, delta * 2.2)
	if is_zero_approx(model.rotation.y) and (_pop == null or not _pop.is_running()):
		view.render_target_update_mode = SubViewport.UPDATE_ONCE


## A quick jump: up and bigger, then back.
func pop(to: float = 1.18) -> void:
	if model == null or not is_inside_tree():
		return
	if _pop != null:
		_pop.kill()
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	model.scale = Vector3.ONE
	_pop = create_tween()
	_pop.tween_property(model, "scale", Vector3.ONE * to, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_pop.tween_property(model, "scale", Vector3.ONE, 0.22).set_trans(Tween.TRANS_SINE)
