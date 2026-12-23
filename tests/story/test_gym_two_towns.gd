extends GymPlayKit
## Two gyms in one go: out of Hazel's door while Fern's gate still swings and Fern walks off, and in
## again at once; then Marlo's gym, with its own colours, members, gates and titans on the benches.


func run() -> void:
	place = GamePlaces.HEARTHFIELD
	gym_id = GameGyms.FIRST
	for id: String in GameGyms.ORDER:
		var seats: Array = seats_of(id)
		check(seats.size() == 4 and seats.all(func(t: String) -> bool: return TitanModel.has_model(t) and seats.count(t) == 1),
				"%s: four different titans to sit on the benches (%s)" % [id, seats])
	if await open_gym("two-towns", 1, []):
		party().set_flag(GymLife.HELLO + gym_id)
		await out_at_once_and_in_again()
		await on_to_the_next_gym()
	finish()


func out_at_once_and_in_again() -> void:
	await come_in(PAD)
	party().set_flag("beat_gym_fern")
	await until(func() -> bool: return gym().open_gates == 1, "Fern's gate to open")
	check(gym().figure_of(0).collision_layer == 0, "Fern is on the way off the carpet")
	# From the door's own sill, so the trip out is over well before Fern's walk is.
	screen().tamer().place_at(BuildingDoors.room_arrival("gym") + Vector3(0.0, 0.0, BuildingDoors.ROOM_ARRIVE + BuildingDoors.LEAVE_PAST + 0.05), PI)
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.OUTSIDE, "the tamer to be out of the gym")
	story()._last_feet = screen().tamer().global_position
	var walking: float = off_their_spot(0)
	doors().start_inside("gym", BuildingDoors.room_arrival("gym"), 0.0)
	await steps(2)
	check(walking > 0.3 and off_their_spot(0) < 0.05, "in again at once, Fern stands beside the carpet (%.2f m off it before, %.2f now)" % [walking, off_their_spot(0)])
	check(gym().open_gates == 1 and not shut(0) and shut(1), "Fern's gate is open, Moss's shut")
	await until(func() -> bool: return gym().figure_of(0).collision_layer != 0, "Fern to be solid again")
	check(off_their_spot(0) < 0.05, "Fern stays there (%.2f m off)" % off_their_spot(0))
	check(seated() == seats_of(gym_id), "their titans on the benches (%s)" % [seated()])


func on_to_the_next_gym() -> void:
	await out_of_room()
	gym_id = "tide"
	party().set_flag(GymLife.HELLO + gym_id)
	await be_in(GamePlaces.place_of_gym(gym_id))
	await calm_after_talk()
	await come_in(PAD)
	check(gym().gym == gym_id and dressed(), "Marlo's gym in its own colours, with its own members")
	check(gym().open_gates == 0 and shut(0) and shut(1), "its gates are shut")
	check(seated() == seats_of(gym_id), "its members' own titans on the benches (%s)" % [seated()])


## How far member `i` is from where they stand once beaten (across the floor, m).
func off_their_spot(i: int) -> float:
	var off: Vector3 = gym().figure_of(i).global_position - gym()._spot("Aside", i)
	return Vector2(off.x, off.z).length()


## The titans on the benches now, and those who should be: each member's two, or a guest.
func seated() -> Array:
	return gym()._fans.map(func(fan: Node3D) -> String: return fan.get_meta(&"titan"))


func seats_of(id: String) -> Array:
	var guests: Array = GymLife.GUESTS.get(str(GameGyms.of(id)["type"]), []).duplicate()
	var out: Array = []
	for member: Dictionary in GameGyms.members_of(id):
		var theirs: Array = (member["team"] as Array).map(func(t: Array) -> String: return t[0]).filter(func(t: String) -> bool: return not t in GymLife.NOT_SEATED)
		while theirs.size() < 2 and not guests.is_empty():
			theirs.append(guests.pop_front())
		out.append_array(theirs)
	return out
