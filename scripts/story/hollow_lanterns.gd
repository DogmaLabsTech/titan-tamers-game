class_name HollowLanterns
extends BeyondTask
## The lantern flowers of a place behind a star gate (its "lanterns" key: [[spot, turned], ...]): tall flowers whose
## bulbs hang closed and dark until the tamer walks up to one; then it opens, shines, and stays lit in the save. With all
## of them lit the place's guardian wakes (BeyondTask).

const MODEL: String = "res://assets/story/places/lantern-hollow/lantern-flower.glb"
## Walking this close (m) lights one; the stem blocks this far round it.
const REACH: float = 1.9
const STEM: float = 0.28
const LIGHT_TIME: float = 1.1
const ASLEEP: Color = Color(0.3, 0.27, 0.34)
const AWAKE: Color = Color(1.0, 0.72, 0.32)
const GLOW: float = 1.25
const POOL: float = 0.85
const POOL_WIDE: float = 6.4


static func make(of_area: PlaceArea) -> HollowLanterns:
	var lights := HollowLanterns.new()
	lights.name = "Lanterns"
	lights.area = of_area
	lights.kind = "lantern"
	lights.reach = REACH
	lights.show_time = LIGHT_TIME
	for i: int in (of_area.data["lanterns"] as Array).size():
		lights._add(i, of_area.data["lanterns"][i])
	return lights


func _add(index: int, spot: Array) -> void:
	var body := StaticBody3D.new()
	body.name = "Flower%d" % index
	body.position = area.at(spot[0])
	body.rotation.y = deg_to_rad(float(spot[1]))
	var model: Node3D = (load(MODEL) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	body.add_child(model)
	var shape := CollisionShape3D.new()
	shape.name = "Shape"
	var round_stem := CylinderShape3D.new()
	round_stem.radius = STEM
	round_stem.height = 2.0
	shape.shape = round_stem
	shape.position.y = 1.0
	body.add_child(shape)
	var bulb: MeshInstance3D = model.find_child("Bulb", true, false) as MeshInstance3D
	var look: StandardMaterial3D = (bulb.mesh.surface_get_material(0) as StandardMaterial3D).duplicate() as StandardMaterial3D
	look.emission_enabled = true
	bulb.set_surface_override_material(0, look)
	var pool: ShaderMaterial = StarGate.pool_material(AWAKE, 0.0)
	body.add_child(StarGate.pool_mesh("Pool", pool, POOL_WIDE, Vector3(bulb.position.x, 0.05, bulb.position.z)))
	_take(body, 3.3, {"bulb": bulb, "look": look, "pool": pool})


## Draws flower `index`: closed and dark, or open, bright and swaying a little.
func _show(index: int) -> void:
	var f: Dictionary = things[index]
	var lit: float = smoothstep(0.0, 1.0, float(f["lit"]))
	var breath: float = 0.92 + 0.08 * sin(_clock * 1.6 + index * 1.9)
	var look: StandardMaterial3D = f["look"]
	look.albedo_color = ASLEEP.lerp(Color.WHITE, lit)
	look.emission = AWAKE
	look.emission_energy_multiplier = GLOW * lit * breath
	(f["pool"] as ShaderMaterial).set_shader_parameter(&"strength", POOL * lit * breath)
	var bulb: Node3D = f["bulb"]
	var pop: float = sin(clampf(float(f["lit"]), 0.0, 1.0) * PI) * 0.18
	bulb.scale = Vector3(lerpf(0.62, 1.0, lit) + pop, lerpf(0.85, 1.0, lit) + pop, lerpf(0.62, 1.0, lit) + pop)
	bulb.rotation.z = 0.06 * sin(_clock * 0.9 + index * 2.3)
