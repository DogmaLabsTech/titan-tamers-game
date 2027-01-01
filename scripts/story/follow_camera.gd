class_name FollowCamera
extends Camera3D
## Follows the tamer from behind and above, easing after it so starts and stops feel soft.
## It follows where the tamer is drawn each frame (Tamer.drawn_position), not its physics steps, so
## it moves a little every frame and never in jumps. It never turns: only its position changes.
## It looks a little ahead the way the tamer goes (LEAD_TIME, at most LEAD_MAX), and pulls back a
## little when the tamer runs and more on the bike (PULL); both ease in and out slowly, so starting,
## stopping and turning round never jerk the view. It never shows past the edge of the world's
## ground (WORLD: it slides back inside) and the tamer always stays on screen
## (tests/story/test_camera_feel.gd).
##
## That is the style HIGH. The other styles (ShoulderRig.FRAMINGS: "a", "b", "c") are the low camera over
## the tamer's shoulder that the player turns: START_STYLE is what the game opens with, `-- --camera=high`
## on the command line overrides it, and in a debug build F9 goes from one to the next while playing.

const HIGH: String = "high"
const START_STYLE: String = "a"
## What Story Mode opens with in this run (tests of the high camera set it to HIGH before they open it).
static var opens_with: String = START_STYLE
## The box people talk in (StoryLife sets it): the low camera keeps the tamer's feet over it.
var talk_box: TalkBox
const STYLE_ARG: String = "--camera="
const STYLE_KEY: Key = KEY_F9
## The high camera's lens (degrees up and down the screen).
const HIGH_FOV: float = 50.0
## The right stick's dead middle, and what is left of it.
const LOOK_DEADZONE: float = 0.18
## A held push keeps its way after a jump of the low camera until it turns this far (radians).
const KEEPS_WAY: float = 0.6
## Through a door the push turns along with a view that has only this little to turn into the room (radians): straight in
## is straight on.
const TURNS_ALONG: float = 0.3

## Where the camera sits, from the tamer's feet: steep (about 60 degrees down), so houses and trees
## seldom stand in the way. When one does (the tamer right north of it), SeeThrough fades it.
## Far enough back that a house never fills more than about a third of the screen, near enough
## that the tamer stays easy to see (tests/story/test_town_world.gd measures both along the walk).
const OFFSET: Vector3 = Vector3(0.0, 14.0, 8.0)
## The point it looks at, from the tamer's feet (about chest height).
const LOOK_AT: Vector3 = Vector3(0.0, 1.0, 0.0)
## How stiffly it follows (per second; higher is stiffer). It follows like a soft spring with no
## bounce (critically damped), so its speed never jumps: it eases out when the tamer starts, eases
## in when it stops, and swings round smoothly when it turns back.
const FOLLOW_RATE: float = 4.0
## How far ahead it looks: where the tamer will be this many seconds on, at most LEAD_MAX metres
## ahead of its resting place once it has caught up. (The spring trails a moving goal by
## 2 / FOLLOW_RATE seconds of travel, so it aims that much further: on the bike at 8 m/s it aims 7 m
## ahead and settles 3 m ahead.)
const LEAD_TIME: float = 0.4
const LEAD_MAX: float = 3.0
## How quickly the look-ahead grows, shrinks and swings round (per second): slow, so it never jerks.
const LEAD_RATE: float = 2.5
## How far it pulls back along its line of sight (1 is OFFSET): standing or walking, running, riding.
const PULL_WALK: float = 1.0
const PULL_RUN: float = 1.1
const PULL_BIKE: float = 1.25
## How quickly it pulls back and comes in again (per second).
const PULL_RATE: float = 2.0
## The world's ground on the map (x and z, metres): the town's grass and the wild area's ground
## north of it. The camera's view of the ground never goes past it.
const WORLD: Rect2 = Rect2(
	-minf(TownLayout.GROUND_SIZE / 2.0, WildLayout.GROUND_HALF_WIDTH), WildLayout.GROUND_NORTH,
	2.0 * minf(TownLayout.GROUND_SIZE / 2.0, WildLayout.GROUND_HALF_WIDTH), TownLayout.GROUND_SIZE / 2.0 - WildLayout.GROUND_NORTH)

## Inside a building (BuildingDoors sets `room` to the middle of its floor) the camera keeps the
## same angle but comes in closer (ROOM_PULL of OFFSET), aims mostly at
## the room's middle and only follows ROOM_FOLLOW of the tamer's way from there, with no look-ahead,
## so the whole room stays in view; the world's edge does not apply there. In a deeper room (the gym's
## hall) it follows more of the way up and down it (room_follow), so either end is framed as a usual
## room's (ROOM_DEPTH) ends are.
const ROOM_PULL: float = 0.69
const ROOM_FOLLOW: float = 0.3
const ROOM_DEPTH: float = 7.0
## Where it aims in a room with the tamer in the middle, from the floor's middle: a little north, so
## the back wall's top and the floor's front edge sit evenly on screen.
const ROOM_AIM: Vector3 = Vector3(0.0, 0.0, -0.8)

var target: Tamer:
	set(value):
		target = value
		if rig != null:
			rig.tamer = value
## How it follows now: HIGH, or one of ShoulderRig.FRAMINGS (set_style changes it).
var style: String = HIGH
## The over-the-shoulder camera, null while the style is HIGH.
var rig: ShoulderRig = null
## Whom the tamer talks with now (StoryLife): the low camera frames both. Null when nobody talks.
var talk_with: Node3D = null
## The finger that turns the low camera (-1 none), and whether the mouse does.
var _look_finger: int = -1
var _look_mouse: bool = false
## The on-screen bike button (StoryScreen sets it): its finger does not turn the camera.
var ride_button: RideButton
## While the walk stands still for a photo the walking keys can turn the view too.
var taking_photos: bool = false
## The push the player held when the low camera last jumped (through a door, to another place): until it is let go or
## points elsewhere, or the player turns the view, it goes on walking the same way. Zero when there is none.
var _kept_push: Vector2 = Vector2.ZERO
## The low camera's way (yaw) when it last showed, while a kept push goes on.
var _kept_yaw: float = 0.0
## The ground the camera keeps its view on: Hearthfield's (WORLD), or the place the tamer travelled
## to (PlaceTravel sets it, PlaceMaps.ground_rect).
var world_rect: Rect2 = WORLD
## The middle of the room floor the tamer is in, or null outdoors.
var room: Variant = null:
	set(value):
		room = value
		room_lean = 0.0
		room_depth = ROOM_DEPTH
		room_width = BuildingList.ROOM.x
		for name: String in BuildingList.NAMES + BuildingList.LATER + BuildingList.hidden.keys():
			if value is Vector3 and (value as Vector3).is_equal_approx(BuildingList.room_origin(name)):
				room_depth = BuildingList.room_size(name).y
				room_width = BuildingList.room_size(name).x
## That room's depth (z, m) and width (x).
var room_depth: float = ROOM_DEPTH
var room_width: float = BuildingList.ROOM.x
## How far south of its place it aims in a room (m): GymLife leans it while people talk, so the
## talk box covers the floor and not the tamer.
var room_lean: float = 0.0
## The look-ahead now (metres on the ground, the spring's lag included) and the pull-back now (1 is
## OFFSET).
var _lead: Vector3 = Vector3.ZERO
var _pull: float = PULL_WALK
## How fast the camera moves now (the spring's speed).
var _speed: Vector3 = Vector3.ZERO


## The camera's resting place for a tamer standing at `feet`.
static func place_for(feet: Vector3) -> Transform3D:
	var at: Vector3 = feet + OFFSET
	return Transform3D(Basis.IDENTITY, at).looking_at(feet + LOOK_AT, Vector3.UP)


## Where the camera sits for `feet`, pulled back `pull` along its line of sight (it still looks at
## the same point, so the view does not tilt).
static func eye_for(feet: Vector3, pull: float) -> Vector3:
	return feet + LOOK_AT + (OFFSET - LOOK_AT) * pull


## One step of a critically damped spring from `from` (moving at `speed`) towards `to`: returns
## [where it is now, its speed now]. Stable for any frame length; from rest it never passes `to`.
static func spring(from: Vector3, speed: Vector3, to: Vector3, delta: float, rate: float = FOLLOW_RATE) -> Array[Vector3]:
	var x: float = rate * delta
	# exp(-x), as the usual cubic approximation (exact enough, and cheap).
	var fall: float = 1.0 / (1.0 + x + 0.48 * x * x + 0.235 * x * x * x)
	var change: Vector3 = from - to
	var push: Vector3 = (speed + change * rate) * delta
	return [to + (change + push) * fall, (speed - push * rate) * fall]


## Where it aims ahead for a tamer going `travel` (metres a second; only along the ground): LEAD_TIME
## of travel (at most LEAD_MAX), plus the spring's lag, which it never catches up, so the camera
## settles at most LEAD_MAX ahead.
static func lead_for(travel: Vector3) -> Vector3:
	var flat := Vector3(travel.x, 0.0, travel.z)
	var lag: float = 2.0 / FOLLOW_RATE
	return (flat * LEAD_TIME).limit_length(LEAD_MAX) + flat * lag


## How far it pulls back for the tamer as it moves now.
static func pull_for(walker: Tamer) -> float:
	if walker.is_riding():
		return PULL_BIKE
	if walker.ground_speed() > Tamer.RUN_FROM:
		return PULL_RUN
	return PULL_WALK


func _ready() -> void:
	set_style(style_asked())


## The style the command line asks for (`-- --camera=<style>`), or START_STYLE.
static func style_asked(args: PackedStringArray = OS.get_cmdline_user_args()) -> String:
	for arg: String in args:
		if arg.begins_with(STYLE_ARG):
			var asked: String = arg.trim_prefix(STYLE_ARG)
			if asked == HIGH or ShoulderRig.FRAMINGS.has(asked):
				return asked
			push_warning("FollowCamera: there is no camera '%s'" % asked)
	return opens_with


## Follows in `to` (HIGH or one of ShoulderRig.FRAMINGS) from now on, at its resting place.
func set_style(to: String) -> void:
	style = to
	rig = null
	fov = HIGH_FOV
	if to != HIGH:
		rig = ShoulderRig.new()
		rig.framing = ShoulderRig.FRAMINGS[to]
		rig.tamer = target
		fov = float(rig.framing["fov"])
	elif target != null:
		target.view_yaw = 0.0
	if target != null:
		snap()


## True while houses and landmarks stay whole when they hide the tamer: the low camera comes closer instead.
func keeps_houses_whole() -> bool:
	return rig != null


func _process(delta: float) -> void:
	if target == null:
		return
	if rig != null:
		rig.stick = _look_stick() if _may_look() else Vector2.ZERO
		_ask_settings()
		rig.held_by_hand = _may_look() and (_look_finger >= 0 or _look_mouse)
		if taking_photos:
			rig.held_by_hand = true
			rig.stick = (rig.stick + StoryControls.walk_vector(Vector2.ZERO)).limit_length(1.0)
		rig.talk_with = talk_with
		rig.advance(delta)
		_show_rig()
		return
	if room != null:
		follow(room_aim(target.drawn_position()), Vector3.ZERO, ROOM_PULL, delta)
		return
	follow(target.drawn_position(), target.velocity, pull_for(target), delta)


## Where the camera aims, in a room, for a tamer at `feet`.
func room_aim(feet: Vector3) -> Vector3:
	var middle: Vector3 = room
	return middle + ROOM_AIM + Vector3(0.0, 0.0, room_lean) + (feet - middle) * Vector3(ROOM_FOLLOW, ROOM_FOLLOW, room_follow(room_depth))


## The share of the tamer's way up and down a room `depth` deep that the camera follows: the room's
## ends sit on screen where a ROOM_DEPTH room's do.
static func room_follow(depth: float) -> float:
	return 1.0 - (1.0 - ROOM_FOLLOW) * minf(ROOM_DEPTH / depth, 1.0)


## One frame of following a tamer drawn at `feet`, going `travel`, that wants pull-back `pull`.
func follow(feet: Vector3, travel: Vector3, pull: float, delta: float) -> void:
	_lead = _lead.lerp(lead_for(travel), 1.0 - exp(-LEAD_RATE * delta))
	_pull = lerpf(_pull, pull, 1.0 - exp(-PULL_RATE * delta))
	var step: Array[Vector3] = spring(global_position, _speed, eye_for(feet + _lead, _pull), delta)
	global_position = step[0]
	_speed = step[1]
	if room != null:
		return
	var slide: Vector3 = inside_world()
	if not slide.is_zero_approx():
		global_position += slide
		# At the world's edge it stops going further out (no spring push back out next frame).
		if _speed.dot(slide) < 0.0:
			_speed -= _speed.project(slide.normalized())


## How far ahead of the tamer the camera aims now, the spring's lag included (tests read it).
func lead() -> Vector3:
	return _lead


## The pull-back now (tests read it).
func pull() -> float:
	return _pull


## How far the camera must slide (on the ground plane) so its view of the ground stays on world_rect.
func inside_world() -> Vector3:
	if not is_inside_tree():
		return Vector3.ZERO
	var view: Rect2 = get_viewport().get_visible_rect()
	var seen := Rect2()
	var corners: Array[Vector2] = [view.position, Vector2(view.end.x, view.position.y), view.end, Vector2(view.position.x, view.end.y)]
	for i: int in corners.size():
		var ground: Vector3 = ground_under(corners[i])
		var flat := Vector2(ground.x, ground.z)
		seen = Rect2(flat, Vector2.ZERO) if i == 0 else seen.expand(flat)
	return Vector3(_slide_into(seen.position.x, seen.end.x, world_rect.position.x, world_rect.end.x), 0.0,
			_slide_into(seen.position.y, seen.end.y, world_rect.position.y, world_rect.end.y))


## How far a seen span [from, to] must move to lie inside [low, high]; a span wider than that is
## centred on it instead (so the two edges never pull against each other).
static func _slide_into(from: float, to: float, low: float, high: float) -> float:
	if to - from >= high - low:
		return (low + high - from - to) / 2.0
	return maxf(low - from, 0.0) - maxf(to - high, 0.0)


## Where the line of sight through `pixel` meets the flat ground (y = 0). The camera always looks
## down steeply, so every corner of the screen sees the ground.
func ground_under(pixel: Vector2) -> Vector3:
	var from: Vector3 = project_ray_origin(pixel)
	var way: Vector3 = project_ray_normal(pixel)
	return from + way * (from.y / maxf(-way.y, 0.01))


## What the low camera takes from the player's settings, and from the talk box when one is open.
func _ask_settings() -> void:
	var audio: GameAudio = GameAudio.of(self)
	if audio != null and audio.settings != null:
		rig.turn_speed = audio.settings.view_speed
		rig.up_down = -1.0 if audio.settings.view_flipped else 1.0
	rig.floor_at = 1.0
	if talk_box != null and talk_box.is_open():
		rig.floor_at = clampf(talk_box.box.get_global_rect().position.y / get_viewport().get_visible_rect().size.y, 0.55, 1.0)


## Puts the low camera where its rig says; walking is relative to the way it looks.
func _show_rig() -> void:
	global_transform = rig.place()
	if not _kept_push.is_zero_approx():
		var push: Vector2 = _pushed()
		if push.length() > 0.1 and absf(push.angle_to(_kept_push)) < KEEPS_WAY:
			# Turned by the player the way turns along, it never swings round to the view's.
			if rig.is_steered():
				target.view_yaw += angle_difference(_kept_yaw, rig.yaw)
			_kept_yaw = rig.yaw
			return
		_kept_push = Vector2.ZERO
	target.view_yaw = rig.yaw


## Which way the player pushes now, also while something else holds the tamer.
func _pushed() -> Vector2:
	return StoryControls.walk_vector(target.stick.vector if target.stick != null else Vector2.ZERO)


## The player may turn the low camera: not while something else holds the tamer (a talk, a door, a fight, a panel).
func _may_look() -> bool:
	return rig != null and target != null and not target.held


## The right stick of whichever controller pushes it most, its dead middle taken out.
static func _look_stick(pads: Array[int] = Input.get_connected_joypads()) -> Vector2:
	var push: Vector2 = Vector2.ZERO
	for pad: int in pads:
		var tilt := Vector2(Input.get_joy_axis(pad, JOY_AXIS_RIGHT_X), Input.get_joy_axis(pad, JOY_AXIS_RIGHT_Y))
		if tilt.length() > push.length():
			push = tilt
	if push.length() < LOOK_DEADZONE:
		return Vector2.ZERO
	return push.normalized() * minf((push.length() - LOOK_DEADZONE) / (1.0 - LOOK_DEADZONE), 1.0)


## A drag with the mouse (either button) or a finger turns the low camera: not one that starts on a button (those never
## come here) nor the finger on the walking stick or the bike button.
func _unhandled_input(event: InputEvent) -> void:
	if not taking_photos and event is InputEventKey and OS.is_debug_build() and event.is_pressed() and not event.is_echo() and (event as InputEventKey).physical_keycode == STYLE_KEY:
		var all: Array = [HIGH] + ShoulderRig.FRAMINGS.keys()
		set_style(all[(all.find(style) + 1) % all.size()])
		return
	if rig == null or event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	if event is InputEventMouseButton:
		_look_mouse = (event as InputEventMouseButton).button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT) != 0
	elif event is InputEventMouseMotion:
		var moved: InputEventMouseMotion = event as InputEventMouseMotion
		if moved.button_mask & (MOUSE_BUTTON_MASK_LEFT | MOUSE_BUTTON_MASK_RIGHT) == 0:
			_look_mouse = false
		elif _look_mouse and _may_look():
			rig.turn_by(moved.relative)
	elif event is InputEventScreenTouch:
		var touch: InputEventScreenTouch = event as InputEventScreenTouch
		var taken: bool = (target != null and target.stick != null and target.stick.holds(touch.index)) or (ride_button != null and ride_button.holds(touch.index))
		if touch.pressed and _look_finger < 0 and not taken:
			_look_finger = touch.index
		elif not touch.pressed and touch.index == _look_finger:
			_look_finger = -1
	elif event is InputEventScreenDrag:
		var drag: InputEventScreenDrag = event as InputEventScreenDrag
		if drag.index == _look_finger and _may_look():
			rig.turn_by(drag.relative)


## A finger or button it never hears let go (the window loses focus, the game is paused) must not go on turning it.
func _notification(what: int) -> void:
	if what in [NOTIFICATION_APPLICATION_FOCUS_OUT, NOTIFICATION_WM_WINDOW_FOCUS_OUT, NOTIFICATION_PAUSED]:
		_let_go()


func _let_go() -> void:
	_look_finger = -1
	_look_mouse = false


## Moves the tamer to `feet`, turned by `turn` round the up axis, and goes along: what the player sees of the tamer and the
## way a held push means stay the same (through a door, BuildingDoors). The low camera then eases to where it belongs
## there; the high one jumps to its place.
func carry_over(feet: Vector3, turn: float) -> void:
	var was: Vector3 = target.drawn_position()
	target.carry_to(feet, turn)
	if rig == null:
		snap()
		return
	_keep_push(turn)
	_fit_room()
	rig.carry(was, turn)
	if absf(angle_difference(target.view_yaw, rig.goes_to())) < TURNS_ALONG:
		_kept_push = Vector2.ZERO
	_kept_yaw = rig.yaw
	_show_rig()


## Moves the tamer as carry_over does, out of a door: it faces `yaw` and the camera stands behind it, looking the same way.
func come_out(feet: Vector3, turn: float, yaw: float) -> void:
	target.carry_to(feet, turn)
	target.face_now(yaw)
	if rig == null:
		snap()
		return
	_keep_push(turn)
	_fit_room()
	rig.snap(true)
	_kept_yaw = rig.yaw
	_show_rig()


func _keep_push(turn: float) -> void:
	_kept_push = _pushed()
	target.view_yaw = wrapf(target.view_yaw + turn, -PI, PI)


func _fit_room() -> void:
	rig.room = room
	if room != null:
		rig.room_size = Vector2(room_width, room_depth)


## Jumps straight to the resting place (when Story Mode opens, or after the tamer is moved).
func snap() -> void:
	if target == null:
		return
	if rig != null:
		talk_with = null
		_let_go()
		_kept_push = _pushed()
		_fit_room()
		rig.snap()
		_kept_yaw = rig.yaw
		_show_rig()
		return
	_lead = Vector3.ZERO
	_speed = Vector3.ZERO
	if room != null:
		_pull = ROOM_PULL
		var aim: Vector3 = room_aim(target.drawn_position())
		global_transform = Transform3D(Basis.IDENTITY, eye_for(aim, ROOM_PULL)).looking_at(aim + LOOK_AT, Vector3.UP)
		return
	_pull = PULL_WALK
	global_transform = place_for(target.drawn_position())
	global_position += inside_world()
