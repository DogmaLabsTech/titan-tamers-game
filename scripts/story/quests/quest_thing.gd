class_name QuestThing
extends Node3D
## Something that stands in the world for a secret quest ("things" in a quest's file, data/story/quests/README.md): it is there
## while its "if" holds and gone when it does not (QuestLife). What every kind shares is here: where it stands, its button
## ("Look"), and what it does when a puzzle is solved. Each kind is a class of its own over this one (KINDS); a new kind of
## puzzle is a new class there, a new quest is only data.
##
## No puzzle here can lock a player in or be lost: nothing runs out, a mistake costs a moment, and what is done is kept in the
## save as it is done. Everything is reached on foot and done with the one button that talks to people, so a controller, keys
## and a finger all do.

## The kinds the data may name.
const KINDS: Array[String] = ["look", "nest", "prints", "pipes", "door", "lead", "order", "boat", "grid", "stones", "pick", "crates", "sneak", "mix"]
const MODELS: String = "res://assets/story/quests/%s.glb"
## Standing this near it (m) shows its button.
const REACH: float = 1.5
const LOOK: String = "Look"
## The plants a puzzle on the ground may ask to have out of its way ("clear"), by the first letters of their rows' names.
const PLANTS: Array[String] = ["Meadow", "Tuft", "Trillium", "Fern", "Flower", "Clover", "Daisy", "Mushroom", "Driftwood"]
const TALL_GRASS: Array[String] = ["Patch"]
## Where the view goes to look at it closely (look_close), from its middle: so far (m) along the way to the tamer, to the side
## and up; and how high what it looks at is. A thing's own "shot" goes before it.
const SHOT: Array[float] = [0.75, 1.9, 1.5, 0.12]

var id: String = ""
var data: Dictionary = {}
var quests: QuestLife
## Who stands there ("person": somebody of the book), or null.
var person: StoryFigure
## The plants taken out of its way: [their row, which one, where it stood].
var _cleared: Array[Array] = []


## The class of a kind (null: plain, as "look").
static func class_of(kind: String) -> GDScript:
	match kind:
		"nest":
			return QuestNest
		"prints":
			return QuestPrints
		"pipes":
			return QuestPipes
		"door":
			return QuestDoor
		"lead":
			return QuestLead
		"order":
			return QuestOrder
		"boat":
			return QuestBoat
		"grid":
			return QuestGrid
		"stones":
			return QuestStones
		"pick":
			return QuestPick
		"crates":
			return QuestCrates
		"sneak":
			return QuestSneak
		"mix":
			return QuestMix
	return null


static func make(thing_id: String, thing: Dictionary, of: QuestLife) -> QuestThing:
	var kind: GDScript = class_of(str(thing.get("kind", "")))
	var out: QuestThing = kind.new() as QuestThing if kind != null else QuestThing.new()
	out.id = thing_id
	out.name = "Quest_" + thing_id.replace("-", "_")
	out.data = thing
	out.quests = of
	return out


## Mistakes in the data of a thing of its kind ([] when there are none).
static func problems_of(thing_id: String, thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	var kind: GDScript = class_of(str(thing.get("kind", "")))
	if kind != null:
		out.assign(kind.call(&"problems", thing_id, thing))
	for path: String in files_of(thing):
		if not ResourceLoader.exists(path):
			out.append("the thing '%s' is made of a file that is not there: %s" % [thing_id, path])
	if thing.has("room") and not QuestRoom.ROOMS.has(str(thing["room"])):
		out.append("the thing '%s' stands in a room this version does not know: %s" % [thing_id, thing["room"]])
	return out


## The files a thing is made of (StoryAhead reads them before the town shows).
static func files_of(thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	if thing.has("model"):
		out.append(MODELS % str(thing["model"]))
	for part: Dictionary in thing.get("models", []):
		out.append(MODELS % str(part["model"]))
	var kind: GDScript = class_of(str(thing.get("kind", "")))
	if kind != null:
		for path: String in kind.call(&"files", thing):
			if not out.has(path):
				out.append(path)
	return out


## Every event thing `thing` can lead to.
static func events_in(thing: Dictionary) -> Array[String]:
	var out: Array[String] = []
	if thing.has("then"):
		out.append(str(thing["then"]))
	for look: Dictionary in thing.get("looks", []):
		out.append(str(look.get("then", "")))
	for key: String in ["scared", "wrong", "met_then", "reset_then"]:
		if thing.has(key):
			out.append(str(thing[key]))
	for key: String in ["flock", "ones"]:
		for one: Dictionary in thing.get(key, []):
			for what: String in ["then", "wrong", "tells"]:
				if one.has(what):
					out.append(str(one[what]))
	if thing.has("warm"):
		out.append(str(thing["warm"]["then"]))
	for leg: Dictionary in thing.get("legs", []):
		for trail: Dictionary in leg.get("trails", []):
			if trail.has("end"):
				out.append(str(trail["end"]))
	return out


## Where [x, z] of the data is in the world, on the ground there: Hearthfield's numbers are the world's, another place's are
## from its middle (as people's are).
static func spot(area: String, at: Variant) -> Vector3:
	var here := Vector2(float(at[0]), float(at[1]))
	if area == GamePlaces.HEARTHFIELD:
		return Vector3(here.x, WildLayout.floor_height(here.x, here.y), here.y)
	return PlaceMaps.world(area, here)


func here(at: Variant) -> Vector3:
	if data.has("room"):
		return QuestRoom.origin(str(data["room"])) + Vector3(float(at[0]), 0.0, float(at[1]))
	return spot(str(data["area"]), at)


## Puts it in the world, standing at its "at" and turned by its "face" (degrees). A kind builds the rest in build().
func stand() -> void:
	global_position = here(data["at"])
	rotation.y = deg_to_rad(float(data.get("face", 0.0)))
	build()


## "clear": [x, z, x, z] is a patch where no flower or tuft grows while it is here, so what lies on the ground is seen whole;
## "mow" is one without tall grass.
func clear_ground(world: Node) -> void:
	_take_out(world, data.get("clear", []), PLANTS)
	_take_out(world, data.get("mow", []), TALL_GRASS)


func _take_out(world: Node, corners: Array, rows: Array[String]) -> void:
	if corners.is_empty():
		return
	var from: Vector3 = here([corners[0], corners[1]])
	var to: Vector3 = here([corners[2], corners[3]])
	var patch := Rect2(from.x, from.z, to.x - from.x, to.z - from.z).abs()
	for node: Node in world.find_children("*", "MultiMeshInstance3D", true, false):
		var row := node as MultiMeshInstance3D
		if row.multimesh == null or not rows.any(func(plant: String) -> bool: return str(row.name).begins_with(plant)):
			continue
		for i: int in row.multimesh.instance_count:
			var stood: Transform3D = row.multimesh.get_instance_transform(i)
			var at: Vector3 = row.global_transform * stood.origin
			if patch.has_point(Vector2(at.x, at.z)):
				_cleared.append([row, i, stood])
				row.multimesh.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ZERO), stood.origin))


## And they grow again when it goes.
func _exit_tree() -> void:
	for plant: Array in _cleared:
		if is_instance_valid(plant[0]):
			(plant[0] as MultiMeshInstance3D).multimesh.set_instance_transform(int(plant[1]), plant[2])
	_cleared.clear()


func build() -> void:
	if data.has("model"):
		add_child(model_of(str(data["model"])))
	for part: Dictionary in data.get("models", []):
		var one: Node3D = model_of(str(part["model"]))
		add_child(one)
		one.position = Vector3(float(part["at"][0]), float(part.get("up", 0.0)), float(part["at"][1]))
		one.rotation.y = deg_to_rad(float(part.get("face", 0.0)))
		one.scale = Vector3.ONE * float(part.get("size", 1.0))
	if data.has("person"):
		var who: String = str(data["person"])
		person = quests.story.make_figure(who, quests.story.book.who(who))
		person.rotation.y = PI  # A figure's front is -z, a thing's +z.
		add_child(person)
	if data.has("titan"):
		var titan: TitanFigure = titan_of(str(data["titan"]), float(data.get("tall", 0.8)))
		add_child(titan)
		if data.get("asleep", false) and titan.model != null:
			titan.model.fall_asleep()
	if data.has("says"):
		var words := Label3D.new()
		words.name = "Says"
		words.text = str(data["says"])
		words.font_size = 72
		words.outline_size = 20
		words.pixel_size = 0.0028
		words.modulate = GameTheme.SUN
		words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		words.position.y = float(data.get("tall", 0.8)) + 0.4
		add_child(words)
	if data.has("round"):
		add_child(post(float(data["round"]), float(data.get("tall", 1.6))))


## A titan standing as part of a thing.
func titan_of(species: String, tall: float) -> TitanFigure:
	var out: TitanFigure = TitanFigure.make(GameTitans.of(self).get_titan(species), tall)
	out.face_camera()
	out.stand_on_ground(false)
	return out


## The part "Glow" of `model`, given a look of its own that set_glow lights.
static func glowing(model: Node3D, colour: Color) -> StandardMaterial3D:
	var look := StandardMaterial3D.new()
	look.albedo_color = colour
	look.roughness = 0.45
	look.emission_enabled = true
	look.emission = colour
	var glow: MeshInstance3D = model.find_child("Glow", true, false) as MeshInstance3D
	if glow != null:
		glow.set_surface_override_material(0, look)
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	set_glow(look, colour, 0.0)
	return look


## `lit` from 0 (off) to 1.
static func set_glow(look: StandardMaterial3D, colour: Color, lit: float) -> void:
	look.albedo_color = colour.darkened(0.35).lerp(colour, lit)
	look.emission = colour
	look.emission_energy_multiplier = 0.08 + 1.5 * lit


## A straight line of light between two spots of a thing.
static func line_of_light(from: Vector3, to: Vector3, colour: Color, thick: float = 0.05) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	var rod := CylinderMesh.new()
	rod.top_radius = thick
	rod.bottom_radius = thick
	rod.height = maxf(0.01, from.distance_to(to))
	rod.radial_segments = 8
	rod.rings = 1
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.albedo_color = colour.lerp(Color.WHITE, 0.35)
	rod.material = look
	out.mesh = rod
	out.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	out.position = (from + to) / 2.0
	var way: Vector3 = (to - from).normalized()
	if not way.is_zero_approx() and absf(way.dot(Vector3.UP)) < 0.999:
		out.basis = Basis(Quaternion(Vector3.UP, way))
	return out


static func model_of(model: String) -> Node3D:
	var out: Node3D = (load(MODELS % model) as PackedScene).instantiate() as Node3D
	out.name = model.to_pascal_case()
	return out


## A round body that stops the tamer.
static func post(radius: float, tall: float, at: Vector3 = Vector3.ZERO) -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = "Body"
	var shape := CollisionShape3D.new()
	var cylinder := CylinderShape3D.new()
	cylinder.radius = radius
	cylinder.height = tall
	shape.shape = cylinder
	shape.position = at + Vector3(0.0, tall / 2.0, 0.0)
	body.add_child(shape)
	return body


## This one is only there to be got ready, hidden (QuestLife): whatever it brings later comes now.
func get_ready() -> void:
	pass


## Is every one of `conditions` so for this player now?
func meets(conditions: Variant) -> bool:
	return StoryBook.meets(conditions, quests.story.has)


## The first of its "looks" that holds now ({}: nothing to say).
func look_now() -> Dictionary:
	for look: Dictionary in data.get("looks", []):
		if meets(look.get("if", [])):
			return look
	return {}


## How far (m) the feet are from what its button is for.
func gap(feet: Vector2) -> float:
	return feet.distance_to(Vector2(global_position.x, global_position.z))


## The words on its button for feet there ("": no button).
func prompt(feet: Vector2) -> String:
	if gap(feet) > float(data.get("reach", REACH)):
		return ""
	var look: Dictionary = look_now()
	return str(look.get("prompt", LOOK)) if not look.is_empty() else ""


## The button was pressed.
func use(_feet: Vector2) -> void:
	var look: Dictionary = look_now()
	if not look.is_empty():
		quests.tell_event(str(look["then"]), self)


## Every physics step while the tamer is in its place. `free`: nothing else has the tamer.
func step(_delta: float, _feet: Vector2, _free: bool) -> void:
	pass


## Wild titans leave the tamer alone this near it (m): nobody is jumped in the middle of a puzzle. 0: they do not care.
func calm() -> float:
	return float(data.get("calm", 0.0))


## The feet are where that matters.
func wants_calm(feet: Vector2) -> bool:
	return calm() > 0.0 and gap(feet) < calm()


## The room it stands in, by BuildingDoors' name ("": outdoors).
func room() -> String:
	return QuestRoom.name_of(str(data["room"])) if data.has("room") else ""


## The view glides close to it, from the side with room for it, with the tamer in the picture too (an event's "look"). Awaitable.
func look_close() -> void:
	var shot: Array = data.get("shot", SHOT)
	var middle: Vector3 = global_position + Vector3(0.0, float(shot[3]), 0.0)
	var way: Vector3 = (quests.story.tamer.global_position - global_position) * Vector3(1.0, 0.0, 1.0)
	way = way.normalized()
	var aside: Vector3 = way.cross(Vector3.UP)
	var from: Vector3 = Vector3.ZERO
	for side: float in [1.0, -1.0]:
		from = global_position + way * float(shot[0]) + aside * float(shot[1]) * side + Vector3(0.0, float(shot[2]), 0.0)
		if quests.sees(from, middle):
			break
	await quests.begin_shot(from, middle)


## Its part of a story event ("show": "quest:<id>"). Awaitable.
func play_show() -> void:
	pass


## The player's flags changed.
func flags_changed() -> void:
	pass


## Its puzzle is there to be done now.
func playing() -> bool:
	return false


func is_solved() -> bool:
	return data.has("sets") and meets([data["sets"]])


## Its puzzle is solved: its "sets" flag is kept, and its "then" event comes.
func solved() -> void:
	if is_solved():
		return
	quests.keep_flag(str(data.get("sets", "")))
	if data.has("then"):
		quests.tell_event(str(data["then"]), self)
