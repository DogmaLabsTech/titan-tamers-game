class_name PortraitTaker
extends Node
## Takes the titans' pictures for MenuPortrait: one at a time, in a little studio of its own, the model loaded
## beside the game. Pictures somebody is looking for go first; those only prepared leave the world a few frames
## in between. It lives under the root while there is something to take, and goes when it is done.

## What is in the picture: head and shoulders, from head to feet, or head and shoulders with the eyes closed
## (worn out and asleep, or happy).
enum Cut { HEAD, WHOLE, ASLEEP, HAPPY }
const PIXELS: int = 240
## How far a titan's body turns from the camera (radians): a three-quarter view.
const TURN: float = 0.42
## How far above the picture's bottom a whole titan's feet stand (a share of it).
const FEET: float = 0.09
## Frames between two pictures while the world is playing.
const REST: int = 20
## Head and shoulders is a good cut for most. For these: how much of that is seen (under 1: nearer), and how far
## the middle goes up (a share of the picture).
const FRAMING: Dictionary[String, Vector2] = {
	"driplet": Vector2(1.0, -0.20), "splashfin": Vector2(0.72, 0.06), "gnashor": Vector2(0.74, 0.04),
	"drageen": Vector2(0.72, 0.06), "darklord": Vector2(0.80, 0.02), "hackeen": Vector2(0.84, 0.0),
	"diamondhead": Vector2(0.80, 0.0), "gustling": Vector2(0.86, 0.0), "coalcub": Vector2(1.08, 0.0),
	"magmite": Vector2(0.90, 0.17), "pebblump": Vector2(1.08, 0.0), "sizzlet": Vector2(0.92, 0.10),
	"galeshark": Vector2(0.65, 0.0),
}

static var _taken: Dictionary[String, Texture2D] = {}
static var _failed: Dictionary[String, bool] = {}
## What is still to take: [the titan's look_id (a dark one has pictures of its own), cut].
static var _asked: Array[Array] = []
static var _one: PortraitTaker
## Set by a test that wants a portrait to wait for its picture: without a screen none is ever taken.
static var takes_in_scripts: bool = false

var _view: SubViewport
var _at: Array = []
var _loading: bool = false
## How many frames the game had drawn when the studio was set up. (A minimised window draws none.)
var _since: int = 0
## The model is seen in its studio: from when its programs are made (the game does not stand still for them).
var _shown: bool = false
var _rest: int = 0


## The titan whose model it is.
static func _model_id(look_id: String) -> String:
	return look_id.trim_suffix(GameTitans.DARK_MARK)


static func _key(id: String, cut: Cut) -> String:
	return "%s/%d" % [id, cut]


## True when a picture of this titan can be taken here: it has a model, and there is a screen (not in the tests).
static func can_take(id: String, cut: Cut = Cut.HEAD) -> bool:
	if cut >= Cut.ASLEEP and not TitanLids.can_close(_model_id(id)):
		return false
	return (takes_in_scripts or DisplayServer.get_name() != "headless") and TitanModel.has_model(_model_id(id)) and not has_failed(id, cut)


static func picture(id: String, cut: Cut) -> Texture2D:
	return _taken.get(_key(id, cut))


static func has_failed(id: String, cut: Cut) -> bool:
	return _failed.has(_key(id, cut))


## Asks for a picture. first: somebody is looking at the empty place now.
static func ask(near: Node, id: String, cut: Cut, first: bool) -> void:
	if not can_take(id, cut) or _taken.has(_key(id, cut)) or not near.is_inside_tree():
		return
	var what: Array = [id, cut]
	if _asked.has(what):
		if not first:
			return
		_asked.erase(what)
	if first:
		_asked.push_front(what)
	else:
		_asked.push_back(what)
	if not is_instance_valid(_one):
		_one = PortraitTaker.new()
		_one.name = "PortraitTaker"
		_one.process_mode = Node.PROCESS_MODE_ALWAYS
		near.get_tree().root.add_child.call_deferred(_one)


## Waits, while the screen is dark, until the first picture of this run is taken, for `most` ms at most (a slow computer
## with all of Story Mode's programs still to make needs some seconds): the graphics card
## makes the program for the studio's finer edges only as it draws there, and the first steps through the town would
## stand still for it. The pictures after it cost nothing.
static func first_taken(tree: SceneTree, most: int = 8000) -> void:
	var end: int = Time.get_ticks_msec() + most
	while _taken.is_empty() and _failed.is_empty() and is_instance_valid(_one) and Time.get_ticks_msec() < end:
		await tree.process_frame


func _process(_delta: float) -> void:
	if _at.is_empty():
		if _rest > 0 and not get_tree().paused:
			_rest -= 1
			return
		if _asked.is_empty():
			queue_free()
			_one = null
			return
		_at = _asked.pop_front()
		if _taken.has(_key(_at[0], _at[1])):
			_at = []
			return
		_loading = ResourceLoader.load_threaded_request(TitanModel.path_for(_model_id(_at[0]))) == OK
		if not _loading:
			_fail()
		return
	if _loading:
		var how: ResourceLoader.ThreadLoadStatus = ResourceLoader.load_threaded_get_status(TitanModel.path_for(_model_id(_at[0])))
		if how == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		_loading = false
		if how != ResourceLoader.THREAD_LOAD_LOADED or not _set_up(_at[0], _at[1], ResourceLoader.load_threaded_get(TitanModel.path_for(_model_id(_at[0])))):
			_fail()
		return
	if not _shown or Engine.get_frames_drawn() - _since < 3:
		return
	var image: Image = _view.get_texture().get_image()
	if image == null or image.is_empty():
		_fail()
		return
	image.generate_mipmaps()
	_taken[_key(_at[0], _at[1])] = ImageTexture.create_from_image(image)
	_clear()


func _fail() -> void:
	push_warning("PortraitTaker: no picture of '%s'" % _at[0])
	_failed[_key(_at[0], _at[1])] = true
	_clear()


func _clear() -> void:
	_at = []
	_rest = REST
	if _view != null:
		_view.queue_free()
		_view = null


## The model in its own little studio. `_held`: keeps the loaded scene until the model has taken it.
func _set_up(look_id: String, cut: Cut, _held: Resource) -> bool:
	var id: String = _model_id(look_id)
	var model := TitanModel.new()
	if model.load_titan(id) != OK:
		model.free()
		return false
	LookToon.apply(model)
	if look_id != id:
		NightDust.put_on(model)
	# In full light: the hour in the town (DayCycle) is written on the looks it shares with the titans out there.
	TitanFigure.in_full_light(model)
	if cut >= Cut.ASLEEP and not TitanLids.close(model, cut == Cut.HAPPY):
		model.free()
		return false
	model.hold(TitanModel.IDLE, 0.0)
	_view = MenuIcon.make_view(PIXELS)
	MenuIcon.add_fill(_view)
	# A bright edge from behind on the left, so a dark titan stands out from its picture's dark colour.
	var edge := DirectionalLight3D.new()
	edge.name = "Edge"
	edge.rotation_degrees = Vector3(-24.0, -146.0, 0.0)
	edge.light_color = Color(1.0, 0.95, 0.85)
	edge.light_energy = 0.8
	_view.add_child(edge)
	add_child(_view)
	var stand := Node3D.new()
	stand.rotation.y = TURN
	_view.add_child(stand)
	stand.add_child(model)
	_aim(model, id, cut == Cut.WHOLE)
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_show_when_made(stand)
	return true


func _show_when_made(stand: Node3D) -> void:
	_shown = false
	stand.visible = false
	await DrawAhead.made(get_tree())
	stand.visible = true
	_since = Engine.get_frames_drawn()
	_shown = true


## Head and shoulders for a titan with a head; all of it for a round one without, or when `whole`.
func _aim(model: TitanModel, id: String, whole: bool) -> void:
	var box: AABB = ItemModel.bounds(model)
	var middle: Vector3 = box.get_center()
	var tall: float = maxf(box.size.y, maxf(box.size.x, box.size.z)) * 1.06
	var bones: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	var skeleton: Skeleton3D = bones.front() as Skeleton3D if not bones.is_empty() else null
	var head: int = skeleton.find_bone("head") if skeleton != null else -1
	if whole:
		tall = maxf(box.size.y * 1.16, Vector2(box.size.x, box.size.z).length() * 0.98)
		middle.y = box.position.y + tall * (0.5 - FEET)
	elif head >= 0:
		var to_model := Transform3D.IDENTITY
		var at: Node = skeleton
		while at != model and at is Node3D:
			to_model = (at as Node3D).transform * to_model
			at = at.get_parent()
		var neck: Vector3 = (to_model * skeleton.get_bone_global_rest(head)).origin
		tall = clampf(maxf(box.size.y * 0.80, (box.end.y - neck.y) * 2.0), box.size.y * 0.6, box.size.y * 1.12)
		middle = neck + Vector3(0.0, tall * 0.04, 0.0)
	if not whole and FRAMING.has(id):
		tall *= FRAMING[id].x
		middle.y += tall * FRAMING[id].y
	middle = middle.rotated(Vector3.UP, TURN)
	var camera := Camera3D.new()
	camera.projection = Camera3D.PROJECTION_ORTHOGONAL
	camera.size = tall
	camera.near = 0.01
	var eye: Vector3 = middle + Vector3(0.0, 0.20, 1.0).normalized() * 8.0
	camera.transform = Transform3D(Basis.looking_at(middle - eye), eye)
	_view.add_child(camera)
