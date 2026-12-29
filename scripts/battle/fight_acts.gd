class_name FightActs
extends RefCounted
## What the titans themselves do for the cues (FightCues runs it): a foe gathering power crouches,
## trembles and glows in its type's colour, and stays so while the player chooses and while its big
## move is on the way, then swells as it lets go; a guard stops the big move in front of ours; a foe
## hit for the last time is seen from further back as it is thrown (FightFx.flinch); and flames and a warm glow stand round ours while it is fired
## up. It only moves what a TitanFigure holds (FightFx.grow) and how it leans, and puts both back.

## Seconds to gather, to swell (and to shrink back), and how long it stays big.
const GATHER_IN: float = 0.8
const LET_GO: float = 0.16
const LETTING: float = 0.4
## How far (radians) a gathering foe leans in.
const LEAN: float = 0.24
const GLOW: String = "res://assets/battle/gather_glow.gdshader"
const FIRE: Color = Color(1.0, 0.52, 0.1)
const STEEL: Color = Color(0.62, 0.8, 1.0)

var fight: BattleScreen
## How far the foe has gathered (0..1), and how far it has swollen as it lets go.
var charge: float = 0.0
var swell: float = 0.0
var _letting: float = 0.0
var _clock: float = 0.0
## The foe whose pose this holds (null: none), and the glow round it.
var _posed: TitanFigure
var _aura: Node3D
var _glow: MeshInstance3D
var _streaks: CPUParticles3D
var _aura_colour: Color
var _flames: CPUParticles3D
var _heat: float = 0.0
var _heat_glow: MeshInstance3D


func _init(of: BattleScreen) -> void:
	fight = of


## `gathering`: the foe holds its power. `fired`: ours burns.
func advance(step: float, gathering: bool, fired: bool) -> void:
	_clock += step
	_gather(step, gathering)
	_burn(step, fired)


# --- the foe gathers power ----------------------------------------------------------------------

## The big move leaves now.
func let_go() -> void:
	_letting = LETTING


func _gather(step: float, gathering: bool) -> void:
	_letting = maxf(0.0, _letting - step)
	var foe: TitanFigure = fight.foe_figure
	if _posed != null and (not is_instance_valid(_posed) or _posed != foe):
		_let_be()
	var held: bool = (gathering or _letting > 0.0) and foe != null and foe.visible
	charge = move_toward(charge, 1.0 if held else 0.0, step / (GATHER_IN if held else LET_GO))
	swell = move_toward(swell, 1.0 if held and _letting > 0.0 else 0.0, step / LET_GO)
	if charge <= 0.0 and swell <= 0.0:
		if _posed != null:
			_let_be()
		return
	if foe == null:
		return
	if _posed == null:
		_posed = foe
		_make_aura(foe)
	# Down on its haunches and leaning in, breathing and trembling harder the longer it gathers; it
	# rears up as it lets go.
	var c: float = smoothstep(0.0, 1.0, charge)
	var tremble: float = 0.014 * sin(_clock * 41.0) * c
	var breath: float = 0.025 * sin(_clock * 6.0) * c
	var up: float = smoothstep(0.0, 1.0, swell)
	var low := Vector3(1.0 + 0.07 * c + tremble, 1.0 - 0.12 * c + breath, 1.0 + 0.07 * c - tremble)
	FightFx.grow(foe, low.lerp(Vector3(1.1, 1.2, 1.1), up))
	foe.rotation.x = lerpf(LEAN * c + tremble, -0.6 * LEAN, up)
	_show_aura(foe, c)


func _let_be() -> void:
	if is_instance_valid(_posed):
		FightFx.grow(_posed, Vector3.ONE)
		_posed.rotation.x = 0.0
	if is_instance_valid(_aura):
		_aura.queue_free()
	_posed = null
	_aura = null


## Painted rays turning behind it (gather_glow.gdshader) and streaks rushing in to it, all in its
## type's colour.
func _make_aura(foe: TitanFigure) -> void:
	_aura_colour = FightScreenFx.type_colour(fight.battle.foe().species.type)
	_aura_colour.s = minf(1.0, _aura_colour.s * 1.25)
	_aura = Node3D.new()
	_aura.name = "Aura"
	# Not the figure's child: its pose (FightFx.grow) sizes everything the figure holds.
	fight.fx.add_child(_aura)
	_glow = _make_glow(_aura_colour)
	_aura.add_child(_glow)
	_streaks = CPUParticles3D.new()
	_streaks.name = "Streaks"
	_streaks.amount = 26
	_streaks.lifetime = 0.55
	_streaks.emission_shape = CPUParticles3D.EMISSION_SHAPE_SPHERE_SURFACE
	_streaks.emission_sphere_radius = foe.height * 1.05
	_streaks.gravity = Vector3.ZERO
	_streaks.initial_velocity_min = 0.0
	_streaks.initial_velocity_max = 0.05
	_streaks.radial_accel_min = -foe.height * 7.5
	_streaks.radial_accel_max = -foe.height * 5.5
	_streaks.particle_flag_align_y = true
	_streaks.scale_amount_min = 0.5
	_streaks.scale_amount_max = 0.9
	_streaks.color_ramp = _fade_in()
	_streaks.mesh = _streak_mesh()
	_streaks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_streaks.color = _aura_colour.lightened(0.25)
	_aura.add_child(_streaks)


func _show_aura(foe: TitanFigure, c: float) -> void:
	if not is_instance_valid(_aura):
		return
	var beat: float = 0.5 + 0.5 * sin(_clock * 6.0)
	_place_glow(_glow, foe, lerpf(1.2, 3.1 + 0.14 * beat, c) * (1.0 + 0.4 * swell), (1.0 + 0.2 * beat) * c)
	_streaks.position = FightFx.chest(foe)
	_streaks.emitting = c > 0.05 and swell <= 0.0


static func _make_glow(of: Color) -> MeshInstance3D:
	var glow := MeshInstance3D.new()
	glow.name = "Glow"
	glow.mesh = QuadMesh.new()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var paint := ShaderMaterial.new()
	paint.shader = load(GLOW)
	paint.set_shader_parameter(&"brush", load(CueArt.BRUSH))
	paint.set_shader_parameter(&"tint", of)
	glow.material_override = paint
	return glow


## Behind `figure` as the camera sees it now, `wide` times its height across.
func _place_glow(glow: MeshInstance3D, figure: TitanFigure, wide: float, power: float) -> void:
	var tall: float = figure.height
	var at: Vector3 = FightFx.chest(figure)
	var eye: Transform3D = fight.camera.global_transform if fight.camera.is_inside_tree() else fight.camera.transform
	var away: Vector3 = at - eye.origin
	away.y = 0.0
	glow.transform = Transform3D(eye.basis.orthonormalized() * Basis.from_scale(Vector3.ONE * wide * tall), at + away.normalized() * tall * 0.4 + Vector3.UP * tall * 0.12)
	var paint: ShaderMaterial = glow.material_override as ShaderMaterial
	paint.set_shader_parameter(&"power", power)
	paint.set_shader_parameter(&"clock", _clock)


# --- a guard stops the big move -----------------------------------------------------------------

## The foe's big `move` meets our shield and goes no further; `then` runs as it breaks on it.
func block(move: GameTitans.Move, then: Callable) -> void:
	var mine: TitanFigure = fight.mine_figure
	var foe: TitanFigure = fight.foe_figure
	if mine == null or foe == null:
		then.call()
		return
	var type: String = move.type if move != null else ""
	var colour: Color = FightScreenFx.type_colour(type)
	var shield_at: Vector3 = FightFx.chest(mine) + (foe.position - mine.position).normalized() * mine.height * 0.62
	var breaks := func() -> void:
		fight.fx.impact(shield_at, colour)
		fight.fx.shock_ring(shield_at, STEEL, 2.0, 0.45)
		fight.fx.spray(shield_at, colour, 40, 5.0)
		fight.camera.shake(1.3, 0.4)
		fight.sfx("guard")
		then.call()
	let_go()
	fight.fx.shield(mine)
	mine.act("attack")
	foe.act("attack")
	if type.is_empty():
		fight.fx.dash(foe, shield_at, breaks)
	else:
		fight.fx.move(type, FightFx.chest(foe), shield_at, FightFx.MOVE_TIME, breaks)


# --- the last hit -------------------------------------------------------------------------------

## The foe is thrown back (FightFx.flinch does that): a close shot draws back from it, so its face and
## the number over it stay in the picture.
func throw_back() -> void:
	if fight.camera.shot_name == "foe_hit":
		var near: FightCamera.Shot = fight.camera.shots["foe_hit"]
		fight.camera.shots["foe_last"] = FightCamera.Shot.new(near.eye + (near.eye - near.look) * 0.4, near.look + Vector3.UP * 0.15, near.fov)
		fight.camera.glide("foe_last", 0.22)


# --- ours is fired up ---------------------------------------------------------------------------

func _burn(step: float, on: bool) -> void:
	var mine: TitanFigure = fight.mine_figure
	_heat = move_toward(_heat, 1.0 if on and mine != null and mine.visible else 0.0, step / GATHER_IN)
	if _heat > 0.0 and mine != null:
		if not is_instance_valid(_heat_glow):
			_heat_glow = _make_glow(FIRE)
			fight.fx.add_child(_heat_glow)
		_place_glow(_heat_glow, mine, 2.3 * _heat, (0.75 + 0.15 * sin(_clock * 9.0)) * _heat)
	elif is_instance_valid(_heat_glow):
		_heat_glow.queue_free()
		_heat_glow = null
	var now: CPUParticles3D = _flames if is_instance_valid(_flames) else null
	if now != null and (not on or now.get_parent() != mine):
		# The last ones burn out by themselves.
		now.finished.connect(now.queue_free)
		now.one_shot = true
		now = null
	if on and now == null and mine != null and mine.visible:
		now = _make_flames(mine.height)
		mine.add_child(now)
	_flames = now


static func _make_flames(tall: float) -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.name = "Flames"
	p.amount = 24
	p.lifetime = 0.5
	p.emission_shape = CPUParticles3D.EMISSION_SHAPE_RING
	p.emission_ring_axis = Vector3.UP
	p.emission_ring_radius = tall * 0.54
	p.emission_ring_inner_radius = tall * 0.42
	p.emission_ring_height = 0.04
	p.direction = Vector3.UP
	p.spread = 4.0
	p.gravity = Vector3.ZERO
	p.initial_velocity_min = tall * 0.12
	p.initial_velocity_max = tall * 0.4
	p.scale_amount_min = tall * 0.36
	p.scale_amount_max = tall * 0.66
	p.scale_amount_curve = _flame_curve()
	p.mesh = _flame_mesh()
	p.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return p


# --- shapes, made once and kept -----------------------------------------------------------------

static var _made: Dictionary[String, Resource] = {}


## Unlit, see-through, coloured by its corners. Mixed, not added: added light is only pale on day grass.
static func _paint() -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.vertex_color_use_as_albedo = true
	m.vertex_color_is_srgb = true
	return m


static func _corner(to: SurfaceTool, at: Vector2, of: Color) -> void:
	to.set_color(of)
	to.add_vertex(Vector3(at.x, at.y, 0.0))


## A brush stroke that tapers away behind it.
static func _streak_mesh() -> CylinderMesh:
	if not _made.has("streak"):
		var drop := CylinderMesh.new()
		drop.top_radius = 0.015
		drop.bottom_radius = 0.0
		drop.height = 0.42
		drop.radial_segments = 6
		drop.rings = 1
		drop.material = _paint()
		_made["streak"] = drop
	return _made["streak"]


## A painted flame, its foot at 0 and 1 high: yellow at the heart, orange, a red tip that fades.
static func _flame_mesh() -> ArrayMesh:
	if not _made.has("flame"):
		var edge: Array[Vector2] = [Vector2(-0.12, 0.0), Vector2(0.14, 0.0), Vector2(0.32, 0.1), Vector2(0.36, 0.3), Vector2(0.3, 0.48), Vector2(0.34, 0.7),
			Vector2(0.16, 0.56), Vector2(0.12, 0.76), Vector2(-0.02, 1.0), Vector2(-0.06, 0.72), Vector2(-0.22, 0.54), Vector2(-0.3, 0.6), Vector2(-0.34, 0.28), Vector2(-0.28, 0.08)]
		var heart := Vector2(0.0, 0.3)
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for i: int in edge.size():
			_corner(st, heart, Color(1.0, 0.86, 0.3, 0.95))
			for p: Vector2 in [edge[i], edge[(i + 1) % edge.size()]]:
				_corner(st, p, Color(1.0, 0.45, 0.06, 0.92).lerp(Color(0.92, 0.14, 0.05, 0.35), p.y))
		var m: StandardMaterial3D = _paint()
		m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
		m.billboard_keep_scale = true
		m.albedo_color = Color(1.35, 1.25, 1.1)  # its heart is brighter than paint: it glows
		var mesh: ArrayMesh = st.commit()
		mesh.surface_set_material(0, m)
		_made["flame"] = mesh
	return _made["flame"]


static func _fade_in() -> Gradient:
	if not _made.has("fade"):
		var g := Gradient.new()
		g.set_color(0, Color(1.0, 1.0, 1.0, 0.0))
		g.set_color(1, Color(1.0, 1.0, 1.0, 0.85))
		_made["fade"] = g
	return _made["fade"]


static func _flame_curve() -> Curve:
	if not _made.has("curve"):
		var c := Curve.new()
		c.add_point(Vector2(0.0, 0.35))
		c.add_point(Vector2(0.3, 1.0))
		c.add_point(Vector2(1.0, 0.0))
		_made["curve"] = c
	return _made["curve"]
