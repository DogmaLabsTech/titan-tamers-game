extends SceneTree
## Stills of each building from the tamer's place on its door path (the follow camera at rest), by
## day (noon) and by night (midnight), door shut (the tamer back on the path) and open (the tamer on
## the step, the door swung in). Not a test (the check does not run it); run it on a hidden
## screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --script tests/story/buildings_stills.gd -- --out <dir>
## Saves <dir>/<name>-<day|night>-<shut|open>.png for every building, then quits.

## How far out of its door the tamer stands (m): on the path (door shut) and on the step (door open).
const SHUT_OUT: float = 2.6
const OPEN_OUT: float = 0.9
## Frames to let run before a shot (the camera settles, the light is applied, the door has opened
## or shut: HouseLife.WAIT, its swing and CLOSE_DELAY).
const SETTLE: int = 120


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var at: int = args.find("--out")
	var out_dir: String = args[at + 1] if at >= 0 and at + 1 < args.size() else "user://stills"
	DirAccess.make_dir_recursive_absolute(out_dir)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	var screen: StoryScreen = current_scene as StoryScreen
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	for i: int in TownLayout.HOUSES.size():
		var name: String = str(TownLayout.HOUSES[i][3])
		var door: Array[Vector3] = TownLayout.door_of(i)
		for hour: Array in [["day", 0.5], ["night", 0.0]]:
			for door_state: Array in [["shut", SHUT_OUT], ["open", OPEN_OUT]]:
				day.time = float(hour[1])
				day.apply()
				screen.tamer().place_at(door[0] + door[1] * float(door_state[1]), 0.0)
				screen.camera().snap()
				# Until the door has finished opening or shutting (HouseLife runs in _process), at most
				# SETTLE frames on, and never fewer than the camera needs to settle.
				var houses: HouseLife = screen.get_node("World/Houses") as HouseLife
				var want: float = 1.0 if door_state[0] == "open" else 0.0
				for f: int in SETTLE * 4:
					await process_frame
					if f >= SETTLE and houses.door_open(i) == want:
						break
				if houses.door_open(i) != want:
					push_warning("%s %s: the door is %.2f open, not %s" % [name, hour[0], houses.door_open(i), door_state[0]])
				var file: String = "%s/%s-%s-%s.png" % [out_dir, name, hour[0], door_state[0]]
				root.get_texture().get_image().save_png(file)
				print("saved %s (door open %.2f)" % [file, (screen.get_node("World/Houses") as HouseLife).door_open(i)])
	quit()
