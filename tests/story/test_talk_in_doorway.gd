extends ChapterKit
## A tip that starts just as the tamer steps into an open doorway: the tamer stands still until it is read, then goes in.
## Made-up save of its own, never the player's.

## The tip starts when the tamer is this close to the door (m), so the step it is on takes it past the door's edge.
const CLOSE: float = 0.4


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	file = "user://tests/%s/talk-in-doorway.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	write({"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": [], "flags": ["met_rowan", "tip_move", "tip_shop", "tip_bag"],
		"fighters": team(2, 6)})
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	story().box.speed_override = 8.0
	await calm()
	for house: int in 2:
		await step_in_as_a_tip_starts(house)
	clear()
	finish()


func step_in_as_a_tip_starts(house: int) -> void:
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	var tamer: Tamer = screen().tamer()
	var step: Array = doors.step_out_of(house)
	var door: Array[Vector3] = doors.houses.door_of(house)
	await stand(step[0], float(step[1]) + PI)
	screen().camera().snap()
	await until(func() -> bool: return doors.houses.doorway_open(house), "door %d to open" % house)
	party().flags.erase("tip_bike")
	tilt(-door[1].z)
	await until(func() -> bool: return (tamer.global_position - door[0]).dot(door[1]) < CLOSE, "the tamer to reach door %d" % house)
	# The bike tip is due after a walk: its last step is this one.
	var bike: int = story().book.tips.find_custom(func(tip: Dictionary) -> bool: return tip["id"] == "bike")
	story()._distance["tip%d" % bike] = float(story().book.tips[bike]["meters"])
	await until(func() -> bool: return story().box.is_open(), "the tip at door %d" % house)
	var free: int = 0
	for i: int in 60:
		await physics_frame
		if not tamer.held:
			free += 1
	check(free == 0, "house %d: the tamer stands still under the tip (free for %d steps of 60)" % [house, free])
	check(story().box.is_open() and doors.trip == BuildingDoors.Trip.OUTSIDE, "house %d: it does not go in before the tip is read" % house)
	await talk_through("the tip at door %d" % house)
	await until(func() -> bool: return doors.trip == BuildingDoors.Trip.INSIDE, "the tamer to go in once it is read")
	tilt(0.0)
	await calm()
	check(doors.building == doors.houses.buildings[house] and not tamer.held, "house %d: then it goes in and walks again" % house)
	await out_of_room()
	await calm()


func tilt(along: float) -> void:
	var stick := InputEventJoypadMotion.new()
	stick.axis = JOY_AXIS_LEFT_Y
	stick.axis_value = signf(along)
	Input.parse_input_event(stick)
