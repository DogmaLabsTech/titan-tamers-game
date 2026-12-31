class_name DoorsKit
extends GameTest
## Going through doors as a player does, one push held on the stick, watching every step for what the player would feel:
## a stop, a moment without say over the tamer, a jump of the camera round it (test_doors_town, test_doors_places).

const LIMIT: float = 6.0
## The slowest the tamer may get running up to a door and in (m/s), once it is going.
const SLOWEST: float = 2.5
## The furthest the camera may jump round the tamer, and turn, in one step on the way in (m, degrees).
const JUMP: float = 1.0
const TURN: float = 8.0

var _push: Vector2 = Vector2.ZERO


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func tamer() -> Tamer:
	return screen().tamer()


func open_story(file: String) -> void:
	GameRouter.of(root).fade_time = 0.0
	GameSave.of(root).use_file("user://tests/%s/%s.json" % [ProjectSettings.globalize_path("res://").md5_text().substr(0, 12), file])
	await GameRouter.of(root).go("story")
	await wait_frames(5)


func steps(count: int) -> void:
	for i: int in count:
		screen().stick().vector = _push
		await physics_frame


func until(done: Callable) -> bool:
	for i: int in int(LIMIT * Engine.physics_ticks_per_second):
		if done.call():
			return true
		await steps(1)
	return done.call()


## The stick that walks the world's way `way` in the view as it is now.
func hold(way: Vector3) -> void:
	_push = Vector2(way.x, way.z).normalized().rotated(tamer().view_yaw)


func let_go() -> void:
	_push = Vector2.ZERO


## Stands the tamer `far` metres before house `index`'s step, looking at its door.
func before(index: int, far: float) -> void:
	let_go()
	var step: Array = doors().step_out_of(index)
	tamer().place_at((step[0] as Vector3) + doors().houses.door_of(index)[1] * far, float(step[1]) + PI)
	screen().camera().snap()
	# From behind the tamer, whatever stands there.
	if screen().camera().rig != null:
		screen().camera().rig.look(tamer().rotation.y)
	await steps(6)


## Runs in at house `index`'s door and out again, checking all the way.
func through(index: int, where: String) -> void:
	var houses: HouseLife = doors().houses
	var building: String = houses.buildings[index]
	var name: String = "%s, %s" % [where, building]
	var out: Vector3 = houses.door_of(index)[1]
	await before(index, 2.6)
	# A little to one side of the door, as players come: it is found all the same.
	tamer().place_at(tamer().global_position + out.rotated(Vector3.UP, PI / 2.0) * (0.45 if index % 2 == 0 else -0.45), tamer().rotation.y)
	await steps(20)
	check((houses.get_child(index).get_node("DoorHint") as DoorHint).visible, "%s: an arrow shows the way in" % name)
	hold(-out)
	var camera: FollowCamera = screen().camera()
	var slowest: float = INF
	var held: int = 0
	var jump: float = 0.0
	var turn: float = 0.0
	var eye: Vector3 = camera.global_position - tamer().drawn_position()
	var look: Vector3 = camera.global_basis.z
	var ran: int = 0
	var outdoors: bool = true
	while doors().trip != BuildingDoors.Trip.INSIDE and ran < LIMIT * 60.0:
		await steps(1)
		if outdoors and doors().trip != BuildingDoors.Trip.OUTSIDE:
			# Every room's door is south: the view is measured from the door, whichever way the house stands.
			outdoors = false
			eye = eye.rotated(Vector3.UP, -atan2(out.x, out.z))
			look = look.rotated(Vector3.UP, -atan2(out.x, out.z))
		ran += 1
		held += 1 if tamer().held else 0
		var eye_now: Vector3 = camera.global_position - tamer().drawn_position()
		if doors().trip == BuildingDoors.Trip.OUTSIDE:
			hold(-out)  # As a player does when the view turns a little on the way.
			if ran > 25:
				slowest = minf(slowest, tamer().ground_speed())
		else:
			jump = maxf(jump, eye_now.distance_to(eye))
			turn = maxf(turn, rad_to_deg(camera.global_basis.z.angle_to(look)))
		eye = eye_now
		look = camera.global_basis.z
	let_go()
	check(doors().trip == BuildingDoors.Trip.INSIDE and doors().building == building, "%s: running at the door leads in" % name)
	check(held == 0, "%s: the player never loses the tamer on the way in (%d steps)" % [name, held])
	check(slowest > SLOWEST, "%s: the door is open in time, nothing stops the run (%.1f m/s)" % [name, slowest])
	check(jump < JUMP and turn < TURN, "%s: the camera goes in along with it (%.2f m, %.1f degrees in one step)" % [name, jump, turn])
	var room: Vector3 = tamer().global_position - BuildingList.room_origin(building)
	check(absf(room.x) < 4.5 and absf(room.z) < BuildingList.room_size(building).y / 2.0, "%s: it is in the room (%s)" % [name, room])
	tamer().place_at(BuildingDoors.room_arrival(building) + Vector3(1.3 if index % 2 == 0 else -1.3, 0.0, 0.0), PI)
	await steps(3)
	hold(Vector3.BACK)
	held = 0
	while doors().trip != BuildingDoors.Trip.COMING_OUT and ran < LIMIT * 120.0:
		await steps(1)
		ran += 1
		held += 1 if tamer().held else 0
	check(fits(), "%s: there is room where the tamer comes out" % name)
	var at: Vector3 = tamer().global_position
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.OUTSIDE)
	check(held == 0 and not tamer().held, "%s: nor on the way out" % name)
	await steps(6)
	check((tamer().global_position - at).dot(out) > 0.5, "%s: the push goes on leading away from the door (%.2f m)" % [name, (tamer().global_position - at).dot(out)])
	check((-camera.global_basis.z * Vector3(1.0, 0.0, 1.0)).normalized().dot(out) > 0.9, "%s: the camera looks away from the door, from behind the tamer" % name)
	let_go()
	await until(func() -> bool: return houses.door_open(index) == 0.0)
	check(houses.door_open(index) == 0.0 and not houses.doorway_open(index), "%s: the door shuts after it" % name)
	check(doors().outdoors_shown() and not tamer().indoors and doors().trip == BuildingDoors.Trip.OUTSIDE, "%s: outside again" % name)


## Whether nothing solid stands in the tamer.
func fits() -> bool:
	var body: CollisionShape3D = tamer().get_node("Shape") as CollisionShape3D
	var query := PhysicsShapeQueryParameters3D.new()
	var slim: CapsuleShape3D = body.shape.duplicate() as CapsuleShape3D
	slim.radius -= 0.04
	slim.height -= 0.08
	query.shape = slim
	query.transform = Transform3D(Basis(), body.global_position + Vector3.UP * 0.06)
	query.collision_mask = tamer().collision_mask
	query.exclude = [tamer().get_rid()]
	return tamer().get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()
