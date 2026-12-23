extends SceneTree
## Stills of the gyms from inside Story Mode itself (the real room, light, toon look and follow
## camera): each place's gym as a visitor walks it, with its members, gates and colours (GymLife), then
## close-ups of each piece of furniture. Not a test (the check does not run it); run it on a hidden
## screen, from the repo root:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1920x1080 --script tests/story/gym_stills.gd -- --out <dir> [--places first,tide] [--meet star] [--no-close] [--no-hud]
## Saves <dir>/<gym>-<moment>.png for each gym (MOMENTS) and <dir>/close-<piece>.png (Hazel's gym);
## `--places` picks gyms by id. The words on screen stay unless --no-hud.
## The save is a made-up one, in a scratch file of this checkout's (user://tests/<checkout>/), never
## the player's own.

## The moments shot in each gym: [members beaten, where the tamer stands (x, z in the room; INF: where
## it comes in)], with "meet" the member's "!" and first words, and with "won" the first member just beaten.
const MOMENTS: Dictionary[String, Array] = {
	"door": [0, Vector2.INF],
	"meet": [0, Vector2(0.0, 3.95)],
	"won": [0, Vector2(0.0, 3.5)],
	"second": [1, Vector2(0.0, 2.0)],
	"leader": [2, Vector2(0.0, -1.75)],
	"counter": [2, Vector2(0.0, -4.2)],
}
## Close-ups: what the camera looks at (room axes, x, up, z) and from how far (metres, along the
## follow camera's own direction, so they keep the game's angle).
const CLOSE: Dictionary[String, Array] = {
	"gate-shut": [Vector3(0.0, 0.5, 1.6), 4.6],
	"gate-open": [Vector3(0.0, 0.5, 1.6), 4.6],
	"mat": [Vector3(0.0, 0.0, 3.3), 4.4],
	"post": [Vector3(-1.44, 0.9, 1.6), 2.6],
	"dais": [Vector3(0.0, 1.0, -5.45), 4.2],
	"sign-banner": [Vector3(-2.2, 2.2, -5.9), 3.6],
	"badge-board": [Vector3(2.9, 2.0, -5.9), 3.0],
	"bench": [Vector3(3.9, 0.6, 3.1), 3.0],
	"floor-door": [Vector3(0.0, 0.0, 5.3), 3.2],
}
const SETTLE: int = 16

var screen: StoryScreen
var gym: GymLife
## The one gym whose member is met and fought for the pictures (--meet, "first"): each takes a while.
var wanted_meeting: String = ""


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	var out_dir: String = _arg("--out", "")
	if out_dir.is_empty():
		push_error("gym_stills: give -- --out <dir>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out_dir)
	GameRouter.of(root).fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var scratch: String = "user://tests/%s/gym-stills-made-up.json" % checkout
	DirAccess.make_dir_recursive_absolute(scratch.get_base_dir())
	var data := FileAccess.open(scratch, FileAccess.WRITE)
	# Every place's own story is past its arrival, so no message comes over the pictures.
	var flags: Array = ["met_rowan", "first_catch", "beat_juno"]
	for c: int in range(1, GameGyms.ORDER.size() + 1):
		flags.append("ch%d_arrived" % c)
	data.store_string(JSON.stringify({"version": 1, "titans": [], "coins": 120, "balls": 6, "badges": [],
			"flags": flags, "fighters": ChapterKit.team(3, 12)}))
	data.close()
	GameSave.of(root).use_file(scratch)
	await GameRouter.of(root).go("story")
	screen = current_scene as StoryScreen
	gym = (screen.get_node("StoryLife") as StoryLife).gym
	if gym == null:
		push_error("gym_stills: Story Mode has no gym life")
		quit(1)
		return
	if "--no-hud" in OS.get_cmdline_user_args():
		for part: Node in screen.find_children("*", "", true, false):
			if part is CanvasLayer:
				(part as CanvasLayer).visible = false
			elif part is Control and (part.get_parent() == screen or not part.get_parent() is Control):
				(part as Control).visible = false
	wanted_meeting = _arg("--meet", "first")
	var wanted: PackedStringArray = _arg("--places", ",".join(GameGyms.ORDER)).split(",")
	for id: String in GameGyms.ORDER:
		if id in wanted:
			await _shoot_gym(id, out_dir)
	if not "--no-close" in OS.get_cmdline_user_args():
		await _close_ups(out_dir)
	quit(0)


func _party() -> Party:
	return gym.story.life.party


## The save as it is after `beaten` of gym `id`'s members, its welcome said.
func _set_beaten(id: String, beaten: int) -> void:
	var members: Array = GameGyms.members_of(id)
	_party().set_flag(GymLife.HELLO + id)
	for i: int in members.size():
		var flag: String = GameGyms.beaten_flag(members[i]["id"])
		_party().flags.erase(flag)
		if i < beaten:
			_party().set_flag(flag)


func _shoot_gym(id: String, out_dir: String) -> void:
	var place: String = GamePlaces.place_of_gym(id)
	var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
	if travel.area != place:
		travel.go_now(place)
		for i: int in 10:
			await physics_frame
	# Nothing of the place's own story over the pictures.
	gym.story._queue.clear()
	if id == wanted_meeting:
		await _welcome(id, out_dir)
	for moment: String in MOMENTS:
		if moment in ["meet", "won"] and id != wanted_meeting:
			continue
		_set_beaten(id, MOMENTS[moment][0])
		var at: Vector2 = MOMENTS[moment][1]
		(screen.get_node("Doors") as BuildingDoors).start_inside("gym", BuildingDoors.room_arrival("gym"), 0.0)
		for i: int in 4:
			await physics_frame
		gym.settle()
		if moment == "meet":
			# In from the door first: someone who is simply there beside a member is left alone.
			for i: int in 12:
				await physics_frame
		if at != Vector2.INF:
			screen.tamer().place_at(gym.room.to_global(Vector3(at.x, 0.0, at.y)), 0.0)
		screen.camera().snap()
		if moment == "won":
			await _win(id, out_dir)
			continue
		if moment == "meet":
			await _shoot(out_dir.path_join("%s-notice.png" % id), 6)
			for i: int in 300:
				if gym.story.box.is_open() and not gym.story.box.typing():
					break
				await process_frame
		await _shoot(out_dir.path_join("%s-%s.png" % [id, moment]), SETTLE if moment != "meet" else 4)
		if moment == "meet":
			await _end_the_meeting()


## The first visit: the leader calls out from their stage.
func _welcome(id: String, out_dir: String) -> void:
	_set_beaten(id, 0)
	_party().flags.erase(GymLife.HELLO + id)
	(screen.get_node("Doors") as BuildingDoors).start_inside("gym", BuildingDoors.room_arrival("gym"), 0.0)
	for i: int in 600:
		if gym.story.box.is_open() and i > 90:
			break
		await process_frame
	await _shoot(out_dir.path_join("%s-welcome.png" % id), 30)
	for i: int in 600:
		if not gym.story.busy():
			break
		if gym.story.box.is_open():
			gym.story.box.advance()
		await process_frame


## The first member is beaten there and then: the gate opens, they step off the carpet and cheer.
func _win(id: String, out_dir: String) -> void:
	for i: int in 4:
		await physics_frame
	_set_beaten(id, 1)
	await _shoot(out_dir.path_join("%s-won-1.png" % id), 24)
	for i: int in 600:
		var on: GymCheer = GymCheer.of(gym.figure_of(0))
		if on != null and on.amount() >= 1.0:
			break
		await process_frame
	await _shoot(out_dir.path_join("%s-won-2.png" % id), 2)


## Out of the member's talk and the fight after it, back to walking.
func _end_the_meeting() -> void:
	for i: int in 1200:
		var life: BattleLife = gym.story.life
		if life.fight != null:
			life.fight.time_scale = 8.0
			if life.fight.battle.phase == Battle.Phase.CHOOSE and not life.fight.popup.visible:
				life.fight._leave()
			elif life.fight.popup.visible and life.fight.popup_buttons.has_node("GoOn"):
				var go: Button = life.fight.popup_buttons.get_node("GoOn") as Button
				if not go.disabled:
					go.pressed.emit()
		elif gym.story.box.is_open():
			gym.story.box.advance()
		elif not gym.story.busy() and i > 30:
			return
		await process_frame


func _close_ups(out_dir: String) -> void:
	var eye := Camera3D.new()
	eye.fov = 50.0
	screen.get_node("World").add_child(eye)
	var way: Vector3 = (FollowCamera.OFFSET - FollowCamera.LOOK_AT).normalized()
	# Hazel's gym again, whichever was shot last.
	(screen.get_node("PlaceTravel") as PlaceTravel).go_now(GamePlaces.HEARTHFIELD)
	for i: int in 10:
		await physics_frame
	(screen.get_node("Doors") as BuildingDoors).start_inside("gym", BuildingDoors.room_arrival("gym"), 0.0)
	gym.story._queue.clear()
	screen.tamer().place_at(gym.room.to_global(Vector3(-3.0, 0.0, 5.0)), 0.0)
	for piece: String in CLOSE:
		_set_beaten("first", 0 if piece in ["gate-shut", "mat"] else 2)
		gym.settle()
		var target: Vector3 = gym.room.to_global(CLOSE[piece][0])
		eye.look_at_from_position(target + way * float(CLOSE[piece][1]), target, Vector3.UP)
		eye.make_current()
		await _shoot(out_dir.path_join("close-%s.png" % piece))


func _shoot(shot: String, frames: int = SETTLE) -> void:
	for i: int in frames:
		await process_frame
	await RenderingServer.frame_post_draw
	var err: Error = root.get_texture().get_image().save_png(shot)
	if err != OK:
		push_error("gym_stills: could not save %s (%s)" % [shot, error_string(err)])
	else:
		print("saved %s (%d draw calls, %dk triangles)" % [shot, Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
				Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME) / 1000.0])
