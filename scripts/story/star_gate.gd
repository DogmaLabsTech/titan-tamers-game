class_name StarGate
extends Node3D
## A star gate: an old stone arch that leads to a small place of its own (GamePlaces.BEYOND). Each gym badge wakes one
## of its five crests; once the story is done its stone door sinks into the ground when the tamer comes near, and
## walking through takes the tamer there with the travel fade (PlaceTravel.go_through). The gate at the other side
## leads back and is never shut. By a shut one a "Look" button says why it is shut.
## Hearthfield's is added by StoryScreen (attach, HOMES), every other by its place (PlaceArea, its "gate" key): those of the
## island's places lead beyond (home), those beyond lead home.
## The model: scripts/story/blender/build_star_gate.py. What a place behind a gate is like: docs/after-the-ending.md.

const MODEL: String = "res://assets/story/star-gate/star-gate.glb"
const LIGHT_SHADER: String = "res://assets/story/star-gate/gate_light.gdshader"
const POOL_SHADER: String = "res://assets/story/star-gate/floor_light.gdshader"
const OPEN_SOUND: String = "res://assets/story/audio/gate-open.ogg"
## Hearthfield's gate: where its arch stands (x, z), and where it leads. FLOOR_AT south of the arch is the middle of its
## round floor.
const HOMES: Dictionary[String, Dictionary] = {
	GamePlaces.HEARTHFIELD: {"at": Vector2(WildLayout.STAR_GATE_FLOOR.x, WildLayout.STAR_GATE_FLOOR.y - FLOOR_AT), "to": "lantern-hollow"},
}
## The model's numbers (build_star_gate.py): half its opening's width, where the round top starts, its floor.
const HALF: float = 1.3
const SPRING: float = 2.6
const FLOOR_AT: float = 2.75
## What the pillars, the shut door and the arch's back block: [size, middle].
const PILLARS: Array[Array] = [[Vector3(1.2, 4.0, 1.5), Vector3(-1.85, 2.0, 0.0)], [Vector3(1.2, 4.0, 1.5), Vector3(1.85, 2.0, 0.0)]]
const DOOR: Array = [Vector3(2.6, 4.0, 0.4), Vector3(0.0, 2.0, 0.0)]
## The door opens for a tamer this near the arch (m) and rises again once it is further than SHUT_FROM; how far it
## sinks, and the seconds that takes. It no longer blocks once it is PASSABLE of the way down.
const OPEN_FROM: float = 6.5
const SHUT_FROM: float = 9.0
const SINKS: float = 4.05
const SINK_TIME: float = 1.6
const PASSABLE: float = 0.7
## Feet this near the arch's middle line (m), between its pillars, go through; only once the tamer has been further
## off than ARM_FROM (so coming out of a gate never leads straight back in).
const THROUGH: float = 0.55
const ARM_FROM: float = 1.6
## Standing this near the arch's floor (m from its middle) shows Look by a shut gate.
const LOOK_REACH: float = 2.6
## Further off than this (m) its crests, their marks and its light are a few dots on the screen: they are not drawn (twelve draw
## calls less in the town).
const SMALL_FROM: float = 45.0
const LOOK: String = "Look"
## The crests' colours (the five gyms', GameGyms.ORDER): asleep in the stone, and awake.
const ASLEEP: Color = Color(0.3, 0.31, 0.38)
const AWAKE_GLOW: float = 1.5
## What wakes each crest of the last gate, in the gyms' order: the guardians of the four places, and the ending.
const LAST_CRESTS: Array[String] = ["hollow_lit", "cove_dry", "deep_calm", "shelf_awake", "game_complete"]
## Flat stones that lead over the grass to Hearthfield's gate (x, z in the world); a place's are its gate's "steps".
const STEPS: Dictionary[String, Array] = {
	GamePlaces.HEARTHFIELD: [Vector2(-0.3, -45.4), Vector2(-1.9, -46.5), Vector2(-3.3, -47.8), Vector2(-4.8, -48.9), Vector2(-6.3, -50.0)],
}
const STEP_MODEL: String = "res://assets/story/places/lantern-hollow/step-stone.glb"

## The place it stands in, and the place it leads to.
var place: String = GamePlaces.HEARTHFIELD
var to: String = ""
## 0 shut, 1 open (the door is down).
var opened: float = 0.0
## Times the door began to open (tests read it).
var openings: int = 0
var prompt: Button
var _screen: StoryScreen
var _arch: Node3D
var _door: Node3D
var _door_shape: CollisionShape3D
var _light: ShaderMaterial
var _pool: ShaderMaterial
var _crests: Array[StandardMaterial3D] = []
## Its crests, their marks and its light (SMALL_FROM).
var _small: Array[MeshInstance3D] = []
var _awake: int = -1
var _wanted_open: bool = false
var _armed: bool = false
var _sound: AudioStreamPlayer3D
var _clock: float = 0.0


## Puts the gates of the places on the map into Story Mode.
static func attach(story: StoryScreen) -> void:
	for id: String in HOMES:
		var spot: Vector2 = HOMES[id]["at"]
		var gate: StarGate = make(id, Vector3(spot.x, WildLayout.STAR_GATE_LEVEL, spot.y), str(HOMES[id]["to"]))
		story.get_node("World").add_child(gate)


## A gate in place `in_place`, its arch's foot at `at` (the world), leading to place `leads_to`.
static func make(in_place: String, at: Vector3, leads_to: String) -> StarGate:
	var gate := StarGate.new()
	gate.name = "StarGate"
	gate.place = in_place
	gate.to = leads_to
	gate.position = at
	gate._build()
	return gate


## The gate of the island's place `id` that leads beyond ({"at", "to"}); {} when it has none, or `id` is beyond itself.
static func home(id: String) -> Dictionary:
	if HOMES.has(id):
		return HOMES[id]
	if not PlaceMaps.has(id) or PlaceMaps.is_pocket(id):
		return {}
	return PlaceMaps.of(id).get("gate", {})


## Where the tamer steps out of place `id`'s gate, home from beyond (the world): on the middle of its round floor.
static func way_out(id: String) -> Vector3:
	var spot: Vector2 = home(id)["at"]
	if id == GamePlaces.HEARTHFIELD:
		return Vector3(spot.x, WildLayout.STAR_GATE_LEVEL + 0.05, spot.y + FLOOR_AT)
	return PlaceMaps.world(id, spot) + Vector3(0.0, 0.05, FLOOR_AT)


## True for a gate that leads beyond; false for one behind another gate, which leads home.
func leads_beyond() -> bool:
	return GamePlaces.BEYOND.has(to)


## True for the gate that opens only once the other places' guardians are awake.
func is_last() -> bool:
	return leads_beyond() and (GamePlaces.BEYOND[to]["opens"] as Array).size() > 1


func _build() -> void:
	var model: Node3D = (load(MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	add_child(model)
	_arch = model.find_child("Arch", true, false) as Node3D
	_door = model.find_child("Door", true, false) as Node3D
	# What lies flat on the ground needs no shadow of its own.
	(model.find_child("Floor", true, false) as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not leads_beyond():
		# On the far side the star floor lies where the tamer steps out: north of the arch.
		for part: String in ["Floor", "Mark0", "Mark1", "Mark2", "Mark3", "Mark4"]:
			(model.find_child(part, true, false) as Node3D).rotation.y = PI
	for i: int in GameGyms.ORDER.size():
		var look := StandardMaterial3D.new()
		look.roughness = 0.22
		look.metallic = 0.15
		look.emission_enabled = true
		_crests.append(look)
		for part: String in ["Crest%d" % i, "Mark%d" % i]:
			var gem: MeshInstance3D = model.find_child(part, true, false) as MeshInstance3D
			gem.set_surface_override_material(0, look)
			if part.begins_with("Crest"):
				# The crests fade with the arch (arch()).
				gem.owner = null
				gem.get_parent().remove_child(gem)
				gem.transform = _arch.transform.affine_inverse() * gem.transform
				_arch.add_child(gem)
			gem.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			_small.append(gem)
	var body := StaticBody3D.new()
	body.name = "Stone"
	for box: Array in PILLARS:
		body.add_child(PlaceKit.box_shape(box[0], box[1]))
	add_child(body)
	var slab := StaticBody3D.new()
	slab.name = "DoorStone"
	_door_shape = PlaceKit.box_shape(DOOR[0], DOOR[1])
	slab.add_child(_door_shape)
	add_child(slab)
	_light = ShaderMaterial.new()
	_light.shader = load(LIGHT_SHADER) as Shader
	_light.set_shader_parameter(&"half_width", HALF)
	_light.set_shader_parameter(&"spring", SPRING)
	var pane := MeshInstance3D.new()
	pane.name = "Light"
	var quad := QuadMesh.new()
	quad.size = Vector2(2.0 * HALF, SPRING + HALF)
	quad.center_offset = Vector3(0.0, (SPRING + HALF) / 2.0, 0.0)
	quad.material = _light
	pane.mesh = quad
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(pane)
	_pool = pool_material(Color(0.42, 0.55, 1.0), 0.0)
	var side: float = 1.0 if leads_beyond() else -1.0
	var pool: MeshInstance3D = pool_mesh("Pool", _pool, 4.6, Vector3(0.0, 0.1, side * 1.7))
	add_child(pool)
	_small.append_array([pane, pool])
	_add_steps()
	_sound = AudioStreamPlayer3D.new()
	_sound.name = "Sound"
	_sound.stream = load(OPEN_SOUND) as AudioStream
	_sound.pitch_scale = 0.62
	_sound.unit_size = 9.0
	_sound.bus = GameAudio.SFX_BUS
	add_child(_sound)
	_show_open()


## The arch with its crests: what fades when it hides the tamer (SeeThrough), and its box in the world.
func arch() -> Node3D:
	return _arch


func arch_box() -> AABB:
	return SeeThrough.model_box(_arch)


## A soft pool of light on the ground (floor_light.gdshader), and the quad it is drawn on.
static func pool_material(colour: Color, strength: float) -> ShaderMaterial:
	var look := ShaderMaterial.new()
	look.shader = load(POOL_SHADER) as Shader
	look.set_shader_parameter(&"colour", colour)
	look.set_shader_parameter(&"strength", strength)
	return look


static func pool_mesh(named: String, look: ShaderMaterial, wide: float, at: Vector3) -> MeshInstance3D:
	var plane := PlaneMesh.new()
	plane.size = Vector2(wide, wide)
	plane.material = look
	var mesh := MeshInstance3D.new()
	mesh.name = named
	mesh.mesh = plane
	mesh.position = at
	mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mesh


## The flat stones over the grass to a home gate.
func _add_steps() -> void:
	var spots: Array = STEPS.get(place, PlaceMaps.of(place).get("gate", {}).get("steps", []))
	if spots.is_empty():
		return
	var rows := ModelRows.new()
	rows.name = "Steps"
	rows.shadows = false
	for i: int in spots.size():
		var spot: Vector2 = spots[i]
		var at: Vector3 = Vector3(spot.x, WildLayout.height(spot.x, spot.y), spot.y) if STEPS.has(place) else PlaceMaps.world(place, spot)
		at += Vector3(0.0, -0.02, 0.0) - position
		rows.copies.append([STEP_MODEL, Transform3D(Basis(Vector3.UP, i * 1.3), at), Color.WHITE])
	add_child(rows)


func _ready() -> void:
	_screen = _story_screen()
	var layer := CanvasLayer.new()
	layer.name = "GateHud"
	layer.layer = 11
	add_child(layer)
	prompt = Button.new()
	prompt.name = LOOK
	prompt.text = LOOK
	prompt.focus_mode = Control.FOCUS_NONE
	prompt.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	prompt.visible = false
	TextLook.button(prompt, TextLook.PLAIN, "a", BattleLife.PROMPT_INSET)
	prompt.pressed.connect(look)
	layer.add_child(prompt)
	if _screen != null and _life() != null:
		_life()._place(prompt, 0)
	_light_crests()


func _story_screen() -> StoryScreen:
	var node: Node = self
	while node != null and not node is StoryScreen:
		node = node.get_parent()
	return node as StoryScreen


func _life() -> BattleLife:
	return _screen.get_node_or_null("BattleLife") as BattleLife


func _travel() -> PlaceTravel:
	return _screen.get_node_or_null("PlaceTravel") as PlaceTravel


func _story() -> StoryLife:
	return _screen.get_node_or_null("StoryLife") as StoryLife


## True when the way through is open to this player: always, home from beyond; else once the story is done.
func may_pass() -> bool:
	var party: Party = _life().party
	return GamePlaces.is_open(to, party.badges, party.flags)


## The tamer is in this gate's place, outdoors and free, with nothing else going on.
func _free() -> bool:
	var travel: PlaceTravel = _travel()
	if travel == null or travel.area != place or travel.travelling() or travel.panel.visible:
		return false
	if travel.doors.trip != BuildingDoors.Trip.OUTSIDE or _screen.tamer().held:
		return false
	var life: BattleLife = _life()
	if life.fight != null or life.panel.visible or life.shop.visible or life.meeting():
		return false
	return _story() == null or not _story().busy()


## The tamer's feet from the arch's foot (x across, y along: south is +).
func _feet() -> Vector2:
	var feet: Vector3 = _screen.tamer().global_position - global_position
	return Vector2(feet.x, feet.z)


func _physics_process(delta: float) -> void:
	if _screen == null or not is_visible_in_tree() or _travel() == null or _travel().area != place:
		if prompt != null:
			prompt.visible = false
		return
	_clock += delta
	var feet: Vector2 = _feet()
	_light_crests()
	for part: MeshInstance3D in _small:
		part.visible = feet.length() < SMALL_FROM
	_swing(feet.length(), delta)
	if feet.length() > ARM_FROM:
		_armed = true
	var free: bool = _free()
	prompt.visible = free and not may_pass() and feet.distance_to(Vector2(0.0, FLOOR_AT)) <= LOOK_REACH \
			and (_story() != null and _story().near.is_empty())
	if free and _armed and opened >= PASSABLE and absf(feet.x) < HALF and absf(feet.y) < THROUGH:
		_go()


## The door sinks for a player who may pass and comes near, and rises again behind them (never on them).
func _swing(far: float, delta: float) -> void:
	var wanted: bool = may_pass() and (far < OPEN_FROM or (_wanted_open and far < SHUT_FROM))
	if wanted and not _wanted_open:
		openings += 1
		if leads_beyond():
			_sound.play()
	_wanted_open = wanted
	var before: float = opened
	opened = move_toward(opened, 1.0 if wanted else 0.0, delta / SINK_TIME)
	if before != opened:
		_show_open()


func _show_open() -> void:
	var eased: float = smoothstep(0.0, 1.0, opened)
	_door.position.y = -SINKS * eased
	_door.visible = opened < 1.0
	_door_shape.disabled = opened >= PASSABLE
	_light.set_shader_parameter(&"open", eased)
	_pool.set_shader_parameter(&"strength", 0.55 * eased)


## Opens it at once (coming home through it: it stands open behind the tamer).
func stand_open() -> void:
	_wanted_open = true
	opened = 1.0
	_armed = false
	_show_open()


## Lights the crests of the badges won; awake ones breathe softly.
func _light_crests() -> void:
	if _screen == null or _life() == null:
		return
	var badges: Array[String] = _life().party.badges
	var flags: Array[String] = _life().party.flags
	var awake: int = 0
	for i: int in _crests.size():
		var won: bool = flags.has(LAST_CRESTS[i]) if is_last() else badges.has(str(GameGyms.of(GameGyms.ORDER[i]).get("badge", "")))
		var colour: Color = FightPlaces.GYM_COLOURS[GameGyms.ORDER[i]]
		awake += 1 if won else 0
		_crests[i].albedo_color = colour if won else ASLEEP
		_crests[i].emission = colour if won else Color.BLACK
		_crests[i].emission_energy_multiplier = AWAKE_GLOW * (0.8 + 0.2 * sin(_clock * 1.7 + i * 1.1)) if won else 0.0
	_awake = awake


## How many crests are awake (tests read it).
func awake() -> int:
	return _awake


func _go() -> void:
	_armed = false
	if _travel().go_through(to):
		GameAudio.of(self).sfx("ball_open", 0.55)


func _unhandled_input(event: InputEvent) -> void:
	if prompt != null and prompt.visible and event.is_action_pressed("ui_accept") and not event.is_echo():
		get_viewport().set_input_as_handled()
		look()


## What a shut gate says, line by line (StoryBook.MAX_LINE letters at most).
static func shut_words(crests: int) -> Array[String]:
	var out: Array[String] = ["An old star gate. Its stone door is shut tight."]
	match crests:
		0:
			out.append("Five crests sleep in the stone. Each gym badge wakes one.")
		1:
			out.append("One crest is awake! Each gym badge wakes another.")
		5:
			out.append("All five crests are awake! Something still holds the door.")
		_:
			out.append("%d crests are awake! Each gym badge wakes another." % crests)
	out.append("It opens for the Island Champion. Finish your adventure first!")
	return out


## What the last gate says while it is shut: its crests wake with the guardians of the other four places (LAST_CRESTS).
static func last_shut_words(crests: int) -> Array[String]:
	var out: Array[String] = ["The last star gate. Its stone door is shut tight."]
	match crests:
		0:
			out.append("Five crests sleep in the stone. They wait for a champion.")
		1:
			out.append("One crest is awake! Every guardian you wake lights another.")
		_:
			out.append("%d crests are awake! Every guardian you wake lights another." % crests)
	out.append("Four star gates, four guardians. Wake them all, and it opens!")
	return out


## Look by a shut gate: it says why it is shut.
func look() -> void:
	if not prompt.visible or _story() == null:
		return
	prompt.visible = false
	var lines: Array[Dictionary] = []
	for words: String in (last_shut_words(_awake) if is_last() else shut_words(_awake)):
		lines.append({"who": "", "text": words})
	var story: StoryLife = _story()
	story.queue_job(func() -> void: await story.tell(lines))
