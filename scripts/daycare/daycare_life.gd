class_name DaycareLife
extends Node
## The Titan Daycare in the world (its rules: Daycare). In the town that has it (a place whose data names it in
## "turned_houses": Shellport) it builds the room behind its door the moment the tamer comes there, with Posy, who keeps it,
## behind her desk and the titans that stay there playing on their mats. At the desk a button, "Titan Daycare" (tap or click it,
## or Enter, Space or the controller's A), opens the counter (DaycarePanel).
## Wherever the tamer is, it tells the daycare how far they walk and which fights they win: that is what the titans learn from.
## Put into Story Mode by StoryScreen, before StoryPlace, so a game that was closed in the room opens in it again.

const BUILDING: String = DaycareRoom.NAME
const KEEPER: String = "Posy"
const KEEPER_ID: String = "posy"
const KEEPER_TINT: Color = Color(0.93, 0.45, 0.36)
const PROMPT: String = "Titan Daycare"
const REACH: float = 0.9
## A step longer than this (m) is a jump (through a door, back to the start), not a walk.
const LONGEST_STEP: float = 2.0
## What counts as a fight won.
const WINS: Array[String] = ["won", "badge", "caught"]
## How tall a titan plays there, by its stage (m), and how far it may reach over its mat.
const TALL: Dictionary[int, float] = {1: 0.62, 2: 0.8, 3: 0.95}
const MAT: float = 0.85
## Seconds between a titan's little shows, from and to; how high it hops then (m).
const PLAY_EVERY: Vector2 = Vector2(2.4, 5.2)
const HOP: float = 0.32
## Where a titan stands while it grows, from the room's middle, and how the camera looks at it first.
const SHOW_AT: Vector3 = Vector3(0.0, 0.03, 0.5)
const SHOW_FROM: Vector3 = Vector3(0.0, 2.3, 5.6)

## What Posy says at the desk. Her lines are read; a line with a recording (scripts/story/voice: cast.json, LINES in
## StoryLines) sounds here by itself.
const WELCOME: String = "Welcome to the Titan Daycare! Leave a titan with me. It trains while you play."
const WELCOME_BACK: String = "Welcome back! Look how hard they are training!"
const TAKEN_IN: String = "I will take good care of this one. Come back any time!"
const GROWN: String = "Look how strong you are now! Come and visit us soon."
const NOT_YET: String = "No rush. We are having so much fun here!"
## How long she talks with her hands over a line nobody recorded (s).
const TALK_TIME: float = 2.6
const LINES: Array[String] = [WELCOME, WELCOME_BACK, TAKEN_IN, GROWN, NOT_YET]

var screen: StoryScreen
var tamer: Tamer
var doors: BuildingDoors
var life: BattleLife
var travel: PlaceTravel
var party: Party:
	get:
		return life.party
var room: Node3D
var keeper: StoryFigure
var prompt: Button
var panel: DaycarePanel
## The titans on their mats: uid -> its figure.
var figures: Dictionary[String, TitanFigure] = {}
## Do titans grow before the player's eyes when they are picked up? (Not in the tests, unless one asks for it.)
var shows: bool = DisplayServer.get_name() != "headless"
var _layer: CanvasLayer
var _last: Vector3 = Vector3.INF
var _next_play: float = 1.0
var _rng := RandomNumberGenerator.new()
var _scene: GrowthScene
var _skip: bool = false
var _talk: float = 0.0


static func attach(story: StoryScreen) -> DaycareLife:
	var made := DaycareLife.new()
	made.name = "DaycareLife"
	made.screen = story
	story.add_child(made)
	return made


## True while the daycare's counter has the tamer (StoryLife.busy).
static func holds(story: Node) -> bool:
	var me: DaycareLife = story.get_node_or_null("DaycareLife") as DaycareLife
	return me != null and me.panel != null


## True while the tamer stands at its desk: the button there is the daycare's (StoryLife._can_greet).
static func asks(story: Node) -> bool:
	var me: DaycareLife = story.get_node_or_null("DaycareLife") as DaycareLife
	return me != null and me.at_counter()


## Does place `id` have the daycare?
static func is_in(id: String) -> bool:
	return PlaceMaps.has(id) and (PlaceMaps.of(id).get("turned_houses", []) as Array).any(func(house: Array) -> bool: return house[0] == BUILDING)


func _ready() -> void:
	tamer = screen.tamer()
	doors = screen.get_node("Doors") as BuildingDoors
	life = screen.get_node("BattleLife") as BattleLife
	travel = screen.get_node("PlaceTravel") as PlaceTravel
	_layer = CanvasLayer.new()
	_layer.name = "DaycareHud"
	_layer.layer = 12
	add_child(_layer)
	prompt = Button.new()
	prompt.name = "EnterDaycare"
	prompt.text = PROMPT
	prompt.focus_mode = Control.FOCUS_NONE
	prompt.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 60)
	if ThumbPlace.wanted(self):
		ThumbPlace.put(prompt, 0)
	prompt.visible = false
	TextLook.button(prompt, KEEPER_TINT.darkened(0.12), "a", BattleLife.PROMPT_INSET)
	prompt.pressed.connect(open)
	_layer.add_child(prompt)
	life.fight_done.connect(_on_fight_done)
	travel.arrived.connect(_on_arrived)
	if is_in(travel.area):
		_on_arrived(travel.area)


# ---- learning ----

func _on_fight_done(outcome: String, _against: String) -> void:
	if WINS.has(outcome):
		party.daycare.won_fight(party)


func _track_walking() -> void:
	var feet: Vector3 = tamer.global_position
	var step: float = Vector2(feet.x - _last.x, feet.z - _last.z).length() if _last != Vector3.INF else 0.0
	_last = feet
	if step > 0.0 and step <= LONGEST_STEP and not tamer.held and life.fight == null and not doors.is_inside():
		party.daycare.walked(party, step)


# ---- the room ----

func _on_arrived(id: String) -> void:
	_last = Vector3.INF
	if not is_in(id):
		if room != null:
			room.visible = false
		return
	if room == null:
		_build_room()
	room.visible = true
	fill()


func _build_room() -> void:
	room = DaycareRoom.build()
	var titans := Node3D.new()
	titans.name = "Titans"
	room.add_child(titans)
	screen.get_node("World/Rooms").add_child(room)
	keeper = StoryFigure.make(KEEPER_ID, "healer", KEEPER_TINT)
	keeper.rotation.y = PI  # A figure's front is north; hers is the room.
	(room.find_child("Npc", true, false) as Node3D).add_child(keeper)
	# The room came after DayCycle looked for everything it lights.
	var day: DayCycle = screen.get_node_or_null("World/DayCycle") as DayCycle
	if day != null:
		day.find_shaded()
		day.apply()


## Puts the titans that stay there on their mats: who is new comes, who went home goes.
func fill() -> void:
	if room == null:
		return
	var titans: Node3D = room.get_node("Titans") as Node3D
	var here: Array[String] = []
	for one: Daycare.Guest in party.daycare.guests:
		here.append(one.fighter.uid)
	for uid: String in figures.keys():
		if not here.has(uid):
			figures[uid].queue_free()
			figures.erase(uid)
	for i: int in mini(party.daycare.guests.size(), Daycare.BEDS):
		var fighter: Fighter = party.daycare.guests[i].fighter
		var spot: Node3D = room.find_child("TitanSpot%d" % (i + 1), true, false) as Node3D
		if not figures.has(fighter.uid):
			var figure: TitanFigure = TitanFigure.make(fighter.species, TALL.get(fighter.species.stage, TALL[2]))
			titans.add_child(figure)
			figure.scale = Vector3.ONE * minf(1.0, MAT / maxf(figure.reach(), 0.01))
			figures[fighter.uid] = figure
		figures[fighter.uid].position = spot.position if spot != null else Vector3((i - 1) * 2.7, 0.0, -2.2)


func _physics_process(_delta: float) -> void:
	_track_walking()
	prompt.visible = at_counter()


func _process(delta: float) -> void:
	if room == null:
		return
	var inside: bool = doors.building == BUILDING
	(room.get_node("Titans") as Node3D).process_mode = Node.PROCESS_MODE_INHERIT if inside else Node.PROCESS_MODE_DISABLED
	if inside and not figures.is_empty():
		_next_play -= delta
		if _next_play <= 0.0:
			_next_play = _rng.randf_range(PLAY_EVERY.x, PLAY_EVERY.y) / figures.size()
			_play(figures.values()[_rng.randi() % figures.size()])
	if keeper != null and inside:
		var voices: GameVoices = GameAudio.of(self).voices if has_node("/root/Audio") else null
		_talk -= delta
		keeper.talk(_talk > 0.0 or (voices != null and voices.is_talking()))


## A titan practises: a move, or a jump all the way round.
func _play(figure: TitanFigure) -> void:
	if figure.has_meta(&"playing"):
		return
	if _rng.randf() < 0.5:
		figure.act("attack")
		return
	figure.set_meta(&"playing", true)
	var floor_y: float = figure.position.y
	var tween: Tween = figure.create_tween()
	tween.tween_method(func(t: float) -> void:
		figure.position.y = floor_y + HOP * 4.0 * t * (1.0 - t)
		figure.rotation.y = TAU * smoothstep(0.0, 1.0, t), 0.0, 1.0, 0.62)
	tween.tween_callback(func() -> void:
		figure.rotation.y = 0.0
		figure.remove_meta(&"playing"))


# ---- the counter ----

## True when the tamer stands at the desk, free to talk to Posy.
func at_counter() -> bool:
	if room == null or panel != null or _scene != null or tamer.held:
		return false
	if doors.trip != BuildingDoors.Trip.INSIDE or doors.building != BUILDING or life.fight != null or life.panel.visible:
		return false
	var spot: Vector3 = (room.find_child("Counter", true, false) as Node3D).global_position
	var feet: Vector3 = tamer.global_position
	return Vector2(feet.x - spot.x, feet.z - spot.z).length() <= REACH


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept") and not event.is_echo() and at_counter():
		get_viewport().set_input_as_handled()
		open()


func open() -> void:
	if not at_counter() or GameRouter.of(self).is_busy():
		return
	tamer.held = true
	tamer.held_push = Vector2.ZERO
	prompt.visible = false
	panel = DaycarePanel.make(party)
	panel.weather = (screen.get_node("World/DayCycle") as DayCycle).weather
	panel.said.connect(_say)
	panel.changed.connect(fill)
	panel.grow = grow if shows else Callable()
	panel.done.connect(_on_done)
	_layer.add_child(panel)
	_say(WELCOME if party.daycare.guests.is_empty() else WELCOME_BACK)


func _on_done() -> void:
	panel = null
	tamer.held = false
	fill()


## Posy says one of her LINES.
func _say(line: String) -> void:
	_talk = TALK_TIME
	if has_node("/root/Audio"):
		GameAudio.of(self).voices.say(StoryVoice.key_of(KEEPER, line))


# ---- growing up ----

## Shows titan `fighter` growing from what it was (`from_id`) to what it is, on the rug, filmed close: a level-up, or each
## evolution in turn. A press goes on to the end. Awaitable.
func grow(fighter: Fighter, from_id: String, from_level: int) -> void:
	var titans: GameTitans = GameTitans.of(self)
	var chain: Array[String] = [from_id]
	while chain[-1] != fighter.id and titans.get_titan(chain[-1]) != null and not titans.get_titan(chain[-1]).evolves_to.is_empty() and chain.size() < 4:
		chain.append(titans.get_titan(chain[-1]).evolves_to)
	if chain.size() == 1:
		chain.append(from_id)
	var at: Vector3 = room.global_position + SHOW_AT
	var camera := Camera3D.new()
	camera.name = "GrowthCamera"
	camera.fov = 42.0
	screen.get_node("World").add_child(camera)
	camera.look_at_from_position(room.global_position + SHOW_FROM, at + Vector3.UP * 0.6, Vector3.UP)
	var before: Camera3D = get_viewport().get_camera_3d()
	camera.make_current()
	tamer.visible = false
	for k: int in chain.size() - 1:
		_scene = GrowthScene.make({"fighter": fighter, "from": chain[k], "to": chain[k + 1], "from_level": from_level, "level": fighter.level}, titans, at, camera)
		# In the world's own light: the figures cast no shadows and nothing of the fight's stage is here.
		screen.get_node("World").add_child(_scene)
		_scene.pose(0.0)
		GameAudio.of(self).sfx("heal", 0.9)
		var t: float = 0.0
		_skip = false
		while t < _scene.length() and not _skip:
			await get_tree().process_frame
			var was: float = t
			t += minf(get_process_delta_time(), 0.05)
			if _scene.evolving and was < GrowthScene.FLASH_AT and t >= GrowthScene.FLASH_AT:
				Rumble.roll(self)
				GameAudio.of(self).sfx("beat_good", 0.8)
			_scene.pose(minf(t, _scene.length()))
		_scene.end()
		_scene.queue_free()
		_scene = null
	tamer.visible = true
	if is_instance_valid(before):
		before.make_current()
	camera.queue_free()


func _input(event: InputEvent) -> void:
	if _scene == null:
		return
	var press := event as InputEventMouseButton
	if (event.is_action_pressed("ui_accept") and not event.is_echo()) or event.is_action_pressed("ui_cancel") or (press != null and press.pressed):
		_skip = true
	if event.is_action("ui_accept") or event.is_action("ui_cancel") or event.is_action(PauseMenu.PAUSE_ACTION) or press != null:
		get_viewport().set_input_as_handled()
