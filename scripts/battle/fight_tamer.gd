class_name FightTamer
extends Node3D
## The player's kid in a fight: it runs in, throws our titan's ball, calls the moves, holds up what it takes out of the
## bag, calls a titan back, aims and throws the Tamer Ball and watches it rock, flinches when our titan is hit, and
## cheers or slumps at the end. It stands behind our titan and to its side (BattleScreen.TAMER_AT), where it hides neither titan, the ball
## nor the plates in the fight's own view.
## The fight only says what happens (play(), run_in(), ...) and goes on at its own pace: no move of the kid's is ever
## waited for. Everything runs on the fight's clock (advance()), so a test that plays faster sees the same.
## The model and its moves are the world's (assets/story/tamer/tamer.glb, tamer_acts.py), the face and the small life too.

const MODEL: String = "res://assets/story/tamer/tamer.glb"
## How far it turns from the foe towards the camera (metres to the camera's side at
## the foe's place), as the titans do.
const TOWARDS_CAMERA: float = 1.8
## At the end it turns to the player: degrees from the foe towards the camera.
const TO_PLAYER: float = 64.0
const TURN_RATE: float = 7.0

const READY: StringName = &"ready"
const POINT: StringName = &"point"
const ITEM: StringName = &"item"
const RECALL: StringName = &"recall"
const THROW: StringName = &"throw"
const AIM: StringName = &"aim"
const PITCH: StringName = &"pitch"
const WATCH: StringName = &"watch"
const CAUGHT: StringName = &"caught"
const BROKE: StringName = &"broke"
const FLINCH: StringName = &"flinch"
const OH_NO: StringName = &"oh_no"
const CHEER: StringName = &"cheer"
const SLUMP: StringName = &"slump"
const RUN: StringName = &"run"
const STOP: StringName = &"stop"
## Seconds one move takes to become the next, and those that must be quicker or softer.
const FADE: float = 0.14
const FADES: Dictionary[StringName, float] = {FLINCH: 0.06, PITCH: 0.10, BROKE: 0.08, CAUGHT: 0.08, OH_NO: 0.12, POINT: 0.08, SLUMP: 0.25, STOP: 0.08, AIM: 0.2}
## The throw that sends our titan out: played this much faster than the clip, the hand lets go at THROW_GOES of it.
const THROW_SPEED: float = 1.25
const THROW_GOES: float = 0.5
## It is ready again this far into it (a share): the end of the world's throw just stands there.
const THROW_ENDS: float = 0.74
## Called back, a titan's ball goes into the bag between these (seconds into "recall"); the next one is in the hand NEXT_BALL
## seconds after its throw begins.
const PUTS_BACK := Vector2(0.40, 0.50)
const NEXT_BALL: float = 0.12
## Seconds into "pitch" (tamer_acts.py) at which the ball leaves the hand: as BallThrow lets it fly.
const PITCH_GOES: float = BallThrow.FLY * BallThrow.WIND_UP
## Running in from the stage's side: this far away, at the world's speeds (Tamer). Running off it goes the other way.
const RUN_FROM: float = 3.4
## Where in the round of "run" (a share) its legs are as "stop" begins: it must be there when it brakes.
const STOPS_AT: float = 0.69
## A ball in the hand (m across): the one our titans live in. The one for the catch is BallThrow's own.
const BALL: float = 0.24
## How high the sent-out ball flies over the straight way in ARC_IN seconds or more; a quicker one flies flatter.
const BALL_ARC: float = 0.7
const ARC_IN: float = 0.45
## Stepping back from aside (stand_aside()): seconds, and how high it hops.
const BACK_IN: float = 0.42
## Braking, the heel it digs in is this far ahead of it (m).
const HEEL: float = 0.30
const BACK_HOP: float = 0.10
const CONTACT_WIDE := Vector2(0.95, 0.75)

## It brakes as it comes running in: its feet are here and go that way (in the stage's space).
signal braked(feet: Vector3, way: Vector3)

var player: AnimationPlayer
var skeleton: Skeleton3D
## The move playing now.
var move: StringName = &""
var _model: Node3D
var _pose: TamerPose
var _face: TamerFace
var _life: TamerLife
var _hair: TamerHair
var _then: StringName = READY
## Its turn: to the foe, and how much of the way to the player it has turned (0 to 1), now and wanted.
var _facing: float = 0.0
var _to_player: float = 0.0
var _to_player_wanted: float = 0.0
## Running: seconds in (below 0: not), and whether it runs off.
var _run_t: float = -1.0
var _off: bool = false
var _home: Vector3
## How far aside it stands (1: all of _aside_by).
var _aside: float = 0.0
var _aside_by: Vector3 = FightStage.TAMER_ASIDE
var _hopping: bool = false
var _contact: MeshInstance3D
var _ball: Node3D
## What it took out of the bag.
var _thing: TamerThing
## The ball on its way: seconds in (below 0: none), seconds until it goes, how long it flies, from and to where.
var _ball_t: float = -1.0
## How big it is just now (a share): it goes into the bag and the next one comes out of it.
var _ball_size: float = 1.0
var _ball_is_next: bool = false
var _ball_waits: float = 0.0
var _ball_flies: float = 0.3
var _ball_from: Vector3
var _ball_to: Vector3


## The kid standing at `at` (its feet), facing a foe at `foe`. Null when the model is missing: the fight goes on without.
static func make(at: Vector3, foe: Vector3) -> FightTamer:
	if not ResourceLoader.exists(MODEL):
		push_error("FightTamer: no model %s" % MODEL)
		return null
	var kid := FightTamer.new()
	kid.name = "Tamer"
	kid._home = at
	kid.position = at
	# The model's front is -z.
	kid._facing = atan2(at.x - foe.x, at.z - foe.z - TOWARDS_CAMERA)
	kid.rotation.y = kid._facing
	kid._build()
	return kid


func _build() -> void:
	_model = (load(MODEL) as PackedScene).instantiate() as Node3D
	_model.name = "Model"
	add_child(_model)
	LookToon.apply(_model)
	skeleton = _model.find_child("Skeleton3D", true, false) as Skeleton3D
	player = _model.find_children("*", "AnimationPlayer", true, false).front() as AnimationPlayer
	player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	# Each frame from the rest pose: what the pose and the face touch up never feeds back into the next one.
	player.deterministic = true
	_pose = TamerPose.new(skeleton)
	_face = TamerFace.new(skeleton)
	_life = TamerLife.new(skeleton)
	_hair = TamerHair.new(skeleton)
	_thing = TamerThing.new(skeleton)
	Tamer.soften(skeleton)
	# Its own copies, in full light: the hour of the town (DayCycle) is written on the looks it shares with the walking tamer.
	HeroClothes.dress(_model)
	TitanFigure.in_full_light(_model)
	HeroClothes.dye(_model)
	Tamer.cheap_shadow(skeleton)
	_contact = MeshInstance3D.new()
	_contact.name = "Contact"
	var quad := QuadMesh.new()
	quad.orientation = PlaneMesh.FACE_Y
	quad.size = CONTACT_WIDE
	_contact.mesh = quad
	var soft := ShaderMaterial.new()
	soft.shader = load(TitanFigure.FIGHTER_CONTACT_SHADER) as Shader
	soft.set_shader_parameter(&"size", quad.size)
	_contact.material_override = soft
	_contact.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_contact.position.y = TitanFigure.CONTACT_LIFT
	add_child(_contact)
	_ball = ItemModel.make("tamer-ball", BALL)
	if _ball == null:
		_ball = Node3D.new()  # no model: it throws all the same
	_ball.name = "HandBall"
	_ball.visible = false
	add_child(_ball)
	_start(READY, READY, 1.0)


## Plays `next`, then `then` (a loop such as READY, AIM, WATCH or CHEER plays until the next call; a move that ends the
## fight stays on its last picture). `speed`: how fast.
func play(next: StringName, then: StringName = READY, speed: float = 1.0) -> void:
	if _run_t >= 0.0:
		if _off:
			return
		_arrive()
	_start(next, then, speed)


func _start(next: StringName, then: StringName, speed: float) -> void:
	if not player.has_animation(next):
		push_warning("FightTamer: the kid has no move %s" % next)
		return
	if move == next and player.get_animation(next).loop_mode != Animation.LOOP_NONE:
		return
	var from_start: bool = move == next
	if move == RECALL and next != RECALL:
		put_away_ball()
	move = next
	_then = then
	if from_start:
		player.stop(true)
	# The pose drawn last eases into the new move (TamerPose), as in the world: the player's own cross-fade shows the rest
	# pose for a picture as it begins.
	player.play(next, 0.0, speed)
	if is_inside_tree():
		_pose.carry_from_last(FADES.get(next, FADE))
	_face.play(next, from_start)


## Runs in from the side and stops at its place, in arrives_in() seconds.
func run_in() -> void:
	visible = true
	_hair.reset()
	_off = false
	_run_t = 0.0
	_start(RUN, RUN, 1.0)
	var round_: float = player.get_animation(RUN).length
	player.seek(fposmod(STOPS_AT * round_ - _brakes_at(), round_))
	_place()


## Seconds from run_in() until it stands.
static func arrives_in() -> float:
	return _brakes_at() + Tamer.STOP_TIME


## Seconds from run_in() until it brakes.
static func _brakes_at() -> float:
	return (RUN_FROM - Tamer.SPEED / Tamer.STOP_BRAKE) / Tamer.SPEED


## Turns and runs away, off the stage.
func run_off() -> void:
	_off = true
	_run_t = 0.0
	put_away_ball()
	_start(RUN, RUN, 1.0)


## Stands at its place, ready, whatever it did (a skipped scene).
func settle() -> void:
	visible = true
	if _run_t >= 0.0 and not _off:
		_arrive()
		_start(READY, READY, 1.0)
		_hair.reset()  # put there, not gone there
	if _ball_t >= 0.0:
		put_away_ball()


func _arrive() -> void:
	_run_t = -1.0
	position = _home


## Turns to the player (the fight is over) or back to the foe.
func turn_to_player(on: bool) -> void:
	_to_player_wanted = 1.0 if on else 0.0


## Throws our titan's ball to `spot`; it lands there after `lands` seconds, the moment the titan steps out.
func send_out(spot: Vector3, lands: float) -> void:
	var length: float = player.get_animation(THROW).length
	# Fast enough for a hand that must let go in time.
	var goes: float = minf(length * THROW_GOES / THROW_SPEED, lands * 0.72)
	var called: bool = move == RECALL
	play(THROW, READY, length * THROW_GOES / goes)
	_ball_t = 0.0
	_ball_waits = goes
	_ball_flies = maxf(lands - goes, 0.05)
	_ball_to = spot + Vector3(0.0, 0.2, 0.0)
	_ball_is_next = called
	_show_ball()


## Takes `item` out of the bag and holds it up.
func use(item: String) -> void:
	play(ITEM)
	_thing.take(item)


## Whether it may be startled: it is not in the middle of a throw or a call.
func is_free() -> bool:
	return _run_t < 0.0 and move in [READY, WATCH, POINT, ITEM, FLINCH] and _ball_t < 0.0


## The ball our titans live in, in its hand (called back); it goes away with put_away_ball() or the next throw.
func call_back() -> void:
	play(RECALL)
	_ball_t = -1.0
	_ball_is_next = false
	_show_ball()


## The ball is there, in its hand from the first picture on.
func _show_ball() -> void:
	_ball_size = 0.01 if _ball_is_next else 1.0
	_ball_from = hand()
	_put_ball(_ball_from, 0.0)
	_ball.visible = true


func put_away_ball() -> void:
	_ball.visible = false
	_ball_t = -1.0


## The middle of a ball in its throwing hand (in the stage's space).
func hand() -> Vector3:
	return transform * (_model.transform * (_to_model(skeleton) * TamerThing.in_hand(skeleton, "R")))


func _to_model(node: Node3D) -> Transform3D:
	var out := Transform3D.IDENTITY
	var at: Node = node
	while at != _model and at is Node3D:
		out = (at as Node3D).transform * out
		at = at.get_parent()
	return out


## Where its head is (in the stage's space): nothing may lie over it.
func face_at() -> Vector3:
	return transform * (_model.transform * _to_model(skeleton) * skeleton.get_bone_global_pose(skeleton.find_bone("head")).origin) + Vector3(0.0, 0.12, 0.0)


## Whether it stands aside, where a shot of our titan from the front shows it beside the titan. It is there, or back, at
## once: the camera has just cut. `low`: for the shot from below.
func stand_aside(on: bool, low: bool = false) -> void:
	_aside = 1.0 if on else 0.0
	_aside_by = FightStage.TAMER_ASIDE + (FightStage.TAMER_ASIDE_LOW if low else Vector3.ZERO)
	_hopping = false
	var was: Vector3 = position
	if _run_t < 0.0:
		_stand()
	if not position.is_equal_approx(was):
		_hair.reset()  # put there, not gone there


## From aside it hops back to its place, while the camera glides away.
func hop_back() -> void:
	_hopping = _aside > 0.0


func _stand() -> void:
	position = _home + _aside_by * smoothstep(0.0, 1.0, _aside) + Vector3.UP * BACK_HOP * sin(PI * _aside)


## Plays on by `step` seconds of the fight's clock.
func advance(step: float) -> void:
	_to_player = lerpf(_to_player, _to_player_wanted, 1.0 - exp(-TURN_RATE * step))
	if _run_t >= 0.0:
		_run_t += step
		_place()
	else:
		rotation.y = _facing - deg_to_rad(TO_PLAYER) * _to_player
		if _hopping:
			_aside = maxf(_aside - step / BACK_IN, 0.0)
		_stand()
	player.advance(step)
	_pose.carry_over(step)
	if move == STOP and _run_t >= 0.0:
		# Thrown back by the braking, as in the world (Tamer._lean_into()).
		var braked_for: float = _run_t - _brakes_at()
		_pose.lean_and_look(-Tamer.MAX_BODY_LEAN * smoothstep(0.0, 0.07, braked_for) * exp(-4.0 * maxf(braked_for - 0.12, 0.0)), 0.0, 0.0)
	var done: bool = not player.is_playing() or move == THROW and player.current_animation_position >= player.current_animation_length * THROW_ENDS
	if done and move != SLUMP and _run_t < 0.0:
		_start(_then, _then, 1.0)
	_pose.shoulders()
	_face.step(step)
	_pose.blink(step, _face.shut(), _face.holds_eyes())
	_life.step(step, 1.0 if move == RUN else 0.0, false, 0.0)
	_hair.step(step)
	_move_ball(step)
	_thing.step(move, player.current_animation_position if player.is_playing() else 0.0)



## Running: where it is after _run_t seconds. In: at full speed until the captured stop brakes it to its place; off: a
## turn on the heel and away.
func _place() -> void:
	var way := Vector3(sin(_facing), 0.0, cos(_facing))  # from the foe, out to the side
	if _off:
		var gone: float = maxf(_run_t - 0.12, 0.0)
		position = _home + way * Tamer.SPEED * gone * smoothstep(0.0, 0.35, gone)
		rotation.y = lerp_angle(rotation.y, _facing + PI, clampf(_run_t / 0.28, 0.0, 1.0))
		visible = position.distance_to(_home) < RUN_FROM * 1.6
		return
	var glide: float = Tamer.SPEED / Tamer.STOP_BRAKE
	var brakes: float = _brakes_at()
	rotation.y = _facing
	if _run_t < brakes:
		position = _home + way * (RUN_FROM - Tamer.SPEED * _run_t)
		return
	if move == RUN:
		_start(STOP, READY, 1.0)
		braked.emit(position - way * HEEL, -way)
	position = _home + way * glide * exp(-Tamer.STOP_BRAKE * (_run_t - brakes))
	if _run_t >= brakes + Tamer.STOP_TIME:
		_arrive()


func _move_ball(step: float) -> void:
	if not _ball.visible:
		return
	if _ball_t >= 0.0:
		_ball_t += step
	if move == RECALL:
		_ball_size = maxf(1.0 - smoothstep(PUTS_BACK.x, PUTS_BACK.y, player.current_animation_position), 0.01)
	elif _ball_is_next:
		_ball_size = clampf(_ball_t / NEXT_BALL, 0.01, 1.0)
	if _ball_t < _ball_waits:
		_ball_from = hand()
		_put_ball(_ball_from, 0.0)
		return
	if _ball_t - step < _ball_waits and step > 0.0:
		# The hand let go between two pictures: from where it was then.
		_ball_from = _ball_from.lerp(hand(), (_ball_waits - _ball_t + step) / step)
	var share: float = (_ball_t - _ball_waits) / _ball_flies
	if share >= 1.0:
		put_away_ball()
		return
	_put_ball(_ball_from.lerp(_ball_to, share) + Vector3(0.0, BALL_ARC * minf(_ball_flies / ARC_IN, 1.0) * sin(share * PI), 0.0), share * TAU * 1.5)


## The ball's middle at `at` (in the stage's space), rolled over by `roll`.
func _put_ball(at: Vector3, roll: float) -> void:
	var turn := Basis(Vector3.RIGHT, -roll)
	_ball.transform = Transform3D(turn, transform.affine_inverse() * at - turn * Vector3(0.0, BALL * 0.45 * _ball_size, 0.0)).scaled_local(Vector3.ONE * _ball_size)
