class_name FishingLine
extends MeshInstance3D
## A cane rod, its line, the float and two rings, drawn together. The rings lie just over the river.

const CAST: float = 0.65
const CREAM: Color = Color("fff3ce")
const RED: Color = Color("f43928")
const GOLD: Color = Color("efaa45")

var shape := ImmediateMesh.new()
var water: Vector3
var bones: Skeleton3D


static func make(tamer: Tamer, to: Vector3) -> FishingLine:
	var rod := FishingLine.new()
	rod.name = "FishingLine"
	rod.mesh = rod.shape
	var paint := StandardMaterial3D.new()
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	paint.vertex_color_use_as_albedo = true
	paint.vertex_color_is_srgb = true
	paint.cull_mode = BaseMaterial3D.CULL_DISABLED
	rod.material_override = paint
	rod.cast_shadow = SHADOW_CASTING_SETTING_OFF
	rod.visible = false
	rod.position = tamer.global_position
	rod.water = to - rod.position
	rod.bones = tamer.look().find_child("Skeleton3D", true, false) as Skeleton3D
	return rod


func draw_cast(time: float, bite: float) -> void:
	visible = true
	shape.clear_surfaces()
	shape.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
	var cast: float = minf(time / CAST, 1.0)
	var dip: float = smoothstep(0.0, 0.24, bite)
	var grip: Vector3 = to_local(bones.to_global(TamerThing.in_hand(bones, "L")))
	var top: Vector3 = grip + water.normalized() * (1.35 + 0.3 * cast)
	top.y = 2.12 - 0.54 * cast - 0.26 * dip
	var way: Vector3 = top - grip
	_band(grip - way * 0.12, grip + way * 0.14, 0.042, 0.039, Color("693923"))
	_band(grip + way * 0.14, top, 0.031, 0.014, GOLD)
	for at: float in [0.14, 0.6, 0.96]:
		var r: float = 0.043 - 0.024 * at
		_band(grip + way * at, grip + way * (at + 0.035), r, r, RED)
	var bob: Vector3 = (top + Vector3.DOWN * 0.65).lerp(water, cast)
	bob.y += 3.0 * cast * (1.0 - cast) + 0.07 + 0.035 * sin(time * 4.0) - 0.19 * dip
	_band(top, bob + Vector3.UP * 0.24, 0.007, 0.007, CREAM, 4)
	_band(bob + Vector3.DOWN * 0.14, bob, 0.045, 0.145, Color("234360"), 12)
	_band(bob, bob + Vector3.UP * 0.07, 0.145, 0.136, CREAM, 12)
	_band(bob + Vector3.UP * 0.07, bob + Vector3.UP * 0.15, 0.136, 0.06, RED, 12)
	_band(bob + Vector3.UP * 0.15, bob + Vector3.UP * 0.25, 0.037, 0.034, GOLD)
	if cast >= 1.0:
		for offset: float in [0.0, 0.5]:
			var share: float = fposmod((time - CAST) * 0.6 + offset, 1.0)
			var radius: float = 0.14 + share * (0.31 + dip * 0.25)
			var centre: Vector3 = water + Vector3.UP * 0.012
			_band(centre, centre, radius, radius + 0.024 * sin(PI * share), Color("cef9fa"), 32)
	shape.surface_end()


## A length of rod or float. Two circles at the same height make a ripple.
func _band(a: Vector3, b: Vector3, start: float, end: float, colour: Color, sides: int = 8) -> void:
	var axis: Vector3 = Vector3.UP if a == b else (b - a).normalized()
	var side: Vector3 = axis.cross(Vector3.BACK).normalized()
	var other: Vector3 = axis.cross(side)
	var last: Vector3 = side
	for i: int in sides:
		var angle: float = TAU * (i + 1) / sides
		var next: Vector3 = side * cos(angle) + other * sin(angle)
		shape.surface_set_color(colour.darkened(0.24 * maxf(0.0, -next.z)))
		shape.surface_add_vertex(a + last * start)
		shape.surface_add_vertex(b + last * end)
		shape.surface_add_vertex(a + next * start)
		shape.surface_add_vertex(b + last * end)
		shape.surface_add_vertex(b + next * end)
		shape.surface_add_vertex(a + next * start)
		last = next
