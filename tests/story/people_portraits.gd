extends SceneTree
## Portraits of the story's people (StoryFigure) where they stand in the game: each one's face, whole
## body and back, and the game's own camera, at a held time of day. Not a test (the check does not
## run it); on a hidden screen, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 683x1024 --fixed-fps 30 \
##     --script tests/story/people_portraits.gd -- --out-dir <dir> [--time 0.5] [--who bramble,healer]
##     [--shots face,front,back,game] [--clip walk] [--at 0.3]
## --time is DayCycle's (0 midnight, 0.5 noon, 0.8 dusk). For the Mobile renderer use
## --rendering-method mobile --rendering-driver vulkan instead of opengl3. --who takes person ids, the
## gyms' members (gym_moss) and leaders (hazel), and "healer". --clip and --at (a share of it) freeze a
## clip there; without them each plays its idle. Writes <dir>/<who>-<shot>.png.

## shot: [eye from the feet, look at from the feet, fov] with the person's front along -z.
const SHOTS: Dictionary[String, Array] = {
	"face": [Vector3(0.32, 1.5, -1.0), Vector3(0.0, 1.42, 0.0), 30.0],
	"front": [Vector3(0.95, 1.35, -3.0), Vector3(0.0, 0.82, 0.0), 36.0],
	"side": [Vector3(3.1, 1.2, -0.2), Vector3(0.0, 0.82, 0.0), 36.0],
	"back": [Vector3(-1.1, 1.6, 2.9), Vector3(0.0, 0.82, 0.0), 36.0],
	"game": [Vector3.ZERO, Vector3.ZERO, 0.0],
}
const SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub"}], "badges": [], "flags": ["met_rowan", "gym_hello_first"]}'
const SETTLE: int = 24
const ROOM_KEEPERS: Dictionary[String, String] = {"healer": "Medical"}

var screen: StoryScreen
var story: StoryLife
var camera: Camera3D


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _frames(count: int) -> void:
	for n: int in count:
		await process_frame


func _run() -> void:
	var out: String = _arg("--out-dir", "")
	if out.is_empty():
		push_error("usage: -- --out-dir <dir> [--time 0.5] [--who bramble,healer] [--shots face,front]")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	StoryLife.in_scripts = true
	var file: String = "user://tests/people-portraits-%d.json" % OS.get_process_id()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var save: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	save.store_string(SAVE)
	save.close()
	GameSave.of(root).use_file(file)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	screen = current_scene as StoryScreen
	story = screen.get_node("StoryLife") as StoryLife
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = fposmod(_arg("--time", "0.5").to_float(), 1.0)
	day.apply()
	camera = Camera3D.new()
	screen.get_node("World").add_child(camera)
	var shots: PackedStringArray = _arg("--shots", ",".join(SHOTS.keys())).split(",")
	for who: String in _arg("--who", "bramble,thistle,healer,hazel").split(","):
		await _portraits(who, shots, out)
	StoryLife.in_scripts = false
	DirAccess.remove_absolute(file)
	quit(0)


## Brings the tamer to `who`'s place and saves their pictures.
func _portraits(who: String, shots: PackedStringArray, out: String) -> void:
	var person: Node3D = await _go_to(who)
	if person == null:
		push_error("people_portraits: nobody called %s" % who)
		return
	print("%s stands at %s in %s, drawn: %s" % [who, person.global_position, person.get_parent().name, person.is_visible_in_tree()])
	var turned: bool = not person is StoryFigure  # A room's keeper looks along +z.
	var front: Basis = person.global_transform.basis.orthonormalized() * Basis(Vector3.UP, PI if turned else 0.0)
	var clip: String = _arg("--clip", "")
	if not clip.is_empty():
		for found: Node in person.find_children("*", "AnimationPlayer", true, false):
			var player := found as AnimationPlayer
			if player.has_animation(clip):
				player.play(clip)
				player.seek(player.get_animation(clip).length * _arg("--at", "0.0").to_float(), true)
				player.pause()
	for shot: String in shots:
		var how: Array = SHOTS[shot]
		_only_the_world()
		if shot == "game":
			screen.tamer().place_at(person.global_position + front * Vector3(0.0, 0.0, -1.3))
			screen.camera().snap()
			screen.camera().make_current()
		else:
			camera.fov = float(how[2])
			camera.look_at_from_position(person.global_position + front * (how[0] as Vector3), person.global_position + front * (how[1] as Vector3))
			camera.make_current()
		await _frames(SETTLE)
		await RenderingServer.frame_post_draw
		var path: String = "%s/%s-%s.png" % [out, who, shot]
		var err: Error = root.get_texture().get_image().save_png(path)
		print("saved " + path if err == OK else "could not save %s (%s)" % [path, error_string(err)])


func _go_to(who: String) -> Node3D:
	var doors: BuildingDoors = screen.get_node("Doors") as BuildingDoors
	var rooms: RoomLife = screen.get_node("RoomLife") as RoomLife
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	if doors.is_inside():  # out again at once, as BuildingDoors does behind its veil
		doors._show_outdoors(true)
		screen.tamer().indoors = false
		screen.camera().room = null
		doors._arrive(BuildingDoors.Trip.OUTSIDE)
	if ROOM_KEEPERS.has(who):
		doors.start_inside("medical", BuildingDoors.room_arrival("medical"), 0.0)
		await _frames(30)
		return rooms.keeper_of(ROOM_KEEPERS[who])
	var member: bool = who.begins_with("gym_")
	var data: Dictionary = story.book.who(who)
	var place: String = ""
	for gym: String in GameGyms.MEMBERS:
		for one: Dictionary in GameGyms.MEMBERS[gym]:
			if str(one["id"]) == who:
				for area: String in GamePlaces.ORDER:
					if str(GameGyms.of(gym).get("leader", "")) == str(story.book.who(story.leader_of(area)).get("name", "")):
						place = area
	if place.is_empty():
		place = StoryLife.area_of(data)
	if place != story.area():
		travel.go_now(place)
		await _frames(60)
	var where: String = str(data.get("where", ""))
	if member or where == "counter:gym":
		doors.start_inside("gym", BuildingDoors.room_arrival("gym"), 0.0)
		await _frames(30)
		return story.figures.get(who) if member else rooms.keeper_of("Gym")
	if where.begins_with("room:"):
		doors.start_inside(where.trim_prefix("room:"), BuildingDoors.room_arrival(where.trim_prefix("room:")), 0.0)
		await _frames(30)
		return story.figures.get(who)
	var figure: StoryFigure = story.figures.get(who)
	if where == "called":
		figure = await story._come(who, null)
	if figure == null:
		return null
	screen.tamer().place_at(figure.global_position + figure.global_transform.basis.z * 2.4)
	await _frames(30)
	return figure


func _only_the_world() -> void:
	var world: Node = screen.get_node("World")
	for layer: Node in root.find_children("*", "CanvasLayer", true, false):
		(layer as CanvasLayer).visible = false
	for node: Node in root.find_children("*", "Control", true, false):
		if not node.is_ancestor_of(world):
			(node as Control).visible = false
	for words: Node in world.find_children("*", "Label3D", true, false):
		(words as Label3D).visible = false
