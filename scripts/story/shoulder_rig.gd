class_name ShoulderRig
extends RefCounted
## The over-the-shoulder camera of Story Mode: low behind the tamer, a little to its
## right, so the way ahead and the horizon show. FollowCamera drives it while its style is one of FRAMINGS and puts the
## answer (place, and which way it looks) on itself; nothing here draws.
##
## - It turns by the right stick, a mouse drag or a finger drag (turn_by, stick), softly swings behind the tamer once
##   nobody has steered it for STEER_REST and the tamer walks (never when it walks towards the camera: with walking
##   relative to the view that would spin for ever), and looks between PITCH_UP and PITCH_DOWN.
## - The middle it turns round (`_pivot`, over the tamer's shoulders) trails the tamer like a soft spring with no bounce.
## - It never stands in or behind something solid: a ball is swept from the tamer to where it wants to be. What comes
##   from the side brings it closer early (WHISKERS), so it eases in; it goes back out slowly. Small things (is_small)
##   are left out: SeeThrough fades them. Squeezed close, it rises over the tamer and looks down (LIFT, LIFT_PITCH) and
##   turns along the wall to the nearest side with room (SLIDE), so the tamer does not stay out of the picture;
##   never against the way the player's hand turns it.
## - In a room it is closer, keeps its back to the open front (ROOM_YAW) and stays inside the room's own box.
## - While people talk (`talk_with`) it frames both, from the side of them it is already on.

## The three framings to choose from: `back` m behind, `pitch` degrees down, `side` m to the right, `fov` degrees up and
## down the screen.
const FRAMINGS: Dictionary[String, Dictionary] = {
	"a": {"back": 3.6, "pitch": 10.0, "side": 0.6, "fov": 60.0},
	"b": {"back": 5.4, "pitch": 17.0, "side": 0.35, "fov": 60.0},
	"c": {"back": 4.4, "pitch": 13.0, "side": 0.5, "fov": 60.0},
}
## The middle it turns round, over the tamer's feet (m).
const PIVOT_UP: float = 1.5
## How far back it goes at a run and on the bike (times `back`), and how fast that changes (per second). Trailing the
## tamer (TRAIL_RATE) adds 2 / TRAIL_RATE seconds of its way to that: 1.1 m at a run, 1.8 m on the bike.
const PULL_RUN: float = 1.05
const PULL_BIKE: float = 1.15
## With the titan on the near side, stand a little further back and look down a little more.
const PAIR_BACK: float = 0.45
const PAIR_TILT: float = 9.0
const PULL_RATE: float = 3.0
## All the way closer, and seeing the most: how far back it stands then (times its usual way), and how much more it looks down.
const ZOOM_CLOSER: float = 0.5
const ZOOM_WIDER: float = 2.1
const ZOOM_WIDER_TILT: float = 9.0
const ZOOM_RATE: float = 6.0
## How stiffly the middle trails the tamer: along the ground, up and down (slower: slopes and steps stay calm), and
## while people talk.
const TRAIL_RATE: float = 9.0
const TRAIL_RATE_UP: float = 7.0
const TRAIL_RATE_TALK: float = 5.0
## How far it can look up and down (degrees down).
const PITCH_UP: float = -14.0
const PITCH_DOWN: float = 50.0
## Turning: the stick's full speed (radians a second, across and up/down), a drag's turn per screen unit (of the
## 1366x1024 base layout), and how quickly the view follows either (per second).
const STICK_SPEED: Vector2 = Vector2(2.6, 1.5)
const DRAG_TURN: float = 0.0042
const TURN_RATE: float = 16.0
const TURN_RATE_TALK: float = 4.0
## The swing behind the tamer: it waits this long after the last steering (s), then turns at most this fast (radians a
## second) on foot at a run and on the bike, getting there gently (per second); the pitch comes back to its own too.
const STEER_REST: float = 1.2
const SWING: float = 0.8
const SWING_BIKE: float = 1.5
const SWING_EASE: float = 2.5
const PITCH_BACK: float = 0.6
## Sweeping for walls: the ball round the camera (m), the feelers' turn to either side (radians) and their say, and how
## fast it comes in and goes back out (per second).
const BALL: float = 0.24
## The wider ball that first goes out sideways to the camera's shoulder: beside a wall it slides in behind the tamer early.
const BALL_SIDE: float = 0.5
const WHISKERS: Array[float] = [-0.35, 0.35]
const WHISKER_SAY: float = 0.55
const IN_RATE: float = 9.0
const OUT_RATE: float = 2.2
## A second, thin sweep from the tamer's waist: a hedge or a low wall it could look over still brings it closer.
const WAIST_UP: float = 0.7
const WAIST_BALL: float = 0.08
## Squeezed to nothing it stands this much higher (m) and looks this much further down (degrees).
const LIFT: float = 0.8
const LIFT_PITCH: float = 34.0
## However close it is, it looks down far enough that the tamer's chest (this high over the feet, m) is at most CHEST_LOW
## degrees under the picture's middle, up to TILT_MOST.
const CHEST_UP: float = 1.15
const CHEST_LOW: float = 18.0
const TILT_MOST: float = 85.0
## The feet stay this share of the screen over a talk box's top; the view gets there in 1 / BOX_RATE seconds.
const BOX_GAP: float = 0.03
const BOX_RATE: float = 2.5
## With less than SLIDE_FROM of its way back free it turns along the wall to the nearest open side: at most this fast
## (radians a second), getting there this gently (per second), trying these turns either way (radians).
const SLIDE_FROM: float = 0.7
## While the player steers or walks (the turn bends the way), only with this little free: the tamer would be out of the
## picture.
const SLIDE_STEERED: float = 0.35
const SLIDE: float = 1.6
const SLIDE_EASE: float = 5.0
const SLIDE_TURNS: Array[float] = [0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1]
## A room: `back` times this, this far down at least (degrees), turned at most this far from the room's back wall
## (radians), this far off its walls and out past its open front (m).
const ROOM_BACK: float = 0.85
const ROOM_PITCH: float = 19.0
const ROOM_YAW: float = 1.1
## In a room it looks at least this far down, also while people talk there: it stays over the furniture's 2 m blocks.
const ROOM_PITCH_UP: float = 14.0
const ROOM_PITCH_TALK: float = 23.0
const ROOM_GAP: float = 0.35
const ROOM_FRONT: float = 3.5
## Talking: the camera's turn off the line between the two (radians), how far back (m, and more per metre between them),
## how far down it looks and how high over the ground it aims: low, so both stand over the talk box.
const TALK_TURN: float = 0.75
const TALK_BACK: float = 3.0
const TALK_BACK_PER_GAP: float = 0.6
const TALK_PITCH: float = 8.0
const TALK_UP: float = 0.75
## A thing the camera looks past instead of coming closer: a prop no higher than SMALL_TOP over the ground or no wider
## than SMALL_WIDE (a lamp post), or anyone standing about.
const SMALL_TOP: float = 1.2
const SMALL_WIDE: float = 0.9
## A room's solid bodies (World/Rooms/<room>).
const ROOM_BODIES: Array[StringName] = [&"Walls", &"Blocks"]
const PROP_HOLDERS: Array[StringName] = [&"Props", &"WildProps", &"PropBlocks", &"Lanterns"]

var framing: Dictionary = FRAMINGS["c"]
var tamer: Tamer
## The floor's middle and size of the room the tamer is in, or null outdoors.
var room: Variant = null
var room_size: Vector2 = BuildingList.ROOM
## Whom the tamer talks with now, or null.
var talk_with: Node3D = null
## Which way it looks (yaw as rotation.y: 0 north; pitch in degrees down), as drawn and as asked for.
var yaw: float = 0.0
var pitch: float = 0.0
## The right stick now (x right, y down, up to 1 long).
var stick: Vector2 = Vector2.ZERO
## The player's settings (GameSettings): how fast the view turns, and up and down flipped (-1).
var turn_speed: float = 1.0
var up_down: float = 1.0
## Where the talk box's top is, as a share of the screen's height from the top (1: no box). The tamer's feet stay over it.
var floor_at: float = 1.0
var _box: float = 0.0
var _pair: float = 0.0
var _zoom: float = 0.0
var _box_top: float = 1.0
## The player looks closer (up to 1) or sees more (down to -1): the triggers, as far as they are pulled.
var zoom: float = 0.0
## The player holds the view with a finger or the mouse, moving it or not.
var held_by_hand: bool = false
var _yaw_to: float = 0.0
var _pitch_to: float = 0.0
var _rest: float = STEER_REST
var _swing: float = 0.0
var _slide: float = 0.0
## The way the player turns it (1 or -1, as yaw; 0 once the stick, finger and mouse are let go).
var _asked: float = 0.0
## The view (yaw, pitch) from before a talk, and whether it is easing back to it.
var _before_talk: Variant = null
var _coming_back: bool = false
var _pivot: Vector3 = Vector3.ZERO
var _pivot_speed: Vector3 = Vector3.ZERO
## As _pivot, but never past something solid beside the tamer (cutting a corner behind it).
var _clear_pivot: Vector3 = Vector3.ZERO
var _back: float = 4.0
var _side: float = 0.5
var _pull_speed: Vector3 = Vector3.ZERO
## How much of the way back, and before it of the way out to the side, is free, as drawn (1 all of it).
var _open: float = 1.0
var _side_open: float = 1.0
var _ball := SphereShape3D.new()
var _wide := SphereShape3D.new()
var _thin := SphereShape3D.new()
## The things found small so far, left out of the sweeps.
var _small: Array[RID] = []


func _init() -> void:
	_ball.radius = BALL
	_wide.radius = BALL_SIDE
	_thin.radius = WAIST_BALL


## Where the camera is and how it is turned now.
func place() -> Transform3D:
	var tilt: float = pitch + (1.0 - _open) * LIFT_PITCH
	tilt += PAIR_TILT * _pair * _open * (1.0 - smoothstep(18.0, 42.0, pitch))
	tilt += ZOOM_WIDER_TILT * maxf(0.0, -_zoom) * _open * (1.0 - smoothstep(18.0, 42.0, pitch))
	var at: Vector3 = _shoulder() + _way_back(yaw) * _open
	if _open < 1.0 and talk_with == null:
		var chest: Vector3 = tamer.drawn_position() + Vector3.UP * CHEST_UP - at
		var ahead: float = chest.dot(Vector3(-sin(yaw), 0.0, -cos(yaw)))
		tilt = maxf(tilt, minf(rad_to_deg(atan2(-chest.y, ahead)) - CHEST_LOW, TILT_MOST))
	if _box > 0.0:
		var feet: Vector3 = tamer.drawn_position() - at
		var far: float = feet.dot(Vector3(-sin(yaw), 0.0, -cos(yaw)))
		var under: float = rad_to_deg(atan((_box_top - BOX_GAP - 0.5) * 2.0 * tan(deg_to_rad(float(framing["fov"]) / 2.0))))
		tilt = lerpf(tilt, maxf(tilt, minf(rad_to_deg(atan2(-feet.y, far)) - under, TILT_MOST)), _box)
	var turned := Basis(Vector3.UP, yaw) * Basis(Vector3.RIGHT, -deg_to_rad(tilt))
	return Transform3D(turned, at)


## Back to its own way of looking down, gently (a show over the tamer's head must be in the picture).
func look_level() -> void:
	_pitch_to = _own_pitch()
	# Right after a talk (the ending's crests), it must not go back to how the player looked before it.
	if _before_talk != null:
		_before_talk = Vector2((_before_talk as Vector2).x, _pitch_to)


## Behind the tamer again, looking where it looks, at the pace of coming back from a talk.
func look_ahead() -> void:
	_yaw_to = tamer.drawn_yaw()
	_pitch_to = _own_pitch()
	_rest = STEER_REST
	_swing = 0.0
	_slide = 0.0
	_asked = 0.0
	_coming_back = true
	_keep_in_limits()


## How far from its middle it is now (m), and how much of the way back is free (tests and the look-round tool read them).
func reach_now() -> float:
	return (_way_aside(yaw) * _side_open + _way_back(yaw) * _open).length()


func open_share() -> float:
	return _open


## Whether the player turns it now.
func is_steered() -> bool:
	return _rest == 0.0


## Which way it is turning to look (yaw).
func goes_to() -> float:
	return _yaw_to


## Turns it by a drag of `by` screen units.
func turn_by(by: Vector2) -> void:
	if by.is_zero_approx():
		return
	_rest = 0.0
	if by.x != 0.0:
		_asked = -signf(by.x)
	_yaw_to -= by.x * DRAG_TURN * turn_speed
	_pitch_to += rad_to_deg(by.y * DRAG_TURN) * turn_speed * up_down
	_keep_in_limits()


## Straight to looking `towards` (yaw), `down` degrees down (stills and tests).
func look(towards: float, down: float = pitch) -> void:
	_rest = 0.0
	_yaw_to = towards
	_pitch_to = down
	_keep_in_limits()
	yaw = _yaw_to
	pitch = _pitch_to


## Turns, at its own pace, to look `towards` (yaw), and `down` degrees down if given: something comes up there that the
## player should see.
func turn_to(towards: float, down: float = _pitch_to) -> void:
	_rest = 0.0
	_yaw_to = towards
	_pitch_to = down
	_keep_in_limits()


## Straight to its resting place behind the tamer, looking where the tamer faces (in a room at its back wall). Where
## the tamer stands with its back to a wall (coming out of a door), it looks from the front instead: the tamer comes
## towards it, and the way the stick was held goes on meaning the same. With `behind` it stays behind, however close.
func snap(behind: bool = false) -> void:
	_small.clear()
	talk_with = null
	_rest = STEER_REST
	_swing = 0.0
	_slide = 0.0
	_before_talk = null
	_coming_back = false
	_pitch_to = _own_pitch()
	pitch = _pitch_to
	_back = _back_for(1.0)
	_side = float(framing["side"])
	_pivot = tamer.drawn_position() + Vector3.UP * PIVOT_UP
	_pivot_speed = Vector3.ZERO
	_clear_pivot = _pivot
	_pull_speed = Vector3.ZERO
	_open = 1.0
	yaw = 0.0 if room != null else tamer.drawn_yaw(1.0)
	if room == null and not behind and _free(_pivot, _way_back(yaw), _ball) < 0.5 and _free(_pivot, _way_back(yaw + PI), _ball) > 0.8:
		yaw = wrapf(yaw + PI, -PI, PI)
	_yaw_to = yaw
	_side_open = minf(_free(_middle(), _way_aside(yaw), _wide), _free(_middle(), _way_aside(yaw), _ball))
	_open = _free(_shoulder(), _way_back(yaw), _ball)


## Goes along with a tamer that was drawn at `was` and has been moved, turned by `turn` round the up axis: the same place
## round it and the same look; from there it eases to where it belongs now. In a room it looks at the back wall: from much
## further round it starts there.
func carry(was: Vector3, turn: float) -> void:
	var feet: Vector3 = tamer.drawn_position()
	_small.clear()
	talk_with = null
	_before_talk = null
	_swing = 0.0
	_slide = 0.0
	_pivot = feet + (_pivot - was).rotated(Vector3.UP, turn)
	_clear_pivot = feet + (_clear_pivot - was).rotated(Vector3.UP, turn)
	_pivot_speed = _pivot_speed.rotated(Vector3.UP, turn)
	yaw = wrapf(yaw + turn, -PI, PI)
	if room != null and absf(yaw) > ROOM_YAW:
		snap(true)  # It would have to swing half round in a small room.
		return
	_yaw_to = 0.0 if room != null else wrapf(_yaw_to + turn, -PI, PI)
	_pitch_to = _own_pitch()
	_rest = STEER_REST
	_coming_back = true


## One drawn frame.
func advance(delta: float) -> void:
	var talking: bool = talk_with != null and is_instance_valid(talk_with)
	var together: bool = room == null and not talking and tamer.buddy != null and tamer.buddy.visible
	_pair = move_toward(_pair, 1.0 if together else 0.0, 3.0 * delta)
	_steer(delta, talking)
	var turn: float = 1.0 - exp(-(TURN_RATE_TALK if talking or _coming_back else TURN_RATE) * delta)
	yaw = lerp_angle(yaw, _yaw_to, turn)
	pitch = lerpf(pitch, _pitch_to, turn)
	if floor_at < 1.0:
		_box_top = floor_at
	_box = move_toward(_box, 1.0 if floor_at < 1.0 else 0.0, BOX_RATE * delta)
	_trail(delta, talking)
	var pull: float = 1.0
	if tamer.is_riding():
		pull = PULL_BIKE
	elif tamer.ground_speed() > Tamer.RUN_FROM:
		pull = PULL_RUN
	_zoom = lerpf(_zoom, 0.0 if talking else zoom, 1.0 - exp(-ZOOM_RATE * delta))
	var back_to: float = (_back_for(pull) + PAIR_BACK * _pair) * (lerpf(1.0, ZOOM_CLOSER, _zoom) if _zoom > 0.0 else lerpf(1.0, ZOOM_WIDER, -_zoom))
	var side_to: float = float(framing["side"])
	if talking:
		back_to = TALK_BACK + TALK_BACK_PER_GAP * _flat(talk_with.global_position - tamer.drawn_position()).length()
		side_to = 0.0
	var pulled: Array[Vector3] = FollowCamera.spring(Vector3(_back, _side, 0.0), _pull_speed, Vector3(back_to, side_to, 0.0), delta, PULL_RATE)
	_back = pulled[0].x
	_side = pulled[0].y
	_pull_speed = pulled[1]
	_come_closer(delta)


func _back_for(pull: float) -> float:
	return float(framing["back"]) * (ROOM_BACK if room != null else pull)


func _own_pitch() -> float:
	return maxf(float(framing["pitch"]), ROOM_PITCH) if room != null else float(framing["pitch"])


## The player's stick, the swing behind the tamer, or the talk's own view.
func _steer(delta: float, talking: bool) -> void:
	if talking:
		if _before_talk == null:
			_before_talk = Vector2(_yaw_to, _pitch_to)
		_rest = STEER_REST
		_swing = 0.0
		_slide = 0.0
		_yaw_to = _talk_yaw()
		_pitch_to = TALK_PITCH if room == null else ROOM_PITCH_TALK
		return
	if _before_talk != null:
		_yaw_to = (_before_talk as Vector2).x
		_pitch_to = (_before_talk as Vector2).y
		_before_talk = null
		_coming_back = true
	if held_by_hand or stick.length() > 0.0 or absf(angle_difference(yaw, _yaw_to)) + absf(pitch - _pitch_to) / 60.0 < 0.03:
		_coming_back = false
	if stick.length() > 0.0:
		_rest = 0.0
		# Squared: a little push turns finely.
		var push: Vector2 = stick * stick.length()
		if push.x != 0.0:
			_asked = -signf(push.x)
		_yaw_to -= push.x * STICK_SPEED.x * turn_speed * delta
		_pitch_to += rad_to_deg(push.y * STICK_SPEED.y * delta) * turn_speed * up_down
	elif held_by_hand:
		_rest = 0.0
	else:
		_asked = 0.0
		_rest += delta
	var speed: float = tamer.ground_speed()
	var swing_to: float = 0.0
	if room == null and _rest >= STEER_REST and speed > Tamer.WALK_FROM and not tamer.held:
		var way: Vector3 = tamer.velocity
		var off: float = angle_difference(_yaw_to, atan2(-way.x, -way.z))
		var most: float = SWING_BIKE if tamer.is_riding() else SWING
		# Less the more it walks towards the camera, none from 120 degrees: that turn would never end.
		swing_to = sin(off) * clampf(1.0 + 2.0 * cos(off), 0.0, 1.0) * most * minf(speed / Tamer.SPEED, 1.0)
		_pitch_to = lerpf(_pitch_to, _own_pitch(), 1.0 - exp(-PITCH_BACK * delta))
	_swing = 0.0 if _rest == 0.0 else lerpf(_swing, swing_to, 1.0 - exp(-SWING_EASE * delta))
	_slide = lerpf(_slide, _slide_to(), 1.0 - exp(-SLIDE_EASE * delta))
	# Never against the player's hand: pushing back, it would stop a light push at the wall.
	if _slide * _asked < 0.0:
		_slide = 0.0
	_yaw_to += (_swing + _slide) * delta
	_keep_in_limits()


## How fast to turn along what stands close behind it, towards the nearest side with room (0 when there is room).
func _slide_to() -> float:
	var calm: bool = _rest >= STEER_REST and tamer.ground_speed() <= Tamer.WALK_FROM
	var under: float = SLIDE_FROM if calm else SLIDE_STEERED
	if room != null or tamer.held or _open >= under:
		return 0.0
	var way: float = 0.0
	var best: float = _room_behind(_yaw_to) + 0.1
	# The side it already turns to first, so it does not waver between two.
	var first: float = -1.0 if _slide < 0.0 else 1.0
	for turn: float in SLIDE_TURNS:
		for side: float in [first, -first]:
			var free: float = _room_behind(_yaw_to + side * turn)
			if free > best:
				best = free
				way = side
		if best >= SLIDE_FROM:
			break
	return way * SLIDE * clampf((under - _open) / 0.3, 0.0, 1.0)


## The share of the way back that is free looking `towards`, for the camera and for the line to the tamer's waist.
func _room_behind(towards: float) -> float:
	var middle: Vector3 = _middle()
	var waist: Vector3 = tamer.drawn_position() + Vector3.UP * WAIST_UP
	# From over the shoulder, where it stands, as _come_closer: a corner may be free behind the tamer and not there.
	var aside: Vector3 = _way_aside(towards)
	var shoulder: Vector3 = middle + aside * _free(middle, aside, _ball)
	return minf(_free(shoulder, _way_back(towards), _ball), _sweep(waist, shoulder + _way_back(towards) - waist, _thin))


func _keep_in_limits() -> void:
	_pitch_to = clampf(_pitch_to, PITCH_UP if room == null else ROOM_PITCH_UP, PITCH_DOWN)
	_yaw_to = wrapf(_yaw_to, -PI, PI)
	if room != null:
		_yaw_to = clampf(_yaw_to, -ROOM_YAW, ROOM_YAW)


## Off the line from the tamer to whom it talks with, on the side the camera is already on.
func _talk_yaw() -> float:
	var line: Vector3 = _flat(talk_with.global_position - tamer.drawn_position())
	if line.length() < 0.1:
		return _yaw_to
	var along: float = atan2(-line.x, -line.z)
	var side: float = signf(angle_difference(along, yaw))
	# From behind the tamer or from behind the other one, whichever it is nearer to.
	if absf(angle_difference(along, yaw)) > PI / 2.0:
		along += PI
		side = signf(angle_difference(along, yaw))
	var to: float = wrapf(along + (side if side != 0.0 else 1.0) * TALK_TURN, -PI, PI)
	return clampf(to, -ROOM_YAW, ROOM_YAW) if room != null else to


func _trail(delta: float, talking: bool) -> void:
	var to: Vector3 = tamer.drawn_position() + Vector3.UP * PIVOT_UP
	if talking:
		var other: Vector3 = talk_with.global_position
		to = (tamer.drawn_position() + other) / 2.0 + Vector3.UP * TALK_UP
	var flat: Array[Vector3] = FollowCamera.spring(_flat(_pivot), _flat(_pivot_speed), _flat(to), delta, TRAIL_RATE_TALK if talking else TRAIL_RATE)
	var high: Array[Vector3] = FollowCamera.spring(Vector3(0.0, _pivot.y, 0.0), Vector3(0.0, _pivot_speed.y, 0.0), Vector3(0.0, to.y, 0.0), delta, TRAIL_RATE_TALK if talking else TRAIL_RATE_UP)
	_pivot = flat[0] + high[0]
	_pivot_speed = flat[1] + high[1]
	var from: Vector3 = tamer.drawn_position() + Vector3.UP * PIVOT_UP
	# Squeezed, it trails the tamer less: that near, the tamer would run out of the picture.
	_clear_pivot = from + (_pivot - from) * minf(_sweep(from, _pivot - from, _ball), clampf(_open * 2.0, 0.0, 1.0))


## The middle, higher the more it is squeezed.
func _middle() -> Vector3:
	return _clear_pivot + Vector3.UP * (1.0 - _open) * LIFT


## From the middle out to the camera's side, looking `towards`.
func _way_aside(towards: float) -> Vector3:
	return Vector3(cos(towards), 0.0, -sin(towards)) * _side


## The point beside the middle that the camera stands straight behind.
func _shoulder() -> Vector3:
	return _middle() + _way_aside(yaw) * _side_open


## From there all the way back to where the camera wants to be, looking `towards`.
func _way_back(towards: float) -> Vector3:
	return (Basis(Vector3.UP, towards) * Basis(Vector3.RIGHT, -deg_to_rad(pitch))).z * _back


func _come_closer(delta: float) -> void:
	# Out to the side first, then back from there: a wall close beside the tamer takes the side away, not the way back.
	var middle: Vector3 = _middle()
	var aside: Vector3 = _way_aside(yaw)
	var side_hard: float = _free(middle, aside, _ball)
	var side_soft: float = minf(side_hard, _free(middle, aside, _wide))
	_side_open = minf(lerpf(_side_open, side_soft, 1.0 - exp(-(IN_RATE if side_soft < _side_open else OUT_RATE) * delta)), side_hard)
	var shoulder: Vector3 = _shoulder()
	var hard: float = _free(shoulder, _way_back(yaw), _ball)
	var soft: float = hard
	for turn: float in WHISKERS:
		soft = minf(soft, lerpf(1.0, _sweep(shoulder, _way_back(yaw + turn), _ball), WHISKER_SAY))
	var waist: Vector3 = tamer.drawn_position() + Vector3.UP * WAIST_UP
	soft = minf(soft, _sweep(waist, shoulder + _way_back(yaw) - waist, _thin))
	_open = lerpf(_open, soft, 1.0 - exp(-(IN_RATE if soft < _open else OUT_RATE) * delta))
	# Never through a wall, however late it was seen.
	_open = minf(_open, hard)


## The share of `way` from `from` that `ball` can go.
func _free(from: Vector3, way: Vector3, ball: SphereShape3D) -> float:
	var free: float = _sweep(from, way, ball)
	return minf(free, _inside_room(from, way)) if room != null else free


func _sweep(from: Vector3, way: Vector3, ball: SphereShape3D) -> float:
	var space: PhysicsDirectSpaceState3D = tamer.get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = ball
	query.collision_mask = tamer.collision_mask
	# Each round either ends or finds one more small thing to leave out.
	for i: int in 8:
		var out: Array[RID] = [tamer.get_rid()]
		out.append_array(_small)
		query.exclude = out
		query.transform = Transform3D(Basis.IDENTITY, from)
		query.motion = way
		var share: PackedFloat32Array = space.cast_motion(query)
		if share.is_empty() or share[1] >= 1.0:
			return 1.0
		query.transform.origin = from + way * share[1]
		query.motion = Vector3.ZERO
		var hit: Dictionary = space.get_rest_info(query)
		if hit.is_empty() or not is_small(instance_from_id(hit["collider_id"]) as CollisionObject3D):
			return share[0]
		_small.append(hit["rid"])
	return 1.0


## The share of `way` from `from` that stays in the room: off its back and side walls, and not far out of its open front.
func _inside_room(from: Vector3, way: Vector3) -> float:
	var middle: Vector3 = room
	var half := Vector2(room_size.x / 2.0 - ROOM_GAP, room_size.y / 2.0)
	var free: float = 1.0
	if absf(way.x) > 0.001:
		free = minf(free, (middle.x + signf(way.x) * half.x - from.x) / way.x)
	if way.z < -0.001:
		free = minf(free, (middle.z - half.y + ROOM_GAP - from.z) / way.z)
	elif way.z > 0.001:
		free = minf(free, (middle.z + half.y + ROOM_FRONT - from.z) / way.z)
	return clampf(free, 0.0, 1.0)


## Whether the camera looks past `body` (SeeThrough fades it, or it is low) rather than coming closer. A room's walls
## count too: its open front blocks the tamer in the same body, and _inside_room keeps the camera off the others. So does
## its furniture (every piece a 2 m block, however low it looks): the camera stands higher than that in a room.
static func is_small(body: CollisionObject3D) -> bool:
	if body == null:
		return false
	if body is StoryFigure or body is CharacterBody3D:
		return true
	if body.name in ROOM_BODIES and BuildingList.in_rooms(body.global_position):
		return true
	var holder: Node = body.get_parent()
	if holder == null:
		return false
	if _is_water(body.name, holder.name):
		return true
	if not holder.name in PROP_HOLDERS:
		return false
	var top: float = 0.0
	var wide: float = 0.0
	for child: Node in body.get_children():
		var shape: CollisionShape3D = child as CollisionShape3D
		if shape == null or shape.shape == null:
			continue
		var box: AABB = shape.global_transform * shape.shape.get_debug_mesh().get_aabb()
		top = maxf(top, box.end.y)
		wide = maxf(wide, maxf(box.size.x, box.size.z))
	# Hearthfield's tall props all fade (PropRows.FADES). The other places stand on flat ground at height 0.
	return holder.name != &"PropBlocks" or top <= SMALL_TOP or wide <= SMALL_WIDE


## Whether the body `name` under `holder` is an unseen wall round water (a river's edges with its bridge's thin rails, a
## pond's; WildLayout, PlaceArea, PlaceTerrain) or an island in the air (PlaceIsles), the sea of Moonwater Cove (TideShells)
## or Hearthfield's knee-high creek, pool and rail bank.
static func _is_water(name: String, holder: String) -> bool:
	return name.begins_with("Pond") or (holder.begins_with("River") and name.begins_with("Edge")) or holder == "HearthScenery" \
		or (holder == "Shells" and name == "Sea")


static func _flat(v: Vector3) -> Vector3:
	return Vector3(v.x, 0.0, v.z)
