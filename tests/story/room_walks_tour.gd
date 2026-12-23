extends RoomWalkKit
## A video of the tamer walking all four rooms by the stick (RoomWalkKit's walks at the game's own
## speed): in from the door, to every place the player wants to reach, and out again. Not a test
## (the check does not run it: its name does not start with test_). Uses a made-up save of its own.
## Run on a hidden screen, from the repo root:
##   xvfb-run -a -s "-screen 0 960x720x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 960x720 --fixed-fps 30 --write-movie <file.avi> --script tests/story/room_walks_tour.gd
## `-- --only <name>` walks that building's room only.


func run() -> void:
	router = GameRouter.of(root)
	var save_file: String = made_up_save()
	await router.go("story")
	await steps(5)
	if screen() == null:
		push_error("room_walks_tour: Story Mode did not open")
		return
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var only: int = args.find("--only")
	var names: Array[String] = BuildingList.NAMES.duplicate()
	if only >= 0:
		if only + 1 >= args.size() or not args[only + 1] in BuildingList.NAMES:
			push_error("room_walks_tour: --only takes one of %s" % [BuildingList.NAMES])
			return
		names = [args[only + 1]]
	for name: String in names:
		use_building(name)
		await walk_to_every_target()
		await steps(STEPS_PER_SECOND)
	clear(save_file)
