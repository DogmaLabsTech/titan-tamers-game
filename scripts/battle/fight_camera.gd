class_name FightCamera
extends Camera3D
## The fight's camera, the anime way: named shots round the two
## titans, hard cuts and fast pushes between them (swung round what they look at, never through it), a
## tilted horizon for tension, a slow swing round while a shot holds, the small sway of a held camera,
## a zoom punch and a shake that kicks hard and dies away. "wide" is the fight's own view (where the buttons, the dodge ring and the
## ball are placed); every other shot is for an entrance, a move or a cutscene, and the camera goes
## home to "wide" for the player's turn.
## Driven by advance(step) on the fight's own clock (BattleScreen.time_scale), never by a Tween, so a
## test that runs the fight faster sees the same pictures.

## A shot: where the eye is, what it looks at, the lens (fov) and the tilt (degrees).
class Shot:
	var eye: Vector3
	var look: Vector3
	var fov: float
	var roll: float

	func _init(at: Vector3, to: Vector3, lens: float, tilt: float = 0.0) -> void:
		eye = at
		look = to
		fov = lens
		roll = tilt


## The fight's own view (the dodge ring, the ball and the stage's
## kept-in-view field are measured from it).
const WIDE_EYE: Vector3 = Vector3(0.0, 2.2, 8.2)
const WIDE_LOOK: Vector3 = Vector3(0.0, 0.5, 0.0)
const WIDE_FOV: float = 40.0
## The still view takes this long (s) to step aside.
const ASIDE_TIME: float = 0.4
## Screens this wide for their height show every titan whole; one of ROOM_ALL or less needs all the room make_room
## gives.
const ROOM_NONE: float = 1.75
const ROOM_ALL: float = 4.0 / 3.0
## How much a shake moves the eye at strength 1 (m).
const SHAKE_REACH: float = 0.10
## How much a shake tilts it at strength 1 (degrees).
const SHAKE_TILT: float = 0.9
const GENTLE_SHAKE: float = 0.15
## A held camera's sway, in every shot but the fight's own still view: metres and degrees.
const SWAY: float = 0.014
const SWAY_TILT: float = 0.22
## The shots of our titan from the front: the kid's own place would be right behind it, its hair over the titan's head.
## They look so far (m, for a titan of the usual size) to its left, so that there is room for both.
const BEHIND_OURS: Array[String] = ["mine_hit", "mine_low", "mine_close"]
const ROOM_FOR_KID: float = 0.40
## The player looks round the arena in the fight's own view (gaze): so far to each side, up and down (degrees), round
## the middle between the two titans, so that both stay in the picture. What is seen from out there is kept in the stage
## and checked as shots of their own ("round ..."): no edge of the world, nothing in the way.
const GAZE_SIDE: float = 20.0
const GAZE_UP: float = 6.0
const GAZE_DOWN: float = 12.0
## How fast it follows the stick, and goes back when it is let go or the turn is over (a second).
const GAZE_SPEED: float = 7.0

## It has cut to another shot.
signal was_cut

var shots: Dictionary[String, Shot] = {}
var gentle: bool = false
## Where the player looks (FightButtons): x to the right, y down, each -1..1; zero is the fight's own view.
var gaze: Vector2 = Vector2.ZERO
## How far it has come there.
var _gaze: Vector2 = Vector2.ZERO
## The shot the camera is at or going to.
var shot_name: String = "wide"
## Whether the shot it cut to has the kid right behind our titan, so that it must stand aside (BEHIND_OURS).
var kid_behind: bool = false
var _eye: Vector3 = WIDE_EYE
var _look: Vector3 = WIDE_LOOK
var _roll: float = 0.0
var _lens: float = WIDE_FOV
var _shake: float = 0.0
var _shake_left: float = 0.0
## How long the shake now playing lasts in all (it fades over that).
var _shake_time: float = 0.4
## A glide: from where, to which shot, how long and how far in (-1: none).
var _from: Shot
var _to: Shot
var _glide_time: float = 0.0
var _glide_t: float = -1.0
## A zoom punch: degrees, length and how far in (-1: none).
var _punch: float = 0.0
var _punch_time: float = 0.0
var _punch_t: float = -1.0
var _drift: Vector3 = Vector3.ZERO
## How fast the held shot swings round what it looks at (radians a second).
var _orbit: float = 0.0
## A lean (lean()): where to, how much, how long, its share spent going in, and how far it is (below 0: none).
var _lean_at: Vector3 = Vector3.ZERO
var _lean: float = 0.0
var _lean_time: float = 1.0
var _lean_quick: float = 0.2
var _lean_turn: float = 0.2
var _lean_rest: float = 0.4
var _lean_t: float = -1.0
## How far it leans now, and where the lean before it had got to (the next one goes on from there).
var _lean_zoom: float = 0.0
var _lean_look: Vector3 = Vector3.ZERO
var _lean_from_zoom: float = 0.0
var _lean_from_look: Vector3 = Vector3.ZERO
var _clock: float = 0.0
## How far (m) the fight's own view stands aside, to our side (make_room).
var _aside: float = 0.0


func _init() -> void:
	name = "Camera"
	fov = WIDE_FOV


## The fight's own view stands a little to our side when our titan `id` reaches so far that a screen of this `size`
## would cut it off (TitanFigure.FAR_REACHING): for the next set_up().
func make_room(id: String, size: Vector2) -> void:
	_aside = 0.0
	if TitanFigure.FAR_REACHING.has(id) and size.y > 0.0:
		_aside = float(TitanFigure.FAR_REACHING[id][1]) * clampf(inverse_lerp(ROOM_NONE, ROOM_ALL, size.x / size.y), 0.0, 1.0)


## The shots for titans standing at `mine` and `foe`, `mine_tall` and `foe_tall` high (m). Each
## titan faces the other, turned a little toward the camera (BattleScreen), so the close-ups sit
## out along that facing. Called again when another titan steps in (its size); the camera stays
## where it is until the next cut (the still view steps aside at once for a titan that needs room: make_room).
## `kid`: where the player's kid stands.
func set_up(mine: Vector3, foe: Vector3, mine_tall: float = 1.75, foe_tall: float = 1.75, kid: Vector3 = BattleScreen.TAMER_AT) -> void:
	var first: bool = shots.is_empty()
	var mid: Vector3 = (mine + foe) / 2.0
	var m_face: Vector3 = Vector3(foe.x - mine.x, 0.0, foe.z - mine.z + 2.0).normalized()
	var f_face: Vector3 = Vector3(mine.x - foe.x, 0.0, mine.z - foe.z + 2.0).normalized()
	var m: float = mine_tall / 1.75
	var k: float = foe_tall / 1.75
	var aside := Vector3(-_aside, 0.0, 0.0)
	shots = {
		"wide": Shot.new(WIDE_EYE + aside, WIDE_LOOK + aside, WIDE_FOV),
		"establish": Shot.new(Vector3(-3.6, 3.2, 8.6), mid + Vector3(0.6, 0.7, -0.6), 46.0, -3.0),
		"high": Shot.new(Vector3(0.0, 8.0, 6.5), mid, 45.0),
		"over_mine": Shot.new(mine + Vector3(-1.4, 2.0 * m, 3.4 * m), foe + Vector3(0.0, 0.8 * k, 0.0), 38.0),
		"over_foe": Shot.new(foe - f_face * 2.4 * k + Vector3(0.0, 2.4 * k, 0.0), mine + Vector3(0.0, 0.8 * m, 0.0), 42.0, 4.0),
		"mine_close": Shot.new(mine + m_face * 2.6 * m + Vector3(0.0, 0.95 * m, 1.1), mine + Vector3(0.0, 0.75 * m, 0.0), 34.0, -4.0),
		"mine_low": Shot.new(mine + m_face * 3.15 * m + Vector3(0.0, 0.30, 1.1), mine + Vector3(0.0, 1.02 * m, 0.0), 52.0, -9.0),
		"foe_close": Shot.new(foe + f_face * 3.4 * k + Vector3(0.0, 1.0 * k, 0.0), foe + Vector3(0.0, 0.85 * k, 0.0), 34.0, 6.0),
		"foe_low": Shot.new(foe + f_face * 3.35 * k + Vector3(0.5, 0.30, 0.0), foe + Vector3(0.0, 1.08 * k, 0.0), 54.0, 10.0),
		# Ours called back and the next one sent out: the side view, the kid well inside it, on the iPad's narrow picture too.
		"swap": Shot.new(mid + Vector3(0.05, 1.0, 5.2), mid + Vector3(-1.0, 0.6, 0.0), 44.0),
		"side": Shot.new(mid + Vector3(0.6, 1.0, 5.2), mid + Vector3(0.0, 0.6, 0.0), 44.0),
		"foe_hit": Shot.new(foe + Vector3(0.6, 1.3 * k, 4.4 * k), foe + Vector3(-0.3, 0.7 * k, 0.0), 40.0, -6.0),
		"mine_hit": Shot.new(mine + m_face * 3.2 * m + Vector3(0.0, 1.3 * m, 1.4), mine + Vector3(0.0, 0.6 * m, 0.0), 40.0, 6.0),
		"mine_chase": Shot.new(mine.lerp(foe, 0.46) + Vector3(-0.5, 1.5 * m, 2.1), foe + Vector3(0.0, 0.65 * k, 0.0), 46.0, 5.0),
		"foe_chase": Shot.new(foe.lerp(mine, 0.46) + Vector3(0.9, 1.6 * k, 1.7), mine + Vector3(0.0, 0.6 * m, 0.0), 48.0, -5.0),
		# The kid throwing our titan's ball (the titan is not out yet), and turned to us at the end.
		"tamer": _of_tamer("tamer", kid, -5.0),
		"tamer_end": _of_tamer("tamer_end", kid, 4.0),
		"sky": Shot.new(foe + f_face * 5.0 * k + Vector3(0.0, 0.6, 0.0), foe + Vector3(0.0, 3.0, 0.0), 58.0, 0.0),
	}
	var still: Shot = shots["wide"]
	for corner: Vector2 in [Vector2(-1.0, -1.0), Vector2(1.0, -1.0), Vector2(-1.0, 1.0), Vector2(1.0, 1.0)]:
		shots["round %d %d" % [corner.x, corner.y]] = Shot.new(_round(still.eye, still.look, corner), still.look, still.fov)
	for shot: String in BEHIND_OURS:
		var s: Shot = shots[shot]
		var left: Vector3 = Vector3.UP.cross(s.look - s.eye).normalized() * ROOM_FOR_KID * m
		s.eye += left
		s.look += left
	if first:
		cut("wide")
	elif shot_name == "wide" and _glide_t < 0.0 and not _eye.is_equal_approx(shots["wide"].eye):
		glide("wide", ASIDE_TIME)  # Another titan of ours stepped in, and needs more room or less.


## Our tamer's shot `name` (FightStage.TAMER_SHOTS, which the stage keeps clear), the tamer standing at `kid`.
static func _of_tamer(name: String, kid: Vector3, turn: float) -> Shot:
	var shot: Array = FightStage.TAMER_SHOTS[name]
	return Shot.new(kid + (shot[0] as Vector3), kid + (shot[1] as Vector3), shot[2], turn)


## `eye` swung round `look` as far as the player looks round (gaze): to the right the eye goes left, up it goes down.
static func _round(eye: Vector3, look: Vector3, to: Vector2) -> Vector3:
	if to.is_zero_approx():
		return eye
	var out: Vector3 = (eye - look).rotated(Vector3.UP, deg_to_rad(-to.x * GAZE_SIDE))
	var across: Vector3 = Vector3.UP.cross(out).normalized()
	return look + out.rotated(across, deg_to_rad(-to.y * (GAZE_DOWN if to.y > 0.0 else GAZE_UP)))


## Where the shot it holds has its eye, however the player looks round just now.
func still_eye() -> Vector3:
	return _eye


## Where `at` is on the screen once the player no longer looks round: for what is put there to stay.
func still_position(at: Vector3) -> Vector2:
	var now: Transform3D = transform
	var there: Vector2 = _gaze
	_gaze = Vector2.ZERO
	_aim(Vector3.ZERO)
	var on: Vector2 = unproject_position(at)
	_gaze = there
	transform = now
	return on


## Every shot's camera, as the stage needs them to know what is in view.
func views() -> Array[Transform3D]:
	var out: Array[Transform3D] = []
	for key: String in shots:
		var s: Shot = shots[key]
		out.append(Transform3D(Basis(), s.eye).looking_at(s.look, Vector3.UP))
	return out


## The widest lens any shot uses (degrees).
func widest() -> float:
	var most: float = WIDE_FOV
	for key: String in shots:
		most = maxf(most, shots[key].fov)
	return most


## Jumps to `shot` at once (a hard cut).
func cut(shot: String) -> void:
	var s: Shot = shots.get(shot)
	if s == null:
		return
	shot_name = shot
	kid_behind = shot in BEHIND_OURS
	_glide_t = -1.0
	_punch_t = -1.0
	_drift = Vector3.ZERO
	_orbit = 0.0
	_end_lean()
	_gaze = Vector2.ZERO
	_place(s.eye, s.look, s.fov, s.roll)
	was_cut.emit()


## Glides to `shot` over `time` seconds: fast, then settling (the anime "push").
func glide(shot: String, time: float) -> void:
	var s: Shot = shots.get(shot)
	if s == null:
		return
	shot_name = shot
	kid_behind = kid_behind and shot in BEHIND_OURS
	# From what is on the screen now, a lean and all.
	_from = Shot.new(_round(_eye, _look, _gaze), _look + _lean_look, _lens - _lean_zoom, _roll)
	_gaze = Vector2.ZERO
	_to = s
	_glide_time = maxf(time, 0.001)
	_glide_t = 0.0
	_punch_t = -1.0
	_drift = Vector3.ZERO
	_orbit = 0.0
	_end_lean()


## Back to the fight's own view, at once.
func home() -> void:
	cut("wide")


## A slow creep forward while a shot holds (metres a second along the view), so nothing is still.
func drift(speed: float) -> void:
	_drift = (_look - _eye).normalized() * speed


## A slow swing round what the shot looks at while it holds (degrees a second; + to the right).
func orbit(speed: float) -> void:
	_orbit = deg_to_rad(speed)


## A quick zoom punch: the lens narrows by `amount` degrees and comes back over `time` s.
func punch(amount: float = 8.0, time: float = 0.25) -> void:
	_punch = amount * GENTLE_SHAKE if gentle else amount
	_punch_time = maxf(time, 0.001)
	_punch_t = 0.0


## A lean towards `at` in the shot it holds: it looks that way (`turn`: 1 straight at it; below 0: as much as
## `amount` asks) and closer by `amount` degrees of lens, `time` s in all: in over the first `quick` s, held,
## and gently back over the last `rest` s (a hit in the still view, the rocking ball). A lean that starts
## in the middle of another goes on from where that one is.
func lean(at: Vector3, amount: float = 5.0, time: float = 0.7, quick: float = 0.14, turn: float = -1.0, rest: float = 0.35) -> void:
	_lean_at = at
	_lean = amount
	_lean_time = maxf(time, 0.001)
	_lean_quick = clampf(quick / _lean_time, 0.01, 0.9)
	_lean_turn = turn if turn >= 0.0 else 0.035 * amount
	_lean_rest = clampf(rest / _lean_time, 0.01, 1.0 - _lean_quick)
	_lean_from_zoom = _lean_zoom
	_lean_from_look = _lean_look
	_lean_t = 0.0


func _end_lean() -> void:
	_lean_t = -1.0
	_lean_zoom = 0.0
	_lean_look = Vector3.ZERO


func shake(strength: float, time: float = 0.4) -> void:
	if gentle:
		strength *= GENTLE_SHAKE
	_shake = maxf(_shake if _shake_left > 0.0 else 0.0, strength)
	_shake_left = maxf(_shake_left, time)
	_shake_time = maxf(_shake_left, 0.001)


## Whether it is on its way to another shot.
func gliding() -> bool:
	return _glide_t >= 0.0


## Whether the camera is still moving by itself (a glide, a punch or a shake; a lean does not count: the
## buttons need not wait for it).
func moving() -> bool:
	return _glide_t >= 0.0 or _punch_t >= 0.0 or _shake_left > 0.0


func advance(step: float) -> void:
	_clock += step
	# Only in the fight's own view, at rest there.
	var wanted: Vector2 = gaze.limit_length(1.0) if shot_name == "wide" and _glide_t < 0.0 else Vector2.ZERO
	_gaze = _gaze.lerp(wanted, 1.0 - exp(-GAZE_SPEED * step))
	if wanted.is_zero_approx() and _gaze.length() < 0.001:
		_gaze = Vector2.ZERO
	if _glide_t >= 0.0:
		_glide_t = minf(_glide_t + step / _glide_time, 1.0)
		# Off quickly, then a long soft landing.
		var u: float = 1.0 - pow(1.0 - _glide_t, 3.2) * (1.0 + 0.35 * _glide_t)
		if _glide_t >= 1.0:
			u = 1.0
		var look_now: Vector3 = _from.look.lerp(_to.look, u)
		var out_from: Vector3 = _from.eye - _from.look
		var out_to: Vector3 = _to.eye - _to.look
		var swung: Vector3 = out_from.normalized().slerp(out_to.normalized(), u) * lerpf(out_from.length(), out_to.length(), u)
		# A swing the long way round would dip under the ground: that one goes straight.
		var eye_now: Vector3 = look_now + swung if out_from.normalized().dot(out_to.normalized()) > -0.3 else _from.eye.lerp(_to.eye, u)
		_place(eye_now, look_now, lerpf(_from.fov, _to.fov, u), lerpf(_from.roll, _to.roll, u))
		if _glide_t >= 1.0:
			_glide_t = -1.0
	elif _drift != Vector3.ZERO:
		_eye += _drift * step
		_look += _drift * step
	if _glide_t < 0.0 and _orbit != 0.0:
		_eye = _look + (_eye - _look).rotated(Vector3.UP, _orbit * step)
	fov = _lens
	if _punch_t >= 0.0:
		_punch_t = minf(_punch_t + step / _punch_time, 1.0)
		# In fast over the first third, back out slowly.
		var p: float = _punch_t / 0.3 if _punch_t < 0.3 else 1.0 - (_punch_t - 0.3) / 0.7
		fov = _lens - _punch * clampf(p, 0.0, 1.0)
		if _punch_t >= 1.0:
			_punch_t = -1.0
	var offset := Vector3.ZERO
	var tilt: float = 0.0
	if _lean_t >= 0.0:
		_lean_t += step / _lean_time
		if _lean_t >= 1.0:
			_end_lean()
		else:
			var into: float = 1.0 - pow(1.0 - minf(_lean_t / _lean_quick, 1.0), 3.0)
			var held: float = 1.0 - smoothstep(1.0 - _lean_rest, 1.0, _lean_t)
			_lean_zoom = lerpf(_lean_from_zoom, _lean, into) * held
			_lean_look = _lean_from_look.lerp((_lean_at - _look) * _lean_turn, into) * held
	fov -= _lean_zoom
	if shot_name != "wide":
		offset = Vector3(_wander(0.55, 1.0), _wander(0.7, 9.0), 0.0) * SWAY
		tilt = _wander(0.4, 17.0) * SWAY_TILT
	if _shake_left > 0.0:
		_shake_left = maxf(_shake_left - step, 0.0)
		# Its first kick is the hardest; it dies away fast.
		var k: float = _shake * pow(clampf(_shake_left / _shake_time, 0.0, 1.0), 1.7)
		offset += Vector3(_wander(13.0, 31.0), _wander(15.0, 47.0), 0.0) * k * SHAKE_REACH * 1.5
		tilt += _wander(11.0, 63.0) * k * SHAKE_TILT
	_aim(offset, tilt, _lean_look)


## Smooth wandering between -1 and 1, `fast` turns a second.
func _wander(fast: float, seed_at: float) -> float:
	var t: float = _clock * fast + seed_at
	var i: float = floorf(t)
	return lerpf(_rand(i), _rand(i + 1.0), smoothstep(0.0, 1.0, t - i))


static func _rand(n: float) -> float:
	return fposmod(sin(n * 127.1) * 43758.5453, 1.0) * 2.0 - 1.0


func _place(eye: Vector3, look: Vector3, lens: float, roll: float) -> void:
	_eye = eye
	_look = look
	_lens = lens
	_roll = roll
	fov = lens
	_aim(Vector3.ZERO)


func _aim(offset: Vector3, tilt: float = 0.0, look_off: Vector3 = Vector3.ZERO) -> void:
	if _eye.distance_to(_look) < 0.01:
		return
	var eye: Vector3 = _round(_eye, _look, _gaze)
	var basis_now: Basis = Basis.looking_at(_look + look_off - eye, Vector3.UP)
	transform = Transform3D(basis_now, eye + basis_now * offset)
	if not is_zero_approx(_roll + tilt):
		rotate_object_local(Vector3.FORWARD, deg_to_rad(_roll + tilt))
