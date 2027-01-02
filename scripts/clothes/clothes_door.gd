class_name ClothesDoor
extends Node
## The clothing shop's wagon in Hearthfield, at the east end of the path that crosses the town (assets/clothes/shop-wagon.glb,
## built by scripts/clothes/blender/build_shop_wagon.py). By its steps stands a button, "Clothing Shop" (tap or click it, or
## Enter, Space or the controller's A), which opens the shop's screen (scripts/clothes/clothes_shop.gd); its Back comes back to
## the same spot (StoryPlace keeps it). Put into Story Mode by StoryScreen; like the lab's (LabDoor), but its own door swings.

const WAGON: String = "res://assets/clothes/shop-wagon.glb"
const SECTION: String = "clothes"
## Where it stands, how it is turned (its front looks west, along the path), and where the tamer stands to go in.
const SPOT: Vector3 = Vector3(15.3, 0.0, -2.0)
const TURN: float = -PI / 2.0
const STEP: Vector3 = Vector3(13.45, 0.0, -2.35)
const REACH: float = 1.5
## What is in the tamer's way, by its own axes: [middle, size].
const WALLS: Array[Array] = [
	[Vector3(0.0, 1.35, -0.075), Vector3(2.88, 2.7, 1.95)],
	[Vector3(-0.63, 0.4, 1.165), Vector3(0.58, 0.8, 0.53)],
	[Vector3(0.1, 0.35, 1.11), Vector3(0.4, 0.7, 0.42)],
]
## On the ground, everything with it: [middle, size] in the town's axes, for what else is put there.
const GROUND: Array[Vector3] = [Vector3(15.11, 0.0, -2.0), Vector3(2.48, 0.0, 2.88)]
## The hole its door leaves in the front wall (across and up, by its own axes).
const DOORWAY: Rect2 = Rect2(-1.04, 0.42, 0.76, 1.7)
## How far its door swings open for the tamer (radians), and how fast.
const AJAR: float = -1.0
const SWING: float = 5.0

var screen: StoryScreen
var tamer: Tamer
var wagon: Node3D
var prompt: Button
var _door: Node3D
var _doors: BuildingDoors
var _life: BattleLife
var _walls: StaticBody3D
## Its windows and lanterns: they come on with the town's lamps (DayCycle knows only the town's own houses).
var _lamps: Array[BaseMaterial3D] = []
var _day: DayCycle
var _leaving: bool = false


static func attach(story: StoryScreen) -> ClothesDoor:
	var door := ClothesDoor.new()
	door.name = "ClothesDoor"
	door.screen = story
	story.add_child(door)
	return door


func _ready() -> void:
	tamer = screen.tamer()
	_doors = screen.get_node("Doors") as BuildingDoors
	_life = screen.get_node("BattleLife") as BattleLife
	_day = screen.get_node_or_null("World/DayCycle") as DayCycle
	_build_wagon()
	var layer := CanvasLayer.new()
	layer.name = "ClothesHud"
	layer.layer = 10
	add_child(layer)
	prompt = Button.new()
	prompt.name = "EnterClothes"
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


func _build_wagon() -> void:
	# (The wagon is painted at import, as the town's houses are: house_import.gd.)
	wagon = (load(WAGON) as PackedScene).instantiate() as Node3D
	wagon.name = "ClothesWagon"
	wagon.position = SPOT
	wagon.rotation.y = TURN
	_door = wagon.find_child("Door", true, false) as Node3D
	_lamps = DayCycle.glow_materials(wagon)
	_walls = StaticBody3D.new()
	_walls.name = "Walls"
	for wall: Array in WALLS:
		var shape := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = wall[1]
		shape.shape = box
		shape.position = wall[0]
		_walls.add_child(shape)
	wagon.add_child(_walls)
	wagon.add_child(_lamplight())
	screen.get_node("World").add_child(wagon)
	var words := Label3D.new()
	words.name = "ClothesSign"
	words.text = GameRouter.TITLES[SECTION]
	words.font_size = 56
	words.pixel_size = 0.006
	words.outline_size = 16
	words.modulate = Color(1.0, 0.97, 0.88)
	words.outline_modulate = Color(0.16, 0.12, 0.2)
	words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	words.position = Vector3(0.0, 3.62, 0.6)
	wagon.add_child(words)


## What is seen through the open door: the warm light inside.
func _lamplight() -> MeshInstance3D:
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1.0, 0.72, 0.38))
	ramp.set_color(1, Color(0.36, 0.17, 0.10))
	var glow := GradientTexture2D.new()
	glow.gradient = ramp
	glow.fill = GradientTexture2D.FILL_RADIAL
	glow.fill_from = Vector2(0.6, 0.25)
	glow.fill_to = Vector2(0.6, 1.0)
	glow.width = 32
	glow.height = 64
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.albedo_texture = glow
	var pane := MeshInstance3D.new()
	pane.name = "Lamplight"
	var quad := QuadMesh.new()
	quad.size = DOORWAY.size
	pane.mesh = quad
	pane.material_override = paint
	pane.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	pane.position = Vector3(DOORWAY.get_center().x, DOORWAY.get_center().y, 0.655)
	return pane


## True when the tamer stands by the door, free to go in (as PlaceTravel.at_sign: on foot or riding, nothing else going on, no
## one near to talk to).
func at_door() -> bool:
	if _leaving or not wagon.visible or _doors.trip != BuildingDoors.Trip.OUTSIDE or tamer.held:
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
	_walls.collision_layer = 1 if wagon.visible else 0
	if _leaving and not GameRouter.of(self).is_busy():
		_leaving = false  # The shop did not open: give the tamer back.
		tamer.held = false
	prompt.visible = at_door()
	if wagon.visible and _door != null:
		_door.rotation.y = lerpf(_door.rotation.y, AJAR if prompt.visible or _leaving else 0.0, 1.0 - exp(-SWING * delta))
	if _day != null and wagon.visible:
		for lamp: BaseMaterial3D in _lamps:
			lamp.emission_energy_multiplier = lerpf(DayCycle.glow_by_day(lamp), DayCycle.glow_by_night(lamp), _day.night())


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
