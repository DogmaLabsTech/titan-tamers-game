class_name GymLife
extends Node
## The gym's two members and their gates: the leader is reached only by beating both members, one after
## the other.
## Added by StoryLife, which owns the talking and the fights. One gym room serves every town
## (assets/story/buildings/gym/, scripts/story/blender/build_gym.py), so here it is dressed for the
## gym of the place the tamer is in: its type's colours and mark, its two members (GameGyms.MEMBERS).
##
## The hall is one straight way from the door to the leader, with two gates across it. Before each
## stands a member: walking up to the one whose turn it is starts their fight ("!", their lines, the
## fight), beating them opens their gate (it swings, its fires light) and they step off the carpet to
## cheer. A lost or fled fight is tried again by walking up again, or with Talk. What is beaten is the
## story's flags, so it stays beaten; with the badge won every gate is open.
## Nothing here is saved but one flag a gym (HELLO), for the leader's welcome.

## The room in the scene.
const ROOM: String = "World/Rooms/Gym"
const BUILDING: String = "gym"
## A member notices a tamer who walks on this close to them (m); after a fight that was not won, again once the
## tamer has been this much further away.
const SPOT: float = 1.8
const SPOT_AGAIN: float = 0.7
## Walking on: a push of at least this much (0 to 1), and not one back to the door (its share that way).
const WALKS_ON: float = 0.1
const WALKS_BACK: float = 0.5
const EXCLAIM_TIME: float = 0.6
## While people talk here the camera leans this far south (m): the tamer stands over the talk box.
const TALK_LEAN: float = 2.2
## How long a gate takes to swing open (s), and how long its fires take to grow.
const SWING_TIME: float = 0.7
const FIRE_TIME: float = 0.5
const FIRE_SHADER: String = "res://assets/story/gym_fire.gdshader"
const GLOW_SHADER: String = "res://assets/story/gym_glow.gdshader"
## The light round a fire: how wide its glow and its spot on the floor are (m), and how strong. A fire
## flares up to FLARE times its size as it is lit.
const HALO: Vector2 = Vector2(1.5, 0.38)
const POOL: Vector2 = Vector2(2.6, 0.3)
const POOL_UP: float = 0.045
const FLARE: float = 1.6
## The ring round the mat to go to next: its shader (whose line runs at RING_EDGE of its half width),
## how high it lies, and the mats' sizes (build_gym.py, MAT_R, LEADER_MAT_R) and the leader's mat's
## place in the room.
const RING_SHADER: String = "res://assets/story/gym_ring.gdshader"
const RING_EDGE: float = 0.74
const RING_UP: float = 0.055
const MAT_RADIUS: float = 1.4
const LEADER_MAT: float = -3.3
const LEADER_MAT_RADIUS: float = 1.3
## Flames lean to the back wall (about the room's x, however each is turned): the camera looks down on
## them, and upright they are blobs.
const FLAME_LEAN: float = -0.75
## The bits of paper thrown when a gate opens.
const PAPER_COUNT: int = 36
const PAPER_TIME: float = 1.6
## People, titans and centrepieces in here are small on screen, so they are drawn less finely than up
## close, and their shadows less finely still: [themselves, their shadow] (GeometryInstance3D.lod_bias).
const PERSON_LOD: Array[float] = [0.45, 0.1]
const FAN_LOD: Array[float] = [0.25, 0.06]
const PIECE_LOD: Array[float] = [0.5, 0.15]
const TURNING_LOD: Array[float] = [1.5, 0.4]
## How high a beaten member hops for the tamer (m), and how long a hop takes.
const HOP: float = 0.22
const HOP_TIME: float = 0.32
const CHEER_TIME: float = 1.8
const NEXT_WAVE: float = 3.0
## For the welcome the camera leans north, to the leader (m), who waves this long (s).
const WELCOME_LEAN: float = -3.4
const WELCOME_WAVE: float = 5.0
## How the leaves stand (their turn about up, degrees), open and shut (build_gym.py, gate_leaves).
const OPEN_TURN: Dictionary[String, float] = {"Left": 177.0, "Right": 3.0}
const SHUT_TURN: Dictionary[String, float] = {"Left": 0.0, "Right": 180.0}
## A shut gate's wall: across the way between the posts.
const SHUT_SIZE: Vector3 = Vector3(2.8, 2.0, 0.2)
## Set once the leader has said how their gym works.
const HELLO: String = "hello_gym_"
const GATE_SOUND: String = "res://assets/story/audio/gate-open.ogg"
const GATE_VOLUME_DB: float = -8.0
## The room's materials that take the gym's colours, by LOOKS' names, and its meshes that shade nothing.
const TINTED: Dictionary[String, String] = {"Type": "type", "Accent": "accent", "Third": "third", "Room": "floor"}
const WALLS: Array[String] = ["Room", "Trim", "Cloth"]
## Per type: the mats' and cloths' colour ("type"), the trim's ("accent"), the columns', the banner's
## and the throne's ("third"), a wash over the floor and walls ("floor"), its mark's mesh, its fires'
## (heart, flame, edge) and its centrepiece's mesh in PIECES.
const LOOKS: Dictionary[String, Dictionary] = {
	"nature": {"type": Color("5f8a3e"), "accent": Color("2b3566"), "third": Color("96232f"), "floor": Color("ffffff"), "emblem": "EmblemNature",
			"fire": [Color("fff3b8"), Color("ffb02e"), Color("f2641e")], "piece": "Nature"},
	"water": {"type": Color("2f98a8"), "accent": Color("23507f"), "third": Color("b9dbe0"), "floor": Color("c4ecec"), "emblem": "EmblemWater",
			"fire": [Color("effdff"), Color("63cdf0"), Color("2f86d6")], "piece": "Water"},
	"fire": {"type": Color("8a2f2c"), "accent": Color("40303a"), "third": Color("d98a34"), "floor": Color("f8dcc8"), "emblem": "EmblemFire",
			"fire": [Color("fff0a0"), Color("ff8a1c"), Color("e03a14")], "piece": "Fire"},
	"storm": {"type": Color("5a6593"), "accent": Color("2f3350"), "third": Color("eabf2c"), "floor": Color("c6cde8"), "emblem": "EmblemStorm",
			"fire": [Color("ffffff"), Color("ffe14a"), Color("f2a51e")], "piece": "Storm"},
	"cosmic": {"type": Color("7a62c0"), "accent": Color("332a66"), "third": Color("2c3370"), "floor": Color("c9bdf0"), "emblem": "EmblemCosmic",
			"fire": [Color("fff0ff"), Color("d592ff"), Color("6f52d6")], "piece": "Cosmic"},
}
## The gyms' centrepieces (build_gym.py, gym_props.py): one stands on each plinth, larger beside the
## leader. The part of it named with "Turns" goes round: about its own axis, this fast (a second).
const PIECES: String = "res://assets/story/buildings/gym/props.glb"
const PIECE_TURN: Dictionary[String, Vector3] = {"Storm": Vector3(0.0, 0.0, -1.3), "Cosmic": Vector3(0.0, 0.5, 0.0)}
const PIECE_SIZE: Array[float] = [1.0, 1.0, 1.25, 1.25]
## Where the plinths stand in the room (build_gym.py, CORNERS; the first two by the door), and their top.
const CORNERS: Array[Vector2] = [Vector2(-3.7, 5.0), Vector2(3.7, 5.0), Vector2(-3.65, -4.0), Vector2(3.65, -4.0)]
const PLINTH_TOP: float = 0.36
## The fire gym's centrepiece burns: how high over its foot, and how large.
const HEARTH: Vector2 = Vector2(0.2, 1.15)
## The members' titans look on from the benches (build_gym.py, BENCHES): for each member, where their
## first sits (across from where the member steps aside) and their second (beside it), if they have one;
## and how large a titan is at most (high, wide; m).
const FAN_SPOTS: Array[Array] = [[Vector3(3.95, 0.4, 3.2), Vector3(-3.95, 0.4, 3.65)], [Vector3(-3.95, 0.4, -0.05), Vector3(3.95, 0.4, 0.4)]]
## Never seated: from above one is only a dark tangle of shards, the other a hollow whirl.
const NOT_SEATED: Array[String] = ["cristallord", "galeforce"]
## Who has come to watch in a seat none of the team takes, per type (their own may be any): titans whose
## faces show from above, and nobody the story still has to show (a villain, or Diamondknite, who comes
## down from the stars at its end).
const GUESTS: Dictionary[String, Array] = {"nature": ["rockcor"], "storm": ["cinderpup"], "cosmic": ["bubbo", "frostnip"]}
const FAN_SIZE: Vector2 = Vector2(0.85, 0.68)
const FAN_TURN: float = 40.0
## This near the gym's door (m) its fights are got ready (_look_ahead).
const READ_FROM: float = 14.0

var story: StoryLife
var room: Node3D
## The gym the room is dressed for now (a GameGyms id).
var gym: String = ""
## How many gates stand open (or are swinging open).
var open_gates: int = 0
## Member id -> true while they wait for the tamer to step back after a fight not won.
var _resting: Dictionary[String, bool] = {}
var _inside: bool = false
## How long beaten members go on showing the camera their joy, before they watch the tamer again (s).
var _glad: float = 0.0
## How far the camera leans while the leader says hello (0: as it does by itself).
var _lean: float = 0.0
var _shut: Array[CollisionShape3D] = []
## Where members stand (_spot), looked up once.
var _spots: Dictionary[String, Vector3] = {}
var _materials: Dictionary[String, StandardMaterial3D] = {}
var _tweens: Array[Tween] = []
## Each fire's light (its glow and its spot on the floor), which grow with it.
var _lights: Dictionary[Node3D, Array] = {}
var _fire: ShaderMaterial
var _halo: ShaderMaterial
var _pool: ShaderMaterial
var _paper: CPUParticles3D
var _ring: MeshInstance3D
var _props: Array[Node3D] = []
var _turning: Array[Node3D] = []
var _fans: Array[Node3D] = []
## The gym whose titans sit on the benches: seated as the tamer first comes in.
var _fans_of: String = ""
var _sound: AudioStreamPlayer3D
## Reads what the fights in here need beside the game.
var ahead: GymAhead


## Adds it to `life`, or nothing (null) when the scene has no gym room with gates.
static func attach(life: StoryLife) -> GymLife:
	var gym_room: Node3D = life.screen.get_node_or_null(ROOM) as Node3D
	if gym_room == null or gym_room.find_child("Gate1Left", true, false) == null:
		push_error("GymLife: the scene has no gym room with gates")
		return null
	var out := GymLife.new()
	out.name = "GymLife"
	out.story = life
	out.room = gym_room
	life.add_child(out)
	return out


func _ready() -> void:
	ahead = GymAhead.new()
	add_child(ahead)
	var body := StaticBody3D.new()
	body.name = "Gates"
	room.add_child(body)
	for i: int in gate_count():
		var shape := CollisionShape3D.new()
		shape.name = "Gate%d" % (i + 1)
		var box := BoxShape3D.new()
		box.size = SHUT_SIZE
		shape.shape = box
		shape.position = Vector3(0.0, SHUT_SIZE.y / 2.0, gate_z(i))
		body.add_child(shape)
		_shut.append(shape)
	_sound = AudioStreamPlayer3D.new()
	_sound.name = "GateSound"
	_sound.stream = load(GATE_SOUND) as AudioStream
	_sound.volume_db = GATE_VOLUME_DB
	_sound.bus = GameAudio.SFX_BUS
	room.add_child(_sound)
	_make_fires()
	_ring = _light(2.0, _shine(RING_SHADER, 0.0), Vector3.ZERO)
	_ring.name = "NextRing"
	_ring.rotation.x = -PI / 2.0
	_paper = _make_paper()
	room.add_child(_paper)
	# Lit from outside through the open roof: the walls would lay half the hall in shade.
	# So would the marks and cloths on them, as thin scratches on the floor.
	for wall: String in WALLS + LOOKS.values().map(func(look: Dictionary) -> String: return look["emblem"]):
		_no_shadow(room.find_child(wall, true, false) as MeshInstance3D)
	# The colours are this visit's own: the room's materials are changed on copies.
	for found: Node in room.get_node("Model").find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		for s: int in mesh.mesh.get_surface_count():
			var material: StandardMaterial3D = mesh.mesh.surface_get_material(s) as StandardMaterial3D
			if material == null or not material.resource_name in TINTED:
				continue
			if not _materials.has(material.resource_name):
				_materials[material.resource_name] = material.duplicate() as StandardMaterial3D
			mesh.set_surface_override_material(s, _materials[material.resource_name])


## Every fire burns with one shader, and has a glow behind it and a spot of light on the floor.
func _make_fires() -> void:
	_fire = _shine(FIRE_SHADER, 0.0)
	_halo = _shine(GLOW_SHADER, HALO.y)
	_halo.set_shader_parameter(&"faces_camera", true)
	_pool = _shine(GLOW_SHADER, POOL.y)
	for found: Node in room.get_node("Model").find_children("Flame*", "MeshInstance3D", true, false):
		var fire := found as MeshInstance3D
		_no_shadow(fire)
		fire.basis = Basis(Vector3.RIGHT, FLAME_LEAN) * fire.basis
		fire.set_surface_override_material(0, _fire)
		var at: Vector3 = room.to_local(fire.global_position)
		_lights[fire] = [_light(HALO.x, _halo, at + Vector3.UP * 0.25), _light(POOL.x, _pool, Vector3(at.x, POOL_UP, at.z))]
		(_lights[fire][1] as Node3D).rotation.x = -PI / 2.0


## `mesh` shades nothing: not itself, nor the copy RoomLife gave it for its shadow.
func _no_shadow(mesh: MeshInstance3D) -> void:
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var copy: Node = mesh.get_node_or_null(NodePath(BuildingList.SHADOW_NODE))
	if copy != null:
		copy.free()


## A person's shadow comes from a copy of their body that draws only it, at a low level of detail (as
## the tamer's: Tamer.SHADOW_LOD_BIAS). In full, three people's shadows cost more than the hall itself.
func _cheap_shadow(person: Node, lod: Array[float]) -> void:
	for found: Node in person.find_children("*", "MeshInstance3D", true, false):
		var body := found as MeshInstance3D
		if body.skin == null or body.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_ON:
			continue
		var shadow := body.duplicate() as MeshInstance3D
		shadow.name = String(body.name) + "_shadow"
		shadow.material_overlay = null
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		shadow.lod_bias = lod[1]
		body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		body.lod_bias = lod[0]
		body.add_sibling(shadow)


func _shine(shader: String, strength: float) -> ShaderMaterial:
	var out := ShaderMaterial.new()
	out.shader = load(shader) as Shader
	if strength > 0.0:
		out.set_shader_parameter(&"strength", strength)
	return out


func _light(size: float, material: ShaderMaterial, at: Vector3) -> MeshInstance3D:
	var out := MeshInstance3D.new()
	var square := QuadMesh.new()
	square.size = Vector2(size, size)
	out.mesh = square
	out.material_override = material
	out.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	out.position = at
	room.add_child(out)
	return out


## The bits of paper that fly up from a gate as it opens (one burst; moved to the gate that needs it).
func _make_paper() -> CPUParticles3D:
	var out := CPUParticles3D.new()
	out.name = "Paper"
	out.emitting = false
	out.one_shot = true
	out.amount = PAPER_COUNT
	out.lifetime = PAPER_TIME
	out.explosiveness = 0.95
	out.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	out.emission_box_extents = Vector3(1.2, 0.1, 0.1)
	out.direction = Vector3.UP
	out.spread = 40.0
	out.initial_velocity_min = 2.2
	out.initial_velocity_max = 4.0
	out.gravity = Vector3(0.0, -5.0, 0.0)
	out.angular_velocity_min = -400.0
	out.angular_velocity_max = 400.0
	out.angle_max = 360.0
	out.scale_amount_min = 0.7
	out.scale_amount_max = 1.2
	var bit := QuadMesh.new()
	bit.size = Vector2(0.12, 0.08)
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	paint.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	bit.material = paint
	out.mesh = bit
	out.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return out


## How many gates the hall has (the room's Gate1Left, Gate2Left, ...).
func gate_count() -> int:
	var n: int = 0
	while room.find_child("Gate%dLeft" % (n + 1), true, false) != null:
		n += 1
	return n


## Where gate `i` (0 the first) crosses the hall: z in the room.
func gate_z(i: int) -> float:
	return room.to_local((room.find_child("Gate%dLeft" % (i + 1), true, false) as Node3D).global_position).z


## Dresses the room for the gym of place `place`: colours, mark, members and gates as this player left
## them. StoryLife calls it as Story Mode opens and after every trip.
func dress(place: String) -> void:
	gym = GamePlaces.gym_of(place)
	var look: Dictionary = LOOKS.get(str(GameGyms.of(gym).get("type", "")), LOOKS["nature"])
	for name_: String in _materials:
		_materials[name_].albedo_color = look[TINTED[name_]]
	var fire: Array = look["fire"]
	_fire.set_shader_parameter(&"heart", fire[0])
	_fire.set_shader_parameter(&"flame", fire[1])
	_fire.set_shader_parameter(&"edge", fire[2])
	for shine: ShaderMaterial in [_halo, _pool]:
		shine.set_shader_parameter(&"colour", fire[1])
	var ramp := Gradient.new()
	ramp.interpolation_mode = Gradient.GRADIENT_INTERPOLATE_CONSTANT
	ramp.offsets = PackedFloat32Array([0.0, 0.25, 0.5, 0.75])
	ramp.colors = PackedColorArray([(look["type"] as Color).lightened(0.3), Color("f2c53d"), Color("fff6dc"), fire[1]])
	_paper.color_initial_ramp = ramp
	_set_props(str(look["piece"]))
	var shell: RoomShell = room.get_parent().get_node_or_null("RoomShell") as RoomShell
	if shell != null:
		shell.wear(look)
	for type: String in LOOKS:
		var emblem: Node3D = room.find_child(str(LOOKS[type]["emblem"]), true, false) as Node3D
		if emblem != null:
			emblem.visible = LOOKS[type] == look
	# Out of the room and into it at their own spots in the same step: StoryPlace looks right after
	# whether the tamer's saved spot in here is free.
	for id: String in story.figures.keys():
		if str(story.book.who(id).get("where", "")) == GameGyms.IN_GYM:
			var before: StoryFigure = story.figures[id]
			before.get_parent().remove_child(before)
			before.queue_free()
			story.figures.erase(id)
	var members: Array = GameGyms.members_of(gym)
	for i: int in members.size():
		var id: String = members[i]["id"]
		var figure: StoryFigure = story.make_figure(id, story.book.who(id))
		GymOutfit.wear(figure.model, Color.html(str(members[i]["tint"])), Color.html(str(members[i]["bottom"])))
		figure.position = room.to_local(_spot("Aside" if i < passed() else "Member", i))
		room.add_child(figure)
		story.figures[id] = figure
		_cheap_shadow(figure, PERSON_LOD)
	if leader() != null:
		_cheap_shadow(leader(), PERSON_LOD)
	_wake(_inside)
	settle()


## Puts everything where it belongs at once: beaten members beside the carpet with their gates open,
## the others on their mats before shut gates.
func settle() -> void:
	for tween: Tween in _tweens:
		tween.kill()
	_tweens.clear()
	_resting.clear()
	_glad = 0.0
	open_gates = passed()
	_ring_next()
	for i: int in gate_count():
		var opened: bool = i < open_gates
		_shut[i].disabled = opened
		_pose_gate(i, 1.0 if opened else 0.0)
		_pose_fires(i, 1.0 if opened else 0.0)
		var figure: StoryFigure = figure_of(i)
		if figure != null:
			figure.global_position = _spot("Aside" if opened else "Member", i)
			figure.face(_look_from(i, opened))


## The ring lies round the mat to go to next: the member's whose turn it is, then the leader's; none
## once the badge is won.
func _ring_next() -> void:
	var done := room.find_child("Done%d" % (open_gates + 1), true, false) as Node3D
	var mat: float = room.to_local(done.global_position).z if done != null else LEADER_MAT
	_ring.position = Vector3(0.0, RING_UP, mat)
	_ring.scale = Vector3.ONE * (MAT_RADIUS if done != null else LEADER_MAT_RADIUS) / RING_EDGE
	_ring.visible = not won()


## True once this gym's badge is won.
func won() -> bool:
	return story.life.party.badges.has(str(GameGyms.of(gym).get("badge", gym)))


## How many members the player is past.
func passed() -> int:
	return GameGyms.members_passed(gym, story.life.party.badges, story.life.party.flags)


## The id of the member to beat next ("" when the leader is next).
func next_member() -> String:
	return GameGyms.next_member(gym, story.life.party.badges, story.life.party.flags)


## Member `i`'s figure (0 the first), or null.
func figure_of(i: int) -> StoryFigure:
	var members: Array = GameGyms.members_of(gym)
	return story.figures.get(str(members[i]["id"])) if i < members.size() else null


## The leader's figure, or null.
func leader() -> Node3D:
	return story.rooms.keeper_of("Gym") if story.rooms != null else null


## The life in the leader (their mouth goes with their voice), or null.
func leader_life() -> PersonLife:
	return PersonLife.give(leader()) if leader() != null else null


## The goal line's words while the tamer is in the gym ("" once the badge is won: the story's own).
func goal() -> String:
	if not in_gym() or won():
		return ""
	var next: String = next_member()
	if next.is_empty():
		return "Now challenge %s!" % GameGyms.of(gym).get("leader", "")
	return ("First, beat %s" if passed() == 0 else "Next, beat %s") % story.book.name_of(next)


## True while the tamer is in the gym's room.
func in_gym() -> bool:
	return story.doors.trip == BuildingDoors.Trip.INSIDE and story.doors.building == BUILDING


## What the leader says to someone who has not beaten the members yet.
func first_the_members() -> Array[Dictionary]:
	return members_first(gym, passed())


## The same for the gym `of_gym` with `beaten` of its members beaten.
static func members_first(of_gym: String, beaten: int) -> Array[Dictionary]:
	var names: Array = GameGyms.members_of(of_gym).slice(beaten).map(func(m: Dictionary) -> String: return str(m["name"]))
	return [{"who": str(GameGyms.of(of_gym).get("leader", "")), "text": "First beat %s. Then it's my turn!" % " and ".join(names)}]


## What the leader of `of_gym` calls out on the first visit.
static func welcome_lines(of_gym: String) -> Array[Dictionary]:
	var names: Array = GameGyms.members_of(of_gym).map(func(m: Dictionary) -> String: return str(m["name"]))
	var leader: String = str(GameGyms.of(of_gym).get("leader", ""))
	return [{"who": leader, "text": "Welcome to my gym!"},
			{"who": leader, "text": "First beat %s, then %s. Then it's my turn!" % names}]


## Near the gym's door, or in it, its fights are got ready beside the game.
func _look_ahead() -> void:
	if ahead.gym == gym or not ReadAhead.wanted():
		return
	var near: bool = in_gym()
	if story.doors.trip == BuildingDoors.Trip.OUTSIDE:
		var door: int = story.doors.houses.buildings.find(BUILDING)
		near = door >= 0 and story.tamer.global_position.distance_to(story.doors.houses.door_of(door)[0]) < READ_FROM
	if near:
		ahead.get_ready((story.screen.get_node("PlaceTravel") as PlaceTravel).area, story.life.party)


func _physics_process(delta: float) -> void:
	_look_ahead()
	if _fans_of != gym and story.doors.is_inside() and story.doors.building == BUILDING:
		_set_fans()  # Behind the door's dark, not on every trip to a town.
	if not in_gym():
		if _inside:
			_inside = false
			_wake(false)
		return
	for part: Node3D in _turning:
		var turn: Vector3 = part.get_meta(&"turn")
		part.rotate_object_local(turn.normalized(), turn.length() * delta)
	if not _inside:
		_inside = true
		_wake(true)
		_come_in()
	story.screen.camera().room_lean = _lean if _lean != 0.0 else TALK_LEAN if story.box.is_open() else 0.0
	_watch_the_tamer(delta)
	_ring.visible = not won()
	if story.busy():
		return
	if open_gates < passed():
		_open_next()
	elif open_gates > passed():
		settle()  # The save was changed under it (a test, a new game): shut again.
	_spot_tamer()


## The tamer comes in: everything in its place, nobody past a shut gate (a spot saved in the room as
## it was before the gates, or stood there by a script), and on the first visit the leader calls out
## how it goes.
func _come_in() -> void:
	settle()
	if open_gates < gate_count():
		var at: Vector3 = room.to_local(story.tamer.global_position)
		if at.z < gate_z(open_gates) + BuildingDoors.TAMER_RADIUS:
			story.tamer.place_at(BuildingDoors.room_arrival(BUILDING), 0.0)
			story.screen.camera().snap()
	story.refresh_goal()
	story.show_goal()
	if passed() == 0 and not story.life.party.has_flag(HELLO + gym):
		story.queue_job(_welcome)


## The leader's welcome, once: who to beat, in which order.
func _welcome() -> void:
	if not in_gym() or passed() > 0 or story.life.party.has_flag(HELLO + gym):
		return
	_lean = WELCOME_LEAN
	GymCheer.play(leader(), GymCheer.Move.WAVE, WELCOME_WAVE)
	story.tamer.act(Tamer.WAVE)
	await story.tell_once(welcome_lines(gym), HELLO + gym)
	_lean = 0.0


## Beaten members turn to the tamer as they go by.
func _watch_the_tamer(delta: float) -> void:
	_glad = maxf(_glad - delta, 0.0)
	if _glad > 0.0:
		return
	for i: int in open_gates:
		var figure: StoryFigure = figure_of(i)
		if figure != null and figure.collision_layer != 0 and figure.global_position.distance_to(_spot("Aside", i)) < 0.5:
			figure.face(story.tamer.global_position)


## The member whose turn it is sees the tamer walk up: "!", then their lines and the fight. Only a tamer who walks:
## one who woke up beside them (a saved spot), or rolled up to them through the door while the view still melted,
## is left alone until the next push, however near.
func _spot_tamer() -> void:
	var id: String = next_member()
	var figure: StoryFigure = story.figures.get(id)
	if figure == null:
		return
	var feet: Vector3 = story.tamer.global_position
	var gap: float = Vector2(feet.x - figure.global_position.x, feet.z - figure.global_position.z).length()
	if gap > SPOT + SPOT_AGAIN:
		_resting[id] = false
	if gap > SPOT or _resting.get(id, false) or not _walks_on():
		return
	_resting[id] = true
	story.queue_job(_meet.bind(id, figure))


## True while the player pushes the tamer anywhere but back to the door (the room's +z).
func _walks_on() -> bool:
	var way: Vector2 = story.tamer.asked
	return way.length() >= WALKS_ON and way.normalized().y < WALKS_BACK


func _meet(id: String, figure: StoryFigure) -> void:
	if not in_gym() or next_member() != id or not is_instance_valid(figure):
		return
	_hop(figure)
	GymCheer.play(figure, GymCheer.Move.WAVE, EXCLAIM_TIME + 0.6)
	await story.meet_trainer(id, figure, EXCLAIM_TIME)


## True when a talk with member `id` is only a chat: beaten, or not theirs to fight now (with the
## badge won nobody's is, whoever was beaten for it).
func only_chats(id: String) -> bool:
	return figure_of(0) != null and story.book.who(id).get("where", "") == GameGyms.IN_GYM and next_member() != id


## A fight was talked into (the Talk button): the member rests until the tamer has stepped back.
func rest(id: String) -> void:
	_resting[id] = true


## The next gate swings open, its fires light, and its member steps off the carpet.
func _open_next() -> void:
	var i: int = open_gates
	open_gates += 1
	_shut[i].disabled = true
	_sound.global_position = room.to_global(Vector3(0.0, 1.0, gate_z(i)))
	_sound.play()
	var swing: Tween = create_tween()
	swing.tween_method(func(amount: float) -> void: _pose_gate(i, amount), 0.0, 1.0, SWING_TIME) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var fires: Tween = create_tween()
	fires.tween_method(func(amount: float) -> void: _pose_fires(i, amount), 0.0, FLARE, FIRE_TIME) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	fires.tween_method(func(amount: float) -> void: _pose_fires(i, amount), FLARE, 1.0, FIRE_TIME)
	_paper.position = Vector3(0.0, 1.1, gate_z(i))
	_paper.restart()
	_tweens = [swing, fires]
	_step_aside(i)
	for fan: Node3D in _fans:
		_hop(fan)
	for before: int in i:
		_cheer(figure_of(before))
	# Whoever is next waves the tamer on.
	var next: Node3D = figure_of(i + 1) if i + 1 < gate_count() else leader()
	GymCheer.play(next, GymCheer.Move.WAVE, NEXT_WAVE)
	_ring_next()
	story.refresh_goal()


func _step_aside(i: int) -> void:
	var figure: StoryFigure = figure_of(i)
	if figure == null:
		return
	var layer: int = figure.collision_layer
	figure.collision_layer = 0  # Walking across the way never blocks the tamer.
	await figure.walk_to(_spot("Aside", i))
	if not is_instance_valid(figure):
		return
	figure.global_position = _spot("Aside" if i < open_gates else "Member", i)
	while is_instance_valid(figure) and figure.is_inside_tree() and in_gym() \
			and figure.global_position.distance_to(story.tamer.global_position) < 2.0 * StoryFigure.RADIUS + 0.05:
		await get_tree().physics_frame  # The tamer stands right there: solid once they have moved on.
	if not is_instance_valid(figure):
		return
	figure.collision_layer = layer
	figure.face(_look_from(i, i < open_gates))
	if i < open_gates:
		_cheer(figure)


## A beaten member is glad for the tamer: up with both arms, and two hops, their face to the camera
## and a little to the carpet.
func _cheer(figure: StoryFigure) -> void:
	if figure != null:
		_glad = CHEER_TIME + 0.4
		figure.face(figure.global_position + Vector3(-0.6 * signf(room.to_local(figure.global_position).x), 0.0, 2.0))
		GymCheer.play(figure, GymCheer.Move.CHEER, CHEER_TIME)
		_hop(figure)


## Two little hops: a beaten member, and the titans looking on, are glad for the tamer; one whose turn it is jumps up.
func _hop(figure: Node3D) -> void:
	var floor_y: float = figure.position.y
	var hop: Tween = figure.create_tween().set_loops(2)
	hop.tween_property(figure, "position:y", floor_y + HOP, HOP_TIME / 2.0).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	hop.tween_property(figure, "position:y", floor_y, HOP_TIME / 2.0).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)


## Where a member stands: the room's empties Member1.. (on their mat) and Aside1.. (beside it).
func _spot(kind: String, i: int) -> Vector3:
	var spot: String = "%s%d" % [kind, i + 1]
	if not _spots.has(spot):
		var node: Node3D = room.find_child(spot, true, false) as Node3D
		_spots[spot] = node.global_position if node != null else room.global_position
	return _spots[spot]


## What a member looks at: the door from their mat; from beside the carpet, the way the tamer comes.
func _look_from(i: int, aside: bool) -> Vector3:
	var at: Vector3 = _spot("Aside" if aside else "Member", i)
	return room.to_global(Vector3(0.0, 0.0, room.to_local(at).z + (1.2 if aside else 3.0)))


## Turns gate `i`'s leaves: 0 shut, 1 open.
func _pose_gate(i: int, amount: float) -> void:
	for side: String in SHUT_TURN:
		var leaf: Node3D = room.find_child("Gate%d%s" % [i + 1, side], true, false) as Node3D
		if leaf != null:
			leaf.rotation.y = deg_to_rad(lerpf(SHUT_TURN[side], OPEN_TURN[side], amount))


## Grows the fires on gate `i`'s posts, and the tick on its mat: 0 out, 1 burning.
func _pose_fires(i: int, amount: float) -> void:
	for side: String in SHUT_TURN:
		var fire: Node3D = room.find_child("Flame%d%s" % [i + 1, side], true, false) as Node3D
		if fire != null:
			for part: Node3D in [fire] + _lights[fire]:
				_grow(part, amount)
	_grow(room.find_child("Done%d" % (i + 1), true, false) as Node3D, minf(amount, 1.0))


func _grow(part: Node3D, amount: float) -> void:
	if part != null:
		part.visible = amount > 0.01
		part.scale = Vector3.ONE * maxf(amount, 0.01)


## Stands the gym's centrepiece on every plinth.
func _set_props(piece: String) -> void:
	for old: Node3D in _props:
		old.queue_free()
	_props.clear()
	_turning.clear()
	var whole := (load(PIECES) as PackedScene).instantiate() as Node3D
	for i: int in CORNERS.size():
		var stand := Node3D.new()
		stand.name = "Piece%d" % (i + 1)
		for part_name: String in [piece, piece + "Turns"]:
			var made := whole.find_child(part_name, true, false) as MeshInstance3D
			if made == null:
				continue
			var part := MeshInstance3D.new()
			part.name = part_name
			part.mesh = made.mesh
			part.transform = made.transform
			if piece == "Water":  # Its rings of water shade each other in stripes; the plinth's shadow does.
				part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			stand.add_child(part)
			if part_name != piece:
				part.set_meta(&"turn", PIECE_TURN[piece])
				_turning.append(part)
		BuildingList.cheap_shadows(stand)
		for part: Node in stand.find_children("*", "MeshInstance3D", true, false):
			# A coarse ring has corners: the turning parts keep more of their roundness.
			var shades: bool = part.name == BuildingList.SHADOW_NODE
			var turns: bool = String(part.get_parent().name if shades else part.name).ends_with("Turns")
			(part as MeshInstance3D).lod_bias = TURNING_LOD[int(shades)] if turns else PIECE_LOD[int(shades)]
		if piece == "Fire":
			_light_hearth(stand)
		stand.scale = Vector3.ONE * PIECE_SIZE[i]
		stand.position = Vector3(CORNERS[i].x, PLINTH_TOP, CORNERS[i].y)
		room.add_child(stand)
		_props.append(stand)
	whole.free()


## The fire gym's logs burn as the posts do.
func _light_hearth(stand: Node3D) -> void:
	var fire := MeshInstance3D.new()
	fire.name = "Hearth"
	fire.mesh = (room.find_child("Flame1Left", true, false) as MeshInstance3D).mesh
	fire.material_override = _fire
	fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fire.position.y = HEARTH.x
	fire.rotation.x = FLAME_LEAN
	fire.scale = Vector3.ONE * HEARTH.y
	stand.add_child(fire)


## Seats the members' titans on the benches (and GUESTS in the seats left), looking at the way.
func _set_fans() -> void:
	for old: Node3D in _fans:
		old.queue_free()
	_fans.clear()
	_fans_of = gym
	var members: Array = GameGyms.members_of(gym)
	var guests: Array = GUESTS.get(str(GameGyms.of(gym).get("type", "")), []).duplicate()
	for i: int in mini(members.size(), FAN_SPOTS.size()):
		var team: Array = members[i]["team"]
		for n: int in FAN_SPOTS[i].size():
			var id: String = str((team[n] as Array)[0]) if n < team.size() else ""
			if (id.is_empty() or id in NOT_SEATED) and not guests.is_empty():
				id = guests.pop_front()
			_seat(id, FAN_SPOTS[i][n])


func _seat(id: String, at: Vector3) -> void:
	if id.is_empty() or id in NOT_SEATED or not TitanModel.has_model(id):
		return
	var fan := Node3D.new()
	fan.name = "Fan%d" % (_fans.size() + 1)
	fan.set_meta(&"titan", id)
	var titan := TitanModel.new()
	titan.name = "Titan"
	fan.add_child(titan)
	room.add_child(fan)
	titan.load_titan(id)
	var box := AABB()
	for found: Node in titan.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		var part: AABB = titan.global_transform.affine_inverse() * mesh.global_transform * mesh.get_aabb()
		box = part if box.size == Vector3.ZERO else box.merge(part)
	_cheap_shadow(titan, FAN_LOD)
	titan.scale = Vector3.ONE * minf(FAN_SIZE.y / box.size.y, FAN_SIZE.x / maxf(box.size.x, box.size.z))
	fan.position = at
	fan.rotation.y = -signf(at.x) * deg_to_rad(FAN_TURN)
	_fans.append(fan)


## Titans and members move only while the tamer is there to see them.
func _wake(awake: bool) -> void:
	for fan: Node3D in _fans:
		fan.process_mode = Node.PROCESS_MODE_INHERIT if awake else Node.PROCESS_MODE_DISABLED
	for i: int in gate_count():
		var figure: StoryFigure = figure_of(i)
		if figure != null and figure.player != null:
			figure.player.active = awake
