class_name HouseLife
extends Node3D
## Makes the town's houses (this node's children, built by scenes/story/build_story.gd) feel lived
## in: a few soft puffs of smoke rise from each chimney and drift with the wind (TownWind), and the
## front door swings open, onto a dark hall, when the tamer stands on the porch step for a moment,
## and closes again once it walks away. While it is open a tamer on foot can step into the doorway
## (the house's "Doorway" block is off) and BuildingDoors takes it inside; on the bike the doorway
## stays blocked and a small "Bike stays outside" shows. The door is the "Door" mesh in each house
## model, its origin on the hinge
## (scripts/story/blender/build_town_pieces.py). The windows' glow is set at import
## (scripts/story/piece_import.gd).

## How long the tamer stands on the step before the door opens, and how long it is away before it
## closes (seconds), so walking past does not flap the door.
const WAIT: float = 0.4
const CLOSE_DELAY: float = 0.5
## How far the door swings in (degrees, about its hinge, into the hall) and how long a full swing takes.
## Past 90 its free edge would cut into the hall's side wall (tests/story/test_house_life.gd checks it).
const OPEN_ANGLE: float = 88.0
const SWING_TIME: float = 0.7
## Where the smoke starts: just above the plain house's chimney cap, from its middle (the buildings'
## own models have no chimney that smokes).
const CHIMNEY_TOP: Vector3 = Vector3(1.4, 4.75, -1.0)
## The smoke: how strongly it rises, and how hard the wind pushes it between and in gusts (m/s²).
const SMOKE_LIFT: float = 0.1
const WIND_CALM: float = 0.12
const WIND_GUST: float = 0.5
## The doorway opens for walking in from this much open (0 shut, 1 wide open).
const PASSABLE: float = 0.9
## How far past the doorway's edges a tamer still counts as in it (its body's half width, less a hair).
const DOORWAY_REACH: float = 0.3
## What the bubble says when a rider stands at an open door.
const BIKE_TEXT: String = "Bike stays outside"
## Where the bubble floats: this high, a little out from the door's step.
const BUBBLE_HEIGHT: float = 2.75
const BUBBLE_OUT: float = 0.3

## A door starts to open, or has shut (StorySound plays the creak and the thud).
signal door_moved(house: Node3D, opening: bool)

## One shared look for every puff (a soft round dot), made once.
static var _puff: QuadMesh

var tamer: Node3D
## Each house's measures (TownLayout.house_shape()) and the building its door leads into, by child
## index: Hearthfield's from TownLayout.HOUSES when left empty; another place (PlaceArea) sets its own
## before this node is in the tree. A place with no houses has none of either.
var shapes: Array[Dictionary] = []
var buildings: Array[String] = []
## Per house: [house, its door, how open (0 to 1), opening or closing (target), seconds on the step,
## seconds away, its smoke (null without a chimney), its bubble, its Doorway block, its index].
var _houses: Array[Array] = []


func _ready() -> void:
	if tamer == null:
		tamer = get_node_or_null("../Tamer") as Node3D
	if tamer == null:
		push_error("HouseLife: no Tamer next to %s, so no door will open" % get_path())
	if shapes.is_empty() and get_child_count() > 0:
		for index: int in TownLayout.HOUSES.size():
			shapes.append(TownLayout.house_shape(index))
			buildings.append(str(TownLayout.HOUSES[index][3]))
	for index: int in get_child_count():
		var house: Node = get_child(index)
		BuildingList.cheap_shadows(house)
		var door: Node3D = house.find_child("Door", true, false) as Node3D
		if door == null:
			push_error("HouseLife: %s has no Door mesh (rebuild its model)" % house.name)
		var smoke: CPUParticles3D = null
		if bool(shapes[index]["plain"]):
			smoke = _smoke()
			house.add_child(smoke)
		var bubble: Label3D = _bubble()
		bubble.position = door_offset(index) + Vector3(0.0, BUBBLE_HEIGHT, BUBBLE_OUT)
		house.add_child(bubble)
		var doorway: CollisionShape3D = house.get_node_or_null("Doorway") as CollisionShape3D
		_houses.append([house, door, 0.0, 0.0, 0.0, 0.0, smoke, bubble, doorway, index])


## House `index`'s door, from its unturned middle, on the footprint's front edge.
func door_offset(index: int) -> Vector3:
	return Vector3(float(shapes[index]["door_x"]), 0.0, float(shapes[index]["front"]))


## Where house `index`'s doorway is in the world (where its door stands, at the door's middle) and
## which way is out of it (TownLayout.door_of for Hearthfield's).
func door_of(index: int) -> Array[Vector3]:
	var house: Node3D = get_child(index) as Node3D
	var at: Vector3 = house.to_global(Vector3(float(shapes[index]["door_x"]), 0.0, float(shapes[index]["wall"])))
	return [at, house.global_basis * Vector3.BACK]


## How open house `index`'s door is: 0 shut, 1 wide open (tests read this).
func door_open(index: int) -> float:
	return float(_houses[index][2])


## True while house `index`'s doorway is open to walk into (tests read this).
func doorway_open(index: int) -> bool:
	var doorway: CollisionShape3D = _houses[index][8]
	return doorway != null and doorway.disabled


## Puts house `index`'s door wide open at once, as if the tamer had just come out through it: it
## closes behind it once the tamer walks off the step (BuildingDoors).
func hold_open(index: int) -> void:
	var entry: Array = _houses[index]
	entry[2] = 1.0
	entry[3] = 1.0
	entry[4] = WAIT
	entry[5] = 0.0
	_update_door(entry, 0.0)


## House `index`'s chimney smoke, or null for a building without a chimney (tests read this).
func smoke_of(index: int) -> CPUParticles3D:
	return _houses[index][6] as CPUParticles3D


func _process(delta: float) -> void:
	var wind: Vector3 = TownWind.push(Time.get_ticks_msec() / 1000.0, WIND_CALM, WIND_GUST)
	for entry: Array in _houses:
		if entry[6] != null:
			(entry[6] as CPUParticles3D).gravity = wind + Vector3(0.0, SMOKE_LIFT, 0.0)
		_update_door(entry, delta)


func _update_door(entry: Array, delta: float) -> void:
	var house: Node3D = entry[0]
	var local: Vector3 = house.to_local(tamer.global_position) if is_instance_valid(tamer) else Vector3.INF
	var index: int = entry[9]
	var shape: Dictionary = shapes[index]
	var on_step: bool = TownLayout.step_and_hall_of(shape).has_point(local)
	entry[4] = float(entry[4]) + delta if on_step else 0.0
	entry[5] = 0.0 if on_step else float(entry[5]) + delta
	if float(entry[4]) >= WAIT:
		entry[3] = 1.0
	elif float(entry[5]) >= CLOSE_DELAY:
		entry[3] = 0.0
	var was: float = float(entry[2])
	var open: float = move_toward(was, float(entry[3]), delta / SWING_TIME)
	entry[2] = open
	var door: Node3D = entry[1]
	if door != null and (was == 0.0) != (open == 0.0):
		door_moved.emit(house, open > 0.0)
		if open > 0.0 and tamer is Tamer:
			(tamer as Tamer).act(Tamer.REACH)
	if door != null:
		door.rotation.y = deg_to_rad(OPEN_ANGLE) * ease(open, -2.0)
	var riding: bool = tamer is Tamer and (tamer as Tamer).is_riding()
	# A tamer already in the open doorway keeps it open while the door swings (blocking it would push
	# the tamer out through the wall); a shut doorway only opens with the door.
	var doorway: CollisionShape3D = entry[8]
	var in_doorway: bool = absf(local.x - float(shape["door_x"])) < float(shape["half"]) + DOORWAY_REACH \
			and local.z < float(shape["front"]) + DOORWAY_REACH and local.z > float(shape["wall"]) - float(shape["hall"]) - DOORWAY_REACH
	var passable: bool = door != null and not riding and (open >= PASSABLE or (doorway != null and doorway.disabled and in_doorway))
	if doorway != null and doorway.disabled != passable:
		doorway.set_deferred(&"disabled", passable)
	# No door (an old model): no bubble either, or it would speak over a door that never opens.
	(entry[7] as Label3D).visible = door != null and riding and open > PASSABLE


func _smoke() -> CPUParticles3D:
	var smoke := CPUParticles3D.new()
	smoke.name = "Smoke"
	smoke.position = CHIMNEY_TOP
	smoke.mesh = _puff_mesh()
	smoke.amount = 6
	smoke.lifetime = 4.5
	# Already puffing when the town opens.
	smoke.preprocess = 4.5
	smoke.randomness = 0.4
	smoke.direction = Vector3.UP
	smoke.spread = 12.0
	smoke.initial_velocity_min = 0.3
	smoke.initial_velocity_max = 0.5
	smoke.damping_min = 0.05
	smoke.damping_max = 0.1
	smoke.gravity = Vector3(0.0, SMOKE_LIFT, 0.0)
	smoke.angle_min = -180.0
	smoke.angle_max = 180.0
	smoke.scale_amount_min = 0.7
	smoke.scale_amount_max = 1.0
	var grow := Curve.new()
	grow.add_point(Vector2(0.0, 0.45))
	grow.add_point(Vector2(1.0, 1.0))
	smoke.scale_amount_curve = grow
	var fade := Gradient.new()
	fade.set_offset(0, 0.0)
	fade.set_color(0, Color(0.95, 0.95, 0.96, 0.0))
	fade.set_offset(1, 1.0)
	fade.set_color(1, Color(0.82, 0.82, 0.85, 0.0))
	fade.add_point(0.15, Color(0.94, 0.94, 0.95, 0.75))
	fade.add_point(0.6, Color(0.88, 0.88, 0.9, 0.45))
	smoke.color_ramp = fade
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return smoke


## A soft round dot that always faces the camera, coloured by each puff's colour.
static func _puff_mesh() -> QuadMesh:
	if _puff != null:
		return _puff
	var dot := Gradient.new()
	dot.set_color(0, Color(1.0, 1.0, 1.0, 1.0))
	dot.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	dot.add_point(0.45, Color(1.0, 1.0, 1.0, 0.8))
	var texture := GradientTexture2D.new()
	texture.gradient = dot
	texture.fill = GradientTexture2D.FILL_RADIAL
	texture.fill_from = Vector2(0.5, 0.5)
	texture.fill_to = Vector2(1.0, 0.5)
	texture.width = 64
	texture.height = 64
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	look.vertex_color_use_as_albedo = true
	look.albedo_texture = texture
	_puff = QuadMesh.new()
	_puff.size = Vector2(0.9, 0.9)
	_puff.material = look
	return _puff


func _bubble() -> Label3D:
	var bubble := Label3D.new()
	bubble.name = "Bubble"
	bubble.text = BIKE_TEXT
	bubble.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	bubble.font_size = 40
	bubble.pixel_size = 0.006
	bubble.outline_size = 14
	bubble.modulate = Color(1.0, 0.98, 0.92)
	bubble.outline_modulate = Color(0.16, 0.12, 0.2)
	bubble.no_depth_test = true
	bubble.visible = false
	return bubble
