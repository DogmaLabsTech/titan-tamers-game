extends GymPlayKit
## A tamer who runs in at a gym's door is met by its first member however long the view takes to change: on a slow
## frame (the room's first picture) the tamer already stands beside them when the room begins. Each gym in turn, a
## phase each: the push let go on the way, so the member waits for the next one; then the push held all the way, so
## they come at once.

const UP := Vector2(0.0, -1.0)
## How near the member the tamer gets before the view has changed (m): the two all but touch.
const BESIDE: float = 0.9


func run() -> void:
	gym_id = GameGyms.ORDER[phase() - 1]
	place = GamePlaces.place_of_gym(gym_id)
	if await open_gym("walk-in-" + gym_id, phase(), []):
		await let_go_on_the_way()
		party().set_flag(GymLife.HELLO + gym_id)
		await pushed_all_the_way()
	if phase() < GameGyms.ORDER.size():
		next_phase()
	finish()


## In at the gym's door by a push held on until the tamer is beside the first member, the view changing all that time.
func run_in_slowly() -> void:
	if doors().is_inside():
		await out_of_room()
	var index: int = doors().houses.buildings.find("gym")
	var step: Array = doors().step_out_of(index)
	screen().tamer().place_at(step[0], float(step[1]) + PI)
	screen().camera().snap()
	await steps(2)
	var out: Vector3 = doors().houses.door_of(index)[1]
	await push(PAD, Vector2(-out.x, -out.z))
	for i: int in WALK_STEPS:
		if doors().trip == BuildingDoors.Trip.COMING_IN:
			doors()._change._gone = 0.0
			if here().z < gym().figure_of(0).position.z + BESIDE:
				break
		await physics_frame
	check(doors().trip == BuildingDoors.Trip.COMING_IN and here().z < gym().figure_of(0).position.z + GymLife.SPOT, "the tamer is beside the first member before the view has changed (%s)" % here())


func let_go_on_the_way() -> void:
	await run_in_slowly()
	await let_go()
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "the gym to open")
	await read(PAD, "the leader's welcome")
	await calm()
	await steps(40)
	check(not story().busy() and fight() == null, "nobody starts on a tamer who stands still")
	await a_member(PAD, 0)
	party().flags.erase("beat_" + str(GameGyms.members_of(gym_id)[0]["id"]))


func pushed_all_the_way() -> void:
	var who: String = GameGyms.members_of(gym_id)[0]["name"]
	await run_in_slowly()
	check(await until(func() -> bool: return story().box.is_open(), who + " to speak"), "%s meets a tamer who runs right up" % who)
	await let_go()
	check((await read(PAD, who + "'s lines")).contains(who + ": "), "%s says who they are" % who)
