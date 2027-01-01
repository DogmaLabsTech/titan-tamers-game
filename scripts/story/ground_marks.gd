class_name GroundMarks
extends Node3D
## Footprints, tyre tracks and little puffs the tamer and its titan leave on soft ground. A dry print lands at
## each foot's landing on dirt and the muddy shores of the pond and the river, fainter on grass, none
## on cobbles, wood (the porch step, the bridge) or water (GroundKind says which); the bike leaves a
## tyre track on dirt. Old marks fade and their slots are reused: PRINTS prints and TRACKS pieces of track at most, all in one MultiMesh
## (one draw call, assets/story/shaders/ground_mark.gdshader). Each step on dry dirt also kicks up a
## small puff of dust (PUFFS at most, a second MultiMesh). Rain and snow take prints even on paving,
## and drops and powder take the dust's place. Marks lie on the ground as drawn (a ray down
## to the town's ground or the wild area's), tipped to its slope. The tamer's own run dust (Look/Dust)
## is separate. Prints follow the tamer's footstep signal. The soft patches under all that moves lie here too (SoftPatches).

const MARK_SHADER: String = "res://assets/story/shaders/ground_mark.gdshader"
## Ring sizes: the most prints and pieces of tyre track at once.
const PRINTS: int = 16
const TRACKS: int = 32
## Seconds a mark stays, and the last part of that over which it fades out.
const PRINT_LIFE: float = 8.0
const TRACK_LIFE: float = 5.0
const FADE: float = 2.5
## A wet mark's life in seconds. Snow multiplies the usual life.
const WET_LIFE: float = 2.0
const SNOW_LIFE: float = 1.75
## A shoe print's size (across, along) and a piece of tyre track's; a piece every TRACK_STEP metres.
const PRINT_SIZE: Vector2 = Vector2(0.13, 0.27)
const TRACK_SIZE: Vector2 = Vector2(0.07, 0.42)
const TRACK_STEP: float = 0.3
## Riding slower than this leaves no track (Tamer.RIDE_STAND_BELOW: the bike stands).
const TRACK_FROM: float = 0.15
## Where a foot lands from the tamer's middle: to the side and a little ahead.
const FOOT_SIDE: float = 0.1
const FOOT_AHEAD: float = 0.12
## Marks sit this far above the ground, so they never flicker into it.
const LIFT: float = 0.012
## How strong a print is on each ground (the shader's alpha); cobbles and wood take none.
const PRINT_STRENGTH: Dictionary[StringName, float] = {GroundKind.DIRT: 1.0, GroundKind.GRASS: 0.35}
const TRACK_STRENGTH: float = 0.85
## What the shader paints a mark as (INSTANCE_CUSTOM.r and .b).
const SHOE: float = 0.0
const PAW: float = 0.5
const TYRE: float = 1.0
const ON_DIRT: float = 0.0
const ON_GRASS: float = 0.5
const ON_MUD: float = 1.0
## Dust: puffs at once at most, per step, how long one lasts, its size and colour.
const PUFFS: int = 6
const PUFFS_PER_STEP: int = 2
const PUFF_LIFE: float = 0.55
const PUFF_SIZE: float = 0.3
const PUFF_RISE: float = 0.25
const DUST: Color = Color(0.76, 0.66, 0.52, 0.65)
const POWDER: Color = Color(0.96, 0.98, 1.0)
const DROP: Color = Color(0.74, 0.9, 1.0)
const DROP_LIFE: float = 0.28
const DROP_SIZE: float = 0.061
const SPRAY_SIZE: float = 0.047

var tamer: Tamer
var _marks: MultiMeshInstance3D
var _puffs: MultiMeshInstance3D
var _town_ground: Node
## Per mark slot: when it was made (-1: empty), how strong when new and now, its ground and where
## it lies (kept here too: a MultiMesh's data cannot be read back on every renderer).
var _born: PackedFloat32Array = []
var _strength: PackedFloat32Array = []
var _shown: PackedFloat32Array = []
var _surface: PackedFloat32Array = []
var _cover: PackedFloat32Array = []
var _spots: Array[Transform3D] = []
var _shape: PackedFloat32Array = []
var _next_print: int = 0
var _next_track: int = 0
## Per puff slot: when it was made (-1: empty), where, and which way it drifts.
var _puff_born: PackedFloat32Array = []
var _puff_at: PackedVector3Array = []
var _puff_drift: PackedVector3Array = []
var _puff_size: PackedFloat32Array = []
var _puff_cover: PackedFloat32Array = []
var _spray_front: bool = false
var _next_puff: int = 0
var _clock: float = 0.0
var _rolled: float = 0.0
var _last_wheel: Vector3
var _was_rolling: bool = false


func _ready() -> void:
	tamer = get_parent().get_node_or_null("Tamer") as Tamer
	if tamer != null:
		tamer.footstep.connect(func(foot: int, _at: Vector3) -> void: foot_landed(foot))
		tamer.touched_down.connect(_touchdown)
		_warm_up.call_deferred()
	_town_ground = get_parent().get_node_or_null("Ground")
	_marks = _make_marks()
	add_child(_marks)
	_puffs = _make_puffs()
	add_child(_puffs)
	add_child(SoftPatches.new())
	_born.resize(PRINTS + TRACKS)
	_born.fill(-1.0)
	_strength.resize(PRINTS + TRACKS)
	_shown.resize(PRINTS + TRACKS)
	_surface.resize(PRINTS + TRACKS)
	_cover.resize(PRINTS + TRACKS)
	_spots.resize(PRINTS + TRACKS)
	_shape.resize(PRINTS + TRACKS)
	_puff_born.resize(PUFFS)
	_puff_born.fill(-1.0)
	_puff_at.resize(PUFFS)
	_puff_drift.resize(PUFFS)
	_puff_size.resize(PUFFS)
	_puff_cover.resize(PUFFS)


## Asks what is underfoot once while the screen still opens: the first answer takes some 50 ms, which would freeze the first step
## of the first walk (tests/story/test_moves.gd, the start).
func _warm_up() -> void:
	GroundKind.at(tamer.global_position)


func _make_marks() -> MultiMeshInstance3D:
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_custom_data = true
	multi.mesh = flat
	multi.instance_count = PRINTS + TRACKS
	for i: int in multi.instance_count:
		multi.set_instance_transform(i, _hidden())
		multi.set_instance_custom_data(i, Color(0.0, 0.0, 0.0, 0.0))
	var node := MultiMeshInstance3D.new()
	node.name = "Marks"
	node.multimesh = multi
	var look := ShaderMaterial.new()
	look.shader = load(MARK_SHADER) as Shader
	node.material_override = look
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	return node


func _make_puffs() -> MultiMeshInstance3D:
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE
	var look := StandardMaterial3D.new()
	look.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	look.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	look.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	look.billboard_keep_scale = true
	look.vertex_color_use_as_albedo = true
	look.albedo_texture = _soft_spot()
	quad.material = look
	var multi := MultiMesh.new()
	multi.transform_format = MultiMesh.TRANSFORM_3D
	multi.use_colors = true
	multi.mesh = quad
	multi.instance_count = PUFFS
	for i: int in PUFFS:
		multi.set_instance_transform(i, _hidden())
		multi.set_instance_color(i, Color(DUST, 0.0))
	var node := MultiMeshInstance3D.new()
	node.name = "Puffs"
	node.multimesh = multi
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.visible = false
	return node


## A soft round spot (white in the middle, clear at the edge), so a puff is no square.
static func _soft_spot() -> GradientTexture2D:
	var soft := Gradient.new()
	soft.set_color(0, Color.WHITE)
	soft.set_color(1, Color(1.0, 1.0, 1.0, 0.0))
	var spot := GradientTexture2D.new()
	spot.gradient = soft
	spot.fill = GradientTexture2D.FILL_RADIAL
	spot.fill_from = Vector2(0.5, 0.5)
	spot.fill_to = Vector2(1.0, 0.5)
	spot.width = 32
	spot.height = 32
	return spot


## An empty slot: shrunk to nothing.
static func _hidden() -> Transform3D:
	return Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), Vector3.ZERO)


func _physics_process(_delta: float) -> void:
	if tamer == null:
		return
	_update_track()


## Foot `foot` (0 left, 1 right) landed. A puddle splashes even at a walk.
func foot_landed(foot: int) -> void:
	var turn := Basis(Vector3.UP, tamer.drawn_yaw(1.0))
	var side: float = -FOOT_SIDE if foot == 0 else FOOT_SIDE
	var at: Vector3 = tamer.global_position + turn * Vector3(side, 0.0, -FOOT_AHEAD)
	var size := Vector2(-PRINT_SIZE.x if foot == 0 else PRINT_SIZE.x, PRINT_SIZE.y)
	var slot: int = _next_print
	var cover: float = tamer.underfoot()
	size *= Vector2.ONE + Vector2(0.5, 0.2) * maxf(cover, 0.0)
	var kind: StringName = _print(at, turn * Vector3.FORWARD, size, SHOE, cover)
	if kind == &"":
		return
	var spot: Transform3D = _spots[slot]
	if cover < 0.0:
		var depth: float = Puddles.depth(at, kind, -cover, spot.basis.y)
		if depth > 0.0:
			for i: int in PUFFS:
				var out := Vector3.FORWARD.rotated(Vector3.UP, TAU * i / PUFFS + side)
				_add_puff(spot.origin + out * 0.045, out * (0.26 + 0.09 * (i % 3)), -depth)
	elif (cover > 0.0 and tamer.move() == Tamer.RUN) or (cover == 0.0 and _surface[slot] == ON_DIRT):
		for i: int in PUFFS_PER_STEP:
			_add_puff(spot.origin, turn * Vector3(side * 2.0 * (i + 1), 0.0, 0.25), cover)


func _touchdown() -> void:
	if tamer.underfoot() > 0.0:
		puff(tamer.global_position)


## The walking titan shares the tamer's row of prints and dust.
func paw(at: Vector3, forward: Vector3, wide: float) -> void:
	_print(at, forward, Vector2.ONE * wide, PAW)


func clear_paws() -> void:
	for slot: int in PRINTS:
		if _shape[slot] == PAW:
			_born[slot] = -1.0
			_marks.multimesh.set_instance_transform(slot, _hidden())


func puff(at: Vector3) -> void:
	var cover: float = tamer.underfoot()
	if cover < 0.0:
		return
	for i: int in PUFFS:
		var out := Vector3.FORWARD.rotated(Vector3.UP, TAU * i / PUFFS)
		_add_puff(at + out * 0.16 + Vector3.UP * 0.12, out * 0.4, cover)


## The ground that took the print, or nothing.
func _print(at: Vector3, forward: Vector3, size: Vector2, shape: float, cover: float = 0.0) -> StringName:
	var kind: StringName = GroundKind.at(at)
	# GroundKind's cobble stops 0.25 m past a path; the painted stones wander further (PathEdge).
	if cover == 0.0 and kind == GroundKind.GRASS and at.z >= WildLayout.SOUTH and PathEdge.near_stones(Vector2(at.x, at.z)):
		kind = GroundKind.COBBLE
	if not PRINT_STRENGTH.has(kind) and not (kind == GroundKind.COBBLE and cover != 0.0):
		return &""
	if in_water(at):
		return &""
	var mud: bool = is_mud(at)
	var surface: float = ON_MUD if mud else (ON_DIRT if kind == GroundKind.DIRT else ON_GRASS)
	var spot: Transform3D = _lying(at, forward, size, cover)
	_add_mark(_next_print, spot, PRINT_STRENGTH.get(kind, 0.0), surface, shape, cover)
	_next_print = (_next_print + 1) % PRINTS
	return kind


## A piece of track every TRACK_STEP metres. The wheels take turns throwing up spray.
func _update_track() -> void:
	var rolling: bool = tamer.is_riding() and tamer.ground_speed() >= TRACK_FROM
	if not rolling:
		_was_rolling = false
		return
	var wheel: Vector3 = tamer.bike().wheel(false).global_position
	wheel.y = tamer.global_position.y
	if not _was_rolling:
		_was_rolling = true
		_last_wheel = wheel
		_rolled = 0.0
		return
	_rolled += wheel.distance_to(_last_wheel)
	_last_wheel = wheel
	if _rolled < TRACK_STEP:
		return
	_rolled = fmod(_rolled, TRACK_STEP)
	var cover: float = tamer.underfoot()
	var heading := Basis(Vector3.UP, tamer.drawn_yaw(1.0)) * Vector3.FORWARD
	if cover < 0.0:
		_spray(heading, -cover)
	# Keep the pieces joined even when a frame takes the wheel well past the next mark.
	var size: Vector2 = TRACK_SIZE
	if cover != 0.0:
		wheel -= heading * _rolled
		size.x *= 1.0 + 0.5 * maxf(cover, 0.0)
	var kind: StringName = GroundKind.at(wheel)
	if not _takes_track(wheel, kind, cover):
		return
	var spot: Transform3D = _lying(wheel - heading * (size.y * 0.5), heading, size, cover)
	var strength: float = TRACK_STRENGTH if kind == GroundKind.DIRT else 0.0
	_add_mark(PRINTS + _next_track, spot, strength, ON_MUD if is_mud(wheel) else ON_DIRT, TYRE, cover)
	_next_track = (_next_track + 1) % TRACKS


func _spray(heading: Vector3, wet: float) -> void:
	var at: Vector3 = tamer.bike().wheel(_spray_front).global_position
	at.y = tamer.global_position.y
	_spray_front = not _spray_front
	var depth: float = Puddles.depth(at, GroundKind.at(at), wet, SoftPatches.lean_at(at))
	if depth > 0.0 and not in_water(at):
		var side: float = 0.3 if _next_puff % 2 == 0 else -0.3
		_add_puff(at, -heading * 0.44 + heading.cross(Vector3.UP) * side, -depth)


## Dirt, or grass and paving too under rain or snow. Never over the pond's water.
static func takes_track(at: Vector3) -> bool:
	return _takes_track(at, GroundKind.at(at), 0.0)


static func _takes_track(at: Vector3, kind: StringName, cover: float) -> bool:
	return (kind == GroundKind.DIRT or (cover != 0.0 and kind in [GroundKind.GRASS, GroundKind.COBBLE])) and not in_water(at)


## True over the pond's water (GroundKind calls its whole disc dirt) or the river's: no print there.
static func in_water(at: Vector3) -> bool:
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	if at.z >= WildLayout.SOUTH:
		return false
	# The river: GroundKind decides it, bridge and all.
	if GroundKind.at(at) == GroundKind.WATER:
		return true
	return Vector2(at.x, at.z).distance_to(pond) < WildLayout.POND_RADIUS


## True on the wet shore round the pond or along the river (GroundKind calls it dirt): darker
## prints, no dust.
static func is_mud(at: Vector3) -> bool:
	var pond := Vector2(WildLayout.POND_MIDDLE.x, WildLayout.POND_MIDDLE.z)
	if at.z >= WildLayout.SOUTH:
		return false
	# The river's banks, as GroundKind draws them.
	var spot := Vector2(at.x, at.z)
	if GroundKind.on_river_bank(spot):
		return true
	return spot.distance_to(pond) <= WildLayout.POND_RADIUS + GroundKind.SHORE


## A flat square `size` big (across, along) lying on the ground at `at`, its toe towards `forward`,
## tipped to the slope there.
func _lying(at: Vector3, forward: Vector3, size: Vector2, cover: float) -> Transform3D:
	# The other places are flat. Their paths and painted marks lie just above the floor.
	var away: bool = cover != 0.0 and not PlaceMaps.place_at(at).is_empty()
	var ground: Array = [Vector3(at.x, PlaceArea.LIFT, at.z), Vector3.UP] if away else ground_at(at)
	var up: Vector3 = ground[1]
	var back: Vector3 = (-forward - up * (-forward).dot(up)).normalized()
	var across: Vector3 = up.cross(back)
	var basis := Basis(across * size.x, up, back * size.y)
	return Transform3D(basis, (ground[0] as Vector3) + up * LIFT)


## The drawn ground under (x, z) of `at`: [point, up direction], from a ray down to the town's or the
## wild area's ground (whose collision is its drawn triangles); WildLayout's height if the ray finds
## neither.
func ground_at(at: Vector3) -> Array:
	var space: PhysicsDirectSpaceState3D = get_world_3d().direct_space_state
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 1.5, at + Vector3.DOWN * 1.5)
	if tamer != null:
		ray.exclude = [tamer.get_rid()]
	var hit: Dictionary = space.intersect_ray(ray)
	if not hit.is_empty() and (hit["collider"] is WildGround or hit["collider"] == _town_ground):
		return [hit["position"], hit["normal"]]
	return [WildLayout.ground_at(at.x, at.z), WildGround.normal_at(at.x, at.z)]


func _add_mark(slot: int, spot: Transform3D, strength: float, surface: float, shape: float, cover: float) -> void:
	_born[slot] = _clock
	_cover[slot] = cover
	strength = lerpf(strength, 1.0 if cover > 0.0 else 0.87, absf(cover))
	_strength[slot] = strength
	_shown[slot] = strength
	_surface[slot] = surface
	_spots[slot] = spot
	_shape[slot] = shape
	_marks.multimesh.set_instance_transform(slot, spot)
	_marks.multimesh.set_instance_custom_data(slot, Color(shape, strength, surface, cover))
	_marks.visible = true


func _add_puff(at: Vector3, drift: Vector3, cover: float) -> void:
	_puff_born[_next_puff] = _clock
	_puff_cover[_next_puff] = cover
	_puff_at[_next_puff] = at + Vector3.UP * 0.05
	_puff_drift[_next_puff] = drift
	_puff_size[_next_puff] = PUFF_SIZE * 0.4
	if cover < 0.0:
		_puff_size[_next_puff] = SPRAY_SIZE if tamer.is_riding() else DROP_SIZE
	_next_puff = (_next_puff + 1) % PUFFS
	_puffs.visible = true


func _process(delta: float) -> void:
	_clock += delta
	_fade_marks()
	_move_puffs()


## Each mark fades over the last FADE seconds of its life; then its slot is empty.
func _fade_marks() -> void:
	if not _marks.visible:
		return
	var used: int = 0
	for slot: int in _born.size():
		if _born[slot] < 0.0:
			continue
		var age: float = _clock - _born[slot]
		var life: float = PRINT_LIFE if slot < PRINTS else TRACK_LIFE
		var cover: float = _cover[slot]
		life = lerpf(life, life * SNOW_LIFE if cover > 0.0 else WET_LIFE, absf(cover))
		if age >= life:
			_born[slot] = -1.0
			_marks.multimesh.set_instance_transform(slot, _hidden())
			_marks.multimesh.set_instance_custom_data(slot, Color(0.0, 0.0, 0.0, 0.0))
			continue
		used = slot + 1
		_shown[slot] = _strength[slot] * (1.0 - smoothstep(maxf(0.0, life - FADE), life, age))
		_marks.multimesh.set_instance_custom_data(slot, Color(_shape[slot], _shown[slot], _surface[slot], cover))
	# Skip empty slots at the end. After the last print fades, start at the front again.
	if used != _marks.multimesh.visible_instance_count:
		_marks.multimesh.visible_instance_count = used
	_marks.visible = used > 0
	if used == 0:
		_next_print = 0
		_next_track = 0


## Puffs rise and drift. Drops travel in a short arc back to the ground.
func _move_puffs() -> void:
	if not _puffs.visible:
		return
	var any: bool = false
	for slot: int in PUFFS:
		if _puff_born[slot] < 0.0:
			continue
		var cover: float = _puff_cover[slot]
		var t: float = (_clock - _puff_born[slot]) / (DROP_LIFE if cover < 0.0 else PUFF_LIFE)
		if t >= 1.0:
			_puff_born[slot] = -1.0
			_puff_size[slot] = 0.0
			_puffs.multimesh.set_instance_transform(slot, _hidden())
			_puffs.multimesh.set_instance_color(slot, Color(DUST, 0.0))
			continue
		any = true
		var size: float = PUFF_SIZE * lerpf(0.4, 1.0, sqrt(t))
		var at: Vector3 = _puff_at[slot] + _puff_drift[slot] * t
		var colour: Color = Color(DUST, DUST.a * (1.0 - t))
		var stretch: float = 1.0
		if cover < 0.0:
			size = _puff_size[slot]
			stretch = 1.0 + 0.75 * absf(2.0 * t - 1.0)
			at.y += 4.0 * t * (1.0 - t) * (0.11 + 0.05 * (slot % 3)) - 0.05 * t
			colour = Color(DROP, -cover * (1.0 - smoothstep(0.65, 1.0, t)))
		else:
			at.y += PUFF_RISE * t
			if cover > 0.0:
				size *= 1.16
				colour = Color(POWDER, cover * (1.0 - t * t))
		_puff_size[slot] = size
		_puffs.multimesh.set_instance_transform(slot, Transform3D(Basis.from_scale(Vector3(1.0, stretch, 1.0) * size), at))
		_puffs.multimesh.set_instance_color(slot, colour)
	_puffs.visible = any


## The marks as drawn (tests read them).
func marks() -> MultiMeshInstance3D:
	return _marks


func puffs() -> MultiMeshInstance3D:
	return _puffs


## The marks there are now: [{at, up, strength (now, after fading), surface, shape, slot}].
func live_marks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for slot: int in _born.size():
		if _born[slot] < 0.0:
			continue
		var spot: Transform3D = _spots[slot]
		var shape: float = _shape[slot]
		out.append({"at": spot.origin, "up": spot.basis.y.normalized(), "strength": _shown[slot], "surface": _surface[slot], "shape": shape, "slot": slot})
	return out


## How big each puff or drop is now (0 for an empty slot).
func puff_sizes() -> PackedFloat32Array:
	return _puff_size


## How many puffs or drops are in the air now.
func puffs_alive() -> int:
	var count: int = 0
	for born: float in _puff_born:
		if born >= 0.0:
			count += 1
	return count
