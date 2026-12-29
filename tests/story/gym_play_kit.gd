class_name GymPlayKit
extends ChapterKit
## Plays one place's gym as a player does (tests/story/test_gym_battles_<place>.gd): from its door
## straight up the carpet, only ever pushing "up", past its two members and their gates to the
## leader and the badge. Phase 1 by touch (a finger on the on-screen stick, taps), phase 2 the same
## with a controller (left stick, A), each on a made-up save of its own with the chapters before this
## one done. Phase 3: a save that has the badge but never met the members (from before there were
## any): every gate open, nobody stops the tamer, the leader's rematch question.

const TOUCH: String = "touch"
const PAD: String = "controller"
## How far off the straight line the tamer may be at the leader (m): there is nothing to steer round.
const STRAIGHT: float = 0.05
## The slowest a walk between two stops may be (physics steps).
const WALK_STEPS: int = 900
const FINGER: int = 3

var place: String = ""
var gym_id: String = ""
var _pushing: String = ""


## Plays `place_id`'s gym; the chapter it belongs to is its place in the story's order.
func play_gym(place_id: String) -> void:
	place = place_id
	gym_id = GamePlaces.gym_of(place_id)
	var chapter: int = GameGyms.ORDER.find(gym_id) + 1
	if phase() <= 2:
		var way: String = TOUCH if phase() == 1 else PAD
		if await open_gym("%s-%s" % [gym_id, way], chapter, []):
			await the_whole_gym(way)
		next_phase()
	else:
		var badge: String = str(GameGyms.of(gym_id)["badge"])
		if await open_gym(gym_id + "-badge", chapter, [badge]):
			await an_old_save_with_the_badge()
	finish()


## Story Mode on the made-up save `save_name` with the chapters before `chapter` done and `badges`
## besides, in this gym's place.
func open_gym(save_name: String, chapter: int, badges: Array) -> bool:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/gym-%s.json" % [checkout, save_name]
	clear()
	var flags: Array = []
	for c: int in range(1, chapter):
		flags.append_array(DONE_FLAGS[c])
	# Far enough in this chapter that nothing else of the story starts at the gym's door.
	flags.append_array(["met_rowan", "first_catch", "ch%d_arrived" % chapter])
	write({"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": BADGES.slice(0, chapter - 1) + badges,
			"flags": flags, "fighters": team(3, 10 + 8 * chapter), "unknown_field": {"kept": true}})
	return await open_file()


## Story Mode on `file` as it is, the tamer in this gym's place.
func open_file() -> bool:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	GameSave.of(root).use_file(file)
	await router.go("story")
	await settle()
	check(story() != null and story().gym != null, "Story Mode has its story side, with the gym's members")
	if story() == null or story().gym == null:
		return false
	story().box.speed_override = 6.0
	await be_in(place)
	await calm_after_talk()
	return true


func gym() -> GymLife:
	return story().gym


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


## Where the tamer stands in the gym's room (x across, z towards the door).
func here() -> Vector3:
	return gym().room.to_local(screen().tamer().global_position)


## Reads whatever the story still says (tips, a welcome to the place) until it is quiet.
func calm_after_talk() -> void:
	await steps(20)
	for i: int in 600:
		if not (story().box.is_open() or story().busy() or not story()._queue.is_empty()):
			return
		if story().box.is_open():
			await read(PAD, "the story around the gym")
		await steps(2)
	check(false, "the story goes quiet (busy %s, box %s, %d queued, fight %s, panel %s, trip %d)" % [story().busy(),
			story().box.is_open(), story()._queue.size(), fight() != null, life().panel.visible, doors().trip])


## Out of the building the tamer is in, if any, and in through the gym's own door, walked by `input`.
func come_in(input: String) -> void:
	if doors().is_inside():
		await out_of_room()
	var index: int = doors().houses.buildings.find("gym")
	var step: Array = doors().step_out_of(index)
	screen().tamer().place_at(step[0], float(step[1]) + PI)
	screen().camera().snap()
	await steps(2)
	var out: Vector3 = doors().houses.door_of(index)[1]
	# The camera looks at the door from behind the tamer: pushing up walks north.
	await walk_until(input, Vector2(-out.x, -out.z), func() -> bool: return doors().trip != BuildingDoors.Trip.OUTSIDE, "walking in at the gym's door")
	await until(func() -> bool: return doors().trip == BuildingDoors.Trip.INSIDE, "the gym to open")
	check(doors().building == "gym", "the gym's door leads into the gym (%s)" % doors().building)
	await steps(4)


# ---------------------------------------------------------------- the player's hands

## Pushes the way `way` (x right, y down) by `input`: a finger slid over the on-screen stick, or the
## controller's left stick; held until let_go().
func push(input: String, way: Vector2) -> void:
	await let_go()
	_pushing = input
	if input == TOUCH:
		var down := InputEventScreenTouch.new()
		down.index = FINGER
		down.position = finger_rest()
		down.pressed = true
		await send(down)
		var slide := InputEventScreenDrag.new()
		slide.index = FINGER
		slide.position = finger_rest() + way * TouchStick.RADIUS
		slide.relative = way * TouchStick.RADIUS
		await send(slide)
	else:
		for axis: Array in [[JOY_AXIS_LEFT_X, way.x], [JOY_AXIS_LEFT_Y, way.y]]:
			var tilt := InputEventJoypadMotion.new()
			tilt.axis = axis[0]
			tilt.axis_value = axis[1]
			await send(tilt)


func finger_rest() -> Vector2:
	return root.get_final_transform() * screen().stick().get_global_transform_with_canvas() * screen().stick().rest_middle()


func let_go() -> void:
	if _pushing == TOUCH:
		var up := InputEventScreenTouch.new()
		up.index = FINGER
		up.position = finger_rest()
		up.pressed = false
		await send(up)
	elif _pushing == PAD:
		for axis: JoyAxis in [JOY_AXIS_LEFT_X, JOY_AXIS_LEFT_Y]:
			var rest := InputEventJoypadMotion.new()
			rest.axis = axis
			rest.axis_value = 0.0
			await send(rest)
	_pushing = ""


## Pushes `way` until `done`, then lets go. False (a failed check) when it takes too long.
func walk_until(input: String, way: Vector2, done: Callable, what: String) -> bool:
	await push(input, way)
	var there: bool = false
	for i: int in WALK_STEPS:
		if done.call():
			there = true
			break
		await physics_frame
	await let_go()
	check(there, "by %s, %s (stopped at %s)" % [input, what, here()])
	return there


## Presses `button` as this player would: a tap, or the controller's A (the action it stands for).
func choose(input: String, button: Control) -> void:
	if input == TOUCH:
		await tap(button)
	else:
		await press_button(JOY_BUTTON_A)


## Brings the game's own highlight to `button` with the controller's cross, as a player does.
func steer_to(button: Button) -> void:
	for press: int in 12:
		var on: Control = root.gui_get_focus_owner()
		if on == button:
			return
		var way: Vector2 = button.get_global_rect().get_center() - (on.get_global_rect().get_center() if on != null else Vector2.ZERO)
		var cross: JoyButton = JOY_BUTTON_DPAD_DOWN if way.y > 0.0 else JOY_BUTTON_DPAD_UP
		if on != null and absf(way.x) > absf(way.y):
			cross = JOY_BUTTON_DPAD_RIGHT if way.x > 0.0 else JOY_BUTTON_DPAD_LEFT
		await press_button(cross)
		await wait_frames(2)
	check(false, "the controller reaches the button \"%s\" (it is on %s)" % [button.text, root.gui_get_focus_owner()])


## Reads the open talk to its end by `input`; returns "who: text" lines.
func read(input: String, what: String) -> String:
	_way = 2 if input == TOUCH else 1
	var said: String = ""
	if not await until(func() -> bool: return story().box.is_open(), what + " to start"):
		return said
	for line: int in 60:
		if not story().box.is_open():
			return said
		check(screen().tamer().held, "the tamer stands still while " + what)
		said += "%s: %s\n" % [story().box.who_label.text, story().box.text_label.text]
		for press: int in (2 if story().box.typing() else 1):
			_way = 2 if input == TOUCH else 1
			await next_line()
		await steps(2)
	check(false, "%s comes to an end (still: %s)" % [what, said.right(300)])
	return said


# ---------------------------------------------------------------- the play

## The whole gym by `input`: the welcome, both members in order, the leader, the badge.
func the_whole_gym(input: String) -> void:
	var members: Array = GameGyms.members_of(gym_id)
	var leader: String = str(GameGyms.of(gym_id)["leader"])
	await come_in(input)
	check(gym().open_gates == 0 and shut(0) and shut(1), "a new visitor finds both gates shut")
	check(gym().gym == gym_id and dressed(), "the room is dressed for this gym (%s)" % gym().gym)
	await until(func() -> bool: return story().box.is_open(), "the leader to speak up")
	await steps(8)
	check(screen().camera().room_lean < 0.0 and GymCheer.of(gym().leader()).amount() > 0.0, "the camera leans to %s, who waves" % leader)
	var hello: String = await read(input, "the leader's welcome")
	check(hello.contains(leader) and hello.contains("%s, then %s" % [members[0]["name"], members[1]["name"]]), "%s says who comes first and next (%s)" % [leader, hello])
	await calm()
	await steps(2)
	check(is_zero_approx(screen().camera().room_lean), "the camera is back with the tamer after it")
	check(saved_flags().has(GymLife.HELLO + gym_id), "the welcome is said once (saved)")
	for i: int in members.size():
		check(title() == ("First, beat %s" if i == 0 else "Next, beat %s") % members[i]["name"], "the goal line names %s (%s)" % [members[i]["name"], title()])
		await a_member(input, i)
	check(title() == "Now challenge %s!" % leader, "the goal line sends the player to %s (%s)" % [leader, title()])
	await the_leader(input, leader)


## Straight on until member `i` sees the tamer; their lines, the fight won, their prize once, their
## gate open and the way clear.
func a_member(input: String, i: int) -> void:
	var member: Dictionary = GameGyms.members_of(gym_id)[i]
	var id: String = member["id"]
	var who: String = member["name"]
	var figure: StoryFigure = gym().figure_of(i)
	check(figure != null and figure.id == id, "%s stands in the gym" % who)
	# Watched from here on: on slow frames the "!" is gone again before the stick is let go.
	var marks: Array[bool] = []
	if figure != null:
		figure.mark.visibility_changed.connect(func() -> void: marks.append(figure.mark.visible))
	if figure == null or not await walk_until(input, Vector2(0.0, -1.0), func() -> bool: return story().busy(), "walking straight on, %s sees the tamer" % who):
		return
	ring_lies_round("Done%d" % (i + 1), who + "'s mat")
	await steps(8)
	check(marks.has(true), "%s shows a \"!\"" % who)
	check(GymCheer.of(figure).amount() > 0.0, "%s waves" % who)
	check(here().z > gym().gate_z(i), "%s stops the tamer before the gate (%s)" % [who, here()])
	var said: String = await read(input, who + "'s lines")
	check(said.contains("%s: " % who), "%s says who they are (%s)" % [who, said])
	if not await until(func() -> bool: return fight() != null, who + "'s fight"):
		return
	check(fight().battle.is_trainer() and not fight().ball_button.visible, "%s's titans cannot be caught" % who)
	var theirs: Array = fight().battle.foes.map(func(f: Fighter) -> Array: return [f.species.id, f.level])
	check(theirs == member["team"], "%s fights with their own team (%s)" % [who, theirs])
	check(fight().battle.foes.all(func(f: Fighter) -> bool: return f.species.type == str(GameGyms.of(gym_id)["type"])), "%s's titans are the gym's type" % who)
	var coins: int = party().coins
	await win_by(input)
	said = await read(input, who + " lost")
	check(said.contains(str(member["won"][0])), "%s takes it kindly (%s)" % [who, said])
	check(saved_flags().has("beat_" + id) and party().coins == coins + int(member["prize"]), "beating %s is saved and pays %d coins once" % [who, member["prize"]])
	await until(func() -> bool: return gym().open_gates == i + 1 and not shut(i), "%s's gate to open" % who)
	await steps(4)
	var next: Node3D = gym().figure_of(i + 1) if i + 1 < gym().gate_count() else gym().leader()
	check(GymCheer.of(next).move == GymCheer.Move.WAVE and GymCheer.of(next).amount() > 0.0, "whoever is next waves the tamer on")
	check(i + 1 >= gym().gate_count() or shut(i + 1), "the next gate stays shut")
	await until(func() -> bool: return GymCheer.of(figure).amount() >= 1.0 and GymCheer.of(figure).move == GymCheer.Move.CHEER, "%s to step aside and cheer" % who)
	check(-figure.global_basis.z.z > 0.8, "%s cheers to the camera (looking %s)" % [who, -figure.global_basis.z])


## The ring of light lies round the mat whose middle is the room's node `mat`.
func ring_lies_round(mat: String, what: String) -> void:
	var at: Vector3 = (gym().room.find_child(mat, true, false) as Node3D).global_position
	check(gym()._ring.visible and gym()._ring.global_position.distance_to(at) < 0.1, "the ring of light lies round %s (%s, the mat at %s)" % [what, gym()._ring.global_position, at])


## Straight on to the leader, who is asked and beaten; the badge, once.
func the_leader(input: String, leader: String) -> void:
	if not await walk_until(input, Vector2(0.0, -1.0), func() -> bool: return life().prompt.visible, "walking straight on leads to %s" % leader):
		return
	check(absf(here().x) < STRAIGHT, "the whole way was one straight line (%.3f m off it)" % here().x)
	var ring: Vector3 = gym()._ring.position
	check(gym()._ring.visible and is_equal_approx(ring.z, GymLife.LEADER_MAT) and ring.z < gym().gate_z(1) - 1.0, "the ring of light lies round %s's mat (z %.2f)" % [leader, ring.z])
	await choose(input, life().prompt)
	await read(input, leader + "'s lines")
	await until(func() -> bool: return life().panel.visible, "%s's question" % leader)
	await steps(4)
	await choose(input, life().panel_buttons.get_node("Fight") as Button)
	await steps(3)
	check(fight() != null and fight().battle.gym and not fight().battle.is_trainer(), "%s's fight starts" % leader)
	if fight() == null:
		return
	await win_by(input)
	await until(func() -> bool: return life().badge_card != null and life().badge_card.ready_for_press(), "the badge screen")
	if life().badge_card != null:
		await press_button(JOY_BUTTON_A)
	await calm_after_talk()
	check(party().badges.count(str(GameGyms.of(gym_id)["badge"])) == 1, "the badge is won")
	check(gym().open_gates == gym().gate_count(), "every gate stays open")
	check(not gym()._ring.visible, "no ring of light any more: nobody is left to beat")
	check((saved().get("unknown_field", {}) as Dictionary).get("kept") == true, "the save keeps what this version does not know")


## Wins the fight on screen: each foe nearly worn out, then the first move, tapped or chosen with the
## controller's A.
func win_by(input: String) -> void:
	fight().time_scale = 6.0
	var move: Button = fight().move_buttons[0]
	for i: int in 3000:
		var b: Battle = fight().battle
		if b.phase == Battle.Phase.OVER:
			break
		if b.phase == Battle.Phase.CHOOSE and not fight().popup.visible and not fight()._ball_busy() and move.is_visible_in_tree() and not move.disabled:
			b.foe().hurt = b.foe().max_hp() - 1
			if input == TOUCH:
				await tap(move)
			else:
				await steer_to(move)
				await press_button(JOY_BUTTON_A)
		await process_frame
		await physics_frame
	check(fight().battle.phase == Battle.Phase.OVER, "the fight to be won")
	if not await until(func() -> bool: return fight() != null and fight().popup.visible and fight().popup_buttons.has_node("GoOn") and not (fight().popup_buttons.get_node("GoOn") as Button).disabled, "the end card"):
		return
	await wait_frames(4)
	if input == TOUCH:
		await tap(fight().popup_buttons.get_node("GoOn") as Button)
	else:
		await steer_to(fight().popup_buttons.get_node("GoOn") as Button)
		await press_button(JOY_BUTTON_A)
	await steps(4)
	check(fight() == null, "the fight closes")


## The room wears this gym's colours and only its own mark, and its members stand in it.
func dressed() -> bool:
	var look: Dictionary = GymLife.LOOKS[str(GameGyms.of(gym_id)["type"])]
	var marks: int = 0
	for type: String in GymLife.LOOKS:
		var emblem: Node3D = gym().room.find_child(str(GymLife.LOOKS[type]["emblem"]), true, false) as Node3D
		if emblem != null and emblem.visible:
			marks += 1
			if type != str(GameGyms.of(gym_id)["type"]):
				return false
	for name: String in GymLife.TINTED:
		if gym()._materials[name].albedo_color != look[GymLife.TINTED[name]]:
			return false
	var members: Array = GameGyms.members_of(gym_id)
	for i: int in members.size():
		if not wears(gym().figure_of(i), Color.html(members[i]["tint"]), Color.html(members[i]["bottom"])):
			return false
	return marks == 1


## True when `figure` is dressed in these colours (GymOutfit).
func wears(figure: StoryFigure, top: Color, bottom: Color) -> bool:
	if figure == null:
		return false
	var worn: Dictionary = PeoplePaint.worn(figure.model)
	return worn.get("top") == top and worn.get("bottom") == bottom


## True when gate `i` stops the tamer. What one sees goes with it: its leaves across the way and the
## fires out, or (once they have swung) folded back, the fires lit and the tick on the mat.
func shut(i: int) -> bool:
	var stops: bool = not (gym().room.get_node("Gates/Gate%d" % (i + 1)) as CollisionShape3D).disabled
	if gym()._tweens.all(func(tween: Tween) -> bool: return not tween.is_running()):
		for side: String in GymLife.SHUT_TURN:
			var leaf := gym().room.find_child("Gate%d%s" % [i + 1, side], true, false) as Node3D
			var turn: float = deg_to_rad(GymLife.SHUT_TURN[side] if stops else GymLife.OPEN_TURN[side])
			check(absf(angle_difference(leaf.rotation.y, turn)) < 0.01, "gate %d's %s leaf stands %s" % [i + 1, side, "shut" if stops else "open"])
			check((gym().room.find_child("Flame%d%s" % [i + 1, side], true, false) as Node3D).visible != stops, "its fire is %s" % ("out" if stops else "lit"))
		check((gym().room.find_child("Done%d" % (i + 1), true, false) as Node3D).visible != stops, "mat %d wears %s" % [i + 1, "its number" if stops else "a tick"])
	return stops


## A save with the badge and no beaten member: gates open, the members beside the carpet, straight to
## the leader, who offers the fight again.
func an_old_save_with_the_badge() -> void:
	await come_in(PAD)
	await steps(10)
	check(gym().open_gates == gym().gate_count() and not shut(0) and not shut(1), "with the badge every gate is open")
	check(not story().box.is_open() and story()._queue.is_empty(), "no welcome for someone who has the badge")
	check(gym().goal().is_empty(), "the goal line is the story's own (%s)" % title())
	if not await walk_until(PAD, Vector2(0.0, -1.0), func() -> bool: return life().prompt.visible, "nobody stops a badge holder on the way to the leader"):
		return
	check(not story().talk_button.visible, "no member's Talk button gets in the way")
	await press_button(JOY_BUTTON_A)
	await read(PAD, "the leader's lines")
	await until(func() -> bool: return life().panel.visible, "the question")
	check(life().panel_text.text.contains("already have this badge"), "the leader knows the badge is won (%s)" % life().panel_text.text)
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(3)
	check(fight() != null and fight().battle.gym and not fight().battle.is_trainer(), "and fights again")
	if fight() != null:
		await win_by(PAD)
		await calm_after_talk()
	check(party().badges.count(str(GameGyms.of(gym_id)["badge"])) == 1, "still one badge")
