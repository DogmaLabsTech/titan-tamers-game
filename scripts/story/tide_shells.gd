class_name TideShells
extends BeyondTask
## The singing shells of a sea cave behind a star gate (its "shells" key: their spots, nearest first), and its tide (its
## "tides" key: how far south the water reaches, z from the place's middle, before the first shell and after each one).
## Stepping on a shell presses it down; it lights up, sings, and the sea draws back to the next one's sand. With the last
## one the cave is dry and its guardian comes out (BeyondTask). The water stops the tamer a step in.

const MODEL: String = "res://assets/story/places/moonwater-cove/step-shell.glb"
const TIDE_SHADER: String = "res://assets/story/places/moonwater-cove/tide.gdshader"
const REACH: float = 1.05
const PRESS_TIME: float = 0.7
const ASLEEP: Color = Color(0.8, 0.72, 0.86)
const AWAKE: Color = Color(1.0, 0.52, 0.78)
const GLOW: float = 0.62
const POOL: float = 0.75
const PEARL_GLOW: float = 0.9
const POOL_WIDE: float = 5.2
## How rough the shells and their pearls are (the rest of the place's paint: 0.85): polished, so the moon catches on them.
const POLISH: float = 0.3
const PEARL_POLISH: float = 0.15
## How far a shell sinks under the foot (m).
const SINKS: float = 0.09
## Seconds the sea takes from one line to the next.
const EBB_TIME: float = 2.6
## The tamer wades this far in (m past the water's line) before the sea stops them.
const WADES: float = 1.0
## How much of the sea is drawn past the place's own ground (m), and the water's mesh: a corner every so many m.
const PAST: float = 4.0
const MESH_STEP: float = 1.5

## Where the water's line is now (z from the place's middle).
var line: float = 0.0
var _tide: ShaderMaterial
var _sheet: MeshInstance3D
var _sea: StaticBody3D
var _from: float = 0.0
var _ebb: float = 1.0
var _sound: AudioStreamPlayer3D


static func make(of_area: PlaceArea) -> TideShells:
	var shells := TideShells.new()
	shells.name = "Shells"
	shells.area = of_area
	shells.kind = "shell"
	shells.reach = REACH
	shells.show_time = PRESS_TIME
	for i: int in (of_area.data["shells"] as Array).size():
		shells._add(i, of_area.data["shells"][i])
	shells._add_sea()
	return shells


func _add(index: int, spot: Vector2) -> void:
	var node := Node3D.new()
	node.name = "Shell%d" % index
	node.position = area.at(spot)
	var model: Node3D = (load(MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	model.rotation.y = 0.35 * sin(index * 2.1)
	node.add_child(model)
	var plate: MeshInstance3D = model.find_child("Plate", true, false) as MeshInstance3D
	var look: StandardMaterial3D = (plate.mesh.surface_get_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
	look.emission_enabled = true
	look.roughness = POLISH
	plate.set_surface_override_material(0, look)
	var pool: ShaderMaterial = StarGate.pool_material(AWAKE, 0.0)
	node.add_child(StarGate.pool_mesh("Pool", pool, POOL_WIDE, Vector3(0.0, 0.05, 0.0)))
	var pearl: MeshInstance3D = model.find_child("Pearl", true, false) as MeshInstance3D
	var shine: StandardMaterial3D = look.duplicate() as StandardMaterial3D
	shine.albedo_color = Color.WHITE
	shine.roughness = PEARL_POLISH
	shine.emission = AWAKE
	shine.emission_energy_multiplier = PEARL_GLOW
	pearl.set_surface_override_material(0, shine)
	pearl.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_take(node, 1.9, {"plate": plate, "rest": plate.position.y, "pearl": pearl, "hangs": pearl.position.y, "look": look, "pool": pool})


func _add_sea() -> void:
	var walk: Rect2 = (area.data["walk"] as Rect2).grow(PAST)
	_tide = ShaderMaterial.new()
	_tide.shader = load(TIDE_SHADER) as Shader
	GroundPaint.water(_tide)
	_tide.set_shader_parameter(&"middle_x", PlaceMaps.origin(area.id).x)
	var plane := PlaneMesh.new()
	plane.size = walk.size
	plane.subdivide_width = int(walk.size.x / MESH_STEP)
	plane.subdivide_depth = int(walk.size.y / MESH_STEP)
	plane.material = _tide
	_sheet = MeshInstance3D.new()
	_sheet.name = "Tide"
	_sheet.mesh = plane
	_sheet.position = area.at(walk.get_center()) + Vector3(0.0, 0.03, 0.0)
	_sheet.extra_cull_margin = 1.0
	_sheet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_sheet)
	_sound = AudioStreamPlayer3D.new()
	_sound.name = "Ebb"
	_sound.stream = load("res://assets/story/audio/water.ogg") as AudioStream
	_sound.unit_size = 14.0
	_sound.bus = GameAudio.SFX_BUS
	add_child(_sound)


## The water's line once `count` shells are pressed (z from the place's middle).
func line_after(count: int) -> float:
	var tides: Array = area.data["tides"]
	return float(tides[clampi(count, 0, tides.size() - 1)])


func _settle() -> void:
	_from = line_after(count_lit())
	_ebb = 1.0
	# It stands in its right place from the start: a saved tamer is put back on the sand at once (StoryPlace).
	var walk: Rect2 = (area.data["walk"] as Rect2).grow(PAST)
	_sea = StaticBody3D.new()
	_sea.name = "Sea"
	_sea.add_child(PlaceKit.box_shape(Vector3(walk.size.x, 3.0, walk.size.y), Vector3(0.0, 1.5, -walk.size.y / 2.0)))
	_sea.position = area.at(Vector2(walk.get_center().x, _from - WADES))
	add_child(_sea)
	_draw_sea()


func light(index: int, story: StoryLife) -> void:
	_from = line
	_ebb = 0.0
	_sound.position = area.at(Vector2(0.0, line - 2.0))
	_sound.play()
	# The sea goes back, and the next shell's pearl comes out.
	if count_lit() + 1 < things.size():
		_turn_view(area.at((area.data["shells"][count_lit() + 1] as Vector2) + Vector2(0.0, -3.0)))
	super.light(index, story)


func _physics_process(delta: float) -> void:
	super._physics_process(delta)
	if _ebb < 1.0:
		_ebb = move_toward(_ebb, 1.0, delta / EBB_TIME)
		if _ebb >= 1.0:
			_sound.stop()
		_draw_sea()


## True once the water has stopped at its line (tests read it).
func is_still() -> bool:
	return _ebb >= 1.0


func _draw_sea() -> void:
	var eased: float = smoothstep(0.0, 1.0, _ebb)
	line = lerpf(_from, line_after(count_lit()), eased)
	_tide.set_shader_parameter(&"line", area.at(Vector2(0.0, line)).z)
	_sea.position.z = area.at(Vector2(0.0, line - WADES)).z
	var dry: bool = all_lit() and _ebb >= 1.0
	_sheet.visible = not dry
	(_sea.get_child(0) as CollisionShape3D).disabled = dry


## Draws shell `index`: pale and still, breathing under its pearl once the sea has left it; or pressed down and shining.
func _show(index: int) -> void:
	var t: Dictionary = things[index]
	var lit: float = smoothstep(0.0, 1.0, float(t["lit"]))
	var node: Node3D = t["node"]
	var dry: float = clampf((node.position.z - area.at(Vector2(0.0, line)).z) / 1.5, 0.0, 1.0)
	var breath: float = 0.5 + 0.5 * sin(_clock * 2.2 + index)
	var call: float = dry * (1.0 - lit) * (0.25 + 0.75 * breath)
	var look: StandardMaterial3D = t["look"]
	look.albedo_color = ASLEEP.lerp(Color.WHITE, maxf(lit, call * 0.6))
	look.emission = AWAKE
	look.emission_energy_multiplier = GLOW * maxf(lit * (0.9 + 0.1 * breath), call * 0.7)
	(t["pool"] as ShaderMaterial).set_shader_parameter(&"strength", POOL * maxf(lit, call * 0.8))
	var plate: Node3D = t["plate"]
	plate.position.y = float(t["rest"]) - SINKS * lit
	# The pearl that hangs over it calls from afar, and goes up like a bubble once the shell is pressed.
	var pearl: Node3D = t["pearl"]
	pearl.visible = dry > 0.0 and lit < 1.0
	pearl.position.y = float(t["hangs"]) + 0.1 * sin(_clock * 1.8 + index) + 1.4 * lit
	pearl.scale = Vector3.ONE * maxf(dry * (1.0 + 1.2 * lit) * (1.0 - smoothstep(0.7, 1.0, lit)), 0.01)
