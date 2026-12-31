class_name LabDoor
extends Node
## The Fusion Lab's little round house in Hearthfield, at the west end of the path that crosses the town: a brick tower with a
## copper dome and a mast that hums (assets/fusion/lab-house.glb, built by scripts/fusion/blender/build_lab_house.py). By its door
## stands a button, "Fusion Lab" (tap or click it, or Enter, Space or the controller's A), which opens the lab's screen
## (scripts/fusion/fusion.gd); its Back comes back to the same spot (StoryPlace keeps it). Put into Story Mode by StoryScreen.

const HOUSE: String = "res://assets/fusion/lab-house.glb"
const SECTION: String = "fusion"
## Where it stands, how far its door is turned from the south towards the end of the path (radians), and where the tamer
## stands to go in.
const SPOT: Vector3 = Vector3(-15.25, 0.0, -1.9)
const TURN: float = 0.6
const STEP: Vector3 = Vector3(-13.82, 0.0, 0.19)
const REACH: float = 1.5
## Its wall, for the tamer's body (m).
const ROUND: float = 1.98
const TALL: float = 3.4
## The material that shines day and night (build_lab_house.py): the pipes' coloured glass and the ball on the mast.
const SHINING: String = "GlowCore"

var screen: StoryScreen
var tamer: Tamer
var house: Node3D
var prompt: Button
var _doors: BuildingDoors
var _life: BattleLife
var _walls: StaticBody3D
var _ball: StandardMaterial3D
## Its windows and the lamplight on its walls: they come on with the town's lamps (DayCycle knows only the town's own houses).
var _lamps: Array[BaseMaterial3D] = []
var _day: DayCycle
var _leaving: bool = false
var _faces_asked: bool = false
var _clock: float = 0.0


static func attach(story: StoryScreen) -> LabDoor:
	var door := LabDoor.new()
	door.name = "LabDoor"
	door.screen = story
	story.add_child(door)
	return door


func _ready() -> void:
	tamer = screen.tamer()
	_doors = screen.get_node("Doors") as BuildingDoors
	_life = screen.get_node("BattleLife") as BattleLife
	_day = screen.get_node_or_null("World/DayCycle") as DayCycle
	_build_house()
	var layer := CanvasLayer.new()
	layer.name = "LabHud"
	layer.layer = 10
	add_child(layer)
	prompt = Button.new()
	prompt.name = "EnterLab"
	prompt.text = GameRouter.TITLES[SECTION]
	prompt.focus_mode = Control.FOCUS_NONE
	prompt.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 60)
	if ThumbPlace.wanted(self):
		ThumbPlace.put(prompt, 0)
	prompt.visible = false
	TextLook.button(prompt, TextLook.PLAIN, "a", BattleLife.PROMPT_INSET)
	prompt.pressed.connect(accept)
	layer.add_child(prompt)


func _build_house() -> void:
	house = (load(HOUSE) as PackedScene).instantiate() as Node3D
	house.name = "FusionLabHouse"
	house.position = SPOT
	house.rotation.y = TURN
	# The house is painted at import, as the town's are (house_import.gd); its coloured glass and its ball shine by day too.
	for node: Node in house.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		for s: int in mesh.mesh.get_surface_count():
			var called: String = mesh.mesh.surface_get_material(s).resource_name
			if called == SHINING:
				_ball = FusionLab.painted(called)
				mesh.set_surface_override_material(s, _ball)
	_lamps = DayCycle.glow_materials(house)
	_walls = StaticBody3D.new()
	_walls.name = "Walls"
	var shape := CollisionShape3D.new()
	var tube := CylinderShape3D.new()
	tube.radius = ROUND
	tube.height = TALL
	shape.shape = tube
	shape.position.y = TALL / 2.0
	_walls.add_child(shape)
	house.add_child(_walls)
	screen.get_node("World").add_child(house)
	var words := Label3D.new()
	words.name = "LabSign"
	words.text = GameRouter.TITLES[SECTION]
	words.font_size = 56
	words.pixel_size = 0.006
	words.outline_size = 16
	words.modulate = Color(1.0, 0.97, 0.88)
	words.outline_modulate = Color(0.16, 0.12, 0.2)
	words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	words.position = Vector3(0.0, 3.05, 2.5)
	house.add_child(words)


## True when the tamer stands by the door, free to go in (as PlaceTravel.at_sign: on foot or riding, nothing else going on, no
## one near to talk to).
func at_door() -> bool:
	if _leaving or not house.visible or _doors.trip != BuildingDoors.Trip.OUTSIDE or tamer.held:
		return false
	if _life.fight != null or _life.panel.visible or _life.shop.visible or _life.meeting():
		return false
	var story: StoryLife = screen.get_node_or_null("StoryLife") as StoryLife
	if story != null and (not story.near.is_empty() or story.busy()):
		return false
	var feet: Vector3 = tamer.global_position
	return Vector2(feet.x - STEP.x, feet.z - STEP.z).length() <= REACH


func _physics_process(delta: float) -> void:
	# In another place, or inside a house, this one is hidden: its walls are not in the way there.
	_walls.collision_layer = 1 if house.visible else 0
	if _leaving and not GameRouter.of(self).is_busy():
		_leaving = false  # The lab did not open: give the tamer back.
		tamer.held = false
	prompt.visible = at_door()
	if prompt.visible and not _faces_asked:
		_faces_asked = true
		_take_faces()
	if _day != null and house.visible:
		for lamp: BaseMaterial3D in _lamps:
			lamp.emission_energy_multiplier = lerpf(DayCycle.glow_by_day(lamp), DayCycle.glow_by_night(lamp), _day.night())
	_clock += delta
	if _ball != null:
		_ball.albedo_color = Color(1.0, 1.0, 1.0) * (1.15 + 0.35 * sin(_clock * 2.2))


## The faces on the lab's cards are photographed while the tamer stands at the door, so they are there when it opens.
func _take_faces() -> void:
	var titans: GameTitans = GameTitans.of(self)
	for mix: GameTitans.Titan in titans.fusions():
		MenuPortrait.prepare(self, [titans.get_titan(mix.fused_from[0]), titans.get_titan(mix.fused_from[1]), mix])


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept") and not event.is_echo() and at_door():
		get_viewport().set_input_as_handled()
		accept()


func accept() -> void:
	var router: GameRouter = GameRouter.of(self)
	if not at_door() or router.is_busy():
		return
	_leaving = true
	tamer.held = true
	router.go(SECTION)
