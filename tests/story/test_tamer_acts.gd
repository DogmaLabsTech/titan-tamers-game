extends GameTest
## The tamer's small acts (tamer_acts.py, played by tamer.gd) and its life (TamerLife):
## - the acts that play once begin and end on idle's pose, and no hand goes into the head, the hair or the shirt;
## - standing long, the tamer looks round, stretches and taps its toes, one after the other, and walking stops that;
## - the chest breathes, faster and deeper after a long run; the eyes glance aside and lead a turn; the shirt's hem swings
##   when the body sets off and stops, and none of it when the tamer is put somewhere else;
## - the hands are fists at a run and open standing; the hair swings at a run;
## - on the bike it stands up on the pedals to speed up and sits back to brake, and pedals on when it only eases off; the
##   bike pops out of a puff of dust between its feet;
## - it shoves at what is drawn in its way, not at what only blocks and not at people; it is never bored while it is held.

## The acts that begin on idle's pose, and those that end on it; degrees any bone may be off (test_tamer MEET_IDLE).
const BEGIN: Array[StringName] = [Tamer.STRETCH, Tamer.TAP, Tamer.NO]
const END: Array[StringName] = [Tamer.STRETCH, Tamer.TAP, Tamer.NO, Tamer.TOUCHDOWN]
const MEET_IDLE: float = 1.0
## The nearest a hand's skin may come to the head and hair, and to the shirt and legs, in any key (metres). Tapping, the
## hands rest on the hips on purpose.
const CLEAR: float = 0.004
const HANDS: Array[Array] = [["hand.L", "fingers.L", "thumb.L"], ["hand.R", "fingers.R", "thumb.R"]]
const HEAD: Array[String] = ["head", "hair_back.R", "hair_back", "hair_back.L", "hair_nape.R", "hair_nape", "hair_nape.L", "hair_side.R", "hair_side.L",
	"hair_fringe.R", "hair_fringe.L"]
const BODY: Array[String] = ["spine", "chest", "hips", "thigh.L", "thigh.R"]
const ACTS: Array[StringName] = [Tamer.STRETCH, Tamer.TAP, Tamer.PUSH, Tamer.FALL, Tamer.TOUCHDOWN, Tamer.NO]
## Shares of each shape that must be seen.
const BREATH_SEEN: float = 0.5
const GLANCE_SEEN: float = 0.6
## The outer joint of a finger in a tight fist (degrees; tamer_joints.py LAST).
const FINGER_SHUT: float = 98.0
const HEM_SEEN: float = 0.2
## At a run a hand is at least this far shut, standing at most this.
const FIST_RUN: float = 0.8
const FIST_STAND: float = 0.45
## Degrees the hair swings at a run, from one side to the other.
const HAIR_SWING: float = 1.5
## Metres the hips come up off the saddle, and go back behind it.
const STAND_UP: float = 0.02
const SIT_BACK: float = 0.01


func run() -> void:
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await wait_frames(5)
	acts_meet_idle()
	hands_stay_clear()
	riding_has_three_ways()
	await rides_with_its_whole_body()
	await shoves_only_at_walls()
	await held_it_waits()
	await life_goes_on()
	await bored_one_after_the_other()
	await running_makes_fists_and_swings_the_hair()


func tamer() -> Tamer:
	return (current_scene as StoryScreen).tamer()


func skeleton() -> Skeleton3D:
	return tamer().look().find_child("Skeleton3D", true, false) as Skeleton3D


func player() -> AnimationPlayer:
	return tamer().look().get_node("Model/AnimationPlayer") as AnimationPlayer


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## Poses the skeleton as clip `move` has it at `at` seconds (the game's own frame puts it back).
func pose(move: StringName, at: float) -> void:
	var sk: Skeleton3D = skeleton()
	var clip: Animation = player().get_animation(move)
	for bone: int in sk.get_bone_count():
		sk.reset_bone_pose(bone)
	for track: int in clip.get_track_count():
		var bone: int = sk.find_bone(clip.track_get_path(track).get_concatenated_subnames())
		if bone < 0:
			continue
		if clip.track_get_type(track) == Animation.TYPE_ROTATION_3D:
			sk.set_bone_pose_rotation(bone, clip.rotation_track_interpolate(track, at))
		elif clip.track_get_type(track) == Animation.TYPE_POSITION_3D:
			sk.set_bone_pose_position(bone, clip.position_track_interpolate(track, at))


func turns(move: StringName, at: float) -> Array[Quaternion]:
	pose(move, at)
	var out: Array[Quaternion] = []
	for bone: int in skeleton().get_bone_count():
		out.append(skeleton().get_bone_pose_rotation(bone).normalized())
	return out


func acts_meet_idle() -> void:
	var idle: Array[Quaternion] = turns(Tamer.IDLE, 0.0)
	for end: bool in [false, true]:
		for act: StringName in (END if end else BEGIN):
			var now: Array[Quaternion] = turns(act, player().get_animation(act).length if end else 0.0)
			var worst: float = 0.0
			for bone: int in now.size():
				if skeleton().get_bone_name(bone) not in ["pack", "cap"]:
					worst = maxf(worst, rad_to_deg(now[bone].angle_to(idle[bone])))
			check(worst < MEET_IDLE, "%s %s on idle's pose (%.2f degrees off)" % [act, "ends" if end else "begins", worst])


func hands_stay_clear() -> void:
	var sk: Skeleton3D = skeleton()
	var body: MeshInstance3D = SkinKit.skinned_body(sk)
	var kept: Array = SkinKit.keep_pose(sk)
	var head: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, HEAD)
	var trunk: Dictionary[int, Dictionary] = SkinKit.skin_grids(sk, body, BODY)
	for bones: Array in HANDS:
		var hand: Array[String] = []
		hand.assign(bones)
		var points: Array = SkinKit.skin_points(sk, body, hand)
		check(points.size() > 50, "%s has skin points (%d)" % [hand[0], points.size()])
		for act: StringName in ACTS:
			var length: float = player().get_animation(act).length
			var near_head: float = INF
			var near_trunk: float = INF
			var when: float = 0.0
			for k: int in roundi(length * 30.0) + 1:
				pose(act, minf(k / 30.0, length))
				near_head = minf(near_head, SkinKit.skin_gap(sk, body.skin, points, head))
				if act != Tamer.TAP:
					var gap: float = SkinKit.skin_gap(sk, body.skin, points, trunk)
					when = k / 30.0 if gap < near_trunk else when
					near_trunk = minf(near_trunk, gap)
			check(near_head > CLEAR, "%s: %s stays clear of the head (closest %.3f m)" % [act, hand[0], near_head])
			check(act == Tamer.TAP or near_trunk > CLEAR, "%s: %s stays clear of the body (closest %.3f m, at %.2f s)" % [act, hand[0], near_trunk, when])
	SkinKit.restore(sk, kept)


func hips_at(move: StringName, at: float) -> Vector3:
	pose(move, at)
	return skeleton().get_bone_global_pose(skeleton().find_bone("hips")).origin


func riding_has_three_ways() -> void:
	for share: float in [0.0, 0.25, 0.5, 0.75]:
		var at: float = share * player().get_animation(Tamer.RIDE).length
		var sit: Vector3 = hips_at(Tamer.RIDE, at)
		var fast: Vector3 = hips_at(&"ride_fast", at)
		var brake: Vector3 = hips_at(&"ride_brake", at)
		check(fast.y - sit.y > STAND_UP, "speeding up it is off the saddle (%.3f m up)" % (fast.y - sit.y))
		check(brake.z - sit.z > SIT_BACK, "braking it sits back (%.3f m)" % (brake.z - sit.z))


## Really riding: full stick stands it up, letting go sits it back; easing the stick off keeps the feet pedalling.
func rides_with_its_whole_body() -> void:
	tamer().place_at(TownLayout.START)
	await steps(3)
	var hips: int = skeleton().find_bone("hips")
	await press_ride()
	for i: int in 60:
		if tamer().move() == Tamer.MOUNT:
			break
		await physics_frame
	var puff: CPUParticles3D = tamer().look().get_node("BikePuff")
	var model: Node3D = tamer().bike().get_node("Model")
	var small: bool = not model.visible
	var puffed: bool = false
	var hidden_first: bool = true
	while tamer().move() == Tamer.MOUNT:
		await physics_frame
		puffed = puffed or puff.emitting
		hidden_first = hidden_first and (puffed or not model.visible)
	check(small and hidden_first and puffed, "the bike pops out of a puff of dust, not before it")
	check(model.visible and tamer().bike().scale.is_equal_approx(Vector3.ONE), "and is as large as it is (%s)" % tamer().bike().scale)
	Input.action_press(StoryControls.UP)
	var highest: float = -INF
	var most: float = 0.0
	for i: int in 60:
		await physics_frame
		most = maxf(most, tamer()._haste)
		highest = maxf(highest, skeleton().get_bone_pose_position(hips).y)
	await steps(60)
	var seat: float = skeleton().get_bone_pose_position(hips).y
	check(most > 0.6 and highest - seat > STAND_UP, "speeding up it stands on the pedals (%.2f, %.3f m up)" % [most, highest - seat])
	Input.action_release(StoryControls.UP)
	Input.action_press(StoryControls.UP, 0.7)
	await steps(50)
	var turned: float = 0.0
	for i: int in 30:
		var crank: float = tamer().drawn_crank_angle(1.0)
		await physics_frame
		turned += absf(angle_difference(crank, tamer().drawn_crank_angle(1.0)))
	check(turned > 1.0, "with the stick eased off a little it pedals on (%.2f rad in half a second)" % turned)
	Input.action_release(StoryControls.UP)
	var least: float = 0.0
	for i: int in 60:
		await physics_frame
		least = minf(least, tamer()._haste)
	check(least < -0.6, "letting go it sits back to brake (%.2f)" % least)
	await steps(60)
	await press_ride()
	await steps(60)
	check(not tamer().is_riding(), "it gets off again")


func press_ride() -> void:
	for pressed: bool in [true, false]:
		var tap := InputEventAction.new()
		tap.action = StoryControls.RIDE
		tap.pressed = pressed
		Input.parse_input_event(tap)
		await steps(2)


## In the open, with a box put right in front of it: one that is drawn, one that only blocks, and a person.
func shoves_only_at_walls() -> void:
	check(await shoved(blocker(StaticBody3D.new(), true)), "it shoves at a wall")
	check(not await shoved(blocker(StaticBody3D.new(), false)), "it does not shove at something that is not there to see")
	check(not await shoved(blocker(StoryFigure.new(), true)), "it does not shove at a person, however broad")


func blocker(body: StaticBody3D, drawn: bool) -> StaticBody3D:
	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = Vector3(2.0, 2.0, 0.4)
	shape.shape = box
	shape.position.y = 1.0
	body.add_child(shape)
	if drawn:
		var look := MeshInstance3D.new()
		look.mesh = BoxMesh.new()
		(look.mesh as BoxMesh).size = box.size
		shape.add_child(look)
	return body


func shoved(at: Node3D) -> bool:
	tamer().place_at(TownLayout.START)
	at.position = TownLayout.START + Vector3(0.0, 0.0, -1.0)
	tamer().get_parent().add_child(at)
	await steps(3)
	Input.action_press(StoryControls.UP)
	var seen: bool = false
	for i: int in 90:
		await physics_frame
		seen = seen or tamer().move() == Tamer.PUSH
	Input.action_release(StoryControls.UP)
	at.queue_free()
	await steps(20)
	return seen


## Held (someone talks, a door opens) it just stands; let go, it takes its time before it is bored.
func held_it_waits() -> void:
	tamer().place_at(TownLayout.START)
	await steps(5)
	tamer()._next_look = 0.3
	tamer().held = true
	var did: Array[StringName] = []
	for i: int in 60:
		await physics_frame
		if tamer().move() not in did:
			did.append(tamer().move())
	tamer().held = false
	tamer()._next_look = Tamer.LOOK_EVERY
	check(did.size() == 1 and did[0] == Tamer.IDLE, "held, it stands and waits (did %s)" % [did])


func life_goes_on() -> void:
	tamer().place_at(TownLayout.START)
	await steps(3)
	var life: TamerLife = tamer().life()
	var most: Dictionary[StringName, float] = {}
	var see: Callable = func() -> void:
		for shape: StringName in [TamerLife.BREATH, TamerLife.HEM_FRONT, TamerLife.HEM_BACK]:
			most[shape] = maxf(most.get(shape, 0.0), life.shown(shape))
		most[TamerLife.GLANCE] = maxf(most.get(TamerLife.GLANCE, 0.0), absf(life.shown(TamerLife.GLANCE)))
	for i: int in 240:
		await physics_frame
		see.call()
	check(most[TamerLife.BREATH] > BREATH_SEEN, "standing, the chest breathes (%.2f)" % most[TamerLife.BREATH])
	check(most[TamerLife.GLANCE] > GLANCE_SEEN, "standing, the eyes glance aside (%.2f)" % most[TamerLife.GLANCE])
	check(most[TamerLife.HEM_FRONT] < HEM_SEEN and most[TamerLife.HEM_BACK] < HEM_SEEN, "standing, the shirt hangs still (%.2f, %.2f)" % [most[TamerLife.HEM_FRONT], most[TamerLife.HEM_BACK]])
	check(life.tired() == 0.0, "standing, it is not out of breath")
	most.clear()
	Input.action_press(StoryControls.UP)
	for i: int in 100:
		await physics_frame
		see.call()
	Input.action_release(StoryControls.UP)
	check(life.tired() > 0.1, "a run makes it puff (%.2f)" % life.tired())
	for i: int in 50:
		await physics_frame
		see.call()
	check(most[TamerLife.HEM_BACK] > HEM_SEEN, "setting off, the hem trails behind (%.2f)" % most[TamerLife.HEM_BACK])
	check(most[TamerLife.HEM_FRONT] > HEM_SEEN, "stopping, the hem swings on ahead (%.2f)" % most[TamerLife.HEM_FRONT])
	await steps(180)
	most.clear()
	tamer().place_at(TownLayout.START + Vector3(0.0, 0.0, 1.5))  # a metre and a half in one frame: 90 m/s
	for i: int in 20:
		await physics_frame
		see.call()
	check(most[TamerLife.HEM_FRONT] < HEM_SEEN and most[TamerLife.HEM_BACK] < HEM_SEEN, "put somewhere else, the hem does not fly up (%.2f, %.2f)" % [most[TamerLife.HEM_FRONT], most[TamerLife.HEM_BACK]])


func bored_one_after_the_other() -> void:
	tamer().place_at(TownLayout.START)
	await steps(3)
	var seen: Array[StringName] = []
	for i: int in 3000:
		if tamer().move() == Tamer.IDLE:
			tamer()._next_look = 0.3  # not the seconds in between
		await physics_frame
		var now: StringName = tamer().move()
		if now != Tamer.IDLE and (seen.is_empty() or seen.back() != now):
			seen.append(now)
			check(tamer().moves().state() == now, "the model shows %s (shows %s)" % [now, tamer().moves().state()])
		if now == Tamer.IDLE_LOOK:
			tamer()._bored_left = minf(tamer()._bored_left, 0.5)  # it is 8 seconds long; watched in test_moves
		if seen.size() == 4:
			break
	check(seen == Tamer.BORED, "standing long it looks round, stretches, looks again and taps its toes (did %s)" % [seen])
	Input.action_press(StoryControls.UP)
	await steps(30)
	check(tamer().move() == Tamer.WALK or tamer().move() == Tamer.RUN or tamer().move() == Tamer.START, "a push of the stick ends that at once (plays %s)" % tamer().move())
	Input.action_release(StoryControls.UP)
	await steps(90)


## How far shut the drawn hand is: how far its four fingers' outer joints are bent, 0 straight to 1 all the way in, the least of them.
func fist(side: String) -> float:
	var least: float = INF
	for finger: String in ["index", "middle", "ring", "pinky"]:
		var bone: int = skeleton().find_bone("%s_tip.%s" % [finger, side])
		var bent: float = skeleton().get_bone_rest(bone).basis.get_rotation_quaternion().angle_to(skeleton().get_bone_pose_rotation(bone))
		least = minf(least, rad_to_deg(bent) / FINGER_SHUT)
	return least


func running_makes_fists_and_swings_the_hair() -> void:
	tamer().place_at(TownLayout.START)
	await steps(20)
	check(maxf(fist("L"), fist("R")) < FIST_STAND, "standing, the hands are open (%.2f, %.2f)" % [fist("L"), fist("R")])
	Input.action_press(StoryControls.UP)
	await steps(70)
	var hair: int = skeleton().find_bone("cap")
	var turned: Array[float] = []
	for i: int in 40:
		await physics_frame
		turned.append(rad_to_deg(skeleton().get_bone_pose_rotation(hair).get_euler().x))
	check(minf(fist("L"), fist("R")) > FIST_RUN, "running, the hands are fists (%.2f, %.2f)" % [fist("L"), fist("R")])
	Input.action_release(StoryControls.UP)
	check(turned.max() - turned.min() > HAIR_SWING, "running, the hair swings (%.1f degrees)" % (turned.max() - turned.min()))
	await steps(60)
