extends DoorsKit
## The first town's doors, in and out at a run (DoorsKit.through), and what can get in the way of it.


func run() -> void:
	await open_story("doors-town")
	for index: int in doors().houses.buildings.size():
		await through(index, "town")
	await along_the_front_at_a_run()
	await from_the_side_with_the_view_turned()
	await someone_before_the_door()
	await right_round_in_the_doorway()
	await the_view_can_be_turned_all_the_way()
	await with_the_high_camera()


## Running along the house's front and turning in at the last moment: the door is well open by then.
func along_the_front_at_a_run() -> void:
	var out: Vector3 = doors().houses.door_of(3)[1]
	var aside: Vector3 = out.rotated(Vector3.UP, PI / 2.0)
	var step: Vector3 = doors().step_out_of(3)[0]
	await before(3, 0.0)
	tamer().place_at(step + out * 1.4 + aside * 3.0, 0.0)
	await steps(6)
	var way: Vector3 = (step - tamer().global_position).normalized()
	hold(way)
	await until(func() -> bool: return (tamer().global_position - step).dot(way) > -0.55)
	hold(-out)
	var open: float = 0.0
	for i: int in 200:
		if doors().trip != BuildingDoors.Trip.OUTSIDE:
			break
		open = doors().houses.door_open(3)
		await steps(1)
	check(doors().trip != BuildingDoors.Trip.OUTSIDE and open > 0.85, "from the side at a run the door is open before the tamer is in it (%.2f)" % open)
	let_go()
	doors()._back_in_town()


## Coming along the house's front with the view still that way: the push turned to the door goes on into the room.
func from_the_side_with_the_view_turned() -> void:
	var out: Vector3 = doors().houses.door_of(1)[1]
	await before(1, 2.0)
	screen().camera().rig.look(tamer().rotation.y + 1.3)
	await steps(4)
	hold(-out)
	check(await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE), "with the view turned to the side it goes in too")
	var at: Vector3 = tamer().global_position
	await steps(8)
	check(tamer().global_position.z < at.z + 0.01 and absf(tamer().global_position.x - at.x) < 0.3, "and the push goes on into the room (%s)" % (tamer().global_position - at))
	let_go()
	await steps(90)
	check(absf(screen().camera().rig.yaw) < 0.05, "the view has come round into the room (%.2f)" % screen().camera().rig.yaw)
	doors()._back_in_town()


## Someone stands where the tamer would come out: it comes out nearer the door, not in them.
func someone_before_the_door() -> void:
	var edge: Vector3 = doors().come_out_of(1)
	var other: StoryFigure = StoryFigure.make("someone", "girl", Color.WHITE)
	screen().get_node("World").add_child(other)
	other.global_position = edge
	await steps(3)
	check(doors().come_out_of(1).distance_to(edge) > 0.5, "someone before the door: it comes out nearer (%.2f m)" % doors().come_out_of(1).distance_to(edge))
	doors().start_inside("shop", BuildingDoors.room_arrival("shop"), PI)
	hold(Vector3.BACK)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.COMING_OUT)
	check(fits(), "and stands in no one")
	let_go()
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.OUTSIDE)
	check(doors().trip == BuildingDoors.Trip.OUTSIDE and doors().trips_out > 0, "outside")
	other.queue_free()
	await steps(3)


## Turning back while the view goes over: out again, once, and the town is all there.
func right_round_in_the_doorway() -> void:
	var out: Vector3 = doors().houses.door_of(0)[1]
	var trips: int = doors().trips_in
	await before(0, 2.0)
	hold(-out)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.COMING_IN)
	_push = -_push
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.COMING_OUT)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.OUTSIDE)
	await steps(30)
	let_go()
	check(doors().trips_in == trips + 1 and doors().trip == BuildingDoors.Trip.OUTSIDE and doors().outdoors_shown(), "right round in the doorway leads out again (%d trips in)" % (doors().trips_in - trips))


## The player's hand on the view through a door: it is never let go of.
func the_view_can_be_turned_all_the_way() -> void:
	await before(1, 2.0)
	hold(-doors().houses.door_of(1)[1])
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.COMING_IN)
	var yaw: float = screen().camera().rig.yaw
	screen().camera().rig.turn_by(Vector2(-120.0, 0.0))
	await steps(20)
	check(absf(angle_difference(screen().camera().rig.yaw, yaw)) > 0.3, "the view turns at once, while the street still melts away")
	let_go()
	doors()._back_in_town()


func with_the_high_camera() -> void:
	screen().camera().set_style(FollowCamera.HIGH)
	await before(1, 2.0)
	hold(-doors().houses.door_of(1)[1])
	check(await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE), "the high camera goes in too")
	check(screen().camera().global_position.distance_to(tamer().global_position) < 14.0, "and frames the room")
	hold(Vector3.BACK)
	check(await until(func() -> bool: return doors().trip == BuildingDoors.Trip.OUTSIDE), "and out")
	let_go()
