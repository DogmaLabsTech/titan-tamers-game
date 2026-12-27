extends ChapterKit
## The tamer does something at each moment of the story (Tamer.act()): it says a word and nods along in a talk, reads a
## message from far away, holds up a gift and a badge, waves goodbye, is startled by a trainer and by a wild titan, hands
## its balls over at the healer's, looks at the map by the signpost and reaches for an opening door. Each of these fails
## when the moment no longer asks for its move. A made-up save of its own, never the player's.

## The moves seen since saw() was last asked, in order.
var _seen: Array[StringName] = []
## Something was in the tamer's hands while it held them up or out.
var _held_a_thing: bool = false
## Something was in them while it did not (the arms still hanging).
var _held_too_soon: bool = false
## Physics steps it has held something up.
var _held_for: int = 0


func run() -> void:
	if not await open_story("tamer-moments-save", 2, team(2, 14)):
		return
	physics_frame.connect(_look)
	process_frame.connect(_look_at_hands)
	await calm()
	await turns_to_people()
	await steps_again_for_a_second_turn()
	await begins_on_the_move()
	await talks_to_a_person()
	await reads_what_comes_from_afar()
	await a_message_leaves_the_gift_up()
	await holds_up_a_gift_and_waves()
	await lets_go_when_interrupted()
	await is_startled_by_a_trainer()
	await is_startled_by_a_titan()
	await hands_over_at_the_healer()
	await asks_in_the_shop()
	await holds_up_the_badge()
	await reads_the_map_by_the_sign()
	await reaches_for_the_door()
	check(not _held_too_soon, "nothing is in its hands before they come up for it")
	physics_frame.disconnect(_look)
	process_frame.disconnect(_look_at_hands)
	clear()
	finish()


func tamer() -> Tamer:
	return screen().tamer()


func _look() -> void:
	if screen() == null:
		return
	if tamer().move() == Tamer.HOLD_UP:
		_held_for += 1
	if _seen.is_empty() or _seen[-1] != tamer().move():
		_seen.append(tamer().move())


func _look_at_hands() -> void:
	if screen() == null or tamer()._thing.node == null or not tamer()._thing.node.visible:
		return
	if tamer().move() in [Tamer.HOLD_UP, Tamer.GIVE, Tamer.READ, Tamer.LOOK_MAP]:
		_held_a_thing = true
	else:
		_held_too_soon = true


## What it did since last asked.
func saw() -> Array[StringName]:
	var out: Array[StringName] = _seen.duplicate()
	_seen.clear()
	return out


## Stands in the open in town, nothing going on.
func in_town() -> void:
	await stand(TownLayout.START)
	await calm()
	await steps(20)
	saw()
	_held_a_thing = false


func turns_to_people() -> void:
	await in_town()
	tamer().turn_to(tamer().global_position + Vector3(0.0, 0.0, 2.0))
	await steps(40)
	check(saw().has(Tamer.TURN) and absf(angle_difference(tamer().rotation.y, PI)) < 0.05, "to somebody behind it, it steps round (%.0f degrees)" % rad_to_deg(tamer().rotation.y))
	tamer().turn_to(tamer().global_position + Vector3(0.5, 0.0, 2.0))
	await steps(40)
	check(not saw().has(Tamer.TURN) and absf(angle_difference(tamer().rotation.y, PI + atan2(0.5, 2.0))) < 0.05, "to somebody nearly in front it only turns a little (%.0f degrees)" % rad_to_deg(tamer().rotation.y))


## Sent round once more just before a turn is done, its feet step again: it never glides round on standing feet.
func steps_again_for_a_second_turn() -> void:
	for way: String in ["back", "on"]:
		await in_town()
		var sk: Skeleton3D = tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D
		var feet: PackedInt32Array = [sk.find_bone("foot.L"), sk.find_bone("foot.R")]
		var stand: PackedFloat32Array = [sk.get_bone_global_pose(feet[0]).origin.y, sk.get_bone_global_pose(feet[1]).origin.y]
		var from: float = tamer().rotation.y
		_turn_by(from + deg_to_rad(120.0))
		await steps(roundi(Tamer.TURN_TIME * 60.0) - 3)
		check(tamer().move() == Tamer.TURN, "it is still in its first turn (%s)" % tamer().move())
		var to: float = from + deg_to_rad(0.0 if way == "back" else 240.0)
		_turn_by(to)
		# The first turn's last step dies away first.
		await steps(ceili(Tamer.TURN_AGAIN * 60.0))
		var lifts: Array[float] = [0.0, 0.0]
		while tamer().move() == Tamer.TURN:
			await physics_frame
			await process_frame
			for i: int in 2:
				lifts[i] = maxf(lifts[i], sk.get_bone_global_pose(feet[i]).origin.y - stand[i])
		check(maxf(lifts[0], lifts[1]) > 0.02, "turning %s, its feet step again (%.3f, %.3f m)" % [way, lifts[0], lifts[1]])
		check(absf(angle_difference(tamer().rotation.y, to)) < 0.05, "and it faces the new way (%.0f degrees)" % rad_to_deg(tamer().rotation.y))
	# Getting on the bike ends the turn.
	await in_town()
	_turn_by(tamer().rotation.y + PI)
	await steps(6)
	var ride := InputEventAction.new()
	ride.action = StoryControls.RIDE
	ride.pressed = true
	Input.parse_input_event(ride)
	await steps(2)
	check(tamer().is_riding() and tamer()._turn_left == 0.0, "getting on the bike, it no longer steps round (%.2f s left)" % tamer()._turn_left)


## Turns it on the spot to face `yaw`.
func _turn_by(yaw: float) -> void:
	tamer().turn_to(tamer().global_position + Vector3(-sin(yaw), 0.0, -cos(yaw)) * 2.0)


## Asked for while it walks or runs (the story takes hold of it first), an act is still done, once it has stopped; a start
## of fright comes at once.
func begins_on_the_move() -> void:
	for runs: bool in [false, true]:
		var how: String = "running" if runs else "walking"
		for move: StringName in [Tamer.HOLD_UP, Tamer.WAVE, Tamer.STARTLE]:
			await in_town()
			Input.action_press(StoryControls.UP, 1.0 if runs else 0.4)
			await steps(50)
			tamer().held = true
			Input.action_release(StoryControls.UP)
			tamer().act(move, "potion" if move == Tamer.HOLD_UP else "")
			await steps(4)
			check(move != Tamer.STARTLE or tamer().move() == move, "%s, it jumps at once (%s)" % [how, tamer().move()])
			await steps(90)
			var did: Array[StringName] = saw()
			check(did.has(move), "%s, it does %s (%s)" % [how, move, did])
			check(move != Tamer.HOLD_UP or _held_a_thing, "%s, with the thing in its hand" % how)
			tamer().held = false
			await steps(30)


func talks_to_a_person() -> void:
	await in_town()
	await stand((story().figures["bramble"] as Node3D).global_position + Vector3(1.2, 0.0, 0.0))
	await press_button(JOY_BUTTON_A)
	await steps(70)
	var did: Array[StringName] = saw()
	check(did.has(Tamer.TELL), "it says a word to begin a talk (%s)" % [did])
	await talk_through("talking to bramble")
	await calm()
	await steps(20)
	saw()
	story().tell([{"who": story().book.name_of("bramble"), "text": "One."}, {"who": story().book.name_of("bramble"), "text": "Two."}] as Array[Dictionary])
	await talk_through("two lines")
	await steps(30)
	did = saw()
	check(did.has(Tamer.NOD) and not did.has(Tamer.READ), "it nods along to somebody who is there (%s)" % [did])


func reads_what_comes_from_afar() -> void:
	await in_town()
	story().tell([{"who": "Tip", "text": "Move with the stick."}] as Array[Dictionary])
	await steps(30)
	check(not saw().has(Tamer.READ), "a tip is not read off the phone")
	await talk_through("a tip")
	await in_town()
	var arrives: Dictionary = story().book.events["ch2_arrive"]
	story().tell(story().book.lines(arrives["say"], str(arrives["who"])))
	await steps(30)
	check(tamer().move() == Tamer.READ and _held_a_thing, "a message from far away is read off its phone (%s)" % tamer().move())
	await talk_through("a message")
	await steps(30)
	check(tamer().move() == Tamer.IDLE and not saw().has(Tamer.NOD), "and put away when it is over (%s)" % tamer().move())


## A message that comes while a gift is still held up shows no phone, and tapped through it does not cut the gift short.
func a_message_leaves_the_gift_up() -> void:
	await in_town()
	_held_for = 0
	tamer().act(Tamer.HOLD_UP, "potion")
	await steps(10)
	var arrives: Dictionary = story().book.events["ch2_arrive"]
	story().tell(story().book.lines(arrives["say"], str(arrives["who"])))
	await talk_through("a message over a gift")
	check(tamer().move() == Tamer.HOLD_UP, "the message is over before the gift is (%s)" % tamer().move())
	await steps(150)
	check(_held_for >= tamer().moves().length(Tamer.HOLD_UP) * 54.0, "the gift stays up all through, message or not (%d steps)" % _held_for)
	check(tamer().move() == Tamer.IDLE and not saw().has(Tamer.READ), "and no phone comes out after it (%s)" % tamer().move())
	_held_for = 0


func holds_up_a_gift_and_waves() -> void:
	await in_town()
	story().book.events["test_gift"] = {"come": "rowan", "say": ["Here you are."], "give": {"potion": 1}, "leave": true}
	story().run_event("test_gift")
	await talk_through("a gift")
	# Long enough for the whole of it, which begins only once the kid stands.
	await steps(240)
	var did: Array[StringName] = saw()
	check(did.has(Tamer.HOLD_UP) and _held_a_thing, "it holds up what it is given (%s)" % [did])
	check(_held_for >= tamer().moves().length(Tamer.HOLD_UP) * 54.0, "all through, no goodbye cuts it short (%d steps)" % _held_for)
	# The game's own first gift, with the tip that comes right after it.
	await in_town()
	var badges: Array = party().badges.duplicate()
	party().badges.clear()
	party().flags.erase("met_rowan")
	for tip: Variant in story().book.tips:
		party().flags.erase(StoryBook.tip_flag(tip))
	_held_for = 0
	story().run_event("welcome")
	await talk_through("the first morning", false)
	await steps(150)
	check(_held_for >= tamer().moves().length(Tamer.HOLD_UP) * 54.0, "the first gift is held up all through, tip or not (%d steps)" % _held_for)
	await rest_of_talk("the tip after it")
	party().badges.assign(badges)
	story().book.events["test_visit"] = {"come": "rowan", "say": ["Bye now."], "leave": true}
	await calm()
	saw()
	story().run_event("test_visit")
	await talk_through("a visit")
	await steps(40)
	did = saw()
	check(did.has(Tamer.WAVE), "it waves goodbye (%s)" % [did])
	story().book.events.erase("test_gift")
	story().book.events.erase("test_visit")


## Free again while it still holds something up, the player turns it round, leans it on a wall or asks for the bike where
## that does not fit: what it held is gone with the act, and does not come back.
func lets_go_when_interrupted() -> void:
	var house: AABB = TownLayout.house_box(0)
	var by_the_wall := Vector3(house.position.x - 0.45, 0.0, house.get_center().z - 0.8)
	for way: Array in [[Tamer.TURN, TownLayout.START, 0.0, StoryControls.DOWN], [Tamer.PUSH, by_the_wall, -PI / 2.0, StoryControls.RIGHT],
			[Tamer.NO, by_the_wall, -PI / 2.0, StoryControls.RIDE]]:
		await in_town()
		tamer().place_at(way[1], way[2])
		await steps(5)
		tamer().act(Tamer.HOLD_UP, "potion")
		await steps(50)
		check(tamer().move() == Tamer.HOLD_UP and tamer()._thing.node.visible, "before %s it holds the potion up (%s)" % [way[0], tamer().move()])
		var press := InputEventAction.new()
		press.action = way[3]
		press.pressed = true
		Input.parse_input_event(press)
		for i: int in 60:
			await physics_frame
			if tamer().move() == way[0]:
				break
		check(tamer().move() == way[0], "%s takes the act's place (%s)" % [way[0], tamer().move()])
		await steps(2)
		check(tamer()._thing.node == null or not tamer()._thing.node.visible, "and nothing hangs in the air at %s" % way[0])
		var lift := InputEventAction.new()
		lift.action = way[3]
		Input.parse_input_event(lift)
		saw()
		await steps(130)
		check(not saw().has(Tamer.HOLD_UP), "the act does not come back after %s" % way[0])


func is_startled_by_a_trainer() -> void:
	await in_town()
	var figure: StoryFigure = story().figures["bramble"]
	await stand(figure.global_position + Vector3(2.5, 0.0, 0.0), 0.0)
	saw()
	story().book.trainers["test"] = {"before": ["Fight!"], "team": []}
	story().meet_trainer("test", figure, 0.7)
	await steps(30)
	var did: Array[StringName] = saw()
	check(did.has(Tamer.STARTLE), "a trainer who has seen it makes it jump (%s)" % [did])
	await talk_through("the trainer")
	story().book.trainers.erase("test")


func is_startled_by_a_titan() -> void:
	await in_town()
	for id: String in story().book.trainers:  # none of them may spot it out there
		life().party.set_flag("beat_" + id)
	await stand(Vector3(0.0, WildLayout.height(0.0, -24.0), -24.0))
	await until(func() -> bool: return not life().wild.wanderers.is_empty(), "a wild titan")
	saw()
	life().wild._start_meeting(life().wild.wanderers[0], false)
	await steps(20)  # the fight itself would begin after WildLife.MEET_FOR
	var did: Array[StringName] = saw()
	check(did.has(Tamer.STARTLE), "a wild titan makes it jump (%s)" % [did])
	life().wild.meeting = {}
	tamer().held = story().box.is_open()
	await rest_of_talk("the word about wild titans")


func at_counter(room: String) -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside(room, rooms.counter_spot(room), 0.0)
	await steps(20)
	await calm()
	saw()
	_held_a_thing = false


func hands_over_at_the_healer() -> void:
	await at_counter("medical")
	life().accept()
	await steps(40)
	var did: Array[StringName] = saw()
	check(did.has(Tamer.GIVE) and _held_a_thing, "at the healer's it hands its balls over (%s)" % [did])
	life().close_panel()


func asks_in_the_shop() -> void:
	await at_counter("shop")
	life().open_shop()
	await steps(20)
	var did: Array[StringName] = saw()
	check(did.has(Tamer.TELL), "in the shop it says what it wants (%s)" % [did])
	life().shop.close()


func holds_up_the_badge() -> void:
	await at_counter("gym")
	life()._gym_fought = GameGyms.FIRST
	life().show_badge(GameGyms.of(GameGyms.FIRST), 10)
	await steps(5)
	saw()
	life()._on_badge_closed()
	await steps(60)
	var did: Array[StringName] = saw()
	check(did.has(Tamer.HOLD_UP) and _held_a_thing, "it holds up the badge it won (%s)" % [did])
	await rest_of_talk("what follows the badge")


func reads_the_map_by_the_sign() -> void:
	tamer().back_to_start()
	await stand(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	await calm()
	_held_a_thing = false
	travel().open_panel()
	await steps(30)
	check(tamer().move() == Tamer.LOOK_MAP and _held_a_thing, "by the signpost it looks at its map (%s)" % tamer().move())
	travel().close_panel()
	await steps(20)
	check(tamer().move() == Tamer.IDLE, "and puts it away (%s)" % tamer().move())


func reaches_for_the_door() -> void:
	var step: AABB = TownLayout.step_box(0)
	await stand((TownLayout.HOUSES[0][1] as Vector3) + step.get_center() * Vector3(1.0, 0.0, 1.0) + Vector3(0.0, 0.3, 0.0))
	saw()
	await until(func() -> bool: return _seen.has(Tamer.REACH), "the tamer to reach for the door", 200)
