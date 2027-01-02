extends QuestPlay
## A film of the secret quests after "The Gray Egg" (that one: capture_quest.gd), a moment of each, played by the stick and the
## button on made-up saves. Not part of tests/check.sh. Recorded as capture_quest.gd is:
##   ... --script tests/story/capture_quests.gd -- --scene geese|boat|stones|pie|crates|kite|sneak|mirrors|stars|door|cure|egg

const BEATEN: Array = ["beat_pinch_1", "beat_lull_1", "beat_whist_1", "beat_tiptoe_1"]
const HUSH: Array[String] = ["gray-egg", "sleepy-bay", "upside-down-storehouse", "shh-tiptoe"]


func run() -> void:
	root.size = Vector2i(1920, 1080)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var scene: String = args[args.find("--scene") + 1]
	quest = "film-" + scene
	await call("film_" + scene)
	print("FILM TO %d at %d" % [Engine.get_frames_drawn(), Engine.get_physics_frames()])
	clear()
	finish()


## Opens the made-up save with the tamer at [x, z] of `area` looking `yaw`'s way, `what` done of quest `id`, `done` quests over.
func set_up(area: String, at: Array, yaw: float, id: String, what: Array, done: Array = [], more: Array = []) -> void:
	var save: Dictionary = tamer_in(area, at, 1 if area == "hearthfield" else 5, more, done)
	if not save.has("quests"):
		save["quests"] = {"done": {}, "follow": id}
	save["quests"]["done"][id] = what
	save["quests"]["follow"] = id
	save["place"]["yaw"] = yaw
	await begin(save)
	story().box.speed_override = 0.0
	for day: Node in screen().find_children("*", "DayCycle", true, false):
		(day as DayCycle).held = true
		(day as DayCycle).time = 0.44
		(day as DayCycle).apply()
	await press_button(JOY_BUTTON_PADDLE1)  # The words are a controller's.
	screen().camera().snap()
	await steps(40)


func roll() -> void:
	await steps(10)
	print("FILM FROM %d at %d" % [Engine.get_frames_drawn(), Engine.get_physics_frames()])


func seconds(time: float) -> void:
	await steps(roundi(time * Engine.physics_ticks_per_second))


func a() -> void:
	await press_button(JOY_BUTTON_A)


## Lets every line of the talk be read, then goes on, until the talk is over (or `lines` of it).
func read_on(time: float = 0.9, lines: int = 99) -> void:
	await until(func() -> bool: return story().box.is_open(), "a talk", 900)
	while story().box.is_open() and lines > 0:
		await until(func() -> bool: return not story().box.typing(), "the line", 900)
		await seconds(time)
		lines -= 1
		await a()
		await steps(6)


func look_to(yaw: float, down: float, time: float) -> void:
	var rig: ShoulderRig = screen().camera().rig
	var from: float = rig.yaw
	var from_down: float = rig.pitch
	var count: int = roundi(time * Engine.physics_ticks_per_second)
	for i: int in count:
		var u: float = smoothstep(0.0, 1.0, (i + 1.0) / count)
		rig.look(lerp_angle(from, yaw, u), lerpf(from_down, down, u))
		await physics_frame


func film_geese() -> void:
	await set_up("hearthfield", [-9.2, -42.4], 1.2, "peep-peep", ["started"])
	var babies: QuestLead = thing("peep-babies") as QuestLead
	# Two walk behind already.
	for i: int in 2:
		(babies.ones[i]["node"] as Node3D).global_position = here([-10.6 - i, -42.6])
		babies.ones[i]["is"] = QuestLead.Is.COMES
		babies.ones[i]["line"] = i
	look_to(-PI / 2.0 + 0.25, 16.0, 0.2)
	await steps(20)
	await roll()
	await walk_way([[-6.0, -42.0], [-3.25, -41.75], [0.0, -42.6]], "by the goose", func() -> bool: return story().box.is_open())
	await read_on(1.0)
	await seconds(1.6)


func film_boat() -> void:
	await set_up("shellport", [-2.8, -47.6], PI / 2.0, "lamp-riddle", ["started", "red", "green", "blue", "read", "lit"])
	await roll()
	var boat: QuestBoat = thing("lamp-boat") as QuestBoat
	await walk_to(boat._lamps["blue"].global_position, "to the blue lamp", func() -> bool: return boat.lamp_at(quests().feet()) == "blue")
	await seconds(1.3)
	await a()
	await until(func() -> bool: return boat.at_stop == 1, "the first stretch")
	await seconds(0.4)
	await a()
	await read_on(0.9)
	await seconds(1.0)


func film_stones() -> void:
	await set_up("shellport", [1.3, -37.2], 0.9, "sleepy-bay", ["started", "seen", "water"], ["gray-egg"], ["beat_pinch_1"])
	var stones: QuestStones = thing("bay-stones") as QuestStones
	await roll()
	for i: int in stones._nodes.size():
		await step_on(stones._nodes[i].global_position, "stone %d" % i, func() -> bool: return stones.lit.size() > i)
	await read_on(0.9, 2)
	await seconds(0.3)


func film_pie() -> void:
	await set_up("cinder-hollow", [9.6, 8.6], PI, "who-ate-the-pie", ["started", "looked"])
	var three: QuestPick = thing("pie-three") as QuestPick
	look_to(PI, 10.0, 0.2)
	await steps(20)
	await roll()
	await walk_to(three._nodes[2].global_position + Vector3(-0.2, 0.0, -1.1), "to Bo")
	await seconds(0.4)
	await a()
	await read_on(1.2)
	await seconds(0.4)


func film_crates() -> void:
	await set_up("cinder-hollow", [4.4, -21.3], -PI / 2.0, "upside-down-storehouse", ["started", "clock", "in"], ["gray-egg", "sleepy-bay"], ["beat_pinch_1", "beat_lull_1"])
	await roll()
	await walk_to(thing("store-door").global_position, "to the door", func() -> bool: return quests().prompt.visible)
	await seconds(0.7)
	await a()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	await until(func() -> bool: return doors.in_hidden() and doors.trip == BuildingDoors.Trip.INSIDE, "the room")
	var crates: QuestCrates = thing("store-crates") as QuestCrates
	await seconds(0.8)
	await walk_to(crates.spot_of(Vector2i(3, 9)), "to the crate", func() -> bool: return quests().prompt.visible)
	await seconds(1.0)
	for k: int in 2:
		await until(func() -> bool: return not crates.push_from(quests().feet()).is_empty() and quests().prompt.visible, "a push")
		await a()
		await seconds(0.8)
		if k == 0:
			await walk_to(crates.spot_of(Vector2i(3, 8)), "after it", func() -> bool: return not crates.push_from(quests().feet()).is_empty())
	await seconds(1.0)


func film_kite() -> void:
	await set_up("galecrest", [3.6, -40.6], 0.0, "runaway-kite", ["started", "seen"])
	var grid: QuestGrid = thing("kite-wheels") as QuestGrid
	for i: int in 5:
		if grid.data["cells"][i].has("right") and i > 0:
			grid.turns[i] = int(grid.data["cells"][i]["right"])
			grid._shown[i] = float(grid.turns[i])
	await roll()
	await walk_to(grid._nodes[0].global_position + Vector3(0.0, 0.0, 0.7), "to the wheel", func() -> bool: return quests().prompt.visible)
	await seconds(1.2)
	for k: int in 3:
		await a()
		await seconds(0.25)
	await until(func() -> bool: return story().box.is_open(), "Jasper", 2400)
	await read_on(1.0, 1)
	await seconds(0.3)


func film_sneak() -> void:
	await set_up("galecrest", [-11.5, -47.2], 0.0, "shh-tiptoe", ["started", "cave"], ["gray-egg", "sleepy-bay", "upside-down-storehouse"], ["beat_pinch_1", "beat_lull_1", "beat_whist_1"])
	await roll()
	await walk_to(thing("den-door").global_position, "to the cave", func() -> bool: return quests().prompt.visible)
	await seconds(0.5)
	await a()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	await until(func() -> bool: return doors.in_hidden() and doors.trip == BuildingDoors.Trip.INSIDE, "the cave")
	var guards: QuestSneak = thing("den-guards") as QuestSneak
	var middle: Vector3 = QuestRoom.origin("den")
	for i: int in 2:
		await until(func() -> bool: return absf((guards.guards[i]["node"] as Node3D).global_position.x - middle.x) > 2.9, "guard %d to be far" % i, 1500)
		await walk_to(middle + Vector3(0.0, 0.0, [4.4, -0.2][i]), "past %d" % i)
	await seconds(0.6)


func film_mirrors() -> void:
	await set_up("galecrest", [-11.5, -48.0], 0.0, "shh-tiptoe", ["started", "cave", "past", "seen"], ["gray-egg", "sleepy-bay", "upside-down-storehouse"], ["beat_pinch_1", "beat_lull_1", "beat_whist_1"])
	await until(func() -> bool: return quests().prompt.visible, "the cave's button")
	await a()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	await until(func() -> bool: return doors.in_hidden() and doors.trip == BuildingDoors.Trip.INSIDE, "the cave")
	var middle: Vector3 = QuestRoom.origin("den")
	await stand(middle + Vector3(0.6, 0.0, -1.4))
	screen().camera().snap()
	await steps(20)
	var grid: QuestGrid = thing("den-mirrors") as QuestGrid
	grid.turns[2] = 1
	grid.turns[3] = 0
	await roll()
	for i: int in 2:
		await walk_to(grid._nodes[i].global_position, "to mirror %d" % i, func() -> bool: return grid.piece_at(quests().feet()) == i)
		await seconds(0.7)
		var before: int = grid.turns[i]
		await until(func() -> bool: return quests().prompt.visible, "its button", 200)
		await a()
		await steps(4)
		if grid.turns[i] == before:
			await a()
		await seconds(0.7)
	await read_on(1.0, 4)


func film_stars() -> void:
	await set_up("starfall-summit", [6.6, -41.0], 0.3, "torn-star-map", ["started", "p1", "p2", "p3", "p4", "map"])
	var stars: QuestOrder = thing("star-stones") as QuestOrder
	await roll()
	for i: int in 7:
		await walk_to(stars._posts[i].global_position + Vector3(0.0, 0.0, 0.55), "to star %d" % i)
		await steps(6)
		await a()
		await steps(8)
	await seconds(0.8)
	await read_on(1.0, 2)


func film_door() -> void:
	await set_up("starfall-summit", [-14.6, -45.2 - 1.3], 0.0, "last-egg", ["started", "asked", "pinch", "last-friends-2-home", "last-friends-3-home", "last-friends-4-home"], HUSH, BEATEN)
	var friends: QuestLead = thing("last-friends") as QuestLead
	(friends.ones[0]["node"] as Node3D).global_position = here([-13.4, -45.6])
	friends.ones[0]["is"] = QuestLead.Is.COMES
	friends.ones[0]["line"] = 0
	await roll()
	await walk_to(here([-17.0, -46.4]), "to the hat", func() -> bool: return quests().prompt.visible)
	await seconds(1.1)
	await a()
	await read_on(1.1)
	await seconds(0.8)


func hideout(what: Array) -> void:
	await set_up("starfall-summit", [-14.6, -46.8], 0.0, "last-egg", ["started", "asked", "pinch", "open", "ready", "last-friends-1-home", "last-friends-2-home", "last-friends-3-home", "last-friends-4-home"] + what, HUSH,
			BEATEN + (["beat_quell_1"] if what.has("beaten") else []))
	await until(func() -> bool: return quests().prompt.visible, "the door's button")


func go_in() -> void:
	await a()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	await until(func() -> bool: return doors.in_hidden() and doors.trip == BuildingDoors.Trip.INSIDE, "the hideout")


func film_cure() -> void:
	await hideout(["read", "last-pot-1", "last-pot-2"])
	await roll()
	await go_in()
	var pot: QuestMix = thing("last-pot") as QuestMix
	await walk_to(pot._jars[0].global_position + Vector3(-0.4, 0.0, 0.95), "to red")
	await a()
	await seconds(0.3)
	await walk_way_in([Vector3(0.0, 0.0, 3.2)], "round")
	await walk_to(pot._jars[2].global_position + Vector3(0.2, 0.0, 0.95), "to blue")
	await a()
	await read_on(0.9, 2)
	await read_on(1.0, 3)


func walk_way_in(way: Array[Vector3], what: String) -> void:
	for at: Vector3 in way:
		await walk_to(QuestRoom.origin("hideout") + at, what)


func film_egg() -> void:
	await hideout(["read", "last-pot-1", "last-pot-2", "last-pot-3", "cure", "beaten"])
	await go_in()
	var nest: QuestNest = thing("last-nest") as QuestNest
	await stand(QuestRoom.origin("hideout") + Vector3(-1.9, 0.0, -2.6))
	screen().camera().snap()
	await steps(20)
	await roll()
	await walk_to(nest.global_position, "to the egg", func() -> bool: return quests().prompt.visible)
	await seconds(0.5)
	for k: int in 6:
		await a()
		await seconds(0.32)
	await read_on(0.9, 2)
	await read_on(1.1)
	await seconds(2.5)
