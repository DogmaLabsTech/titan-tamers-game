class_name StarGateKit
extends ChapterKit
## What the star gate tests share (test_star_gate.gd, test_lantern_hollow.gd): a made-up save of a player who has
## finished the story as a version before the star gates saved it (never the player's own), and the tamer walked by the
## stick, as a player holds it.

const HOLLOW: String = "lantern-hollow"
## Every flag of the story up to the ending (the chapters' own data tests check they are real).
const ENDING: Array[String] = ["ch5_arrived", "beat_juno_5", "juno_team", "got_star", "beat_hackerlord_5", "beat_darklord",
	"crests_shone", "got_diamondknite", "game_complete"]


## A finished player's save, with `more` flags over the ending's.
static func finished_save(more: Array = []) -> Dictionary:
	var flags: Array = []
	for c: int in DONE_FLAGS:
		flags.append_array(DONE_FLAGS[c])
	flags.append_array(ENDING)
	flags.append_array(more)
	return {"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.duplicate(), "flags": flags,
		"fighters": team(6, 45), "unknown_field": {"kept": true}}


## Story Mode opened again on the save as it is now, or on `new_save` in its place (a restart, without one).
func open_again(new_save: Dictionary = {}) -> void:
	StoryPlace.force_on = true
	await router.go("menu")
	await settle()
	if not new_save.is_empty():
		clear()
		write(new_save)
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	story().box.speed_override = 6.0


func home_gate() -> StarGate:
	return screen().get_node("World/StarGate") as StarGate


## The gate of the place the tamer is in.
func gate() -> StarGate:
	return home_gate() if travel().area == GamePlaces.HEARTHFIELD else travel().place.gate


## Walks the tamer to `target` as a player holding the stick would, until it is there, `done` says so, or it sticks.
func walk_to(target: Vector3, what: String, done: Callable = Callable()) -> bool:
	var best: float = INF
	var since: int = 0
	for k: int in 1500:
		var at: Vector3 = screen().tamer().global_position
		var gap := Vector2(target.x - at.x, target.z - at.z)
		if (done.is_valid() and done.call()) or gap.length() < 0.5:
			await _let_go()
			return true
		_stick(gap.normalized())
		await physics_frame
		if gap.length() < best - 0.05:
			best = gap.length()
			since = 0
		else:
			since += 1
			if since > 100:
				break
	await _let_go()
	check(false, "%s: the tamer gets there (stuck %.1f m off, at %s)" % [what, best, screen().tamer().global_position])
	return false


## Pushes the stick so that the tamer goes `push`'s way over the ground (y is south), however the camera has turned.
func _stick(push: Vector2) -> void:
	push = push.rotated(screen().tamer().view_yaw)
	for axis: int in 2:
		var move := InputEventJoypadMotion.new()
		move.axis = (JOY_AXIS_LEFT_X if axis == 0 else JOY_AXIS_LEFT_Y) as JoyAxis
		move.axis_value = push[axis]
		Input.parse_input_event(move)


func _let_go() -> void:
	_stick(Vector2.ZERO)
	await steps(2)


func finish() -> void:
	StoryPlace.force_on = false
	super.finish()
