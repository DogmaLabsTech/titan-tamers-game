class_name ClearView
extends Node
## Keeps the tamer in sight of the low camera (FollowCamera.rig): whatever stands between the two, in any place, is
## drawn with a soft hole round the line from the camera to the tamer while it is there. No list of things per town:
## it looks at everything drawn under the World but the ground, the water, the tamer and the style trees (SeeThrough
## fades those one by one). A thing close to the line is drawn by a twin of its own material that leaves out the
## pixels in the hole (see_through.gdshaderinc: see_share with no roof cut away), so outside the hole it looks as it
## always does and nothing pops. Low things (LOW over the tamer's feet) stay whole.
## It also keeps the floating words (the signposts') from growing huge up close: nearer than WORDS_FROM they keep the
## size they have there.
## With the high camera, in fights and in talks with no camera of its own it does nothing: everything is put back.

const HOLE_SHADER: String = "res://assets/story/shaders/see_through.gdshaderinc"
## Beside the game only what is in the way is made while the player moves; the rest once nothing has moved for this long (ms).
const CALM: int = 500
## Slower than this (m/s) the tamer and the camera stand still.
const STILL: float = 0.3
## How near the line a thing's box must come to be drawn by its twin (m): over the hole's 1.2 m.
const NEAR_LINE: float = 1.4
const LOW: float = 0.7
## Nearer than this (m) the floating words stop growing.
const WORDS_FROM: float = 12.0
## Everything's box is measured again in this many frames (people, titans and the train move).
const ROUNDS: int = 10
## The tamer's middle over its feet (see_through.gdshaderinc's TAMER_MIDDLE).
const MIDDLE: float = 0.85
## What is never opened: grounds, water, grass, marks and lights on the ground, the sky (by shader file).
const WHOLE_SHADERS: Array[String] = ["grass_ground", "place_ground", "painted_mark", "wild_ground", "earth_path", "river_water",
	"pond_water", "grass_tuft", "tall_grass", "ground_mark", "lamp_pool", "look_contact", "town_sky"]
## And whole branches of the World: the style trees (SeeThrough) and the grounds.
const WHOLE_NODES: Array[StringName] = [&"RoomShell", &"HearthEdges", &"TreeRows", &"Trees", &"Ground", &"WildGround", &"GroundCover", &"WildCover",
	&"TallGrass", &"River", &"Water", &"Sea", &"GroundMarks", &"LampPools", &"SkyDome", &"Weather"]

## One drawn thing: its boxes in the world (one per copy), and what it is drawn with while opened.
class Thing:
	var node: GeometryInstance3D
	var boxes: Array[AABB] = []
	## The box round them all.
	var whole: AABB
	var many: bool = false
	var open: bool = false
	## What to put back: the override, the surfaces' overrides or the copies' mesh.
	var own: Variant = null
	var twins: Array[Material] = []
	## The wash or cloth painted over a person (material_overlay), to put back.
	var over: Material = null


var camera: FollowCamera
var tamer: Tamer
var world: Node3D
var _things: Dictionary[int, Thing] = {}
var _order: Array[int] = []
var _next: int = 0
var _words: Dictionary[int, float] = {}
var _twins: Dictionary[Material, Material] = {}
## The rows' meshes drawn with the hole, made once each.
var _holed_meshes: Dictionary[Mesh, Mesh] = {}
## The twins brought up to date this frame, and each shader's uniforms (asking for them is slow).
var _fresh: Dictionary[Material, bool] = {}
static var _uniforms: Dictionary[Shader, Array] = {}
var _was_on: bool = false
static var _shaders: Dictionary[String, Shader] = {}
static var _hole: String = ""
## The kinds whose hole is still to be made beside the game, each with a thing of it (its id): one of them stays whole until then.
var _coming: Dictionary[String, int] = {}
## Those of _coming that something in the way needs: made next, also while the player walks.
var _wanted: Array[String] = []
var _making: bool = false
## Where the camera and the tamer were, and when either last moved (ms).
var _eye_was: Vector3
var _feet_were: Vector3
var _moved_at: int = 0
## The kinds drawn with the hole once already in this run.
static var _tried: Dictionary[String, bool] = {}
## The twins' shaders, kept when Story Mode is left: the graphics card's programs go with them, and _tried would be untrue.
static var _hole_shaders: Dictionary[Shader, bool] = {}
## Those of them that were asked for already (_make_kind).
static var _written: Dictionary[Shader, bool] = {}


func _ready() -> void:
	# After the camera has moved.
	process_priority = 100
	_gather(world)
	get_tree().node_added.connect(_on_added)


func _on_added(node: Node) -> void:
	if (node is GeometryInstance3D) and world.is_ancestor_of(node):
		_take.call_deferred(node.get_instance_id())


func _gather(from: Node) -> void:
	for node: Node in from.find_children("*", "GeometryInstance3D", true, false):
		_take(node.get_instance_id())


func _take(id: int) -> void:
	var node: GeometryInstance3D = instance_from_id(id) as GeometryInstance3D if is_instance_id_valid(id) else null
	if node == null or not node.is_inside_tree() or _things.has(id):
		return
	if node is Label3D:
		if (node as Label3D).billboard != BaseMaterial3D.BILLBOARD_DISABLED:
			_words[id] = (node as Label3D).pixel_size
		return
	if not (node is MeshInstance3D or node is MultiMeshInstance3D) or tamer.is_ancestor_of(node):
		return
	if node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
		return
	var at: Node = node
	while at != null and at != world:
		if at.name in WHOLE_NODES:
			return
		at = at.get_parent()
	var thing := Thing.new()
	thing.node = node
	thing.many = node is MultiMeshInstance3D
	_things[id] = thing
	_order.append(id)
	_measure(thing)


func _measure(thing: Thing) -> void:
	if not thing.many:
		thing.whole = thing.node.global_transform * thing.node.get_aabb()
		thing.boxes = [thing.whole]
		return
	var multi: MultiMesh = (thing.node as MultiMeshInstance3D).multimesh
	if multi == null or multi.mesh == null:
		thing.boxes = []
		return
	if thing.boxes.size() == multi.instance_count:
		return
	var one: AABB = multi.mesh.get_aabb()
	thing.boxes.clear()
	for i: int in multi.instance_count:
		thing.boxes.append(thing.node.global_transform * multi.get_instance_transform(i) * one)
		thing.whole = thing.boxes[0] if i == 0 else thing.whole.merge(thing.boxes[i])


func _process(delta: float) -> void:
	var on: bool = camera != null and camera.rig != null and camera.current and tamer != null
	if not on:
		if _was_on:
			_put_all_back()
		_was_on = false
		return
	_was_on = true
	@warning_ignore("integer_division")
	for i: int in _order.size() / ROUNDS + 1:
		if _order.is_empty():
			break
		_next = (_next + 1) % _order.size()
		var id: int = _order[_next]
		if not is_instance_id_valid(id):
			_things.erase(id)
			_order.remove_at(_next)
		elif _things[id].node.is_inside_tree():
			_measure(_things[id])
	var eye: Vector3 = camera.global_position
	var feet: Vector3 = tamer.drawn_position()
	var middle: Vector3 = feet + Vector3.UP * MIDDLE
	if maxf(eye.distance_to(_eye_was), feet.distance_to(_feet_were)) > STILL * delta:
		_moved_at = Time.get_ticks_msec()
	_eye_was = eye
	_feet_were = feet
	_fresh.clear()
	for id: int in _order:
		if not is_instance_id_valid(id):
			continue
		var thing: Thing = _things[id]
		var hides: bool = thing.node.is_visible_in_tree() and _in_the_way(thing, eye, middle, feet.y + LOW)
		if hides and camera.talk_with != null and is_instance_valid(camera.talk_with) and camera.talk_with.is_ancestor_of(thing.node):
			hides = false  # Whom the tamer talks with is in the picture too (ShoulderRig frames both), and stays whole.
		if hides and not thing.open:
			hides = _is_ready(thing.node, id)
		if hides != thing.open:
			if hides:
				_open(thing)
			else:
				_put_back(thing)
		if thing.open:
			for twin: Material in thing.twins:
				if twin != null and not _fresh.has(twin):
					_fresh[twin] = true
					_refresh(twin, feet)
	for id: int in _words:
		if is_instance_id_valid(id):
			var words: Label3D = instance_from_id(id) as Label3D
			# A name taken off with its person for a scene is still there, but not in the world.
			if words.is_inside_tree():
				words.pixel_size = _words[id] * minf(eye.distance_to(words.global_position) / WORDS_FROM, 1.0)


## Are the programs of `node` with the hole there? If not, they are made next, and it stays whole until then.
func _is_ready(node: GeometryInstance3D, id: int) -> bool:
	if _coming.is_empty() and not DrawAhead.wanted():
		return true
	var kind: String = _kind_of(node)
	if not _coming.has(kind):
		if kind.is_empty() or _tried.has(kind) or not DrawAhead.wanted():
			return true
		# Something that came later: a wild titan of another kind, say.
		_coming[kind] = id
	if not _wanted.has(kind):
		_wanted.append(kind)
	if not _making:
		_make_beside()
	return false


func _in_the_way(thing: Thing, eye: Vector3, middle: Vector3, low: float) -> bool:
	if thing.boxes.size() > 1 and not thing.whole.grow(NEAR_LINE).intersects_segment(eye, middle):
		return false
	for box: AABB in thing.boxes:
		if box.end.y > low and box.grow(NEAR_LINE).intersects_segment(eye, middle):
			return true
	return false


## Has the hole's programs made for one thing of every kind not opened before, beside the game: the first wall and the
## first tree to come between the camera and the tamer would each stop the walk for a moment. Until a kind's are there
## (only the first time after an update) such a thing stays whole. Godot makes a thing's programs as soon as it is in a
## 3D world, shown or not: so a hidden copy of each stands here meanwhile. All of them one after another would keep every
## thread of the computer busy, and the walk would not be smooth: so they are made while the screen is dark
## and whenever the player stands still, and while the player walks only the kind that is really in the way. Returns how
## many kinds are new.
func open_each_kind_beside() -> int:
	if camera == null or camera.rig == null:
		return 0
	var fresh: int = 0
	for id: int in _order:
		# (One that is open now has its programs, and wears another look.)
		if not is_instance_id_valid(id) or not _things[id].node.is_inside_tree() or _things[id].open:
			continue
		var kind: String = _kind_of(_things[id].node)
		if not kind.is_empty() and not _tried.has(kind) and not _coming.has(kind):
			_coming[kind] = id
			fresh += 1
	if fresh > 0 and not _making:
		_make_beside()
	return fresh


func _make_beside() -> void:
	_making = true
	var tree: SceneTree = get_tree()
	# One after another: the physics of every frame waits for one of the same threads, and stood still for three seconds
	# with all of them at work on this.
	while not _coming.is_empty():
		var kind: String = _next_kind()
		if kind.is_empty():
			await tree.process_frame
			continue
		var thing: Thing = _things.get(_coming[kind])
		# (One that is gone again made nothing: the next of its kind asks anew.)
		if thing != null and is_instance_valid(thing.node) and await _make_kind(tree, thing.node):
			_tried[kind] = true
		_coming.erase(kind)
		_wanted.erase(kind)
	_making = false


## The kind to make now: one that is in the way, else any while nothing moves and no fight is on; "" for none.
func _next_kind() -> String:
	if not _wanted.is_empty():
		return _wanted[0]
	if (_was_on and Time.get_ticks_msec() - _moved_at < CALM) or (not _was_on and _moved_at > 0):
		return ""
	# The nearest first: that is what comes in the way soonest.
	var nearest: String = ""
	var least: float = INF
	for kind: String in _coming:
		var thing: Thing = _things.get(_coming[kind])
		var far: float = thing.whole.get_center().distance_squared_to(_feet_were) if thing != null else 0.0
		if far < least:
			least = far
			nearest = kind
	return nearest


## Only when all of it is there is the kind ready: opened sooner, the thing in the way would stop the game until it is.
## False when `node` went away meanwhile.
func _make_kind(tree: SceneTree, node: Variant) -> bool:
	# Its shaders first, one a frame and with nothing else in the queue (FightWarm.finish says why).
	var fresh: Array[Shader] = []
	for look: Material in _looks_of(node):
		var twin: ShaderMaterial = _twin(look) as ShaderMaterial
		if twin != null and not _written.has(twin.shader):
			_written[twin.shader] = true
			fresh.append(twin.shader)
	if not fresh.is_empty():
		await DrawAhead.finished(tree)
		for shader: Shader in fresh:
			shader.get_rid()
			await tree.process_frame
		await DrawAhead.finished(tree)
	if not is_instance_valid(node):
		return false
	var copy: GeometryInstance3D = _holed_copy(node)
	add_child(copy)
	await DrawAhead.finished(tree)
	copy.queue_free()
	return true


## The materials `node` is drawn with.
static func _looks_of(node: GeometryInstance3D) -> Array[Material]:
	var out: Array[Material] = [node.material_overlay]
	if node.material_override != null:
		out.append(node.material_override)
		return out
	var many: MultiMesh = (node as MultiMeshInstance3D).multimesh if node is MultiMeshInstance3D else null
	var mesh: Mesh = many.mesh if many != null else (node as MeshInstance3D).mesh if node is MeshInstance3D else null
	for i: int in mesh.get_surface_count() if mesh != null else 0:
		out.append(mesh.surface_get_material(i) if many != null else (node as MeshInstance3D).get_active_material(i))
	return out


## A hidden thing that needs the same programs as `node` with the hole.
func _holed_copy(node: GeometryInstance3D) -> GeometryInstance3D:
	var out: GeometryInstance3D
	if node is MultiMeshInstance3D:
		var own: MultiMesh = (node as MultiMeshInstance3D).multimesh
		var one := MultiMesh.new()
		one.transform_format = own.transform_format
		one.use_colors = own.use_colors
		one.use_custom_data = own.use_custom_data
		one.mesh = own.mesh if node.material_override != null else _holed_mesh(own.mesh)
		one.instance_count = 1
		out = MultiMeshInstance3D.new()
		(out as MultiMeshInstance3D).multimesh = one
	else:
		var shape: MeshInstance3D = node as MeshInstance3D
		out = MeshInstance3D.new()
		(out as MeshInstance3D).mesh = shape.mesh
		for i: int in shape.mesh.get_surface_count():
			(out as MeshInstance3D).set_surface_override_material(i, _twin(shape.get_active_material(i)))
	out.material_override = _twin(node.material_override)
	out.material_overlay = _twin(node.material_overlay)
	out.cast_shadow = node.cast_shadow
	out.visible = false
	return out


## What decides which programs the graphics card needs for `node` with the hole: its materials' shaders, what its mesh
## holds, and whether it is a row of copies. "" for one that draws nothing.
static func _kind_of(node: GeometryInstance3D) -> String:
	var many: bool = node is MultiMeshInstance3D
	var mesh: Mesh = (node as MeshInstance3D).mesh if not many else null
	if many and (node as MultiMeshInstance3D).multimesh != null:
		mesh = (node as MultiMeshInstance3D).multimesh.mesh
	if mesh == null:
		return ""
	var out: PackedStringArray = ["row" if many else "one", _look_kind(node.material_overlay)]
	for i: int in mesh.get_surface_count():
		var look: Material = node.material_override
		if look == null:
			look = mesh.surface_get_material(i) if many else (node as MeshInstance3D).get_active_material(i)
		out.append("%s %d" % [_look_kind(look), (mesh as ArrayMesh).surface_get_format(i) if mesh is ArrayMesh else 0])
	return "|".join(out)


static func _look_kind(look: Material) -> String:
	if look is ShaderMaterial and (look as ShaderMaterial).shader != null:
		return (look as ShaderMaterial).shader.resource_path
	if look is BaseMaterial3D:
		var plain := look as BaseMaterial3D
		return "%d %d %d %d" % [plain.transparency, plain.cull_mode, plain.blend_mode, plain.shading_mode]
	return ""


## Whether `node` is drawn with the hole now (tests).
func is_open(node: Node) -> bool:
	return _things.has(node.get_instance_id()) and _things[node.get_instance_id()].open


func _open(thing: Thing) -> void:
	thing.open = true
	thing.twins.clear()
	var node: GeometryInstance3D = thing.node
	_open_look(thing, node)
	thing.over = node.material_overlay
	if thing.over != null:
		var twin: Material = _twin(thing.over)
		thing.twins.append(twin)
		# One that cannot have the hole is left off while it is open.
		node.material_overlay = twin


func _open_look(thing: Thing, node: GeometryInstance3D) -> void:
	if node.material_override != null:
		thing.own = node.material_override
		thing.twins.append(_twin(node.material_override))
		if thing.twins[0] != null:
			node.material_override = thing.twins[0]
		return
	if thing.many:
		var multi: MultiMesh = (node as MultiMeshInstance3D).multimesh
		thing.own = multi.mesh
		var mesh: Mesh = _holed_mesh(multi.mesh)
		for i: int in mesh.get_surface_count():
			thing.twins.append(_twin((thing.own as Mesh).surface_get_material(i)))
		multi.mesh = mesh
		return
	var shape: MeshInstance3D = node as MeshInstance3D
	var own: Array[Material] = []
	if shape.mesh != null:
		for i: int in shape.mesh.get_surface_count():
			own.append(shape.get_surface_override_material(i))
			var twin: Material = _twin(shape.get_active_material(i))
			thing.twins.append(twin)
			if twin != null:
				shape.set_surface_override_material(i, twin)
	thing.own = own


func _holed_mesh(own: Mesh) -> Mesh:
	if not _holed_meshes.has(own):
		var mesh: Mesh = own.duplicate() as Mesh
		for i: int in mesh.get_surface_count():
			var twin: Material = _twin(mesh.surface_get_material(i))
			if twin != null:
				mesh.surface_set_material(i, twin)
		_holed_meshes[own] = mesh
	return _holed_meshes[own]


func _put_back(thing: Thing) -> void:
	thing.open = false
	var node: GeometryInstance3D = thing.node
	if thing.over != null and node.material_overlay == thing.twins[-1]:
		node.material_overlay = thing.over
	thing.over = null
	if thing.own is Material:
		# Unless someone else gave it another look meanwhile.
		if node.material_override == thing.twins[0]:
			node.material_override = thing.own
	elif thing.own is Mesh:
		(node as MultiMeshInstance3D).multimesh.mesh = thing.own
	elif thing.own is Array:
		var shape: MeshInstance3D = node as MeshInstance3D
		var own: Array = thing.own
		for i: int in own.size():
			if shape.mesh != null and i < shape.mesh.get_surface_count() and thing.twins[i] != null and shape.get_surface_override_material(i) == thing.twins[i]:
				shape.set_surface_override_material(i, own[i])
	thing.own = null


## Everything has its own look again until the next frame (for whoever reads or changes the World's materials).
func put_back() -> void:
	_put_all_back()


func _put_all_back() -> void:
	for id: int in _order:
		if is_instance_id_valid(id) and _things[id].open:
			_put_back(_things[id])
	for id: int in _words:
		if is_instance_id_valid(id):
			(instance_from_id(id) as Label3D).pixel_size = _words[id]


## The twin of `own` with the hole, made once; null for one that stays whole.
func _twin(own: Material) -> Material:
	if own == null:
		return null
	if _twins.has(own):
		return _twins[own]
	if own is ShaderMaterial and _hole_shaders.has((own as ShaderMaterial).shader):
		# One already: its thing is open now.
		return own
	var made: Material = null
	if own is BaseMaterial3D and (own as BaseMaterial3D).blend_mode == BaseMaterial3D.BLEND_MODE_MIX \
			and (own as BaseMaterial3D).shading_mode != BaseMaterial3D.SHADING_MODE_UNSHADED:
		made = SeeThrough._faded_twin(own as BaseMaterial3D)
	elif own is ShaderMaterial and (own as ShaderMaterial).shader != null:
		var shader: Shader = _holed((own as ShaderMaterial).shader)
		if shader != null:
			made = own.duplicate() as Material
			(made as ShaderMaterial).shader = shader
			made.set_meta(SeeThrough.OWN_MATERIAL, own)
	if made != null:
		# No roof cut away: the hole alone.
		(made as ShaderMaterial).set_shader_parameter(&"cut_height", 1000.0)
		(made as ShaderMaterial).set_shader_parameter(&"fade", 1.0)
		_hole_shaders[(made as ShaderMaterial).shader] = true
	_twins[own] = made
	return made


## Where the tamer stands now, and the look its own material has now (DayCycle changes both kinds' light).
func _refresh(twin: Material, feet: Vector3) -> void:
	var look: ShaderMaterial = twin as ShaderMaterial
	var own: Material = twin.get_meta(SeeThrough.OWN_MATERIAL, null) as Material
	look.set_shader_parameter(&"tamer_at", feet)
	if own is BaseMaterial3D:
		look.set_shader_parameter(&"emission_energy", (own as BaseMaterial3D).emission_energy_multiplier if (own as BaseMaterial3D).emission_enabled else 0.0)
		# A lantern flower and a gate's crest wake up in another colour.
		look.set_shader_parameter(&"emission_colour", (own as BaseMaterial3D).emission)
		look.set_shader_parameter(&"albedo_colour", (own as BaseMaterial3D).albedo_color)
	elif own is ShaderMaterial:
		var shader: Shader = (own as ShaderMaterial).shader
		if not _uniforms.has(shader):
			_uniforms[shader] = shader.get_shader_uniform_list().map(func(uniform: Dictionary) -> StringName: return uniform["name"])
		for key: StringName in _uniforms[shader]:
			var value: Variant = (own as ShaderMaterial).get_shader_parameter(key)
			# Most stay as they are: only what changed goes to the renderer.
			if value != null and value != look.get_shader_parameter(key):
				look.set_shader_parameter(key, value)


## `shader` with the hole: its includes written out, the hole's own put in, and the pixels in the hole left
## out first thing in its fragment(). Null when it stays whole or has no fragment() of its own.
static func _holed(shader: Shader) -> Shader:
	var path: String = shader.resource_path
	# Light laid over the picture hides nothing: cut, a shaft of moonlight would turn to dots.
	if path.get_file().get_basename() in WHOLE_SHADERS or shader.code.contains("blend_add"):
		return null
	if _shaders.has(path) and not path.is_empty():
		return _shaders[path]
	var made: Shader = null
	var seen: Array[String] = []
	var code: String = _written_out(shader.code, seen)
	var first: int = code.find("void fragment()")
	var kind: int = code.find("shader_type")
	if first >= 0 and kind >= 0 and not seen.has(HOLE_SHADER):
		var body: int = code.find("{", first) + 1
		code = code.substr(0, body) + "\n\tif (cv_see_out(FRAGCOORD.xy, (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD, PROJECTION_MATRIX)) {\n\t\tdiscard;\n\t}\n" + code.substr(body)
		# After the render modes and defines, before the first function: right before fragment() everything is known.
		code = code.substr(0, first) + _hole_code() + code.substr(first)
		made = Shader.new()
		made.code = code
	_shaders[path] = made
	return made



## The hole's own functions under names of their own: a shader may hold the same ones already, or switched off.
static func _hole_code() -> String:
	if _hole.is_empty():
		_hole = _written_out("#include \"%s\"\n" % HOLE_SHADER, [])
		var names := RegEx.create_from_string("\\b(lod_\\w+|LOD_\\w+|fade_by_instance|fade_from|fade_to|see_\\w+|HOLE_\\w+|TAMER_MIDDLE|eye|at|way|along|off|hole|near|middle|share|frag|projection)\\b")
		_hole = names.sub(_hole, "cv_$1", true)
	return _hole

static func _written_out(code: String, seen: Array[String]) -> String:
	var out: PackedStringArray = []
	for line: String in code.split("\n"):
		if not line.strip_edges().begins_with("#include"):
			out.append(line)
			continue
		# As often as the shader asks for it: which of them count is up to its own #ifdefs.
		var path: String = line.get_slice("\"", 1)
		seen.append(path)
		out.append(_written_out((load(path) as ShaderInclude).code, seen))
	return "\n".join(out)
