class_name BallThrow
extends Node3D
## The Tamer Ball's throw in 3D, for any 3D stage (the fight uses it, scripts/battle/battle_screen.gd):
## the ball waits beside our titan, winds back and flies in an arc to the wild one, knocks against it, hops back to
## its side and opens towards it; the titan streams in as light; the ball snaps shut, drops, bounces and rocks three times while its clasp
## beats like a heart; then it either clicks shut, hops for joy and glows gold (caught) or strains and bursts
## open and lets the titan out again (broke free).
## Every pose is a function of the time since that stage began, so a caller that runs faster (a test,
## time_scale) or jumps ahead gets the same pictures:
##   wait_pose(t)        while the player times the throw
##   throw_pose(t)       0 to THROW_TIME: fly, take in, drop, rock
##   outcome_pose(t)     0 to OUTCOME_TIME, after decide(caught)
## The titan given to aim() is drawn into the ball and hidden; on a break-out it grows back.
## Sounds (FightSound) and the fight's effects (FightFx) keep time by the constants here and `stage`.

## Seconds of each part of the throw.
const FLY: float = 0.74
const TAKE_IN: float = 0.72
const DROP: float = 0.62
## The throw's first part: the ball draws back before it goes (a share of FLY).
const WIND_UP: float = 0.24
## Taking in (shares of TAKE_IN): the knock and the hop up until OPENS, wide open by OPENED, the titan drawn in
## until SHUTS, shut with a snap at SHUT.
const OPENS: float = 0.20
const OPENED: float = 0.36
const SHUTS: float = 0.76
const SHUT: float = 0.88
## The drop (shares of DROP): on the ground at LANDS, squashed until UP_AGAIN, then one small bounce.
const LANDS: float = 0.7
const UP_AGAIN: float = 0.82
## Three rocks: each starts at ROCK_EVERY * k, lasts ROCK_TIME, leaning ROCK_LEAN[k] degrees; to the left, to the
## right, and a last small one. What is left of ROCK_EVERY is the breath everyone holds.
const ROCK_EVERY: float = 0.74
const ROCK_TIME: float = 0.60
const ROCK_LEAN: Array[float] = [32.0, -28.0, 21.0]
const ROCKS: int = 3
const THROW_TIME: float = FLY + TAKE_IN + DROP + ROCK_EVERY * ROCKS
const OUTCOME_TIME: float = 1.5
## The share of OUTCOME_TIME a ball strains before it bursts open.
const STRAIN: float = 0.3
## The caught ball's hop (shares of OUTCOME_TIME): the click until HOP_FROM, back on the ground at HOP_TO.
const HOP_FROM: float = 0.12
const HOP_TO: float = 0.45
const HOP_HEIGHT: float = 0.34
## The crystal's radius on the field (m): the glory round the ball leaves it clear.
const BALL_ROUND: float = 0.35
## The ball's size on the field (metres, its widest side, horn to horn) and how high it flies over the arc.
const SIZE: float = 0.92
const ARC_HEIGHT: float = 0.85
## In a thrower's hand (in_hand) it is this share of its size, and grows as it flies, higher (over our titan's head).
const HAND_SIZE: float = 0.38
const HAND_ARC: float = 1.35
## Where the ball hangs while it takes the titan in: this high over its feet and this far to the tamer's side, so
## that both are seen, and the light between them.
const TAKE_IN_HEIGHT: float = 1.15
const TAKE_IN_ASIDE: float = 0.98
## Up to this tall (m) a titan needs no more room than that.
const SMALL: float = 1.4
## How big the ball swells while it shakes, just before it bursts on a break-out.
const BURST_SCALE: float = 1.12
## The light inside: at rest, and gold once the titan is ours.
const BLUE: Color = Color(0.42, 0.80, 1.0)
const GOLD: Color = Color(1.0, 0.80, 0.36)
const STREAM_BLUE: Color = Color(0.50, 0.82, 1.0)
## How bright the clasp beats with each rock.
const BEAT_GLOW: Array[float] = [0.55, 0.75, 1.0]

## "" (hidden), "waiting", "flying", "taking in", "dropping", "rocking", "caught", "breaking out".
var stage: String = ""
## Where the ball waits (the tamer's side) and where it lands (in front of the titan's feet).
var hold_at: Vector3 = Vector3.ZERO
## Taken into the hand, it is there in this many seconds.
const COMES_IN: float = 0.2
## Someone holds it: it lies still in the hand at hold_at, which may move until the ball leaves it (after WIND_UP).
var in_hand: bool = false
var land_at: Vector3 = Vector3.ZERO
var ball: Node3D
var caught: bool = false
## The catch game went perfectly: the ball flies gold (its light and its trail). It says nothing of the ending.
var golden: bool = false
var _look: ShaderMaterial
var _flash: MeshInstance3D
var _stream: MeshInstance3D
var _shadow: MeshInstance3D
var _sparks: CPUParticles3D
var _dust: CPUParticles3D
var _ring: MeshInstance3D
var _titan: Node3D
## How the titan stood and how big it was (its own turn and size) before it was drawn in.
var _titan_basis: Basis = Basis.IDENTITY
var _titan_at: Vector3 = Vector3.ZERO
## The light over the titan as it goes in and comes out, and the parts it lies on.
var _titan_parts: Array[MeshInstance3D] = []
## The ball's last waiting pose, where the throw starts from (no jump when the catch game ends).
var _from_at: Vector3 = Vector3.ZERO
var _from_turn: Vector3 = Vector3.ZERO
var _from_size: float = 1.0
## The way to the camera along the ground: the open ball turns its mouth a little to it.
var _ahead: Vector3 = Vector3.BACK
## The way to the tamer's side along the ground, and the open ball's turn: its mouth to the titan.
var _aside: Vector3 = Vector3.LEFT
## How far the titan is over a small one's size (0 up to SMALL m, 1 at twice that): the ball keeps clear of a big one, to
## the side and in front, so that it is not hidden behind its head.
var _big: float = 0.0
var _open_turn: Vector3 = Vector3(OPEN_TIP, 0.9, 0.0)
## Puffs of dust made since the throw began.
var _puffs: int = 0
## Which stars have been thrown: 1 the knock's, 2 the snap's, 3 decided, 4 the burst's.
var _told: int = 0
## Half the ball's height: its middle over the ground when it sits.
var _half: float = SIZE / 2.0

const FLASH_SHADER: String = "res://assets/items/ball_flash.gdshader"
const STREAM_SHADER: String = "res://assets/items/ball_stream.gdshader"
const LIGHT_SHADER: String = "res://assets/items/ball_titan_light.gdshader"
const RING_SHADER: String = "res://assets/items/ball_ring.gdshader"
const DUST: Color = Color(0.86, 0.72, 0.55)
## The trail's and the stream's pieces along their length.
const TRAIL_STEPS: int = 14
## The trail behind the flying ball: how far back in time it reaches (s) and how wide it starts (m).
const TRAIL_TIME: float = 0.24
const TRAIL_WIDE: float = 0.33
## How far the open ball tips its mouth down towards the titan (radians).
const OPEN_TIP: float = 0.72
## Kept for the run, as BallLook's (the headless renderer logs an error for a material that dies undrawn).
static var _light: ShaderMaterial
static var _flash_material: ShaderMaterial
static var _stream_material: ShaderMaterial
static var _ring_material: ShaderMaterial
## The stars', the dust's and the shadow's looks, drawn once for all fights.
static var _star_look: StandardMaterial3D
static var _dust_look: StandardMaterial3D
static var _shadow_look: StandardMaterial3D


func _init() -> void:
	name = "BallThrow"
	ball = ItemModel.make("tamer-ball", SIZE)
	if ball == null:
		ball = Node3D.new()  # no model: the throw still runs, nothing breaks
	ball.name = "Ball"
	add_child(ball)
	_look = BallLook.own(ball)
	# The model stands on its bottom: lift it so the ball turns round its middle.
	_half = ItemModel.bounds(ball).size.y / 2.0
	var model: Node3D = ball.get_node_or_null(ItemModel.MODEL_NODE) as Node3D
	if model != null:
		model.position.y = -_half
	_shadow = MeshInstance3D.new()
	_shadow.name = "Shadow"
	var patch := PlaneMesh.new()
	patch.size = Vector2.ONE * SIZE * 1.15
	_shadow.mesh = patch
	if _shadow_look == null:
		_shadow_look = _plain_look(_soft_disc())
		_shadow_look.albedo_color = Color(0.13, 0.09, 0.17, 0.62)
	_shadow.material_override = _shadow_look
	_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_shadow)
	if _light == null:
		_light = _shader_material(LIGHT_SHADER)
		_flash_material = _shader_material(FLASH_SHADER)
		_stream_material = _shader_material(STREAM_SHADER)
		_ring_material = _shader_material(RING_SHADER)
	_flash = _light_piece("Flash", _flash_material)
	var card := QuadMesh.new()
	card.size = Vector2.ONE * 2.0
	_flash.mesh = card
	_stream = _light_piece("Stream", _stream_material)
	_stream.mesh = ImmediateMesh.new()
	_ring = _light_piece("Ring", _ring_material)
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE * 2.0
	_ring.mesh = flat
	_sparks = _star_burst()
	add_child(_sparks)
	_dust = _dust_puff()
	add_child(_dust)
	_hide_all()


static func _shader_material(path: String) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.shader = load(path) as Shader
	return made


func _light_piece(piece: String, look: ShaderMaterial) -> MeshInstance3D:
	var made := MeshInstance3D.new()
	made.name = piece
	made.material_override = look
	made.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(made)
	return made


## A flat see-through picture, lit by nothing.
static func _plain_look(picture: Texture2D) -> StandardMaterial3D:
	var made := StandardMaterial3D.new()
	made.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	made.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	made.albedo_texture = picture
	return made


## The same for particles: always facing you, each in its own colour.
static func _particle_look(picture: Texture2D) -> StandardMaterial3D:
	var made: StandardMaterial3D = _plain_look(picture)
	made.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	made.billboard_keep_scale = true
	made.vertex_color_use_as_albedo = true
	made.vertex_color_is_srgb = true
	return made


## The catch's gold stars: up and out in a fountain, turning, falling, shrinking away.
func _star_burst() -> CPUParticles3D:
	var made := CPUParticles3D.new()
	made.name = "Sparks"
	made.emitting = false
	made.one_shot = true
	made.amount = 32
	made.lifetime = 1.2
	made.explosiveness = 0.94
	made.direction = Vector3.UP
	made.spread = 62.0
	made.initial_velocity_min = 1.8
	made.initial_velocity_max = 4.0
	made.gravity = Vector3(0.0, -4.4, 0.0)
	made.angle_min = -40.0
	made.angle_max = 40.0
	made.angular_velocity_min = -160.0
	made.angular_velocity_max = 160.0
	made.scale_amount_min = 0.5
	made.scale_amount_max = 1.25
	var fade := Curve.new()
	fade.add_point(Vector2(0.0, 0.3))
	fade.add_point(Vector2(0.12, 1.0))
	fade.add_point(Vector2(0.6, 0.9))
	fade.add_point(Vector2(1.0, 0.0))
	made.scale_amount_curve = fade
	var star := QuadMesh.new()
	star.size = Vector2(0.34, 0.34)
	if _star_look == null:
		_star_look = _particle_look(_bold_star())
	star.material = _star_look
	made.mesh = star
	return made


## A low puff of dust round the ball's foot.
func _dust_puff() -> CPUParticles3D:
	var made := CPUParticles3D.new()
	made.name = "Dust"
	made.emitting = false
	made.one_shot = true
	made.amount = 16
	made.lifetime = 0.6
	made.explosiveness = 0.96
	made.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	made.emission_ring_axis = Vector3.UP
	made.emission_ring_radius = 0.42
	made.emission_ring_inner_radius = 0.26
	made.emission_ring_height = 0.02
	made.direction = Vector3.UP
	made.spread = 80.0
	made.initial_velocity_min = 0.3
	made.initial_velocity_max = 0.9
	made.gravity = Vector3(0.0, 0.4, 0.0)
	made.damping_min = 1.0
	made.damping_max = 1.8
	made.scale_amount_min = 0.6
	made.scale_amount_max = 1.2
	var fade := Curve.new()
	fade.add_point(Vector2(0.0, 0.35))
	fade.add_point(Vector2(0.3, 1.0))
	fade.add_point(Vector2(1.0, 0.0))
	made.scale_amount_curve = fade
	made.color = Color(DUST, 0.60)
	var card := QuadMesh.new()
	card.size = Vector2.ONE * 0.24
	if _dust_look == null:
		_dust_look = _particle_look(_soft_disc())
	card.material = _dust_look
	made.mesh = card
	return made


## The titan the ball takes in, standing at `feet` (at the height of the ground it stands on: the ball
## lands on that ground, a little in front of it, and its shadow lies there).
func aim(titan: Node3D, feet: Vector3, towards_camera: Vector3) -> void:
	_light_titan(0.0)
	if _titan != null and is_instance_valid(_titan) and _titan != titan:
		_titan.basis = _titan_basis
		_titan.position = _titan_at
	_titan = titan
	_titan_parts.clear()
	_big = clampf((titan as TitanFigure).height / SMALL - 1.0, 0.0, 1.0) if titan is TitanFigure else 0.0
	if titan != null:
		_titan_basis = titan.basis
		_titan_at = titan.position
	# Along the ground only: the ball lands on it, not up towards the camera.
	_ahead = Vector3(towards_camera.x, 0.0, towards_camera.z).normalized()
	land_at = feet + _ahead * 0.45
	_aside = Vector3.UP.cross(_ahead)
	if (hold_at - land_at).dot(_aside) < 0.0:
		_aside = -_aside
	# Turned to the titan, and enough to the camera to see into it.
	var mouth: Vector3 = _ahead * 0.62 - _aside * 0.78
	_open_turn = Vector3(OPEN_TIP, atan2(mouth.x, mouth.z), 0.0)
	_from_at = hold_at
	_from_turn = Vector3.ZERO
	_from_size = 1.0


## Waiting beside our titan: it floats, looks about and beats along with the heart (CatchGame's beats start
## with the same clock).
func wait_pose(t: float) -> void:
	stage = "waiting"
	caught = false
	_restore_titan(true)
	_show_ball()
	var beat: float = _beat(t)
	ball.position = hold_at + Vector3(0.0, sin(t * 2.6) * 0.045, 0.0)
	ball.rotation = Vector3(0.10 + sin(t * 1.7) * 0.05, sin(t * 1.3) * 0.45, sin(t * 2.1) * 0.09)
	_from_size = 1.0 + 0.055 * beat
	if in_hand:
		ball.position = hold_at
		ball.rotation *= 0.4
		_from_size *= HAND_SIZE * lerpf(0.05, 1.0, smoothstep(0.0, COMES_IN, t))
	ball.scale = Vector3.ONE * _from_size
	_from_at = ball.position
	_from_turn = ball.rotation
	_shine(0.18 + 0.5 * beat, BLUE, 0.25 + 0.6 * beat)
	_open(0.0)
	_set_flash(0.0, 0.0)
	_set_ring(0.0)
	_no_stream()
	_place_shadow(false)


## 1 as the heart beats, fading until the next one.
static func _beat(t: float) -> float:
	var since: float = t - CatchGame.beat_time(0)
	if since < 0.0:
		return 0.0
	return pow(1.0 - fposmod(since, CatchGame.BEAT) / CatchGame.BEAT, 3.0)


## Where the flying ball is, `t` seconds into the throw.
func _flight(t: float) -> Vector3:
	var w: float = clampf(t / FLY, 0.0, 1.0)
	var to: Vector3 = _hit_at()
	if in_hand:
		var u: float = maxf(w - WIND_UP, 0.0) / (1.0 - WIND_UP)
		return _from_at.lerp(to, u) + Vector3(0.0, sin(u * PI) * HAND_ARC, 0.0)
	var way: Vector3 = (to - _from_at).normalized()
	var back: Vector3 = _from_at - way * 0.34 + Vector3(0.0, -0.12, 0.0)
	if w < WIND_UP:
		return _from_at.lerp(back, _ease(w / WIND_UP))
	var v: float = (w - WIND_UP) / (1.0 - WIND_UP)
	return back.lerp(to, v) + Vector3(0.0, sin(v * PI) * ARC_HEIGHT, 0.0)


## Where the ball knocks against the titan, and where it hangs while it takes it in.
func _hit_at() -> Vector3:
	return land_at + Vector3(0.0, TAKE_IN_HEIGHT * 0.70, 0.0) + _aside * (0.28 + 0.50 * _big) + _ahead * 0.70 * _big


func _over() -> Vector3:
	return land_at + Vector3(0.0, TAKE_IN_HEIGHT, 0.0) + _aside * (TAKE_IN_ASIDE + 0.45 * _big) + _ahead * 0.60 * _big


## The throw, `t` seconds after the catch game ended (0 to THROW_TIME).
func throw_pose(t: float) -> void:
	_show_ball()
	ball.scale = Vector3.ONE
	if t < FLY:
		_fly(t)
	elif t < FLY + TAKE_IN:
		_take_in((t - FLY) / TAKE_IN)
	elif t < FLY + TAKE_IN + DROP:
		_drop((t - FLY - TAKE_IN) / DROP)
	else:
		_rock(t - FLY - TAKE_IN - DROP)
	_place_shadow(true)


func _fly(t: float) -> void:
	stage = "flying"
	_puffs = 0
	_told = 0
	_set_ring(0.0)
	_restore_titan(true)
	_open(0.0)
	var w: float = t / FLY
	if in_hand and w < WIND_UP:
		_from_at = hold_at
	ball.position = _flight(t)
	if w < WIND_UP:
		# Drawn back, tipped away from where it goes, a little squeezed.
		var k: float = _ease(w / WIND_UP)
		ball.rotation = _from_turn.lerp(Vector3(-0.55, 0.0, 0.18), k)
		ball.scale = Vector3.ONE * (_from_size if in_hand else lerpf(_from_size, 0.94, k))
	else:
		# Two turns forward, ending upright where the knock starts.
		var v: float = (w - WIND_UP) / (1.0 - WIND_UP)
		ball.rotation = Vector3(lerpf(-0.55, TAU * 2.0, v), sin(v * PI) * 0.5, 0.18 * (1.0 - v))
		ball.scale = Vector3.ONE * (lerpf(_from_size, 1.0, smoothstep(0.0, 0.8, v)) if in_hand else lerpf(0.94, 1.0, minf(v * 5.0, 1.0)))
	_shine(0.9 if golden else 0.35, GOLD if golden else BLUE, 0.3)
	_set_flash(0.0, 0.0)
	_trail(t)


func _take_in(u: float) -> void:
	stage = "taking in"
	_set_ring(0.0)
	if _told < 1:
		_told = 1
		_throw_stars(Color(1.0, 0.97, 0.86), 9, _hit_at(), 0.7)
	var over: Vector3 = _over()
	if u < OPENS:
		# It knocks against the titan and hops back to its side, turning its mouth to it.
		var k: float = u / OPENS
		ball.position = _hit_at().lerp(over, _ease_out(k)) + Vector3(0.0, sin(k * PI) * 0.22, 0.0)
		ball.rotation = _open_turn * _ease(k)
		var hit: float = 1.0 - clampf(k / 0.35, 0.0, 1.0)
		ball.scale = Vector3(1.0 + 0.16 * sin(hit * PI), 1.0 - 0.20 * sin(hit * PI), 1.0 + 0.16 * sin(hit * PI))
		_open(0.0)
		_shine(0.35 + k, BLUE, 0.3)
		_set_flash(1.0 - smoothstep(0.35, 0.95, k), 0.55 + 0.9 * _ease_out(k), _hit_at() - _aside * 0.2)
		_no_stream()
		_stand_titan(true)
		_flinch(sin(clampf(k / 0.6, 0.0, 1.0) * PI))
		_light_titan(k * 0.6)
		return
	var draw: float = clampf((u - OPENED) / (SHUTS - OPENED), 0.0, 1.0)
	var lid: float = _back_out(clampf((u - OPENS) / (OPENED - OPENS), 0.0, 1.0))
	if u > SHUTS:
		# It snaps shut, faster and faster.
		lid = 1.0 - pow(clampf((u - SHUTS) / (SHUT - SHUTS), 0.0, 1.0), 2.0)
	# The snap: light round the seam and off the clasp, ringing on into the drop.
	var snap: float = _snap((u - SHUT) * TAKE_IN)
	if u >= SHUT and _told < 2:
		_told = 2
		_throw_stars(Color(0.62, 0.90, 1.0), 9, over + Vector3(0.0, 0.1, 0.0), 0.7)
	var jolt: float = sin(clampf((u - SHUT) / (1.0 - SHUT), 0.0, 1.0) * PI)
	# It leans into the pull and trembles as the titan streams in, and jolts as it shuts.
	var pull: float = sin(draw * PI)
	ball.position = over + Vector3(sin(u * 62.0) * 0.012 * pull, 0.05 * pull + 0.07 * jolt, 0.0)
	ball.rotation = _open_turn + Vector3(0.14 * pull - 0.12 * jolt, 0.0, sin(u * 55.0) * 0.03 * pull)
	ball.scale = Vector3.ONE * (1.0 + 0.10 * pull - 0.09 * jolt)
	_open(lid)
	# (Its light is already up from the knock as it opens.)
	_shine(lerpf(1.35 if u < OPENED else 0.35, 1.5, clampf(lid, 0.0, 1.0)) + 0.8 * snap, BLUE, 0.4 + 1.8 * snap, 0.40 * snap)
	if u >= SHUT:
		_set_flash(snap, 1.35 - 0.35 * snap, null, BLUE, BALL_ROUND * 0.9)
	else:
		_set_flash(0.40 * minf(lid, 1.0), 0.50 + 0.30 * pull, _mouth())
	_light_titan(0.6 + 0.4 * clampf(lid, 0.0, 1.0), draw)
	_shrink_titan(_ease_in(draw), _mouth())
	if draw > 0.0 and draw < 1.0:
		_draw_stream(draw)
	else:
		_no_stream()


func _drop(u: float) -> void:
	stage = "dropping"
	_shrink_titan(1.0)
	_no_stream()
	# Falls (gravity, ease in) to the ground by LANDS, squashes there for a moment (about 70 ms: two frames
	# even at 30 fps), then one small, quick bounce, so it reads as a hop rather than a pop.
	var over: Vector3 = _over()
	var y: float = 0.0
	var squash: float = 1.0
	var f: float = minf(u / LANDS, 1.0)
	if u < LANDS:
		y = (over.y - land_at.y - _half) * (1.0 - f * f)
	elif u < UP_AGAIN:
		squash = 1.0 - 0.16 * sin((u - LANDS) / (UP_AGAIN - LANDS) * PI)
	else:
		y = 0.075 * sin((u - UP_AGAIN) / (1.0 - UP_AGAIN) * PI)
	# Squashed, its middle comes down with it: the bottom stays on the ground.
	var flat: Vector3 = Vector3(over.x, land_at.y, over.z).lerp(land_at, _ease(f))
	ball.position = flat + Vector3(0.0, _half * squash + y, 0.0)
	# It rights itself as it falls.
	ball.rotation = _open_turn * (1.0 - _ease(minf(f * 1.25, 1.0)))
	ball.scale = Vector3(1.0 + (1.0 - squash) * 0.8, squash, 1.0 + (1.0 - squash) * 0.8)
	_open(0.0)
	var snap: float = _snap((1.0 - SHUT) * TAKE_IN + u * DROP)
	_shine(lerpf(0.35, 0.15, u) + (1.0 - squash) * 3.0 + 0.8 * snap, BLUE, lerpf(0.4, 0.0, u) + 1.8 * snap, 0.40 * snap)
	_set_flash(snap if snap > 0.02 else 0.0, 1.35 - 0.35 * snap, null, BLUE, BALL_ROUND * 0.9)
	_puff(1 if u >= LANDS else 0)
	_set_ring((u - LANDS) / (1.0 - LANDS), 0.45, 0.85, DUST)


func _rock(t: float) -> void:
	stage = "rocking"
	_shrink_titan(1.0)
	_no_stream()
	_open(0.0)
	# It rolls a little as it leans, so it rocks on the ground rather than turning in the air.
	var lean: float = deg_to_rad(rock_lean(t))
	ball.rotation = Vector3(0.0, lean * 0.35, lean)
	# The clasp beats with each rock, brighter every time; the light inside pushes against the crystal.
	var k: int = clampi(int(t / ROCK_EVERY), 0, ROCKS - 1)
	var since: float = t - k * ROCK_EVERY
	var beat: float = minf(since / 0.06, 1.0) * exp(-since * 5.5)
	var press: float = 0.09 * beat
	ball.position = land_at + Vector3(-lean * _half, _half * (1.0 - press), 0.0)
	ball.scale = Vector3(1.0 + 0.5 * press, 1.0 - press, 1.0 + 0.5 * press)
	_puff(2 + k)
	_set_ring(since / 0.5, 0.55 + 0.15 * k, 0.9 + 0.1 * k, BLUE.lerp(GOLD, 0.35 * k + 0.1))
	# (Between the beats it breathes: somebody is in there.)
	_shine(0.12 + 0.13 * (1.0 - cos(t * TAU * 1.35)) + (0.45 + 0.2 * k) * beat, BLUE.lerp(GOLD, 0.25 * k), 1.8 * BEAT_GLOW[k] * beat)
	_set_flash(minf(0.45 + 0.2 * k, 1.0) * beat, 1.0 + 0.25 * k, null, BLUE.lerp(GOLD, 0.35 * k), BALL_ROUND)


## The lean (degrees, + to the left) `t` seconds into the rocking: three rocks, each a swing over and a
## smaller one back, with a still breath before the next.
static func rock_lean(t: float) -> float:
	var k: int = int(t / ROCK_EVERY)
	if t < 0.0 or k >= ROCKS:
		return 0.0
	var u: float = (t - k * ROCK_EVERY) / ROCK_TIME
	if u >= 1.0:
		return 0.0
	return sin(pow(u, 0.88) * TAU) * ROCK_LEAN[k] * pow(1.0 - u, 0.60) * 1.15


## After the rocking: caught or broke free. The outcome then plays with outcome_pose.
func decide(was_caught: bool) -> void:
	caught = was_caught
	_told = 3
	if caught:
		_throw_stars(Color(1.0, 0.80, 0.14), 32, land_at + Vector3(0.0, _half * 1.2, 0.0))


## Stars flying off `from`: `count` of them, `far` 1 for the big ones of an ending.
func _throw_stars(tint: Color, count: int, from: Vector3, far: float = 1.0) -> void:
	if _lit_elsewhere():
		return
	_sparks.color = tint
	_sparks.amount = count
	_sparks.position = from
	_sparks.spread = 80.0 if far < 1.0 or not caught else 62.0
	_sparks.lifetime = 1.2 * far
	_sparks.initial_velocity_min = (1.8 if caught else 2.8) * far
	_sparks.initial_velocity_max = 4.2 * far
	_sparks.scale_amount_max = 1.25 * far
	_sparks.restart()
	_sparks.emitting = true


func outcome_pose(t: float) -> void:
	var u: float = clampf(t / OUTCOME_TIME, 0.0, 1.0)
	_no_stream()
	if caught:
		_caught(u)
	elif u < STRAIN:
		_strain(u / STRAIN)
	else:
		_burst((u - STRAIN) / (1.0 - STRAIN))


## It clicks shut (a squash and a white blink), hops for joy, swaying with its clasp to you, lands and sits there glowing gold.
func _caught(u: float) -> void:
	stage = "caught"
	_show_ball()
	_open(0.0)
	_shrink_titan(1.0)
	var y: float = 0.0
	var squash: float = 1.0
	var sway: float = 0.0
	if u < HOP_FROM:
		squash = 1.0 - 0.16 * sin(u / HOP_FROM * PI)
	elif u < HOP_TO:
		var k: float = (u - HOP_FROM) / (HOP_TO - HOP_FROM)
		y = 4.0 * k * (1.0 - k) * HOP_HEIGHT
		squash = 1.0 + 0.07 * sin(k * PI)
		sway = sin(k * TAU)
	else:
		var k: float = clampf((u - HOP_TO) / 0.16, 0.0, 1.0)
		squash = 1.0 - 0.13 * sin(k * PI)
	ball.position = land_at + Vector3(0.0, _half * squash + y, 0.0)
	ball.rotation = Vector3(-0.16 * absf(sway), 0.45 * sway, -0.26 * sway)
	ball.scale = Vector3(1.0 + (1.0 - squash) * 0.8, squash, 1.0 + (1.0 - squash) * 0.8)
	var blink: float = 1.0 - clampf(u / 0.12, 0.0, 1.0)
	var proud: float = 0.5 + 0.35 * sin(u * TAU * 1.5) * (1.0 - u)
	# And a last gleam once it sits.
	var gleam: float = maxf(0.0, 1.0 - absf(u - 0.80) / 0.09)
	_shine(proud + 1.6 * blink + 0.5 * gleam, GOLD, 0.9 + 1.4 * blink + 1.6 * gleam, 0.55 * blink + 0.16 * gleam)
	# A burst of light, and a glory that stays behind it while it hops.
	var halo: float = 0.8 * (1.0 - smoothstep(0.55, 0.97, u)) + 0.35 * gleam
	_set_flash(maxf(0.95 * (1.0 - smoothstep(0.0, 0.34, u)), halo), 0.5 + 1.5 * _ease_out(minf(u / 0.3, 1.0)), land_at + Vector3(0.0, _half + y, 0.0), GOLD, BALL_ROUND * smoothstep(0.05, 0.16, u))
	_set_ring(u / 0.5, 1.0, 1.7, GOLD)
	_place_shadow(true)


## Something in there pushes: it shakes harder and harder, the lid rattling, light in the gap.
func _strain(k: float) -> void:
	stage = "breaking out"
	_show_ball()
	_shrink_titan(1.0)
	var swell: float = lerpf(1.0, BURST_SCALE, k * k)
	# Swelling, it rises with its size so it does not sink into the ground.
	ball.position = land_at + Vector3(0.0, _half * swell, 0.0)
	ball.rotation = Vector3(0.0, 0.0, deg_to_rad(sin(k * TAU * 3.0) * lerpf(15.0, 28.0, k)))
	ball.scale = Vector3.ONE * swell
	_open(0.30 * absf(sin(k * PI * 4.0)) * (0.45 + 0.55 * k))
	_shine(0.4 + 1.8 * k, BLUE, 1.2 * k)
	_set_flash(minf(k * 8.0, 1.0) * lerpf(0.35, 0.8, k), 1.1, null, BLUE, BALL_ROUND * 0.9)
	_set_ring(0.0)
	_place_shadow(true)


## The lid flies open, the titan springs out of the light where the ball was, and the empty ball tumbles away to the
## tamer's side and is gone in a blink of light.
func _burst(v: float) -> void:
	stage = "breaking out"
	if _told < 4:
		_told = 4
		_throw_stars(Color(0.45, 0.84, 1.0), 14, land_at + Vector3(0.0, _half * 2.2, 0.0) - _ahead * 0.3)
	var up: float = _ease_out(minf(v / 0.55, 1.0))
	var tumble: float = -signf(_aside.x) if absf(_aside.x) > 0.01 else 1.0
	ball.position = land_at + _aside * 1.9 * v + Vector3(0.0, _half * BURST_SCALE + 4.0 * v * (1.0 - v) * 0.95, 0.0)
	ball.rotation = Vector3(-v * 2.6, 0.0, v * 4.2 * tumble)
	ball.scale = Vector3.ONE * BURST_SCALE * lerpf(1.0, 0.55, smoothstep(0.34, 0.62, v))
	ball.visible = v < 0.62
	_open(minf(_back_out(minf(v / 0.16, 1.0)), 1.15))
	_shine(2.2 * (1.0 - up), BLUE, 0.0, maxf(0.3 * (1.0 - minf(v / 0.12, 1.0)) * minf(v / 0.02, 1.0), smoothstep(0.42, 0.62, v)))
	# The flash swells on from the shake's, then fades, where the ball burst (it does not follow the ball's tumble).
	_set_flash(lerpf(0.8, 1.0, minf(v * 6.0, 1.0)) * (1.0 - smoothstep(0.12, 0.66, v)), 1.1 + 1.7 * up,
		land_at + Vector3(0.0, _half * BURST_SCALE, 0.0), BLUE, BALL_ROUND * 0.9 * (1.0 - minf(v * 10.0, 1.0)))
	_set_ring(v / 0.6, 1.0, 1.7, BLUE)
	_shrink_titan(1.0 - _ease_out(clampf(v / 0.4, 0.0, 1.0)), land_at + Vector3(0.0, _half, 0.0))
	_light_titan(1.0 - smoothstep(0.25, 0.7, v))
	_place_shadow(ball.visible)


## Hides the ball, the flash and the sparks; the titan stands as it was (restore) or stays as it is.
func finish(restore_titan: bool) -> void:
	_hide_all()
	if restore_titan:
		_restore_titan(true)


## How big the titan is it was aimed at: 0 a small one, 1 the biggest.
func is_big() -> float:
	return _big


## True while a throw or its outcome is on screen.
func busy() -> bool:
	return stage != ""


func _hide_all() -> void:
	stage = ""
	ball.visible = false
	_shadow.visible = false
	_sparks.emitting = false
	_dust.emitting = false
	_set_flash(0.0, 0.0)
	_set_ring(0.0)
	_no_stream()


func _show_ball() -> void:
	ball.visible = true


func _open(share: float) -> void:
	BallLook.open(ball, share)


## The light inside (how strong, which colour), the clasp's own, and a white blink all over.
func _shine(glow: float, colour: Color, mark: float, blink: float = 0.0) -> void:
	_look.set_shader_parameter(&"glow", glow)
	_look.set_shader_parameter(&"glow_colour", colour)
	_look.set_shader_parameter(&"mark", mark)
	_look.set_shader_parameter(&"flash", blink)


## A stage with effects of its own for the ball's lights and stars takes the "Flash" out of the picture (its layers
## 0): then this leaves out its own stars and the light on the titan too.
func _lit_elsewhere() -> bool:
	return _flash.layers == 0


## The flash at `at` (the ball's middle unless given); with a `hole` (m) it lies round the ball, not over it.
func _set_flash(strength: float, size: float, at: Variant = null, tint: Color = BLUE, hole: float = 0.0) -> void:
	_flash.visible = strength > 0.001
	_flash_material.set_shader_parameter(&"strength", clampf(strength, 0.0, 1.0))
	_flash_material.set_shader_parameter(&"colour", tint)
	_flash_material.set_shader_parameter(&"hole", hole)
	_flash_material.set_shader_parameter(&"ground", land_at.y + (global_position.y if is_inside_tree() else 0.0))
	_flash.scale = Vector3.ONE * maxf(size, 0.001)
	_flash.position = at if at is Vector3 else ball.position


## The ring running out over the ground: how far it has got (0 or less, 1 or more: none), how strong, how far (m).
func _set_ring(share: float, strength: float = 0.0, reach: float = 1.0, tint: Color = GOLD) -> void:
	_ring.visible = share > 0.0 and share < 1.0 and not _lit_elsewhere()
	if not _ring.visible:
		return
	_ring.position = land_at + Vector3(0.0, 0.02, 0.0)
	_ring.scale = Vector3(reach, 1.0, reach)
	_ring_material.set_shader_parameter(&"share", share)
	_ring_material.set_shader_parameter(&"strength", strength)
	_ring_material.set_shader_parameter(&"colour", tint)


## Dust as the ball lands (1) and with each rock (2, 3, 4): once each, however the time runs.
func _puff(count: int) -> void:
	if count > _puffs and not _lit_elsewhere():
		_dust.position = land_at + Vector3(0.0, 0.05, 0.0)
		_dust.restart()
		_dust.emitting = true
	_puffs = count


## How strong the flash is now (0 to 1).
func flash_strength() -> float:
	return float(_flash_material.get_shader_parameter(&"strength"))


func _place_shadow(on: bool) -> void:
	_shadow.visible = on and ball.visible
	if not _shadow.visible:
		return
	var up: float = maxf(0.0, ball.position.y - _half - land_at.y)
	_shadow.position = Vector3(ball.position.x, land_at.y + 0.012, ball.position.z)
	_shadow.scale = Vector3.ONE * clampf(1.0 - up * 0.3, 0.45, 1.0) * maxf(ball.scale.x, 0.01)


## The middle of the open ball's mouth.
func _mouth() -> Vector3:
	return ball.position + ball.basis.orthonormalized() * Vector3(0.0, _half * 0.30, _half * 0.30)


## The trail behind the flying ball: a ribbon through where it was in the last TRAIL_TIME seconds.
func _trail(t: float) -> void:
	var start: float = FLY * WIND_UP
	if t <= start + 0.02:
		_no_stream()
		return
	var points: Array[Vector3] = []
	var wide: Array[float] = []
	for i: int in TRAIL_STEPS + 1:
		var k: float = float(i) / TRAIL_STEPS
		points.append(_flight(maxf(t - TRAIL_TIME * k, start)))
		wide.append(TRAIL_WIDE * (1.5 if golden else 1.0) * (1.0 - k))
	_ribbon(points, wide, 0.9, t, false)


## The titan's light streaming up into the ball's mouth, in a swirl.
func _draw_stream(draw: float) -> void:
	if _titan == null or not is_instance_valid(_titan):
		_no_stream()
		return
	var from: Vector3 = _titan.position + Vector3(0.0, 0.25 + 0.4 * (1.0 - draw), 0.0)
	var to: Vector3 = _mouth()
	var points: Array[Vector3] = []
	var wide: Array[float] = []
	for i: int in TRAIL_STEPS + 1:
		var k: float = float(i) / TRAIL_STEPS
		var turn: float = k * 5.0 + draw * 9.0
		points.append(to.lerp(from, k) + (Vector3(0.0, sin(turn), cos(turn)) * 0.10 + Vector3(0.0, 0.30, 0.0)) * sin(k * PI))
		wide.append(lerpf(0.13, 0.62, pow(k, 1.2)) * (1.0 - 0.45 * draw))
	_ribbon(points, wide, minf(draw * 6.0, 1.0) * (1.0 - smoothstep(0.88, 1.0, draw)), draw, true)


func _no_stream() -> void:
	_stream.visible = false


## A soft ribbon of light through `points`, `wide` metres to each side, always turned to the camera.
func _ribbon(points: Array[Vector3], wide: Array[float], strength: float, clock: float, rooted: bool) -> void:
	var mesh := _stream.mesh as ImmediateMesh
	mesh.clear_surfaces()
	_stream.visible = true
	_stream_material.set_shader_parameter(&"strength", strength)
	_stream_material.set_shader_parameter(&"clock", clock)
	_stream_material.set_shader_parameter(&"rooted", 1.0 if rooted else 0.0)
	# (The titan's own light stays blue.)
	_stream_material.set_shader_parameter(&"colour", GOLD if golden and not rooted else STREAM_BLUE)
	var eye: Vector3 = land_at + _ahead * 9.0 + Vector3(0.0, 3.5, 0.0)
	mesh.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i: int in points.size():
		var along: Vector3 = points[mini(i + 1, points.size() - 1)] - points[maxi(i - 1, 0)]
		var side: Vector3 = along.cross(eye - points[i])
		side = side.normalized() * wide[i] if side.length_squared() > 1e-8 else Vector3.ZERO
		var v: float = float(i) / (points.size() - 1)
		mesh.surface_set_uv(Vector2(0.0, v))
		mesh.surface_add_vertex(points[i] - side)
		mesh.surface_set_uv(Vector2(1.0, v))
		mesh.surface_add_vertex(points[i] + side)
	mesh.surface_end()


## Turns the titan to light, `level` 0 (itself) to 1.
func _light_titan(level: float, hot: float = 0.0) -> void:
	if _titan == null or not is_instance_valid(_titan) or _lit_elsewhere():
		return
	if not _titan.visible:
		level = 0.0
	if level <= 0.0 and _titan_parts.is_empty():
		return
	if _titan_parts.is_empty():
		for node: Node in _titan.find_children("*", "MeshInstance3D", true, false):
			var part := node as MeshInstance3D
			# The titan's own shape only (not the dark patch it stands on), and nothing something else lights already.
			if part.material_overlay == null and part.mesh is ArrayMesh:
				part.material_overlay = _light
				_titan_parts.append(part)
	_light.set_shader_parameter(&"level", level)
	_light.set_shader_parameter(&"hot", hot)
	if level <= 0.0:
		for part: MeshInstance3D in _titan_parts:
			if is_instance_valid(part) and part.material_overlay == _light:
				part.material_overlay = null
		_titan_parts.clear()


## Shrinks the titan by `u` (0 whole, 1 gone), drawing it towards `into` (where the ball is) as it goes, stretched
## out long and thin along its way there.
func _shrink_titan(u: float, into: Vector3 = land_at) -> void:
	if _titan == null or not is_instance_valid(_titan):
		return
	var keep: float = 1.0 - clampf(u, 0.0, 1.0)
	_titan.visible = keep > 0.02
	var pulled: float = sin(clampf(u, 0.0, 1.0) * PI)
	var thin: float = maxf(keep * (1.0 - 0.45 * pulled), 0.001)
	var long: float = maxf(keep * (1.0 + 0.75 * pulled), 0.001)
	var way: Vector3 = into - _titan_at
	way = way.normalized() if way.length_squared() > 0.0001 else Vector3.UP
	# Along its way `long`, across it `thin`.
	var more: Vector3 = way * (long - thin)
	_titan.basis = Basis(Vector3(thin, 0.0, 0.0) + more * way.x, Vector3(0.0, thin, 0.0) + more * way.y,
		Vector3(0.0, 0.0, thin) + more * way.z) * _titan_basis
	_titan.position = _titan_at.lerp(into, 1.0 - keep)
	if keep <= 0.02:
		_light_titan(0.0)


## How much of the shutting's snap still rings, `since` seconds after it.
static func _snap(since: float) -> float:
	return 0.0 if since < 0.0 else exp(-since * 11.0)


func _restore_titan(show: bool) -> void:
	_light_titan(0.0)
	_stand_titan(show)


## The titan at its own place and size.
func _stand_titan(show: bool) -> void:
	if _titan == null or not is_instance_valid(_titan):
		return
	_titan.basis = _titan_basis
	_titan.position = _titan_at
	_titan.visible = show


## The knock: the titan ducks a little under it.
func _flinch(hard: float) -> void:
	if _titan != null and is_instance_valid(_titan):
		_titan.basis = Basis.from_scale(Vector3(1.0 + 0.06 * hard, 1.0 - 0.13 * hard, 1.0 + 0.06 * hard)) * _titan_basis


static func _ease(u: float) -> float:
	return u * u * (3.0 - 2.0 * u)


static func _ease_in(u: float) -> float:
	return u * u


static func _ease_out(u: float) -> float:
	return 1.0 - (1.0 - u) * (1.0 - u)


## Out past 1 and back to it.
static func _back_out(u: float) -> float:
	var k: float = u - 1.0
	return 1.0 + 2.9 * k * k * k + 1.9 * k * k


## A soft round dark patch, drawn once.
static func _soft_disc() -> GradientTexture2D:
	var fade := Gradient.new()
	fade.set_color(0, Color.WHITE)
	fade.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	fade.add_point(0.45, Color(1.0, 1.0, 1.0, 0.72))
	var made := GradientTexture2D.new()
	made.gradient = fade
	made.fill = GradientTexture2D.FILL_RADIAL
	made.fill_from = Vector2(0.5, 0.5)
	made.fill_to = Vector2(0.5, 0.0)
	made.width = 64
	made.height = 64
	return made


## A plump five-point star, bevelled: each tip one bright and one deeper side, a darker edge, a light middle (white,
## for the particles' own colour). Drawn once.
static func _bold_star() -> ImageTexture:
	var size: int = 48
	var image := Image.create(size, size, true, Image.FORMAT_RGBA8)
	var valley := Vector2.from_angle(PI / 5.0) * 0.50
	for y: int in size:
		for x: int in size:
			var p := Vector2(x + 0.5 - size / 2.0, y + 0.5 - size / 2.0) / (size / 2.0)
			# The edge between a tip (0.94 out) and the valley beside it, seen along this point's own angle.
			var side: float = fposmod((p.angle() + PI / 2.0) / (TAU / 5.0) + 0.5, 1.0) - 0.5
			var turn: float = absf(side) * TAU / 5.0
			var edge: float = 0.94 * valley.y / (valley.y * cos(turn) + (0.94 - valley.x) * sin(turn))
			var inside: float = edge - p.length()
			var tone: float = lerpf(0.80, 1.0, smoothstep(-0.02, 0.02, -side))
			tone = lerpf(tone, 1.0, 1.0 - smoothstep(0.05, 0.30, p.length()))
			tone = lerpf(0.55, tone, smoothstep(0.05, 0.12, inside))
			image.set_pixel(x, y, Color(tone, tone, tone, clampf(inside * size / 4.0 + 0.5, 0.0, 1.0)))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
