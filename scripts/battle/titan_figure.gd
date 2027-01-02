class_name TitanFigure
extends Node3D
## A titan standing in the world or in a fight: its 3D model when it has one (TitanModel, in the
## toon look), else its flat card cut-out as a stand-in until the model is made.

const WALK: String = "walk"
## The bones that carry a foot (titan_kit's names): how far they travel in the walk is the stride.
const FEET: Array[String] = ["foot.", "frontpaw.", "hindpaw."]
## Samples through the walk when its stride is measured.
const PACE_SAMPLES: int = 24
## A flat stand-in's steps while it walks: how high it bobs (m) and how many steps a second.
const STEP_BOB: float = 0.07
const STEPS: float = 3.0
## The patch under the feet: how much wider than the body, a flat stand-in's and the smallest width (shares of the
## height), and how high it lies over the ground (m): under the soles. At 5 cm it lies over a titan's toes and dyes them purple.
const CONTACT_SHADER: String = "res://assets/titans/look/look_contact.gdshader"
const CONTACT_WIDER: float = 1.8
const CONTACT_PICTURE: float = 0.7
const CONTACT_LEAST: float = 0.5
const CONTACT_LIFT: float = 0.012
## The widest patch (m), whatever the tail and wings reach: about a fight's pad.
const CONTACT_MOST: float = 2.6
## Over the ground by this much (m), a leaping body has no patch left under it.
const CONTACT_GONE: float = 1.2
const CONTACT_STRENGTH: float = 0.6
## A fighter's patch knows its feet (assets/battle/arena/fight_contact.gdshader): each foot's own patch reaches this
## far (a share of the height), and is gone once the foot is FOOT_GONE (a share of the height) over its standing place.
const FIGHTER_CONTACT_SHADER: String = "res://assets/battle/arena/fight_contact.gdshader"
const FOOT_REACH: float = 0.115
const FOOT_GONE: float = 0.12
const MOST_FEET: int = 4
## The fighters (stand_on_ground(true)), so each can find the one it faces.
const FIGHTERS: StringName = &"fight_figures"
## A fighter's breath at rest and worn out: how much taller it makes it (a share) and how long one takes (s).
const BREATH: Vector2 = Vector2(0.015, 0.04)
const BREATH_TIME: Vector2 = Vector2(3.1, 1.5)
## Bracing for the other's attack: how long (s), how low it crouches (a share) and how far it slides back (m).
const BRACE_TIME: float = 0.9
const BRACE_LOW: float = 0.15
const BRACE_BACK: float = 0.16
## Shaking it off after a hit: how long (s) and how far the head goes (radians).
const SHAKE_TIME: float = 0.8
const SHAKE_FAR: float = 0.5
## The little things it does while it waits: seconds between them (from, to) and how long each takes (s).
const FIDGET_EVERY: Vector2 = Vector2(4.0, 8.5)
const FIDGETS: Dictionary[String, float] = {"glance": 1.7, "round": 2.4, "sniff": 1.5, "tilt": 1.5, "hop": 0.75}
const HOP_HIGH: float = 0.17
const HOP_LOW: float = 0.1
## How far a worn-out head hangs (radians), and how far its body sags (a share) and leans on its front feet (radians).
const DROOP: float = 0.55
const SAG: float = 0.07
const SAG_LEAN: float = 0.075
const SAG_FOLD: float = 0.5
const TAIL_DROOP: float = 0.8
## How it holds itself (_bearing), each at its place: how low (a share), how far back and up (m), leaning, twisting and
## rolling (radians), its legs folded and drawn up (shares), its tail down and to a side (radians).
enum { LOW, BACK, UP, LEAN, TWIST, ROLL, FOLD, TUCK, TAIL_DOWN, TAIL_SIDE, BEARING }
## What a move cuts short eases out in this long (s).
const CUT_TIME: float = 0.16
## While it waits it stands a little open to the camera (radians at most), so its face shows; how fast it turns (a share a
## second). The camera stands towards the stage's +z.
const OPEN: float = 0.55
## Titans whose two halves are not alike stand more open, so both are seen.
const TWO_SIDED: Dictionary[String, float] = {"sizzlet": 1.2}
const OPEN_FOLLOW: float = 3.0
## A fighter's patch lies this far over its spot (m), under its soles, as a wild one's does (CONTACT_LIFT).
const FIGHTER_LIFT: float = 0.012
## A model that reaches under its own ground is set on it, by this much at most (m): one that hangs lower hovers when it moves.
const MOST_RAISE: float = 0.03
## These sit on the ground with a round underside: so much deeper (m), or they seem to float on its lowest point.
const SETTLES: Dictionary[String, float] = {"tsunamaw": 0.05}
## Titans whose arms or tail reach so far that, standing on our side, they would be cut off at the edge of an iPad's screen:
## [their share of the height their stage gives them, how far (m) the fight's own view moves aside for them there].
const FAR_REACHING: Dictionary[String, Array] = {"abyssa": [0.9, 0.45], "tsunamaw": [1.0, 0.45], "thornbeast": [1.0, 0.15],
	"hailjaw": [0.95, 0.45], "snolder": [1.0, 0.15], "fossiblaze": [0.92, 0.45], "cometooth": [0.92, 0.45], "galaxodon": [0.94, 0.45], "gillagrin": [0.92, 0.45],
	"galeshark": [0.9, 0.2]}
## How fast a waiting fighter's feet tell how high they stand (a share a second).
const REST_FOLLOW: float = 1.5

var height: float = 1.5
## How much its body gives (TitanBounce.of).
var bounce: float = TitanBounce.PLAIN
## How far it is crouched for a spring (0 to 1; below 0: stretched, its legs drawn up, in the air), how far a landing
## presses it down (TitanBounce.landing), and how high it springs (m): FightFx's to set, all 0 as it stands.
var press: float = 0.0
var landed: float = 0.0
var sprung: float = 0.0
## How far its knees fold in a crouch (_knees; -1: not known yet).
var _fold_most: float = -1.0
var model: TitanModel
var picture: Sprite3D
## True between walk(true) and walk(false).
var walking: bool = false
## The soft dark patch under the feet (stand_on_ground), and how much ground the body covers (m, across and along).
var contact: MeshInstance3D
var _spread := Vector2.ZERO
## How high over the ground the patch was last set for (m; -1: not yet).
var _patch_up: float = -1.0
## The ground's height under the figure (world y), once known: the patch stays down there when the body leaps, and
## fades as it rises. NAN: the figure stands on its ground.
var ground_y: float = NAN:
	set(value):
		ground_y = value
		_settle_contact()
## A fighter's own copies of the toon materials, which take no cast shadow (LookToon shares one per model material
## with the same titan walking in the wild).
static var _fighter_looks: Dictionary[ShaderMaterial, ShaderMaterial] = {}
## A toon look -> its copy in full light (in_full_light).
static var _lit_looks: Dictionary[ShaderMaterial, ShaderMaterial] = {}
var _step_clock: float = 0.0
## The flat stand-in's resting height: its middle (upright, turning only round its up), or its feet
## after face_camera().
var _rest_y: float = 0.0
## Each model's stride pace at its own size (m/s at play speed 1), measured once per titan.
static var _paces: Dictionary[String, float] = {}
## The drawn titan inside the model: a fighter's breath, crouch and hop move this, the fight's own effects the model and the
## figure round it (growing out of a flash, steps, leaps). As it stood at first, and a metre of the fight in its own units.
var body: Node3D
var _body_rest: Transform3D
var _metre: float = 1.0
var _open: float = 0.0
var _most_open: float = OPEN
## How high its hop has it now (the model's own units), and the model as it stands at its full size.
var _up: float = 0.0
var _full_size: Transform3D
## Where it stands and which way, for its feet's patches: its turn to the camera and its step back.
var _stance := Transform3D.IDENTITY
## How it held itself last (_bearing), and what is left of what was cut short.
var _held: PackedFloat32Array = []
var _easing: PackedFloat32Array = []
var _ease_left: float = 0.0
var _cut: bool = false
## Its legs and tail (_liven): null without either.
var legs: TitanLegs
## A fighter's head (_liven): null for any other figure, and for a titan without a head to turn.
var gaze: TitanGaze
## How worn out it is (0 fresh to 1): it breathes harder and hangs its head.
var weary: float = 0.0:
	set(value):
		weary = clampf(value, 0.0, 1.0)
## The little thing it does now (FIDGETS; empty: none).
var fidget: String = ""
var _fighter: bool = false
var _skeleton: Skeleton3D
var _feet: Array[int] = []
var _lift: float = CONTACT_LIFT
var _feet_rest: PackedFloat32Array = []
var _life_clock: float = 0.0
var _life_rng := RandomNumberGenerator.new()
var _next_fidget: float = 0.0
var _fidget_t: float = 0.0
var _brace_t: float = -1.0
var _shake_t: float = -1.0
## The move it played last frame, to know when a hit is over.
var _was_move: String = ""


## `from_behind` uses the card's back view for the flat stand-in.
static func make(species: GameTitans.Titan, tall: float, from_behind: bool = false) -> TitanFigure:
	var figure := TitanFigure.new()
	figure.name = "Titan"
	figure.height = tall
	figure.bounce = TitanBounce.of(species.id, species.stage)
	figure._most_open = TWO_SIDED.get(species.id, OPEN)
	if TitanModel.has_model(species.id):
		figure._add_model(species.id, species.dark)
		if species.dark:
			figure.add_child(DustCloud.make(tall, figure._spread))
	else:
		figure._add_picture(species.cutout_back if from_behind and not species.cutout_back.is_empty() else species.cutout)
		if species.dark and figure.picture != null:
			figure.picture.modulate = NightDust.PICTURE[2]
	return figure


func _add_model(id: String, dark: bool = false) -> void:
	model = TitanModel.new()
	add_child(model)
	if model.load_titan(id) != OK:
		return
	LookToon.apply(model)
	if dark:
		NightDust.put_on(model)
	var box := AABB()
	var first: bool = true
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = found as MeshInstance3D
		# The model is not in the tree yet: add up its transforms by hand.
		var to_model := Transform3D.IDENTITY
		var at: Node = mesh
		while at != model and at is Node3D:
			to_model = (at as Node3D).transform * to_model
			at = at.get_parent()
		var part: AABB = to_model * mesh.get_aabb()
		box = part if first else box.merge(part)
		first = false
		mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not first and box.size.y > 0.0:
		model.scale = Vector3.ONE * (height / box.size.y)
		_spread = Vector2(box.size.x, box.size.z) * model.scale.x
		# On its soles: a model that reaches a little under its own ground would stand in the stone up to its toes.
		model.position.y = clampf(-box.position.y * model.scale.y, 0.0, MOST_RAISE)


## How far its body reaches from its middle as it stands (m): to its sides or to its front and back, whichever is more.
func reach() -> float:
	return maxf(_spread.x, _spread.y) * 0.5 if _spread != Vector2.ZERO else height * CONTACT_PICTURE * 0.5


## True for a long body (four legs and a tail): seen from the front it hides its other half.
func is_long() -> bool:
	return _spread.y > _spread.x * 1.15


func _add_picture(path: String) -> void:
	if not ResourceLoader.exists(path):
		return
	picture = Sprite3D.new()
	picture.texture = load(path) as Texture2D
	picture.pixel_size = height / float(maxi(1, picture.texture.get_height()))
	_rest_y = height / 2.0
	picture.position.y = _rest_y
	picture.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
	picture.alpha_cut = SpriteBase3D.ALPHA_CUT_DISCARD
	picture.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	add_child(picture)


## Plants the figure on the ground: a soft dark patch under its feet, and with `casts` the sun's own shadow of the 3D
## model too (its triangles drawn once more for each shadow split: for the two in a fight, not for the wild ones); it
## then takes no cast shadow itself, or its own would show saw-toothed on it.
func stand_on_ground(casts: bool) -> void:
	if contact == null:
		contact = MeshInstance3D.new()
		contact.name = "Contact"
		var quad := QuadMesh.new()
		quad.orientation = PlaneMesh.FACE_Y
		var spread: Vector2 = _spread if _spread != Vector2.ZERO else Vector2.ONE * height * CONTACT_PICTURE
		quad.size = (spread.max(Vector2.ONE * height * CONTACT_LEAST) * CONTACT_WIDER).min(Vector2.ONE * CONTACT_MOST)
		# A middle of its own: the shader draws the rim over rises in the ground (look_contact.gdshader).
		quad.subdivide_width = 1
		quad.subdivide_depth = 1
		contact.mesh = quad
		var soft := ShaderMaterial.new()
		soft.shader = load(FIGHTER_CONTACT_SHADER if casts else CONTACT_SHADER) as Shader
		if casts:
			soft.set_shader_parameter(&"size", quad.size)
		contact.material_override = soft
		contact.position.y = _lift
		contact.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(contact)
	if model != null:
		for found: Node in model.find_children("*", "MeshInstance3D", true, false):
			var mesh := found as MeshInstance3D
			mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if casts else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			for s: int in mesh.get_surface_override_material_count():
				var toon: ShaderMaterial = mesh.get_surface_override_material(s) as ShaderMaterial
				if casts and toon != null and not _fighter_looks.values().has(toon):
					mesh.set_surface_override_material(s, _fighter_look(toon))
	if casts:
		_liven()
	set_notify_transform(true)


## A fighter lives while it waits: it breathes, watches the other one, does little things of its own now and then,
## braces when the other attacks and shakes itself after a hit. All of it on `body` and the head
## (TitanGaze), so what the fight does with the figure and the model (steps, leaps, falls, growing out of a flash) goes on over it.
func _liven() -> void:
	if _fighter or model == null or model.animation_player() == null:
		return
	for child: Node in model.get_children():
		if child is Node3D and body == null:
			body = child
	if body == null:
		return
	_fighter = true
	_easing.resize(BEARING)
	_body_rest = body.transform
	_metre = 1.0 / model.scale.y
	_full_size = model.transform
	# TitanModel sets the drawn titan's height after every step of its moves (_keep_on_ground): a hop goes on top of
	# that, here and nowhere else.
	model.animation_player().mixer_applied.connect(func() -> void: body.position.y += _up - float(SETTLES.get(model.titan_id, 0.0)) * _metre)
	add_to_group(FIGHTERS)
	# Two of a kind on one stage do not do the same things at the same time.
	_life_rng.seed = hash(model.titan_id) + (get_tree().get_node_count_in_group(FIGHTERS) if is_inside_tree() else get_instance_id())
	_life_clock = _life_rng.randf() * BREATH_TIME.x
	_next_fidget = _life_rng.randf_range(FIDGET_EVERY.x, FIDGET_EVERY.y)
	# Two of a kind do not sway as one.
	var player: AnimationPlayer = model.animation_player()
	if player.current_animation == TitanModel.IDLE:
		player.seek(_life_rng.randf() * player.current_animation_length, true)
	var skeletons: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return
	_skeleton = skeletons.front() as Skeleton3D
	for bone: int in _skeleton.get_bone_count():
		for start: String in FEET:
			if _skeleton.get_bone_name(bone).begins_with(start) and _feet.size() < MOST_FEET:
				_feet.append(bone)
	legs = TitanLegs.new()
	legs.name = "Legs"
	legs.body = body
	if legs.find_bones(_skeleton):
		_skeleton.add_child(legs)
	else:
		legs.free()
		legs = null
	gaze = TitanGaze.new()
	gaze.name = "Gaze"
	_skeleton.add_child(gaze)
	if not _feet.is_empty() and contact != null:
		# Under its soles: over them it would cut the feet off at the toes.
		_lift = FIGHTER_LIFT
		contact.position.y = _lift


## The other fighter on the same stage (null: none, or it is gone from sight).
func rival() -> TitanFigure:
	if not is_inside_tree():
		return null
	for node: Node in get_tree().get_nodes_in_group(FIGHTERS):
		var other := node as TitanFigure
		if other != self and other != null and other.get_parent() == get_parent() and other.visible and not other.is_queued_for_deletion():
			return other
	return null


## Whether it lives while it waits (_liven): then `press`, `landed` and `sprung` move it.
func lives() -> bool:
	return _fighter


## Presses the whole of a figure that does not (a wild one, one in a scene) flat round its feet by `k` (1: a crouch all the
## way down, below 0: tall), as much as its body gives. The patch under it stays as it is.
func squash(k: float) -> void:
	var part: Node3D = model if model != null else picture
	if part == null:
		return
	if not part.has_meta(&"stands"):
		part.set_meta(&"stands", part.transform)
	var stands: Transform3D = part.get_meta(&"stands")
	part.transform = Transform3D(Basis.from_scale(TitanBounce.size(k * TitanBounce.PRESS * bounce)), Vector3.ZERO) * stands


## Ducks and slides back a little: the other one attacks.
func brace() -> void:
	if _fighter:
		_brace_t = 0.0
		_cut = _cut or not fidget.is_empty()
		fidget = ""


## Starts the little thing `what` (FIDGETS) now.
func start_fidget(what: String) -> void:
	if _fighter and FIDGETS.has(what):
		fidget = what
		_fidget_t = 0.0


func _live(delta: float) -> void:
	_life_clock += delta
	var player: AnimationPlayer = model.animation_player()
	if player == null:
		return
	var move: String = player.current_animation
	var waiting: bool = move == TitanModel.IDLE
	if _was_move == "hit" and waiting:
		_shake_t = 0.0
	# What it did is over from one frame to the next: it eases out of it.
	var cut: bool = _cut or (_was_move == TitanModel.IDLE) != waiting
	_cut = false
	_was_move = move
	if _brace_t >= 0.0:
		_brace_t += delta
		if _brace_t >= BRACE_TIME:
			_brace_t = -1.0
	if _shake_t >= 0.0:
		_shake_t += delta
		if _shake_t >= SHAKE_TIME:
			_shake_t = -1.0
	if (not waiting or _brace_t >= 0.0) and not fidget.is_empty():
		fidget = ""
		cut = true
	_run_fidget(delta, waiting)
	var now: PackedFloat32Array = _bearing(waiting)
	if cut and _held.size() == now.size():
		for i: int in now.size():
			_easing[i] = _held[i] - now[i]
		_ease_left = 1.0
	_ease_left = maxf(_ease_left - delta / CUT_TIME, 0.0)
	for i: int in now.size():
		now[i] += _easing[i] * _ease_left * _ease_left
	_held = now
	# Open to the camera while it waits: the more its back is to it, the more.
	var side: Vector3 = basis.inverse() * Vector3.BACK
	var away: float = atan2(side.x, side.z)
	var open: float = signf(away) * _most_open * smoothstep(PI * 0.2, PI * 0.72, absf(away)) if waiting else 0.0
	_open = lerpf(_open, open, 1.0 - exp(-OPEN_FOLLOW * delta))
	# The breath: from the feet up, so they stay where they are.
	var breath: float = sin(_life_clock * TAU / lerpf(BREATH_TIME.x, BREATH_TIME.y, weary)) * lerpf(BREATH.x, BREATH.y, weary)
	var tall: float = 1.0 + breath - now[LOW]
	var wide: float = 1.0 - (tall - 1.0) * 0.5
	var turn: Basis = Basis(Vector3.UP, _open + now[TWIST]) * Basis(Vector3.RIGHT, now[LEAN]) * Basis(Vector3.BACK, now[ROLL])
	body.transform = Transform3D(turn * Basis.from_scale(Vector3(wide, tall, wide)), Vector3(0.0, 0.0, -now[BACK]) * _metre) * _body_rest
	_up = maxf(now[UP], 0.0) * _metre
	_stance = Transform3D(Basis(Vector3.UP, _open + now[TWIST]), Vector3(0.0, 0.0, -now[BACK]) * _metre)
	if legs != null:
		legs.fold = maxf(now[FOLD], 0.0)
		legs.tuck = maxf(now[TUCK], 0.0)
		legs.tail_down = now[TAIL_DOWN]
		legs.tail_side = now[TAIL_SIDE]
		legs.sits = smoothstep(0.0, 0.35, maxf(press + landed, now[BACK] / BRACE_BACK)) if is_inside_tree() else 0.0
		legs.floor_y = global_position.y - TitanBounce.IN_GRASS if legs.sits > 0.0 else 0.0
	_look_about(waiting)
	_feet_on_ground(_up / _metre, delta if waiting else 0.0)


## How it holds itself this moment, one number for each of LOW to TAIL_SIDE: what it does (braces, shakes, a little thing)
## over how worn out it is.
func _bearing(waiting: bool) -> PackedFloat32Array:
	var now := PackedFloat32Array()
	now.resize(BEARING)
	# With legs to fold it sinks between them; without, all of it squashes.
	var gives: float = 0.65 if legs != null and legs.has_legs() else 0.85
	var squash: float = gives * clampf(bounce, 0.35, 1.15)
	if waiting:
		now[LOW] = SAG * weary * squash
		now[LEAN] = SAG_LEAN * weary
		now[FOLD] = SAG_FOLD * weary
		now[TAIL_DOWN] = TAIL_DROOP * weary
	if _brace_t >= 0.0:
		var u: float = _brace_t / BRACE_TIME
		# Down fast, held, then up a touch too high and settled.
		var duck: float = smoothstep(0.0, 0.18, u) * (1.0 - smoothstep(0.55, 0.85, u)) - 0.3 * sin(clampf((u - 0.8) / 0.2, 0.0, 1.0) * PI)
		now[LOW] = duck * BRACE_LOW * squash
		now[BACK] = duck * BRACE_BACK
		now[LEAN] = -duck * 0.06
		# No lower than its tail and jaw allow.
		var may: float = _knees() / TitanBounce.KNEES
		now[FOLD] = maxf(now[FOLD], duck * 0.8 * may)
		now[TAIL_DOWN] = duck * 0.35 * may
	var ease: float = _fidget_ease()
	var u2: float = _fidget_t / FIDGETS[fidget] if not fidget.is_empty() else 0.0
	match fidget:
		"hop":
			var air: float = sin(clampf((u2 - 0.2) / 0.52, 0.0, 1.0) * PI)
			var crouch: float = sin(clampf(u2 / 0.25, 0.0, 1.0) * PI) + sin(clampf((u2 - 0.72) / 0.28, 0.0, 1.0) * PI)
			# Down, up long and thin with every foot off the ground and drawn up, down again.
			now[LOW] += HOP_LOW * crouch * squash - 0.05 * air
			now[UP] = air * HOP_HIGH * height / 1.75
			now[FOLD] += crouch * 0.65
			now[TUCK] = air * 0.8
			now[TAIL_DOWN] -= air * 0.4
		"sniff":
			now[LEAN] += ease * 0.07
			now[LOW] += ease * 0.02
			now[FOLD] += ease * 0.3
		"tilt":
			now[ROLL] = ease * 0.05
			now[TAIL_SIDE] = ease * 0.3
		"glance":
			# Glad to see its tamer.
			now[TAIL_SIDE] = ease * 0.45 * sin(_fidget_t * 17.0)
	if _shake_t >= 0.0:
		var s: float = _shake_t / SHAKE_TIME
		var wild: float = (1.0 - s) * smoothstep(0.0, 0.08, s)
		now[TWIST] = sin(s * TAU * 3.0 - 0.6) * 0.2 * wild
		now[ROLL] = sin(s * TAU * 3.0 + 0.9) * 0.12 * wild
		now[LOW] += 0.03 * wild
		now[FOLD] += 0.45 * wild
		now[TAIL_SIDE] = -sin(s * TAU * 3.0) * 0.6 * wild
	var down: float = press + landed
	# Springing up again after a landing it stretches less than it was pressed.
	now[LOW] += (press + (landed if landed > 0.0 else landed * 0.6)) * TitanBounce.PRESS * bounce * gives
	now[FOLD] = maxf(now[FOLD], down * _knees())
	now[TUCK] = maxf(now[TUCK], -press * 0.6)
	# Its tail goes up as it goes down, and drags behind it in the air.
	now[TAIL_DOWN] -= maxf(down, 0.0) * 0.35
	now[UP] += sprung
	return now


## How far its knees may fold in a crouch: TitanBounce.KNEES, or less for one whose belly, jaw or tail would go into the ground first.
func _knees() -> float:
	if _fold_most >= 0.0:
		return _fold_most
	_fold_most = TitanBounce.KNEES
	if legs == null or not legs.has_legs():
		return _fold_most
	var room: float = _hangs_over() + TitanBounce.IN_GRASS
	while _fold_most > 0.0 and legs.sinks(_fold_most) * model.scale.y > room:
		_fold_most -= 0.05
	_fold_most = maxf(_fold_most, 0.0)
	return _fold_most


## How high (m) the lowest part of it that is no leg hangs over the ground as it stands.
func _hangs_over() -> float:
	var in_leg: Dictionary[int, bool] = {}
	var in_shin: Dictionary[int, bool] = {}
	var skin: Dictionary = TitanMoves._outline(model, _skeleton)
	for bone: int in _skeleton.get_bone_count():  # a bone comes after the one it hangs on
		var on: int = _skeleton.get_bone_parent(bone)
		in_leg[bone] = in_leg.get(on, false) or legs.starts_leg(bone)
		in_shin[bone] = in_shin.get(on, false) or legs.starts_leg(bone, true)
		if skin.has(bone) and not in_shin[bone]:
			legs.belly[bone] = skin[bone]
	var to_model: Transform3D = model.global_transform.affine_inverse() * _skeleton.global_transform
	var low: float = INF
	for bone: int in skin:
		if not in_leg[bone]:
			for point: Vector3 in (to_model * _skeleton.get_bone_global_rest(bone)) * (skin[bone] as PackedVector3Array):
				low = minf(low, point.y)
	return low * model.scale.y if low < INF else 0.0


## How far into the little thing it does it is: 0 as it starts and ends, 1 in the middle.
func _fidget_ease() -> float:
	if fidget.is_empty():
		return 0.0
	var u: float = _fidget_t / FIDGETS[fidget]
	return smoothstep(0.0, 0.25, u) * (1.0 - smoothstep(0.75, 1.0, u))


## Counts down to the next little thing and picks it.
func _run_fidget(delta: float, waiting: bool) -> void:
	if not fidget.is_empty():
		_fidget_t += delta
		if _fidget_t >= FIDGETS[fidget]:
			fidget = ""
		return
	if not waiting or walking:
		return
	_next_fidget -= delta
	if _next_fidget > 0.0:
		return
	_next_fidget = _life_rng.randf_range(FIDGET_EVERY.x, FIDGET_EVERY.y)
	var can: Array[String] = ["hop"]
	if gaze != null:
		can = ["glance", "round", "sniff", "tilt", "hop"]
	if weary > 0.6:
		can.erase("hop")
	if not can.is_empty():
		start_fidget(can[_life_rng.randi() % can.size()])


## Where the head goes: the other titan, or the little thing it does.
func _look_about(waiting: bool) -> void:
	if gaze == null:
		return
	if gaze._head < 0 and not gaze.find_bones():
		gaze.queue_free()
		gaze = null
		return
	var u: float = _fidget_t / FIDGETS[fidget] if not fidget.is_empty() else 0.0
	var ease: float = _fidget_ease()
	var other: TitanFigure = rival()
	# At the other one, a little past it on the camera's side, so its own face shows.
	gaze.target = other.global_position + Vector3(0.0, other.height * 0.72, 0.8) if other != null else Vector3.INF
	gaze.nod = DROOP * weary * (1.0 if waiting else 0.0)
	gaze.tilt = 0.0
	match fidget:
		"glance":
			# At its tamer, whose eyes the player looks through.
			var eye: Camera3D = get_viewport().get_camera_3d()
			if eye != null and u < 0.8:
				gaze.target = eye.global_position
		"round":
			gaze.target = global_position + global_basis.orthonormalized() * Vector3(sin(u * TAU) * 3.0, height * 0.8, 3.0)
		"sniff":
			gaze.nod += ease * 0.6 + ease * 0.13 * sin(u * 40.0)
		"tilt":
			gaze.tilt = ease * 0.45
	gaze.nod = minf(gaze.nod, TitanGaze.ALL_HEAD.get(model.titan_id, INF))
	gaze.tilt = minf(gaze.tilt, TitanGaze.ALL_HEAD.get(model.titan_id, INF))
	gaze.share = 1.0 if waiting else 0.0
	gaze.open = _open
	gaze.shake = 0.0
	if _shake_t >= 0.0:
		var s: float = _shake_t / SHAKE_TIME
		gaze.shake = sin(s * TAU * 3.0) * SHAKE_FAR * (1.0 - s) * smoothstep(0.0, 0.1, s)


## Tells the patch where the feet are, as the titan stands at its full size (it grows out of a flash: measured then, its
## feet would stand at no height at all, and in the air ever after). `settle`: seconds of waiting, in which it learns how
## high its feet stand.
func _feet_on_ground(up: float, settle: float) -> void:
	if contact == null or _feet.is_empty() or not is_inside_tree():
		return
	# From the drawn titan's own frame, without its breath and hop.
	var to_body: Transform3D = body.global_transform.affine_inverse() * _skeleton.global_transform
	var stands: Transform3D = _full_size * _stance * _body_rest
	var spots := PackedVector4Array()
	for i: int in _feet.size():
		var at: Vector3 = stands * (to_body * _skeleton.get_bone_global_pose(_feet[i]).origin)
		if _feet_rest.size() <= i:
			_feet_rest.append(at.y)
		elif settle > 0.0:
			_feet_rest[i] = minf(lerpf(_feet_rest[i], at.y, 1.0 - exp(-REST_FOLLOW * settle)), at.y)
		var lift: float = maxf(at.y - _feet_rest[i] + up, 0.0) / height
		spots.append(Vector4(at.x, at.z, height * FOOT_REACH, clampf(1.0 - lift / FOOT_GONE, 0.0, 1.0)))
	while spots.size() < MOST_FEET:
		spots.append(Vector4.ZERO)
	(contact.material_override as ShaderMaterial).set_shader_parameter(&"feet", spots)
	# In a hop the patch under the whole body draws in with it, and it grows and shrinks as the titan does (FightFx.grow).
	contact.scale = Vector3.ONE * maxf(model.scale.x / _full_size.basis.x.length(), 0.001) * (1.0 - 0.35 * clampf(up / (HOP_HIGH * height / 1.75), 0.0, 1.0))


static func _fighter_look(toon: ShaderMaterial) -> ShaderMaterial:
	if not _fighter_looks.has(toon):
		var own := toon.duplicate() as ShaderMaterial
		own.set_shader_parameter(&"cast_share", 0.0)
		# The story's hour (DayCycle writes it on the shared material) stays out: a fight has its own light.
		own.set_shader_parameter(&"shade_light", Vector3.ONE)
		own.set_shader_parameter(&"back_light", Vector3.ZERO)
		_fighter_looks[toon] = own
	return _fighter_looks[toon]


## Gives a toon-shaded model looks in full light, whatever the hour out in the town: DayCycle writes that on the looks all of the
## same model share. One copy each, kept, for every model that asks.
static func in_full_light(of: Node) -> void:
	for found: Node in of.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		for i: int in mesh.get_surface_override_material_count():
			mesh.set_surface_override_material(i, full_light_look(mesh.get_surface_override_material(i)))


## One look's copy in full light (itself when it has no such light, or is such a copy).
static func full_light_look(of: Material) -> Material:
	var look := of as ShaderMaterial
	if look == null or look.shader == null or not look.shader.resource_path in DayCycle.BACK_SHADERS or _lit_looks.values().has(look):
		return of
	if not _lit_looks.has(look):
		var own := look.duplicate() as ShaderMaterial
		own.set_shader_parameter(&"shade_light", Vector3.ONE)
		own.set_shader_parameter(&"back_light", Vector3.ZERO)
		_lit_looks[look] = own
	return _lit_looks[look]


## Lights a fighter for a night fight: its own copies of its looks, their shade and the light from behind it `shade` and
## `back` (DayCycle's shade_light and back_light), and their colours `share` of a day's.
func night_light(shade: Vector3, back: Vector3, share: Color) -> void:
	if model != null:
		light_at_night(model, shade, back, share)


## The same for any toon-shaded model in the fight (the kid's too).
static func light_at_night(of: Node, shade: Vector3, back: Vector3, share: Color) -> void:
	for found: Node in of.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		for i: int in mesh.get_surface_override_material_count():
			var look := mesh.get_surface_override_material(i) as ShaderMaterial
			if look == null or look.shader == null or not look.shader.resource_path in DayCycle.BACK_SHADERS:
				continue
			var own := look.duplicate() as ShaderMaterial
			own.set_shader_parameter(&"shade_light", shade)
			own.set_shader_parameter(&"back_light", back)
			var paint: Variant = own.get_shader_parameter(&"albedo_colour")
			own.set_shader_parameter(&"albedo_colour", (paint as Color if paint is Color else Color.WHITE) * share)
			mesh.set_surface_override_material(i, own)


func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSFORM_CHANGED:
		_settle_contact()


## Keeps the patch on the ground under a body in the air, fainter the higher it is.
func _settle_contact() -> void:
	if contact == null or not is_inside_tree():
		return
	var up: float = maxf(global_position.y - ground_y, 0.0) if not is_nan(ground_y) else 0.0
	if is_equal_approx(up, _patch_up):
		return
	_patch_up = up
	contact.position = Vector3(0.0, _lift, 0.0)
	if up > 0.0 and absf(global_basis.determinant()) > 0.0001:
		contact.position += global_basis.inverse() * Vector3(0.0, -up, 0.0)
	contact.visible = up < CONTACT_GONE
	(contact.material_override as ShaderMaterial).set_shader_parameter(&"strength", CONTACT_STRENGTH * (1.0 - clampf(up / CONTACT_GONE, 0.0, 1.0)))


## Plays a move on the model; the flat stand-in gives a little hop instead. A fighter's attack makes the other one brace.
func act(move: String) -> void:
	if _fighter and move == "attack":
		var other: TitanFigure = rival()
		if other != null:
			other.brace()
	if model != null and model.play_once(move):
		return
	if picture != null and is_inside_tree():
		var tween: Tween = create_tween()
		tween.tween_property(picture, "position:y", _rest_y + 0.25, 0.12)
		tween.tween_property(picture, "position:y", _rest_y, 0.18)


## Turns a flat stand-in to face the camera fully, pivoting on its feet: from the game's high camera
## an upright card below it is seen nearly edge on and shrinks to a line on the ground.
func face_camera() -> void:
	if picture == null:
		return
	picture.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	picture.offset = Vector2(0.0, picture.texture.get_height() / 2.0)
	_rest_y = 0.0
	picture.position.y = _rest_y


## How fast (m/s) the walk's standing feet move back at play speed 1, at this figure's size: the
## speed it must move at for its feet not to slide. 0 without a model, a walk or feet. Walks loop
## on the spot (docs/art-style.md), so a foot travels its whole stride back in half a loop.
func walk_pace() -> float:
	var player: AnimationPlayer = model.animation_player() if model != null else null
	if player == null or not player.has_animation(WALK) or not is_inside_tree():
		return 0.0
	if not _paces.has(model.titan_id):
		_paces[model.titan_id] = _measure_pace(player)
	return _paces[model.titan_id] * model.scale.x


## The stride pace at the model's own size: the walk is stepped through, then the move that was
## playing is put back where it was, in the same frame (nothing is drawn in between).
func _measure_pace(player: AnimationPlayer) -> float:
	var skeletons: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return 0.0
	var skeleton: Skeleton3D = skeletons.front() as Skeleton3D
	# Into the model's own frame (front +z), whatever nodes the skeleton sits under.
	var to_model: Transform3D = model.global_transform.affine_inverse() * skeleton.global_transform
	var feet: Array[int] = []
	for bone: int in skeleton.get_bone_count():
		for start: String in FEET:
			if skeleton.get_bone_name(bone).begins_with(start):
				feet.append(bone)
	if feet.is_empty():
		return 0.0
	var was: StringName = player.current_animation
	var was_at: float = player.current_animation_position if not was.is_empty() else 0.0
	var walk: Animation = player.get_animation(WALK)
	var low: Array[float] = []
	var high: Array[float] = []
	for bone: int in feet:
		low.append(INF)
		high.append(-INF)
	player.play(WALK)
	for i: int in PACE_SAMPLES:
		player.seek(walk.length * i / PACE_SAMPLES, true)
		skeleton.force_update_all_bone_transforms()
		for f: int in feet.size():
			var z: float = (to_model * skeleton.get_bone_global_pose(feet[f]).origin).z
			low[f] = minf(low[f], z)
			high[f] = maxf(high[f], z)
	if was.is_empty():
		player.stop()
	else:
		player.play(was)
		player.seek(was_at, true)
	var stride: float = 0.0
	for f: int in feet.size():
		stride = maxf(stride, high[f] - low[f])
	return 2.0 * stride / walk.length


## Starts or stops walking: the model's walk (played at `rate`, so its feet keep pace with the
## ground) blends in, and idle back; a flat stand-in bobs a step at a time.
func walk(on: bool, rate: float = 1.0) -> void:
	if model != null and model.animation_player() != null:
		var player: AnimationPlayer = model.animation_player()
		player.speed_scale = rate if on else 1.0
		var move: String = WALK if on and player.has_animation(WALK) else TitanModel.IDLE
		if on != walking and player.current_animation != move:
			model.play_once(move)
	walking = on
	if not on and picture != null:
		_step_clock = 0.0
		picture.position.y = _rest_y


func _process(delta: float) -> void:
	if _fighter:
		_live(delta)
	if not walking or picture == null:
		return
	_step_clock += delta
	picture.position.y = _rest_y + absf(sin(_step_clock * STEPS * PI)) * STEP_BOB
