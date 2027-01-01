class_name Tamer
extends CharacterBody3D
## The player's tamer. Walks or runs where the keys, controller or on-screen stick point, slides
## along walls, turns smoothly to face the way it goes, and rides a bike.
## "Up" on the stick is the way the view looks (view_yaw): north (-z) while the camera never turns.
##
## Speed: a stick pushed a little walks (WALK_SPEED, a calm kid's pace), pushed all the way runs
## (SPEED). Keys run; Shift (or the controller's left shoulder) held walks. Its look ("Look/Model", made in Blender by
## scripts/story/blender/build_tamer.py) blends the walk into the run by speed, both put at the
## point of their cycle that matches the ground it really covered, so planted feet do not slide
## (TamerMoves). Getting going from standing steps off with the start move (by the ground covered,
## so the planted foot stays put); turning right round first turns on the spot, and at a run first
## plants and brakes; letting go at a run stops with a settling step; standing a while, it looks
## round now and then (idle_look). Each pair of moves cross-fades for its own time (fade()).
## On top of the moves (TamerPose): the upper body leans by how fast the tamer speeds up, slows
## down and turns; the head turns a little towards where it is about to go; on a slope each foot
## reaches the ground under it (the hips drop for the lower one); it breathes, glances and its shirt swings (TamerLife),
## and so does its hair (TamerHair). A foot landing at a walk or run
## sends footstep (StorySound and GroundMarks listen).
##
## The bike ("Look/Bike", Bike): B, the controller's Y or the touch RideButton gets on (a short
## mount move) and off again (mount backwards, after braking to a stop; landed when it is off).
## On the bike it is faster, steers more slowly, always rolls the way it faces, leans into turns,
## its wheels turn at ground speed and the pedals, with the feet on them, turn with the wheels.
## It blocks with a longer shape ("BikeShape"); getting on is refused in a doorway or where that
## shape would overlap something (ride_refused, and standing, the tamer shakes its head: NO).
##
## The body moves in physics steps (60 a second); screens draw at 60 or 120 frames a second. So
## what you see, the child node "Look", is drawn between the last two steps every frame. That keeps
## walking smooth without switching on Godot's game-wide physics interpolation (a project setting,
## and switching it on while running put every other node at the world's middle).

## Top speed on foot (a run), the walk, and on the bike (metres a second).
const SPEED: float = 5.0
const WALK_SPEED: float = 2.0
const RIDE_SPEED: float = 8.0
## How far the stick is pushed (0 to 1) for each speed: full walking speed from WALK_FULL_TILT, still
## a walk up to WALK_TILT, then faster up to a full run at RUN_FULL_TILT.
const WALK_FULL_TILT: float = 0.35
const WALK_TILT: float = 0.6
const RUN_FULL_TILT: float = 0.9
## How fast the tamer reaches its speed and stops again (per second, frame-rate independent).
const ACCELERATION: float = 14.0
## Speeding up is gentler than stopping: a kid pushes off into a run over a few steps, and the
## gait has time to turn from a walk into a run (momentum).
const SPEED_UP: float = 7.0
## Setting off from standing (the start move) the push-off is quicker, START_SPEED_UP at a standstill
## easing to SPEED_UP by walking speed, so the first step lands soon after pressing
## (heel down about 0.25 s in at a walk). Faster than a walk it speeds up at
## SPEED_UP: the start hands over to the walk's stride, and reaching a run's speed inside
## it would whirl the walk's legs.
const START_SPEED_UP: float = 32.0
const RIDE_ACCELERATION: float = 2.5
const RIDE_BRAKE: float = 4.0
const TURN_RATE: float = 12.0
## The bike steers at RIDE_TURN_RATE when slow and RIDE_TURN_RATE + RIDE_TURN_GAIN at full speed
## (so it gets round the town's corners at 8 m/s);
## how fast it is turning eases towards that over 1 / STEER_SMOOTH seconds,
## so the steering and the lean that follows it never jerk.
const RIDE_TURN_RATE: float = 4.0
const RIDE_TURN_GAIN: float = 4.0
const STEER_SMOOTH: float = 16.0
const GRAVITY: float = 20.0
## Below this height the tamer has fallen out of the world: it goes back to the start.
const FALL_LIMIT: float = -5.0

## What move() returns. WALK and RUN are the same blended gait, named by which has more of it.
const IDLE: StringName = &"idle"
const IDLE_LOOK: StringName = &"idle_look"
const WALK: StringName = &"walk"
const START: StringName = &"start"
const RUN: StringName = &"run"
const TURN: StringName = &"turn"
const STOP: StringName = &"stop"
const RIDE: StringName = &"ride"
const RIDE_IDLE: StringName = &"ride_idle"
const MOUNT: StringName = &"mount"
const DISMOUNT: StringName = &"dismount"
## The acts (tamer_acts.py): two ways to be bored, shoving at a wall, dropping, landing, and "the bike does not fit here".
const STRETCH: StringName = &"stretch"
const TAP: StringName = &"tap"
const PUSH: StringName = &"push"
const FALL: StringName = &"fall"
const TOUCHDOWN: StringName = &"touchdown"
const NO: StringName = &"no"
## What the tamer does when it stands a while, one after the other.
const BORED: Array[StringName] = [IDLE_LOOK, STRETCH, IDLE_LOOK, TAP]
## What it does with people and things when it is asked to (act()).
const NOD: StringName = &"nod"
const TELL: StringName = &"tell"
const WAVE: StringName = &"wave"
const HOLD_UP: StringName = &"hold_up"
const STARTLE: StringName = &"startle"
const GIVE: StringName = &"give"
const READ: StringName = &"read"
const LOOK_MAP: StringName = &"look_map"
const REACH: StringName = &"reach"
## Glad with nothing to show for it (the fight's own jump for joy).
const HOORAY: StringName = &"caught"
## A small gesture or something to read (GESTURES) does not cut one of these short.
const WEIGHTY: Array[StringName] = [HOLD_UP, HOORAY, STARTLE, GIVE]
const GESTURES: Array[StringName] = [NOD, TELL, WAVE, READ, LOOK_MAP]
## Turning to someone less than this far round (degrees), it just turns; further, it steps round (TURN).
const TURN_TO_DEG: float = 50.0
## No blink begins in these: they are over in a moment, and it would be all that is seen of the face.
const WATCHFUL: Array[StringName] = [START, TURN, FALL, MOUNT, DISMOUNT, STARTLE]
## It drops (FALL) after this many seconds without ground under it (a step or a bump is shorter), and bends its knees
## when it lands again.
const FALL_AFTER: float = 0.12
## It shoves at what stands in its way after this many seconds of getting nowhere: something at least as high as the hands
## (PUSH_HEIGHT; PUSH_HANDS to either side), no further off than they reach (PUSH_REACH), and nearly square ahead (the
## cosine PUSH_SQUARE).
const PUSH_AFTER: float = 0.35
const PUSH_HEIGHT: float = 1.1
const PUSH_REACH: float = 0.46
const PUSH_HANDS: float = 0.17
const PUSH_SQUARE: float = 0.8
## Metres of ground one walk cycle (two steps) covers, and one run cycle: WALK_STRIDE and
## RUN_STRIDE in build_tamer.py, measured from the motion capture at the kid's size (change both
## together; the build stops if the capture says otherwise, tests/story/test_tamer.gd fails on
## sliding feet).
const WALK_STRIDE: float = 1.455
const RUN_STRIDE: float = 2.621
## Between these ground speeds the walk blends into the run. The blend moves at most RUN_BLEND_RATE
## a second (all the way in 0.4 s), so even a quick speed-up shows a stride or two in between.
const RUN_FROM: float = 2.6
const RUN_FULL: float = 4.4
const RUN_BLEND_RATE: float = 2.5
## Faster than WALK_FROM over the ground (metres a second) a standing tamer starts walking; slower
## than STAND_BELOW a walking one stands. The gap keeps a speed that hovers near one number (sliding
## along a wall) from flicking between the two moves.
const WALK_FROM: float = 0.4
const STAND_BELOW: float = 0.2
## Seconds to blend from one move into another, unless FADES names the pair.
const BLEND_TIME: float = 0.2
## Cross-fade seconds for pairs of moves ("from>to"): none where the poses meet exactly (the start
## ends on the walk's pose at START_PHASE: a fade would hold its last pose while the body goes on,
## dragging the planted foot), quick where they nearly meet, longer where weight has to settle
## (stopping, standing up from a look). The start always hands over to the walk (the run
## share is held at none while it plays), so "start>run" is only a fallback, never used in play.
const FADES: Dictionary[String, float] = {
	"idle>start": 0.05, "idle_look>start": 0.25, "turn>start": 0.16, "stop>start": 0.2,
	"start>walk": 0.0, "start>run": 0.06, "start>idle": 0.3, "start>turn": 0.15, "start>stop": 0.15,
	"walk>idle": 0.3, "run>idle": 0.3, "walk>stop": 0.18, "run>stop": 0.18, "walk>turn": 0.15, "run>turn": 0.2,
	"stop>idle": 0.25, "stop>turn": 0.18, "turn>idle": 0.2, "idle>turn": 0.12, "idle_look>turn": 0.2,
	"idle>look_map": 0.3, "look_map>idle": 0.3, "idle>read": 0.3, "read>idle": 0.3,
	"idle>idle_look": 0.3, "idle_look>idle": 0.4,
	"ride>ride_idle": 0.45, "ride_idle>ride": 0.35, "mount>ride_idle": 0.12, "mount>ride": 0.35, "ride_idle>dismount": 0.15,
	"idle>stretch": 0.3, "stretch>idle": 0.3, "stretch>start": 0.25, "idle>tap": 0.3, "tap>idle": 0.3, "tap>start": 0.2,
	"idle>push": 0.25, "push>idle": 0.3, "push>start": 0.2, "push>turn": 0.2,
	"idle>fall": 0.10, "walk>fall": 0.10, "run>fall": 0.10, "start>fall": 0.10, "stop>fall": 0.10, "turn>fall": 0.10, "fall>touchdown": 0.06, "fall>start": 0.12, "touchdown>idle": 0.2,
	"touchdown>start": 0.15, "idle>no": 0.12, "no>idle": 0.2,
	"ride>dismount": 0.25, "dismount>idle": 0.15, "idle>mount": 0.09,
}
## Pairs of moves whose arms ease over longer than the rest (seconds, "from>to"). Setting off while
## looking round, the hand comes down from shading the eyes into the walk's swing over this long
## rather than whipping down in the body's fade; setting off from standing, the quicker push-off
## (START_SPEED_UP) plays the start's first arm swing in a few frames, so its arms ease in too.
## Coming to a stop at a walk, the arms swing out a little after the feet stand. Out of a turn on the spot the fists are
## still half shut as the start begins: they open over this long. Off the bike, the arms come down from its grips; onto
## it, they reach for them as softly.
## For these pairs _animate switches the Transition node at once (its fade is one time for every
## bone) and TamerPose eases the difference out instead: the legs over the pair's FADES time, the
## arms over this. A pair whose FADES time is 0 is not eased at all (it switches plainly).
const ARM_FADES: Dictionary[String, float] = {"idle_look>start": 0.6, "idle>start": 0.25, "turn>start": 0.3, "walk>idle": 0.55, "dismount>idle": 0.3, "idle>mount": 0.2}
## Where in its cycle the walk takes over from the start move, and the metres the start covers:
## START_PHASE and START_DISTANCE in build_tamer.py (change them together).
const START_PHASE: float = 0.75
const START_DISTANCE: float = 0.7682
## The start clip runs on to START_OVER times START_DISTANCE (the walk's own pose past the
## hand-over: build_tamer.py START_OVER), so a frame that still shows it just after the hand-over
## shows the right pose.
const START_OVER: float = 1.1
## Pushing more than this far round from the way it faces (degrees) turns on the spot first.
const TURN_FROM_DEG: float = 120.0
## The turn on the spot lasts as long as its move (build_tamer.py TURN_FRAMES at 30 a second). The body goes round eased, between
## the shares TURN_BEGINS and TURN_ENDS of it: the clip's feet step round by the same numbers, so a planted one stays put.
const TURN_TIME: float = 0.6
const TURN_BEGINS: float = 0.04
const TURN_ENDS: float = 0.86
## Its three steps land at these shares of it (build_tamer.py TURN_OPENS, TURN_PASSES, TURN_CLOSES): the inside foot, the
## outside one, the inside one again.
const TURN_LANDS_1: float = 0.36
const TURN_LANDS_2: float = 0.72
const TURN_LANDS_3: float = 0.96
## Pushing on, it sets off again this long (seconds) before the turn is over.
const TURN_GOES: float = 0.16
## A turn that begins while the last one still shows starts its move again, out of the pose it was in (seconds).
const TURN_AGAIN: float = 0.12
## Moving off at a run out of the turn, the start move takes over from it at this speed (metres a second), as far on as if it
## had already gone START_GOT metres: it never stands between the two. The body leans PUSH_OFF_LEAN degrees into it.
const START_TAKES_OVER: float = 0.3
const START_GOT: float = 0.05
const PUSH_OFF_LEAN: float = 11.0
## Letting go faster than this (metres a second) stops with the stop move, which lasts STOP_TIME
## (its frames in build_tamer.py at 30 a second). While it plays the body brakes at STOP_BRAKE a
## second (its speed falls as exp(-STOP_BRAKE * t)): the braking the build took out of the captured
## stop, so the planted foot stays put (build_tamer.py prints it).
const STOP_FROM: float = 3.5
const STOP_TIME: float = 0.933
const STOP_BRAKE: float = 7.497
## Startled at a run it stops this fast (per second), before its feet land from the jump.
const STARTLE_BRAKE: float = 22.0
## Reversing faster than STOP_FROM first plants and brakes (the stop move, slowing at PLANT_BRAKE a
## second) until slower than TURN_BELOW, then turns: momentum, not an instant flip.
const PLANT_BRAKE: float = 6.0
const TURN_BELOW: float = 1.5
## The upper body's lean on foot (degrees): LEAN_PER_ACCEL for each m/s² of speeding up (back when
## slowing), TURN_LEAN_SHARE of the lean a turn's sideways pull asks for, never more than
## MAX_BODY_LEAN; it follows at BODY_LEAN_RATE a second.
const LEAN_PER_ACCEL: float = 1.1
const TURN_LEAN_SHARE: float = 0.4
const MAX_BODY_LEAN: float = 14.0
const BODY_LEAN_RATE: float = 8.0
## The head turns towards where the tamer is going, at most LOOK_AHEAD_MAX degrees, at LOOK_RATE.
const LOOK_AHEAD_MAX: float = 40.0
const LOOK_RATE: float = 6.0
## Feet on slopes: each foot looks for the ground from FOOT_RAY above the tamer's feet to FOOT_RAY
## below and reaches at most FOOT_MAX_OFFSET up or down from where the move has it. The reach
## follows the ground's height under each foot (not the body's), so a planted foot stays on its
## spot while the body climbs past it. Rolling ground is followed at once (a lag lets a swinging
## foot catch on rising ground); only ground that jumps faster than FOOT_JUMP_SPEED metres a second
## between two frames (onto a step or a stone; 5 cm in a 60th, whatever the frame rate) eases in at
## FOOT_RATE a second. Each foot also tilts to the slope under it (its ground's normal, eased at
## FOOT_RATE, at most FOOT_MAX_TILT degrees: foot_tilt()). On the bike or in the air the feet stay
## exactly as the move has them.
const FOOT_RAY: float = 0.6
const FOOT_MAX_TILT: float = 35.0
const FOOT_MAX_OFFSET: float = 0.3
const FOOT_RATE: float = 30.0
const FOOT_JUMP_SPEED: float = 3.0
## The left and the right foot (footstep's first argument).
const LEFT: int = 0
const RIGHT: int = 1
## Standing still, the tamer looks round about every LOOK_EVERY seconds, give or take LOOK_SPREAD.
const LOOK_EVERY: float = 8.0
const LOOK_SPREAD: float = 2.0
const LOOK_SEED: int = 1128
## On the bike, faster than RIDE_FROM it pedals; slower than RIDE_STAND_BELOW it stops, one foot down.
const RIDE_FROM: float = 0.3
const RIDE_STAND_BELOW: float = 0.15
const MOUNT_TIME: float = 0.6
## How fast a stopped bike's crank is set to Bike.IDLE_CRANK (per second).
const CRANK_SET_RATE: float = 8.0
## But no faster than this (radians per second), or the feet would whirl.
const CRANK_SET_MOST: float = 7.0
## And stepping off, as fast as the body goes over into that move (per second).
const CRANK_OFF_RATE: float = 14.0
const CRANK_OFF_MOST: float = 7.0
## Braking, the crank eases to there this fast (per second), never faster than the wheels would turn it.
const CRANK_REST_RATE: float = 4.0
## Riding, it stands on the pedals while it is this much (m/s) short of the speed it wants, and brakes on straight arms
## while it is as much too fast; within HASTE_NEAR of the speed it wants it sits down. How fast it changes between them (per second).
const HASTE_SPEED: float = 2.5
const HASTE_NEAR: float = 0.6
const HASTE_RATE: float = 5.0
const BRAKE_RATE: float = 14.0
const HASTE_DONE: float = 0.5
## Braking at least this hard (a share of the whole pose) stops the feet; just easing off, they pedal on. Between the two
## the crank slows.
const FEET_STOP := Vector2(0.12, 0.5)
## Speeding up, the bike rolls this far (degrees) to either side against the pedals.
const HASTE_SWAY: float = 4.5
## Braking tips the bike over its front wheel, as a spring: degrees for each m/s² of slowing, the most of it, the spring's
## own swings a second and its damping, and the push (degrees a second) as a foot goes down, that it settles from.
const DIP_PER_BRAKE: float = 0.16
const DIP_MOST: float = 3.0
const DIP_HZ: float = 1.9
const DIP_DAMPING: float = 0.38
const DIP_AT_STOP: float = 34.0
## The nose this far up (degrees), the body is thrown all the way forward (TamerMoves.set_lurch()).
const LURCH_DIP: float = 1.6
## Lean into a turn: this share of the lean a real bike needs, never more than MAX_LEAN degrees.
const LEAN_SHARE: float = 0.5
const MAX_LEAN: float = 14.0
const LEAN_RATE: float = 6.0
## No getting on the bike this close to a door (metres).
const DOORWAY: float = 1.6
## Dust puffs at the feet from this share of a run.
const DUST_FROM: float = 0.6
## Landing after a drop puffs them for this long (seconds).
const LANDING_DUST: float = 0.2
## Braking from a run too, while the feet dig in.
const BRAKING_DUST: float = 0.25
## Where the puffs come from, ahead of the feet's middle (metres): behind the heels at a run, under the feet otherwise.
const DUST_BEHIND: float = 0.24
const DUST_UNDER: float = -0.06
## Braking on the bike harder than this (_haste), the back wheel raises dust, this far behind the middle (metres).
const DUST_SKID: float = 0.45
const DUST_WHEEL: float = 0.55
## See soften(): how soft the edge of the light is on the kid, and how warm.
const SOFT_EDGE: float = 0.15
const SOFT_BLUSH: float = 0.16
## The body's shadow comes from a copy of it that draws only the shadow, at a lighter level of
## detail (this lod_bias; the body on screen keeps its own). The body has 19.5k triangles,
## its copy draws about 5k of them at walking distance; at 0.5 it draws at most half, the soft shadow
## on the ground unchanged to the eye.
## The saving needs the body's import to make levels of detail (test_motion checks it does).
const SHADOW_LOD_BIAS: float = 0.5

## Sent after the tamer jumps back to its start, so the camera can jump with it.
signal moved_to_start
## Sent when the player asks to get on the bike where it does not fit.
signal ride_refused
## Sent when a foot lands at a walk or a run (LEFT or RIGHT, where it lands on the ground).
signal footstep(foot: int, at: Vector3)
## Both feet down after a fall.
signal touched_down
## Sent when the tamer stands on the ground again after getting off the bike.
signal landed

## The on-screen stick, if there is one (StoryScreen connects it).
var stick: TouchStick
## StoryLife's walking titan, while there is one.
var buddy: Buddy
## While true the player's input is not read: the tamer walks by `held_push` instead (BuildingDoors
## walks it through a doorway while the screen fades) and the bike button is ignored.
var held: bool = false
var held_push: Vector2 = Vector2.ZERO
## The way over the ground the player (or held_push) asked for in the last step (0 to 1 long), whatever stood in it.
var asked: Vector2 = Vector2.ZERO
## A way over the ground that a push is bent towards (up to 1 long), as at a door a little to the side (BuildingDoors): it
## moves nobody who does not push, and never makes a push longer.
var guide: Vector2 = Vector2.ZERO
## Something carries the tamer through the air (WindStones, StarTrail): where its feet are to be this step, or null. Nothing
## stops it on the way and there is no ground under it (it hangs as in a fall); set to null it drops onto what is there.
var carried_to: Variant = null
## Which way the player's view looks (radians, as rotation.y: 0 north): "up" on the stick walks that way
## (FollowCamera sets it when its view turns; held_push stays the world's own way).
var view_yaw: float = 0.0
## True inside a building: the bike stays outside, so getting on is refused.
var indoors: bool = false
var weather: Weather
## Where the tamer starts, and goes back to after a fall.
var start: Vector3 = TownLayout.START
## The doors of the place the tamer travelled to (PlaceTravel sets them, on the footprints' front
## edges): no getting on the bike in those doorways either.
var other_doors: Array[Vector3] = []
var _step_before: Vector3
var _step_now: Vector3
## The facing (rotation.y) at the last two physics steps, drawn between like the position.
var _yaw_before: float = 0.0
var _yaw_now: float = 0.0
var _router: GameRouter
var _moves: TamerMoves
## How fast the tamer moved over the ground in the last physics step (metres a second).
var _ground_speed: float = 0.0
var _move: StringName = IDLE
## Where in its cycle the gait is (0 to 1), and how much of it is the run.
var _phase: float = START_PHASE
var _run_share: float = 0.0
var _riding: bool = false
## Braking to get off; once stopped, the dismount starts.
var _getting_off: bool = false
var _ride_asked: bool = false
## Seconds left of getting on or off, of a turn on the spot, of a stop, of something to do while standing long (BORED).
var _mount_left: float = 0.0
var _mount_before: float = 0.0
var _turn_left: float = 0.0
var _turn_to: float = 0.0
## Which way round (1 to the left, -1 to the right), and how much of the way it has gone (0 to 1).
var _turn_way: float = 1.0
var _turn_gone: float = 0.0
var _stop_left: float = 0.0
var _bored_left: float = 0.0
var _bored_next: int = 0
## The act asked for last (empty: none), seconds left of it (INF: until end_act()), and what it holds.
var _act: StringName = &""
## A turn on the spot has begun while the last one's move still showed.
var _turns_again: bool = false
var _act_left: float = 0.0
var _act_gone: float = 0.0
var _thing: TamerThing
## The cloud of dust the bike pops out of, and goes away in.
var _bike_puff: CPUParticles3D
## Turning to someone without steps: where to (NAN: not).
var _look_to: float = NAN
## Seconds without ground, seconds of getting nowhere, and what is left of the landing.
var _air_time: float = 0.0
var _stuck_time: float = 0.0
var _stuck_push: Vector2 = Vector2.ZERO
## What it walked into is a wall to shove at.
var _at_wall: bool = false
var _touchdown_left: float = 0.0
## How it pedals now (TamerMoves.set_haste()).
var _haste: float = 0.0
var _haste_before: float = 0.0
var _haste_lead: float = 0.0
var _idle_for: float = 0.0
var _next_look: float = LOOK_EVERY
var _rng := RandomNumberGenerator.new()
## Seconds left of the "no" when the bike does not fit (NO).
var _no_left: float = 0.0
## Braking before turning round at a run.
var _planting: bool = false
## Metres covered since the start move began (drawn frames, like the gait's phase).
var _start_went: float = 0.0
## The bike's turning speed (radians a second), eased (STEER_SMOOTH).
var _steer_rate: float = 0.0
## The upper body's lean (degrees: forward, and to the right), the head's turn (degrees, to the
## left), and each foot's reach to the ground (metres, wanted and drawn).
var _lean_forward: float = 0.0
var _lean_side: float = 0.0
var _look_turn: float = 0.0
var _foot_ground: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
var _foot_ground_drawn: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
var _foot_ground_before: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
var _foot_reach: PackedFloat32Array = PackedFloat32Array([0.0, 0.0])
var _foot_last: PackedVector3Array = PackedVector3Array([Vector3.ZERO, Vector3.ZERO])
var _foot_normal: PackedVector3Array = PackedVector3Array([Vector3.UP, Vector3.UP])
var _foot_normal_drawn: PackedVector3Array = PackedVector3Array([Vector3.UP, Vector3.UP])
var _speed_before: float = 0.0
## Physics steps in a row on the floor (0 in the air).
var _floor_steps: int = 0
## The speed on foot the player is asking for (metres a second).
var _wanted_speed: float = 0.0
var _pose: TamerPose
var _life: TamerLife
var _hair: TamerHair
var _face: TamerFace
## The child nodes, looked up once (they are used every drawn frame).
@onready var _look: Node3D = get_node("Look") as Node3D
@onready var _bike: Bike = get_node("Look/Bike") as Bike
@onready var _bike_shape: CollisionShape3D = get_node("BikeShape") as CollisionShape3D
@onready var _dust: CPUParticles3D = get_node("Look/Dust") as CPUParticles3D
## The wheels' and the crank's angles (radians) at the last two physics steps.
var _wheel_before: float = 0.0
var _wheel_now: float = 0.0
var _crank_before: float = Bike.IDLE_CRANK
var _crank_now: float = Bike.IDLE_CRANK
## Degrees the bike leans (positive to the left) and dips over its front wheel, and how fast that changes.
var _lean: float = 0.0
var _dip: float = 0.0
var _dip_before: float = 0.0
var _dip_speed: float = 0.0


func _ready() -> void:
	_router = GameRouter.of(self)
	_step_before = global_position
	_step_now = global_position
	_foot_ground = PackedFloat32Array([global_position.y, global_position.y])
	_foot_ground_drawn = _foot_ground.duplicate()
	_foot_ground_before = _foot_ground.duplicate()
	_moves = TamerMoves.new(look().get_node("Model/AnimationPlayer") as AnimationPlayer)
	_pose = TamerPose.new(look().find_child("Skeleton3D", true, false) as Skeleton3D)
	_life = TamerLife.new(_pose.skeleton())
	_hair = TamerHair.new(_pose.skeleton())
	_face = TamerFace.new(_pose.skeleton())
	_thing = TamerThing.new(_pose.skeleton())
	_bike_puff = Bike.puff(dust())
	cheap_shadow(_pose.skeleton())
	# The same look-round timings every run, so tests and videos repeat.
	_rng.seed = LOOK_SEED
	_next_look = _pick_look()
	_set_riding(false)
	_animate(0.0)


func look() -> Node3D:
	return _look


## A softer edge between light and shade on the kid than the style's crisp one (LookToon), as the titans have: a hard line across the
## face reads as a stain. Call once its toon materials are on.
static func soften(sk: Skeleton3D) -> void:
	for node: Node in sk.get_children():
		var body: MeshInstance3D = node as MeshInstance3D
		if body == null or body.mesh == null:
			continue
		for i: int in body.mesh.get_surface_count():
			var toon: ShaderMaterial = body.get_surface_override_material(i) as ShaderMaterial
			if toon != null:
				toon.set_shader_parameter(&"band_soft", SOFT_EDGE)
				toon.set_shader_parameter(&"edge_amount", SOFT_BLUSH)


## Gives the skinned body a shadow-only copy at SHADOW_LOD_BIAS and stops it casting its own.
static func cheap_shadow(sk: Skeleton3D) -> void:
	for node: Node in sk.get_children():
		var body: MeshInstance3D = node as MeshInstance3D
		if body == null or body.skin == null or body.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		var shadow: MeshInstance3D = body.duplicate() as MeshInstance3D
		shadow.name = String(body.name) + "_shadow"
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		shadow.lod_bias = SHADOW_LOD_BIAS
		body.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		body.add_sibling(shadow)


func bike() -> Bike:
	return _bike


func bike_shape() -> CollisionShape3D:
	return _bike_shape


func dust() -> CPUParticles3D:
	return _dust


## The breath, the glances and the shirt's swing on top of the moves.
func life() -> TamerLife:
	return _life


func hair() -> TamerHair:
	return _hair


## The face that goes with the moves.
func face() -> TamerFace:
	return _face


## The model's moves (tests read the tree and the clips).
func moves() -> TamerMoves:
	return _moves


## The move playing now: IDLE, START, WALK, RUN, TURN, STOP, one of the acts (IDLE_LOOK, STRETCH, TAP, PUSH, FALL,
## TOUCHDOWN, NO, and what act() plays: NOD to REACH, HOORAY), RIDE, RIDE_IDLE, MOUNT or DISMOUNT.
func move() -> StringName:
	return _move


func ground_speed() -> float:
	return _ground_speed


func run_share() -> float:
	return _run_share


func gait_phase() -> float:
	return _phase


func is_riding() -> bool:
	return _riding


## The upper body's lean on top of the moves (degrees: forward, and to the right).
func body_lean() -> Vector2:
	return Vector2(_lean_forward, _lean_side)


## How far the head is turned towards where the tamer goes (degrees, to the left).
func look_turn() -> float:
	return _look_turn


## How far each foot reaches up (or down, negative) to the ground under it, as drawn (metres).
func foot_reach() -> PackedFloat32Array:
	return _foot_reach


## How far the wheels have turned in all (radians, forward is growing).
func wheel_angle() -> float:
	return _wheel_now


func crank_angle() -> float:
	return _crank_now


func lean() -> float:
	return _lean


## The wheels' and the crank's angles as drawn this frame (between the last two physics steps).
func drawn_wheel_angle(fraction: float = Engine.get_physics_interpolation_fraction()) -> float:
	return lerpf(_wheel_before, _wheel_now, fraction)


func drawn_crank_angle(fraction: float = Engine.get_physics_interpolation_fraction()) -> float:
	return lerp_angle(_crank_before, _crank_now, fraction)


## Where the tamer is drawn this frame (between the last two physics steps). The camera follows this.
func drawn_position() -> Vector3:
	return _step_before.lerp(_step_now, Engine.get_physics_interpolation_fraction())


## Which way the tamer is drawn facing, `fraction` of the way from the last physics step to the
## next (screens draw at 120 frames a second, turning happens 60 times a second).
func drawn_yaw(fraction: float = Engine.get_physics_interpolation_fraction()) -> float:
	return lerp_angle(_yaw_before, _yaw_now, fraction)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(StoryControls.RIDE) and not event.is_echo():
		_ride_asked = true


func _process(delta: float) -> void:
	var fraction: float = Engine.get_physics_interpolation_fraction()
	var shown: Node3D = look()
	shown.global_position = drawn_position()
	# Leaning rolls the look about its forward axis (z), after it is turned to face its way.
	var crank: float = drawn_crank_angle(fraction)
	var haste: float = lerpf(_haste_before, _haste, fraction)
	var dip: float = lerpf(_dip_before, _dip, fraction)
	var sway: float = HASTE_SWAY * maxf(haste, 0.0) * sin(crank)
	shown.basis = Basis(Vector3.UP, drawn_yaw(fraction)) * Basis(Vector3.BACK, deg_to_rad(_lean + sway)) * Basis(Vector3.RIGHT, deg_to_rad(-dip))
	bike().turn_to(drawn_wheel_angle(fraction), crank)
	if _move == WALK or _move == RUN:
		var before: float = _phase
		_phase = fposmod(_phase + _ground_speed * delta / stride(), 1.0)
		_moves.set_gait(_phase, _run_share)
		for foot: int in [LEFT, RIGHT]:
			if _passed(before, _phase, 0.5 * foot):
				_step(foot)
	elif _move == START:
		# Not stopped at START_DISTANCE: what this frame went past it carries on into the walk
		# (_animate), so the planted foot does not stand still for a frame and slide.
		var went_before: float = _start_went
		_start_went += _ground_speed * delta
		_moves.set_start(_start_went / (START_DISTANCE * START_OVER))
		# The start's right foot lands where the walk's does (half way through its cycle).
		if _passed(_start_phase(went_before), _start_phase(_start_went), 0.5):
			_step(RIGHT)
	_moves.set_ride(fposmod(crank / TAU, 1.0))
	_moves.set_haste(haste)
	# The bike's nose comes up as it stands: that is when the body goes on.
	_moves.set_lurch(-dip / LURCH_DIP if _move == RIDE_IDLE else 0.0)
	if _move == MOUNT or _move == DISMOUNT:
		# Only while it plays: fading out after getting off, it stays at the standing end. Counted down in physics steps, but
		# drawn in between them like the fade into it (else the two run by different clocks, and an arm jerks where they add up).
		var got: float = 1.0 - lerpf(_mount_before, _mount_left, fraction) / MOUNT_TIME
		var on: float = 1.0 - got if _move == DISMOUNT else got
		_moves.set_mount(on)
		bike().come_out(on)
	else:
		bike().come_out(1.0)
	_moves.advance(delta)
	_pose.carry_over(delta)
	_pose.shoulders()
	_face.play(_state_of(_move))
	_face.wander = _life.wandering()
	_face.step(delta)
	_pose.blink(delta, _face.shut(), _move in WATCHFUL or _face.holds_eyes())
	_feel_ground()
	_touch_up(delta)
	if _move == _act:  # until then it waits, the thing not out yet
		_thing.step(_move, _act_gone)
	_life.step(delta, _run_share if _move == RUN or _move == WALK else 0.0, _move == IDLE or _move == RIDE_IDLE, _look_turn)
	_hair.step(delta)


## Adds the lean, the look and the feet's reach to the ground on top of the pose the moves gave.
func _touch_up(delta: float) -> void:
	var free: bool = _riding or not is_on_floor()
	for foot: int in [LEFT, RIGHT]:
		# Rolling ground: the drawn height moves with the ground's own change at once. A jump faster
		# than FOOT_JUMP_SPEED is not followed; the gap it leaves eases out all the way (no last
		# snap). On the bike or in the air _foot_ground is the body's height: followed exactly.
		var changed: float = _foot_ground[foot] - _foot_ground_before[foot]
		_foot_ground_before[foot] = _foot_ground[foot]
		if free:
			_foot_ground_drawn[foot] = _foot_ground[foot]
		elif absf(changed) <= FOOT_JUMP_SPEED * delta:
			_foot_ground_drawn[foot] += changed
		_foot_ground_drawn[foot] = lerpf(_foot_ground_drawn[foot], _foot_ground[foot], 1.0 - exp(-FOOT_RATE * delta))
		_foot_reach[foot] = clampf(_foot_ground_drawn[foot] - drawn_position().y, -FOOT_MAX_OFFSET, FOOT_MAX_OFFSET)
		# lerp, not slerp: both point up-ish, and Vector3.slerp of two nearly equal vectors builds an
		# unnormalized axis (an engine error every frame on the wild ground).
		_foot_normal_drawn[foot] = _foot_normal_drawn[foot].lerp(_foot_normal[foot], 1.0 - exp(-FOOT_RATE * delta)).normalized()
	_pose.lean_and_look(_lean_forward, _lean_side, _look_turn)
	_pose.reach_ground(_foot_reach[LEFT], _foot_reach[RIGHT], _foot_normal_drawn)


## The walk's phase the start is at, `went` metres in (START_PHASE when it hands over).
static func _start_phase(went: float) -> float:
	return START_PHASE - (START_DISTANCE - went) / WALK_STRIDE


## True when a phase going from `before` to `now` (forward, wrapping at 1) passed `mark`.
static func _passed(before: float, now: float, mark: float) -> bool:
	var to_mark: float = fposmod(mark - before, 1.0)
	return to_mark > 0.0 and to_mark <= fposmod(now - before, 1.0)


## A foot landed: where it is, on the ground under it.
func _step(foot: int) -> void:
	if not is_on_floor():
		return
	var at: Vector3 = foot_position(foot)
	at.y = _foot_ground[foot]
	footstep.emit(foot, at)


## Where the left or right foot's ankle is in the world now.
func foot_position(foot: int) -> Vector3:
	var sk: Skeleton3D = _pose.skeleton()
	var bone: int = sk.find_bone("foot.L" if foot == LEFT else "foot.R")
	return (sk.global_transform * sk.get_bone_global_pose(bone)).origin


## Metres one gait cycle covers at the current blend of walk and run.
func stride() -> float:
	return lerpf(WALK_STRIDE, RUN_STRIDE, _run_share)


func _physics_process(delta: float) -> void:
	# While the screen fades to another, the player's input is not for this screen (Router).
	if _router.is_busy():
		_step_before = _step_now
		_yaw_before = _yaw_now
		_wheel_before = _wheel_now
		_crank_before = _crank_now
		_haste_before = _haste
		_dip_before = _dip
		_mount_before = _mount_left
		_ground_speed = 0.0
		_ride_asked = false
		_animate(delta)
		return
	if _ride_asked:
		_ride_asked = false
		if not held:
			_on_ride_pressed()
	var push: Vector2 = held_push if held else StoryControls.walk_vector(stick.vector if stick != null else Vector2.ZERO).rotated(-view_yaw)
	asked = push
	if not held and guide != Vector2.ZERO and push.length() > 0.3:
		push = (push + guide * push.length()).limit_length(push.length())
	_count_down(delta)
	if _riding:
		_ride(push, delta)
	else:
		_walk(push, delta)
	var solid: int = collision_mask
	if carried_to != null:
		velocity = ((carried_to as Vector3) - global_position) / delta
		collision_mask = 0
	elif is_on_floor():
		velocity.y = 0.0
	else:
		velocity.y -= GRAVITY * delta
	move_and_slide()
	collision_mask = solid
	if carried_to != null:
		velocity = Vector3.ZERO  # Set down, it stands.
	if global_position.y < FALL_LIMIT:
		back_to_start()
		return
	_step_before = _step_now
	_step_now = global_position
	_yaw_before = _yaw_now
	_yaw_now = rotation.y
	# What it really moved over the ground (a wall stops it even while the stick still pushes).
	# In the air there is no ground to step on, so it stands (falling off the world, say).
	var real: Vector3 = get_real_velocity()
	_speed_before = _ground_speed
	_floor_steps = _floor_steps + 1 if is_on_floor() else 0
	_ground_speed = Vector2(real.x, real.z).length() if is_on_floor() else 0.0
	# Speeding up to a run, the gait turns into a run's as soon as it can (the walk played that fast
	# whirls its legs); slowing down it follows the ground.
	# The start move is a walk's step: the gait takes over from it as a walk (the share held at none
	# while it plays: it ends on the walk's own pose), then turns into a run.
	var going: bool = _move == WALK or _move == RUN
	var heading_for: float = maxf(_ground_speed, _wanted_speed) if going else _ground_speed
	var run_to: float = clampf((heading_for - RUN_FROM) / (RUN_FULL - RUN_FROM), 0.0, 1.0)
	if _move == START:
		run_to = 0.0
	_run_share = move_toward(_run_share, run_to, RUN_BLEND_RATE * delta)
	_turn_bike_parts(delta)
	_feel_air_and_walls(delta, push)
	_animate(delta)
	_lean_into(delta, push)


## The upper body leans by how fast the tamer speeds up or slows down and by how hard it turns,
## and the head turns towards where it goes (on foot; on the bike the whole look leans instead).
func _lean_into(delta: float, push: Vector2) -> void:
	var forward: float = 0.0
	var side: float = 0.0
	var look_to: float = 0.0
	# Leaving the ground for a step (a bump) zeroes the ground speed: no lean from that, nor from
	# landing again (the last two steps were both on the floor).
	if not _riding and _floor_steps >= 2:
		forward = clampf((_ground_speed - _speed_before) / delta * LEAN_PER_ACCEL, -MAX_BODY_LEAN, MAX_BODY_LEAN)
		# The start move leans into its first step itself (build_tamer.py start_pose_raw): the push-off's
		# speed-up adds none on top. It would tip the body in and out within a tenth of a second, and
		# swing a hand hanging beside the thigh into it.
		if _move == START and forward > 0.0:
			forward = 0.0
		if _wanted_speed > WALK_SPEED and _turn_left > 0.0:
			forward = PUSH_OFF_LEAN * smoothstep(0.5, 0.8, 1.0 - _turn_left / TURN_TIME)
		var yaw_rate: float = angle_difference(_yaw_before, _yaw_now) / delta
		# Turning left (yaw growing) leans left, which is negative here.
		side = clampf(-rad_to_deg(atan(_ground_speed * yaw_rate / GRAVITY)) * TURN_LEAN_SHARE, -MAX_BODY_LEAN, MAX_BODY_LEAN)
	if _turn_left > 0.0:
		look_to = angle_difference(rotation.y, _turn_to)
	elif push.length() > 0.05:
		look_to = angle_difference(rotation.y, facing_of(push))
	look_to = clampf(rad_to_deg(look_to), -LOOK_AHEAD_MAX, LOOK_AHEAD_MAX)
	var follow: float = 1.0 - exp(-BODY_LEAN_RATE * delta)
	_lean_forward = lerpf(_lean_forward, forward, follow)
	_lean_side = lerpf(_lean_side, side, follow)
	_look_turn = lerpf(_look_turn, look_to, 1.0 - exp(-LOOK_RATE * delta))


## The ground's height under each foot (the tamer's own height on the bike or in the air, so the
## feet stay as the move has them). Every drawn frame, where each foot was drawn: feet move between
## drawn frames, and a screen may draw more or fewer frames than there are physics steps.
func _feel_ground() -> void:
	for foot: int in [LEFT, RIGHT]:
		_foot_ground[foot] = drawn_position().y
		_foot_normal[foot] = Vector3.UP
		# Where the foot will be drawn next (it moved about as far since the last frame), so a foot
		# swinging onto rising ground is lifted in time; after a jump (place_at) just where it is.
		var now: Vector3 = foot_position(foot)
		var moved: Vector3 = now - _foot_last[foot]
		_foot_last[foot] = now
		if _riding or not is_on_floor():
			continue
		var at: Vector3 = now + moved if moved.length() < FOOT_RAY else now
		var query := PhysicsRayQueryParameters3D.create(Vector3(at.x, global_position.y + FOOT_RAY, at.z),
			Vector3(at.x, global_position.y - FOOT_RAY, at.z))
		query.exclude = [get_rid()]
		var hit: Dictionary = get_world_3d().direct_space_state.intersect_ray(query)
		if not hit.is_empty():
			_foot_ground[foot] = (hit.position as Vector3).y
			_foot_normal[foot] = foot_tilt(hit.normal as Vector3)


## The ground's `normal` as a foot may follow it: tilted at most FOOT_MAX_TILT degrees from
## upright (a ray that grazes a rock's side or a cliff face would turn the shoe on its side), and
## upright for a face that points down or straight sideways.
static func foot_tilt(normal: Vector3) -> Vector3:
	var flat := Vector3(normal.x, 0.0, normal.z)
	if normal.y <= 0.0 or flat.length() < 1e-4:
		return Vector3.UP
	var most: float = deg_to_rad(FOOT_MAX_TILT)
	if normal.normalized().y >= cos(most):
		return normal.normalized()
	return flat.normalized() * sin(most) + Vector3.UP * cos(most)


func _count_down(delta: float) -> void:
	if _turn_left > 0.0:
		_turn_steps(1.0 - _turn_left / TURN_TIME, 1.0 - maxf(_turn_left - delta, 0.0) / TURN_TIME)
	_turn_left = maxf(_turn_left - delta, 0.0)
	_stop_left = maxf(_stop_left - delta, 0.0)
	# An act waits its turn: it is over once it has been seen, not once something else has played in its place.
	if _move == NO:
		_no_left = maxf(_no_left - delta, 0.0)
	if _move == TOUCHDOWN:
		_touchdown_left = maxf(_touchdown_left - delta, 0.0)
	if _move == _act and _act_left > 0.0:
		_act_left = maxf(_act_left - delta, 0.0)
		_act_gone += delta
		if _act_left == 0.0:
			end_act()
	_mount_before = _mount_left
	if _mount_left > 0.0:
		var puffs_at: float = MOUNT_TIME * (Bike.PUFF_BACK if _getting_off else 1.0 - Bike.PUFF_AT)
		if _mount_left > puffs_at and _mount_left - delta <= puffs_at:
			_pop_bike()
		_mount_left = maxf(_mount_left - delta, 0.0)
		if _mount_left == 0.0 and _getting_off:
			_set_riding(false)
			landed.emit()


## The way the tamer faces when it goes along `push`.
static func facing_of(push: Vector2) -> float:
	return atan2(-push.x, -push.y)


## Ground speed for a stick pushed `tilt` (0 to 1) on foot: walks, then runs (see WALK_TILT).
## With `walk_only` (Shift held) it never runs.
static func foot_speed(tilt: float, walk_only: bool) -> float:
	var walk: float = WALK_SPEED * clampf(tilt / WALK_FULL_TILT, 0.0, 1.0)
	if walk_only or tilt <= WALK_TILT:
		return walk
	return lerpf(WALK_SPEED, SPEED, clampf((tilt - WALK_TILT) / (RUN_FULL_TILT - WALK_TILT), 0.0, 1.0))


func _walk(push: Vector2, delta: float) -> void:
	var pushing: bool = push.length() > 0.05
	var aim: float = facing_of(push)
	var reversing: bool = push.length() > 0.3 and absf(angle_difference(rotation.y, aim)) > deg_to_rad(TURN_FROM_DEG)
	if _turn_left > 0.0:
		# Swinging the stick on during a turn turns to where it points now.
		if push.length() > 0.3:
			_turn_to = aim
	elif reversing and is_on_floor() and _ground_speed >= (TURN_BELOW if _planting else STOP_FROM):
		# Right round at a run: plant and brake first (the stop move), turn once slow.
		if not _planting:
			_planting = true
			_stop_left = STOP_TIME
	elif reversing:
		# Right round: turn on the spot first.
		_step_round(aim)
	else:
		_planting = false
		if not pushing and _ground_speed >= STOP_FROM and is_on_floor():
			_stop_left = STOP_TIME
		elif pushing:
			_stop_left = 0.0
	var speed: float = 0.0 if _turn_left > TURN_GOES or _planting else foot_speed(push.length(), StoryControls.walk_held())
	_wanted_speed = speed if pushing else 0.0
	var wanted: Vector3 = Vector3(push.x, 0.0, push.y).normalized() * speed if pushing and speed > 0.0 else Vector3.ZERO
	var rate: float = ACCELERATION
	if _planting:
		rate = PLANT_BRAKE
	elif _act == STARTLE and _act_left > 0.0 and not pushing:
		rate = STARTLE_BRAKE
	elif _stop_left > 0.0 and not pushing:
		rate = STOP_BRAKE
	elif wanted.length() > Vector2(velocity.x, velocity.z).length():
		rate = SPEED_UP
		if _move == START:
			# Eased down to SPEED_UP by walking speed, never switched: a sudden change of push reads
			# as a jolt through the whole body (test_motion's snap check). The step the key goes down
			# still pushes at SPEED_UP (the move becomes START after this, in _animate): measured with
			# that, first_step_is_quick's limits allow for it.
			var now: float = Vector2(velocity.x, velocity.z).length()
			rate = lerpf(START_SPEED_UP, SPEED_UP, clampf(now / WALK_SPEED, 0.0, 1.0))
	var blend: float = 1.0 - exp(-rate * delta)
	velocity.x = lerpf(velocity.x, wanted.x, blend)
	velocity.z = lerpf(velocity.z, wanted.z, blend)
	if _turn_left > 0.0:
		# The short way round (test_moves turns on a slant), but right behind it the way it has begun.
		var left: float = angle_difference(rotation.y, _turn_to)
		if absf(left) > PI - 0.1:
			left = absf(left) * _turn_way
		var gone: float = turned(1.0 - _turn_left / TURN_TIME)
		rotation.y = wrapf(rotation.y + left * (gone - _turn_gone) / maxf(1.0 - _turn_gone, 0.0001), -PI, PI)
		_turn_gone = gone
	elif pushing and not _planting:
		_look_to = NAN
		rotation.y = lerp_angle(rotation.y, aim, 1.0 - exp(-TURN_RATE * delta))
	elif not is_nan(_look_to):
		rotation.y = lerp_angle(rotation.y, _look_to, 1.0 - exp(-TURN_RATE * delta))
		if absf(angle_difference(rotation.y, _look_to)) < 0.005:
			_look_to = NAN


## On the bike it rolls the way it faces and steers towards the push; getting off brakes first.
func _ride(push: Vector2, delta: float) -> void:
	var forward := Vector3(-sin(rotation.y), 0.0, -cos(rotation.y))
	var speed: float = Vector2(velocity.x, velocity.z).length()
	var wanted: float = 0.0
	var steering: bool = _mount_left == 0.0 and not _getting_off and push.length() > 0.05
	var steer_to: float = 0.0
	if steering:
		var rate: float = RIDE_TURN_RATE + RIDE_TURN_GAIN * clampf(speed / RIDE_SPEED, 0.0, 1.0)
		steer_to = angle_difference(rotation.y, facing_of(push)) * rate
	_steer_rate = lerpf(_steer_rate, steer_to, 1.0 - exp(-STEER_SMOOTH * delta))
	rotation.y = wrapf(rotation.y + _steer_rate * delta, -PI, PI)
	if steering:
		# Pushing against the way it rolls slows it while it swings round.
		var along: float = forward.dot(Vector3(push.x, 0.0, push.y).normalized())
		wanted = RIDE_SPEED * push.length() * clampf(0.5 + 0.5 * along, 0.35, 1.0)
	var short: float = wanted - speed
	var haste_to: float = clampf((maxf(short - HASTE_NEAR, 0.0) if short > 0.0 else short) / HASTE_SPEED, -1.0, 1.0) if _move == RIDE else 0.0
	if haste_to < 0.0:  # sitting up again before it stands still, ready to put a foot down
		haste_to *= smoothstep(HASTE_DONE, HASTE_SPEED * 0.7, speed)
	# Eased twice, so the body starts to move as gently as it comes to rest.
	var soft: float = 1.0 - exp(-2.0 * (BRAKE_RATE if haste_to < _haste and haste_to < 0.0 else HASTE_RATE) * delta)
	_haste_lead = lerpf(_haste_lead, haste_to, soft)
	_haste_before = _haste
	_haste = lerpf(_haste, _haste_lead, soft)
	var rate: float = RIDE_ACCELERATION if wanted > speed else RIDE_BRAKE
	speed = lerpf(speed, wanted, 1.0 - exp(-rate * delta))
	forward = Vector3(-sin(rotation.y), 0.0, -cos(rotation.y))
	velocity.x = forward.x * speed
	velocity.z = forward.z * speed
	if _getting_off and _mount_left == 0.0 and _ground_speed < RIDE_STAND_BELOW and is_on_floor():
		_mount_left = MOUNT_TIME
		_mount_before = MOUNT_TIME


func _on_ride_pressed() -> void:
	if _mount_left > 0.0 or _no_left > 0.0:
		return
	if _riding:
		_getting_off = true
	elif can_get_on():
		_set_riding(true)
		bike().come_out(0.0)
		_mount_left = MOUNT_TIME
	else:
		# The bike does not fit here: standing, a shake of the head and the hand says no; on the move
		# it just goes on.
		if _ground_speed < WALK_FROM:
			_no_left = _moves.length(NO)
		ride_refused.emit()


## True where the bike fits: on the ground, outdoors, not in a doorway, and nothing inside the bike's
## shape.
func can_get_on() -> bool:
	if not is_on_floor() or indoors:
		return false
	var doors: Array[Vector3] = other_doors.duplicate()
	for i: int in TownLayout.HOUSES.size():
		var house: Array = TownLayout.HOUSES[i]
		doors.append((house[1] as Vector3) + TownLayout.door_offset(i).rotated(Vector3.UP, deg_to_rad(float(house[2]))))
	for door: Vector3 in doors:
		if Vector2(door.x - global_position.x, door.z - global_position.z).length() < DOORWAY:
			return false
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = bike_shape().shape
	query.transform = bike_shape().global_transform
	query.margin = 0.05
	query.exclude = [get_rid()]
	return get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


func _set_riding(on: bool) -> void:
	_riding = on
	_getting_off = false
	bike().set_shown(on)
	bike_shape().set_deferred(&"disabled", not on)
	_crank_before = Bike.IDLE_CRANK
	_crank_now = Bike.IDLE_CRANK
	_lean = 0.0
	_dip = 0.0
	_dip_before = 0.0
	_dip_speed = 0.0
	_steer_rate = 0.0
	_haste = 0.0
	_haste_before = 0.0
	_haste_lead = 0.0
	_no_left = 0.0
	_touchdown_left = 0.0
	_turn_left = 0.0
	_look_to = NAN
	end_act()


## Wheels turn by the ground really covered; the crank with them while pedalling, else it is set
## ready (right pedal up). The bike leans into turns.
func _turn_bike_parts(delta: float) -> void:
	_wheel_before = _wheel_now
	_crank_before = _crank_now
	var lean_to: float = 0.0
	if _riding:
		var travelled: float = Vector2(_step_now.x - _step_before.x, _step_now.z - _step_before.z).length()
		_wheel_now += travelled / Bike.WHEEL_RADIUS
		if _move == RIDE:
			var turn: float = travelled / Bike.WHEEL_RADIUS / Bike.WHEEL_TURNS_PER_CRANK
			# Braking, the wheels roll on and the feet come to rest with the right pedal up, where it stops.
			var rest: float = minf(turn, _crank_ahead() * CRANK_REST_RATE * delta)
			_crank_now += lerpf(turn, rest, smoothstep(FEET_STOP.x, FEET_STOP.y, -_haste))
			var yaw_rate: float = angle_difference(_yaw_before, _yaw_now) / delta
			lean_to = clampf(rad_to_deg(atan(_ground_speed * yaw_rate / GRAVITY)) * LEAN_SHARE, -MAX_LEAN, MAX_LEAN)
		elif _move == DISMOUNT:
			# Stepping off, the pedals go the short way to where the move has the feet.
			var most: float = CRANK_OFF_MOST * delta
			_crank_now += clampf(angle_difference(_crank_now, Bike.IDLE_CRANK) * (1.0 - exp(-CRANK_OFF_RATE * delta)), -most, most)
		else:
			_crank_now += minf(_crank_ahead() * (1.0 - exp(-CRANK_SET_RATE * delta)), CRANK_SET_MOST * delta)
	_lean = lerpf(_lean, lean_to, 1.0 - exp(-LEAN_RATE * delta))
	_dip_bike(delta)


## The bike's nose goes down as it brakes and comes back up, a little too far, as it stands.
func _dip_bike(delta: float) -> void:
	var brakes: float = maxf(_speed_before - _ground_speed, 0.0) / delta if _riding and _move == RIDE and is_on_floor() else 0.0
	var w: float = TAU * DIP_HZ
	_dip_speed += (w * w * (minf(brakes * DIP_PER_BRAKE, DIP_MOST) - _dip) - 2.0 * DIP_DAMPING * w * _dip_speed) * delta
	_dip_before = _dip
	_dip += _dip_speed * delta


## How far the crank still has to turn forward to Bike.IDLE_CRANK (a pedal never goes backwards
## while the wheels roll on; a hair past it counts as there).
func _crank_ahead() -> float:
	var ahead: float = fposmod(Bike.IDLE_CRANK - _crank_now, TAU)
	return ahead - TAU if ahead > TAU - 0.05 else ahead


## How long it has been without ground (landing after a drop bends the knees) and how long it has been walking into
## something it can shove at.
func _feel_air_and_walls(delta: float, push: Vector2) -> void:
	if is_on_floor():
		if _air_time > FALL_AFTER and not _riding:
			_touchdown_left = _moves.length(TOUCHDOWN)
			touched_down.emit()
		_air_time = 0.0
	else:
		_air_time += delta
	var stuck: bool = not _riding and push.length() > 0.3 and _ground_speed < STAND_BELOW and _turn_left <= 0.0
	# Another way pushed is another thing in the way.
	if stuck and _stuck_time > 0.0 and absf(push.angle_to(_stuck_push)) > PI / 6.0:
		_stuck_time = 0.0
	if _stuck_time == 0.0:
		_stuck_push = push
	# Whether that is a wall is looked up once, as the time is up.
	if stuck and _stuck_time <= PUSH_AFTER and _stuck_time + delta > PUSH_AFTER:
		_at_wall = _wall_ahead()
	_stuck_time = _stuck_time + delta if stuck else 0.0


## True with something to lean on right in front: a wall that is really drawn, at hand height, within reach and square to
## the way it faces, for both hands. What only blocks (the water's edge, a low counter's tall box) and people do not count.
func _wall_ahead() -> bool:
	if not is_on_wall():
		return false
	var ahead := Vector3(-sin(rotation.y), 0.0, -cos(rotation.y))
	var from: Vector3 = global_position + Vector3(0.0, PUSH_HEIGHT, 0.0)
	var query := PhysicsRayQueryParameters3D.create(from, from + ahead * PUSH_REACH)
	query.exclude = [get_rid()]
	var hit: Dictionary = get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty() or (hit.normal as Vector3).dot(-ahead) <= PUSH_SQUARE or hit.collider is StoryFigure:
		return false
	var aside: Vector3 = ahead.cross(Vector3.UP) * PUSH_HANDS
	return _drawn_there(hit.collider as Node3D, from + aside, ahead) and _drawn_there(hit.collider as Node3D, from - aside, ahead)


## Whether `body` draws something within PUSH_REACH of `from` the way `ahead`. (Asked once for each time the tamer walks
## into something; a mesh keeps its triangles ready after the first time.)
func _drawn_there(body: Node3D, from: Vector3, ahead: Vector3) -> bool:
	for node: Node in body.find_children("*", "MeshInstance3D", true, false):
		var part: MeshInstance3D = node as MeshInstance3D
		var into: Transform3D = part.global_transform.affine_inverse()
		if part.mesh == null or not part.is_visible_in_tree() or not part.get_aabb().intersects_segment(into * from, into * (from + ahead * PUSH_REACH)):
			continue
		var triangles: TriangleMesh = part.mesh.generate_triangle_mesh()
		if triangles != null and not triangles.intersect_segment(into * from, into * (from + ahead * PUSH_REACH)).is_empty():
			return true
	return false


## Picks the move for this step and shows it.
func _animate(delta: float) -> void:
	var before: StringName = _move
	_move = _choose_move(delta)
	if _act_gone > 0.0 and _move != _act:
		end_act()  # something else took its place (a turn, a wall, no room for the bike): what it held goes too
	if before == RIDE and _move == RIDE_IDLE:
		_dip_speed -= DIP_AT_STOP
	if _move not in BORED:
		_bored_left = 0.0
	var again: bool = _turns_again and _move == TURN
	_turns_again = false
	if _move == before and not again:
		_update_dust()
		return
	if _move == START:
		_start_went = START_GOT if before == TURN and _wanted_speed > WALK_SPEED else 0.0
		_moves.set_start(_start_went / (START_DISTANCE * START_OVER))
		# A start out of a stop let go early may still carry run share: it plays as a walk's step and
		# hands over to the walk's stride (stride()), so the share starts again from none.
		_run_share = 0.0
	elif (_move == WALK or _move == RUN) and before != WALK and before != RUN:
		_phase = START_PHASE
		if before == START:
			# The walk goes on from where the start got to (it may have gone a little past its end).
			_phase = fposmod(START_PHASE + maxf(_start_went - START_DISTANCE, 0.0) / stride(), 1.0)
	var seconds: float = fade(before, _move)
	# Only with a body fade to carry the arms' along: without one the pair switches plainly.
	var arm_seconds: float = ARM_FADES.get("%s>%s" % [before, _move], 0.0) if seconds > 0.0 else 0.0
	if again:
		_pose.carry_from_last(TURN_AGAIN)
	elif _moves.state() != _state_of(_move) and seconds > 0.0:
		_pose.carry_from_last(seconds, arm_seconds)
	_moves.show(_state_of(_move), 0.0 if arm_seconds > 0.0 else seconds, again)
	_update_dust()


func _choose_move(delta: float) -> StringName:
	if _mount_left > 0.0:
		return DISMOUNT if _getting_off else MOUNT
	if _riding:
		if _getting_off and _move == RIDE:
			return RIDE  # until it steps off: no foot down in between
		var limit: float = RIDE_STAND_BELOW if _move == RIDE else RIDE_FROM
		return RIDE if _ground_speed >= limit else RIDE_IDLE
	if _air_time > FALL_AFTER:
		return FALL
	if _act == STARTLE and _act_left > 0.0 and _wanted_speed == 0.0:
		_stop_left = 0.0
		return STARTLE  # at once, whatever it was doing
	if _turn_left > 0.0 and not _pushes_off():
		return TURN
	if _stop_left > 0.0:
		return STOP
	var gait: bool = _move == WALK or _move == RUN or _move == START
	if next_move(WALK if gait else IDLE, _ground_speed) == WALK:
		_idle_for = 0.0
		_no_left = 0.0
		_touchdown_left = 0.0
		if _wanted_speed > 0.0:  # just rolling to a stop, what it was asked to do still comes
			end_act()
		if not gait or (_move == START and _start_went < START_DISTANCE):
			return START
		return RUN if _run_share >= 0.5 else WALK
	return _stand(delta)


## Coming out of a turn on the spot with the stick still pushed: under way before the turn is quite over.
func _pushes_off() -> bool:
	return _turn_left <= TURN_TIME * (1.0 - TURN_ENDS) and _wanted_speed > WALK_SPEED and _ground_speed >= START_TAKES_OVER


## Standing: idle, and now and then something to do (BORED); or landing, saying no, or shoving at a wall.
func _stand(delta: float) -> StringName:
	if _touchdown_left > 0.0 or _no_left > 0.0 or _shoving():
		_idle_for = 0.0
		return TOUCHDOWN if _touchdown_left > 0.0 else NO if _no_left > 0.0 else PUSH
	if _act_left > 0.0:
		_idle_for = 0.0
		return _act
	if held:  # somebody is talking, or a door opens: no stretching or toe tapping at that
		_idle_for = 0.0
		return IDLE
	if _bored_left > 0.0:
		_bored_left = maxf(_bored_left - delta, 0.0)
		return BORED[_bored_next - 1] if _bored_left > 0.0 else IDLE
	_idle_for += delta
	if _idle_for < _next_look:
		return IDLE
	_idle_for = 0.0
	_next_look = _pick_look()
	var bored: StringName = BORED[_bored_next % BORED.size()]
	_bored_next = _bored_next % BORED.size() + 1
	_bored_left = _moves.length(bored)
	return bored


## Does `move` (NOD to REACH) as soon as it stands, with `item` in its hands (TamerThing.take(); "" nothing): a word with
## someone, a wave, a gift held up (HOORAY when there is no model of it to hold). A STARTLE comes at once, even on the move.
## READ and LOOK_MAP go on until end_act(). Walking on ends an act; asking again for one that is on changes nothing; on the bike
## nothing happens.
func act(move: StringName, item: String = "") -> void:
	if move == HOLD_UP and not ItemModel.has_model(item):
		move = HOORAY
	var busy: bool = _act_left > 0.0 and (move == _act or move in GESTURES and _act in WEIGHTY)
	if _riding or _mount_left > 0.0 or busy:
		return
	_act = move
	_act_left = INF if move in [READ, LOOK_MAP] else _moves.length(move)
	_act_gone = 0.0
	_thing.take(item)


func end_act() -> void:
	_act = &""
	_act_left = 0.0
	_act_gone = 0.0
	_thing.drop()


## Turns on foot to look at `at`, stepping round when that is far (startled, it turns as it jumps).
func turn_to(at: Vector3) -> void:
	var to: Vector3 = at - global_position
	if _riding or _mount_left > 0.0 or Vector2(to.x, to.z).length() < 0.05:
		return
	var yaw: float = atan2(-to.x, -to.z)
	if absf(angle_difference(rotation.y, yaw)) > deg_to_rad(TURN_TO_DEG) and _act != STARTLE:
		_step_round(yaw)
	else:
		_look_to = yaw


## Starts a turn on the spot to face `yaw`.
func _step_round(yaw: float) -> void:
	_turns_again = _move == TURN
	_turn_left = TURN_TIME
	_turn_to = yaw
	_turn_way = 1.0 if angle_difference(rotation.y, yaw) >= 0.0 else -1.0
	_turn_gone = 0.0
	_look_to = NAN
	_stop_left = 0.0
	_planting = false


## Sends the footsteps of a turn on the spot that land as it goes from share `before` of its time to share `now`.
func _turn_steps(before: float, now: float) -> void:
	var inside: int = LEFT if _turn_way > 0.0 else RIGHT
	for landing: Array in [[TURN_LANDS_1, inside], [TURN_LANDS_2, LEFT + RIGHT - inside], [TURN_LANDS_3, inside]]:
		if before < landing[0] and landing[0] <= now:
			_step(landing[1])


## How much of a turn on the spot is done at `share` of its time: turned() in build_tamer.py.
static func turned(share: float) -> float:
	return smoothstep(TURN_BEGINS, TURN_ENDS, share)


func _shoving() -> bool:
	return _stuck_time > PUSH_AFTER and _at_wall


func _pick_look() -> float:
	return _rng.randf_range(LOOK_EVERY - LOOK_SPREAD, LOOK_EVERY + LOOK_SPREAD)


func _state_of(move: StringName) -> StringName:
	match move:
		TURN:
			return TURN if _turn_way > 0.0 else &"turn_right"
		WALK, RUN:
			return &"gait"
		DISMOUNT:
			return MOUNT
	return move


## Seconds the cross-fade from move `from` to move `to` takes (FADES, else BLEND_TIME).
static func fade(from: StringName, to: StringName) -> float:
	return FADES.get("%s>%s" % [from, to], BLEND_TIME)


## What lies underfoot, from soaked (-1) through dry (0) to deep snow (1). Rooms stay dry.
func underfoot() -> float:
	return 0.0 if indoors or weather == null else weather.lies - weather.wet


## The cloud that hides the bike as it comes and goes is mist on wet ground, powder in snow.
func _pop_bike() -> void:
	var cover: float = underfoot()
	var colour: Color = dust().color_ramp.get_color(0)
	colour = colour.lerp(Color(0.84, 0.92, 1.0), absf(cover))
	var fade: Gradient = _bike_puff.color_ramp
	for i: int in fade.get_point_count():
		fade.set_color(i, Color(colour, fade.get_color(i).a))
	_bike_puff.restart()


func _update_dust() -> void:
	if underfoot() != 0.0:
		dust().emitting = false
		return
	var landing: bool = _move == TOUCHDOWN and _touchdown_left > _moves.length(TOUCHDOWN) - LANDING_DUST
	var braking: bool = _move == STOP and _stop_left > STOP_TIME - BRAKING_DUST
	var skidding: bool = _move == RIDE and _haste < -DUST_SKID
	dust().position.z = DUST_WHEEL if skidding else DUST_UNDER if landing or braking else DUST_BEHIND
	dust().emitting = is_on_floor() and (landing or braking or skidding or _move == RUN and _run_share >= DUST_FROM)


## The move to play at `ground_speed`, given the one playing now (see WALK_FROM and STAND_BELOW):
## WALK for walking or running, else IDLE.
static func next_move(playing: StringName, ground_speed: float) -> StringName:
	if playing == WALK or playing == RUN:
		return WALK if ground_speed >= STAND_BELOW else IDLE
	return WALK if ground_speed > WALK_FROM else IDLE


## Puts the tamer at its start, standing still (after a fall, or when Story Mode opens).
func back_to_start() -> void:
	place_at(start)
	moved_to_start.emit()


## Puts the tamer at `feet`, standing still on foot and facing `yaw` (0 is north, PI south), with no
## easing in between.
func place_at(feet: Vector3, yaw: float = 0.0) -> void:
	global_position = feet
	velocity = Vector3.ZERO
	rotation.y = yaw
	_yaw_before = yaw
	_yaw_now = yaw
	_step_before = feet
	_step_now = feet
	look().global_position = feet
	_hair.reset()
	_ground_speed = 0.0
	_run_share = 0.0
	_ride_asked = false
	_mount_left = 0.0
	_mount_before = 0.0
	_turn_left = 0.0
	_look_to = NAN
	_stop_left = 0.0
	_no_left = 0.0
	_bored_left = 0.0
	_bored_next = 0
	_air_time = 0.0
	_stuck_time = 0.0
	_touchdown_left = 0.0
	_haste = 0.0
	_haste_before = 0.0
	_haste_lead = 0.0
	_idle_for = 0.0
	_planting = false
	_lean_forward = 0.0
	_lean_side = 0.0
	_look_turn = 0.0
	_speed_before = 0.0
	_floor_steps = 0
	_wanted_speed = 0.0
	_foot_ground = PackedFloat32Array([feet.y, feet.y])
	_foot_ground_drawn = PackedFloat32Array([feet.y, feet.y])
	_foot_ground_before = PackedFloat32Array([feet.y, feet.y])
	_foot_reach = PackedFloat32Array([0.0, 0.0])
	_foot_normal = PackedVector3Array([Vector3.UP, Vector3.UP])
	_foot_normal_drawn = PackedVector3Array([Vector3.UP, Vector3.UP])
	if _moves != null:
		_set_riding(false)
		_animate(0.0)


## Moves the tamer to `feet`, turned by `turn` round the up axis, and lets it go on as it was: its pace, its step and its
## hair (through a door, FollowCamera.carry_over). A rider goes on on foot, no faster than a run.
func carry_to(feet: Vector3, turn: float) -> void:
	if _riding:
		_set_riding(false)
		_mount_left = 0.0
		_mount_before = 0.0
		velocity = velocity.limit_length(SPEED)
	var was: Vector3 = drawn_position()
	var up: float = feet.y - global_position.y
	_step_before = feet + (_step_before - _step_now).rotated(Vector3.UP, turn)
	_step_now = feet
	global_position = feet
	velocity = velocity.rotated(Vector3.UP, turn)
	rotation.y = wrapf(rotation.y + turn, -PI, PI)
	_yaw_before = wrapf(_yaw_before + turn, -PI, PI)
	_yaw_now = rotation.y
	_turn_to = wrapf(_turn_to + turn, -PI, PI)
	if not is_nan(_look_to):
		_look_to = wrapf(_look_to + turn, -PI, PI)
	look().global_position = drawn_position()
	for foot: int in [LEFT, RIGHT]:
		_foot_ground[foot] += up
		_foot_ground_drawn[foot] += up
		_foot_ground_before[foot] += up
		_foot_last[foot] = drawn_position() + (_foot_last[foot] - was).rotated(Vector3.UP, turn)
	_hair.carry(was, drawn_position(), turn)
	_ride_asked = false


## Faces `yaw` at once, its pace turned along.
func face_now(yaw: float) -> void:
	carry_to(global_position, angle_difference(rotation.y, yaw))
