class_name TeamStudio
extends Node
## Takes the small pictures of titans for the Team page's cards: each titan's own 3D model, head and shoulders, in
## the page's light, awake or asleep. The model files are read in the background; setting one up or taking its picture
## is done one a frame. A picture is kept while the game runs (two for each kind at most, some 0.4 MB each at most).
## TeamFace asks for them; what no card waits for any more is dropped. TeamStage has its big models read here too, and
## makes its see-through view with view().

const PIXELS: int = 192
## Cards that wait for their picture are in this group.
const WAITING: StringName = &"team_faces_waiting"
## Stages that want a model read are in this one.
const STAGES: StringName = &"team_stages_waiting"
## A picture is ready so many frames after its titan was set up.
const FRAMES: int = 2
## With nothing left to read, take or keep for a stage it stays this many frames more.
const LINGER: int = 30
## So many models are read at the same time.
const AT_ONCE: int = 3
const TRIES: int = 2
## Turned a little to the side (radians): a face reads better than from straight ahead.
const TURN: float = -0.38
## Head and shoulders is a good cut for most. For these: how much of that is seen (under 1: nearer), and how far the
## middle goes up (a share of the picture).
const FRAMING: Dictionary[String, Vector2] = {
	"driplet": Vector2(1.0, -0.16), "splashfin": Vector2(0.76, 0.05), "gnashor": Vector2(0.78, 0.04), "drageen": Vector2(0.74, 0.05),
	"darklord": Vector2(0.82, 0.02), "hackeen": Vector2(0.86, 0.0), "diamondhead": Vector2(0.82, 0.0), "gustling": Vector2(0.88, 0.0),
	"coalcub": Vector2(1.08, 0.0), "magmite": Vector2(0.95, 0.12), "pebblump": Vector2(1.08, 0.0), "sizzlet": Vector2(0.97, 0.06),
	"galeshark": Vector2(0.7, 0.0),
}

## Each type's place shines on who stands in it: [the sky's rim, what the ground throws up, the shade, the sun (its
## strength in it), the shadow on that ground, how strong the rim is].
const LIGHT: Dictionary[String, Array] = {
	"fire": [Color(1.0, 0.66, 0.50), Color(1.0, 0.48, 0.24), Color(1.0, 0.86, 0.84), Color(1.0, 0.94, 0.86), Color(0.27, 0.10, 0.12), 1.0],
	"water": [Color(0.66, 0.88, 1.0), Color(1.0, 0.88, 0.62), Color(0.86, 0.94, 1.0), Color(1.0, 0.98, 0.93), Color(0.30, 0.20, 0.17), 1.0],
	"nature": [Color(0.82, 0.96, 1.0), Color(0.52, 0.84, 0.30), Color(0.88, 0.98, 0.88), Color(1.0, 0.98, 0.90), Color(0.05, 0.16, 0.07), 1.0],
	"storm": [Color(1.0, 0.86, 0.58), Color(1.0, 0.76, 0.32), Color(0.70, 0.66, 0.92), Color(0.78, 0.72, 0.72), Color(0.15, 0.08, 0.08), 1.7],
	"cosmic": [Color(0.84, 0.86, 1.0), Color(0.62, 0.44, 1.0), Color(0.60, 0.54, 0.98), Color(0.60, 0.58, 0.88), Color(0.08, 0.03, 0.19), 2.3],
}
## The air of a type's place, what its ground does to who stands on it, and the haze over it (cut.gdshader: air, ground,
## haze). Wings, glass and
## eyes have materials of their own, which the lights above do not colour enough.
const AIR: Dictionary[String, Array] = {
	"fire": [Vector3(1.0, 0.97, 0.95), Vector3(0.97, 0.88, 0.84), Color.TRANSPARENT], "water": [Vector3.ONE, Vector3(0.98, 0.95, 0.90), Color.TRANSPARENT],
	"nature": [Vector3(0.99, 1.0, 0.98), Vector3(0.88, 0.95, 0.82), Color.TRANSPARENT], "storm": [Vector3(0.93, 0.89, 0.93), Vector3(0.92, 0.84, 0.72), Color(0.62, 0.52, 0.52, 0.08)],
	"cosmic": [Vector3(0.84, 0.76, 0.95), Vector3(0.82, 0.74, 0.90), Color(0.46, 0.34, 0.72, 0.22)],
}
## The light behind who stands there: from where (x: 1 right, -1 left; y: -1 up) and its colour (a: how strong).
const RIM: Dictionary[String, Array] = {
	"fire": [Vector2(-0.7, -0.7), Color(1.0, 0.72, 0.42, 0.45)], "water": [Vector2(-0.6, -0.8), Color(1.0, 0.97, 0.85, 0.40)],
	"nature": [Vector2(0.6, -0.8), Color(0.92, 1.0, 0.72, 0.40)], "storm": [Vector2(0.8, -0.6), Color(1.0, 0.86, 0.48, 0.60)],
	"cosmic": [Vector2(0.65, -0.75), Color(0.80, 0.80, 1.0, 0.85)],
}
## Put behind an id for its sleeping picture.
const ASLEEP: String = "~"

static var _taken: Dictionary[String, Texture2D] = {}
## How often a picture did not come out (TRIES: given up).
static var _failed: Dictionary[String, int] = {}
static var _asked: Array[String] = []
static var _one: TeamStudio
## Our own copies of the titans' materials (the story writes its hour's light on the shared ones). Kept: the headless
## renderer logs an error when a figure that was never drawn goes together with its materials.
static var _looks: Dictionary[ShaderMaterial, ShaderMaterial] = {}
## Models to read, being read, and read (null: could not be): each as long as a card or a stage waits for it (_is_wanted).
static var _queue: Array[String] = []
static var _reading: Array[String] = []
## How many models were read (or taken from the cache) since the game began: for the tests.
static var reads: int = 0
static var _read: Dictionary[String, Resource] = {}

## The titans set up now: {key, view, since}.
var _sets: Array[Dictionary] = []
var _idle: int = 0


## `look_id`: GameTitans.Titan.look_id(), so a dark titan has pictures of its own.
static func key_of(look_id: String, asleep: bool) -> String:
	return look_id + ASLEEP if asleep else look_id


## The titan whose model the picture `key` is taken from.
static func id_of(key: String) -> String:
	return key.trim_suffix(ASLEEP).trim_suffix(GameTitans.DARK_MARK)


static func picture(key: String) -> Texture2D:
	return _taken.get(key)


## True when this titan's picture can be taken here: it has a model, and there is a screen (none in the tests).
static func can_take(key: String) -> bool:
	return DisplayServer.get_name() != "headless" and TitanModel.has_model(id_of(key)) and not has_failed(key)


static func has_failed(key: String) -> bool:
	return _failed.get(key, 0) >= TRIES


static func ask(near: Node, key: String) -> void:
	if not can_take(key) or _taken.has(key) or not near.is_inside_tree():
		return
	if is_instance_valid(_one) and _one._sets.any(func(one: Dictionary) -> bool: return one["key"] == key):
		return
	if not _asked.has(key):
		_asked.append(key)
	read(id_of(key))
	_open(near.get_tree())


## Has the model of titan `id` read in the background; has_read() says when it is there. first: before all others.
static func read(id: String, first: bool = false) -> void:
	if _read.has(id) or _reading.has(id):
		return
	if first:
		_queue.erase(id)
		_queue.push_front(id)
	elif not _queue.has(id):
		_queue.append(id)
	_open(Engine.get_main_loop() as SceneTree)


static func _start_reading(id: String) -> void:
	reads += 1
	var path: String = TitanModel.path_for(id)
	if ResourceLoader.has_cached(path):
		_read[id] = load(path)
	elif ResourceLoader.load_threaded_request(path) == OK:
		_reading.append(id)
	else:
		_read[id] = null


static func has_read(id: String) -> bool:
	return _read.has(id)


static func _open(tree: SceneTree) -> void:
	if is_instance_valid(_one) and not _one.is_queued_for_deletion():
		_one._idle = 0
		return
	_one = TeamStudio.new()
	_one.name = "TeamStudio"
	_one.process_mode = Node.PROCESS_MODE_ALWAYS
	tree.root.add_child.call_deferred(_one)


## A see-through view with the page's light: a warm sun from the upper left, the sky from behind, a soft fill, and the
## ground from below; shine() gives them a type's colours.
static func view(pixels: Vector2i) -> SubViewport:
	var v := SubViewport.new()
	v.name = "View"
	v.own_world_3d = true
	v.transparent_bg = true
	# The Mobile renderer's plain see-through views know four steps of see-through; these know them all.
	v.use_hdr_2d = linear()
	v.msaa_3d = Viewport.MSAA_4X
	v.gui_disable_input = true
	v.size = pixels
	for beam: Array in [["Sun", Vector3(-40.0, -36.0, 0.0), Color(1.0, 0.96, 0.90), 1.0], ["Edge", Vector3(-22.0, 150.0, 0.0), Color(0.82, 0.88, 1.0), 1.0],
			["Fill", Vector3(8.0, 20.0, 0.0), Color(1.0, 0.94, 0.86), 0.24], ["Bounce", Vector3(58.0, -14.0, 0.0), Color(1.0, 0.9, 0.7), 0.34]]:
		var l := DirectionalLight3D.new()
		l.name = beam[0]
		l.rotation_degrees = beam[1]
		l.light_color = beam[2]
		l.light_energy = beam[3]
		v.add_child(l)
	return v


static func shine(on: SubViewport, type: String) -> void:
	var colours: Array = LIGHT.get(type, LIGHT["nature"])
	(on.get_node("Edge") as DirectionalLight3D).light_color = colours[0]
	(on.get_node("Edge") as DirectionalLight3D).light_energy = colours[5]
	(on.get_node("Bounce") as DirectionalLight3D).light_color = colours[1]
	(on.get_node("Sun") as DirectionalLight3D).light_color = colours[3]


## True when the views are drawn in linear light (every renderer but Compatibility).
static func linear() -> bool:
	return RenderingServer.get_current_rendering_method() != "gl_compatibility"


## Puts the toon look on a titan, in the light of its type's place. still: for a picture: it does not blink, and its
## materials go with it.
static func dress(model: Node3D, species: GameTitans.Titan, still: bool) -> void:
	var shade: Color = LIGHT.get(species.type if species != null else "", LIGHT["nature"])[2]
	LookToon.apply(model)
	if species != null and species.dark:
		NightDust.put_on(model)
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		for s: int in mesh.get_surface_override_material_count():
			var shared := mesh.get_surface_override_material(s) as ShaderMaterial
			if shared == null:
				continue
			var own: ShaderMaterial = null if still else _looks.get(shared)
			if own == null:
				own = shared.duplicate() as ShaderMaterial
				own.set_shader_parameter(&"cast_share", 0.0)
				own.set_shader_parameter(&"shade_light", Vector3(shade.r, shade.g, shade.b))
				own.set_shader_parameter(&"back_light", Vector3.ZERO)
				if still:
					own.set_shader_parameter(&"blink", 0.0)
				else:
					_looks[shared] = own
			mesh.set_surface_override_material(s, own)


## The space a model takes, in `node`'s own frame (it need not be in the tree).
static func bounds(node: Node3D) -> AABB:
	var box := AABB()
	var first: bool = true
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		if mesh.mesh == null:
			continue
		var part: AABB = up_to(node, mesh) * mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
	return box


static func up_to(top: Node, from: Node) -> Transform3D:
	var way := Transform3D.IDENTITY
	var at: Node = from
	while at != top and at is Node3D:
		way = (at as Node3D).transform * way
		at = at.get_parent()
	return way


func _process(_delta: float) -> void:
	# Whose card is gone needs no picture.
	_asked.assign(_asked.filter(_is_waited_for))
	while _reading.size() < AT_ONCE and not _queue.is_empty():
		var next: String = _queue.pop_front()
		if _is_wanted(next):
			_start_reading(next)
	for id: String in _reading.duplicate():
		var path: String = TitanModel.path_for(id)
		if ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			_reading.erase(id)
			_read[id] = ResourceLoader.load_threaded_get(path)
	var busy: bool = false
	for one: Dictionary in _sets.duplicate():
		if Engine.get_frames_drawn() - int(one["since"]) >= FRAMES:
			_take(one)
			busy = true
			break
	for key: String in _asked:
		if not busy and _read.has(id_of(key)):
			_asked.erase(key)
			_set_up(key)
			break
	for id: String in _read.keys():
		if not _is_wanted(id):
			_read.erase(id)
	_idle = _idle + 1 if _asked.is_empty() and _sets.is_empty() and _reading.is_empty() and _queue.is_empty() and _read.is_empty() else 0
	if _idle > LINGER:
		queue_free()


## Does a card (awake or asleep) or a stage still need this model read?
func _is_wanted(id: String) -> bool:
	return _asked.any(func(key: String) -> bool: return id_of(key) == id) or get_tree().get_nodes_in_group(STAGES).any(func(n: Node) -> bool: return (n as TeamStage).wants(id))


func _is_waited_for(key: String) -> bool:
	return get_tree().get_nodes_in_group(WAITING).any(func(n: Node) -> bool: return (n as TeamFace).key() == key)


func _take(one: Dictionary) -> void:
	_sets.erase(one)
	var from: SubViewport = one["view"]
	var image: Image = from.get_texture().get_image()
	from.queue_free()
	if image == null or image.is_empty():
		_fail(one["key"])
		return
	image.generate_mipmaps()
	_taken[one["key"]] = ImageTexture.create_from_image(image)


func _fail(key: String) -> void:
	push_warning("TeamStudio: no picture of '%s'" % key)
	_failed[key] = _failed.get(key, 0) + 1
	if not has_failed(key) and not _asked.has(key):
		_asked.append(key)
		read(id_of(key))


## The model in its little studio.
func _set_up(key: String) -> void:
	if DisplayServer.get_name() == "headless":
		return
	var id: String = id_of(key)
	var model := TitanModel.new()
	if model.load_titan(id) != OK:
		model.free()
		_fail(key)
		return
	if key.ends_with(ASLEEP):
		TeamSleep.put(model, id)
	var species: GameTitans.Titan = GameTitans.of(self).get_titan(key.trim_suffix(ASLEEP))
	var type: String = species.type if species != null else ""
	dress(model, species, true)
	model.hold(TitanModel.IDLE, 0.0)
	var small: SubViewport = view(Vector2i(PIXELS, PIXELS))
	shine(small, type)
	add_child(small)
	var stand := Node3D.new()
	stand.rotation.y = TURN
	small.add_child(stand)
	stand.add_child(model)
	small.add_child(_camera(model, id))
	small.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_sets.append({"key": key, "view": small, "since": Engine.get_frames_drawn()})


## Head and shoulders for a titan with a head, all of it for a round one without.
func _camera(model: TitanModel, id: String) -> Camera3D:
	var box: AABB = bounds(model)
	var middle: Vector3 = box.get_center()
	var tall: float = maxf(box.size.y, maxf(box.size.x, box.size.z)) * 1.06
	var bones: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	var skeleton: Skeleton3D = bones.front() as Skeleton3D if not bones.is_empty() else null
	var head: int = skeleton.find_bone("head") if skeleton != null else -1
	if head >= 0:
		var neck: Vector3 = (up_to(model, skeleton) * skeleton.get_bone_global_rest(head)).origin
		tall = clampf(maxf(box.size.y * 0.80, (box.end.y - neck.y) * 2.0), box.size.y * 0.6, box.size.y * 1.12)
		middle = neck + Vector3(0.0, tall * 0.04, 0.0)
	if FRAMING.has(id):
		tall *= FRAMING[id].x
		middle.y += tall * FRAMING[id].y
	middle = middle.rotated(Vector3.UP, TURN)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = tall
	camera.near = 0.01
	var eye: Vector3 = middle + Vector3(0.0, 0.18, 1.0).normalized() * 8.0
	camera.transform = Transform3D(Basis.looking_at(middle - eye), eye)
	return camera
