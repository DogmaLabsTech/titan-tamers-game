class_name BallLook
extends RefCounted
## The Tamer Ball's look and its lid: puts assets/items/tamer_ball.gdshader on the ball's one painted material
## (every copy shares it: ItemModel.make does this for "tamer-ball"), and opens and lights a ball that is
## played (BallThrow, which has a material of its own so that no ball in a shop glows with it).
##   BallLook.open(ball, 0.6)         the upper half swung back on its hinge (0 shut, 1 wide open)
##   BallLook.own(ball).set_shader_parameter(&"glow", 1.0)   the light inside

const ID: String = "tamer-ball"
const SHADER: String = "res://assets/items/tamer_ball.gdshader"
## The painted material's name in the model, and its parts (scripts/items/blender/build_tamer_ball.py).
const MATERIAL: String = "M_Ball"
const LID: String = "Top"
const STAR: String = "Core"
## How far the lid swings back when the ball is wide open (degrees).
const WIDE: float = 98.0

## Kept for the run: a material that dies with its last ball makes the headless renderer log an error (see LookToon).
static var _shared: ShaderMaterial
static var _own: ShaderMaterial


## Every ball's look, on each of its painted parts. Returns how many surfaces changed.
static func apply(model: Node) -> int:
	if _shared == null:
		_shared = _made_from(model)
	return _put(model, _shared)


## The thrown ball's own material, on `model` (one for the run: only one ball flies at a time).
static func own(model: Node) -> ShaderMaterial:
	if _own == null:
		_own = _made_from(model)
	_put(model, _own)
	return _own


## Swings the lid: 0 shut, 1 wide open (a little over 1 for an overshoot). The star inside shows once it is open.
static func open(model: Node, share: float) -> void:
	var lid: Node3D = model.find_child(LID, true, false) as Node3D
	if lid != null:
		lid.rotation.x = -deg_to_rad(WIDE) * share
	var star: Node3D = model.find_child(STAR, true, false) as Node3D
	if star != null:
		star.visible = share > 0.01


static func _made_from(model: Node) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	made.resource_name = "Tamer Ball"
	made.shader = load(SHADER) as Shader
	for mesh_node: MeshInstance3D in _meshes(model):
		var painted := mesh_node.mesh.surface_get_material(0) as BaseMaterial3D
		if painted != null and painted.albedo_texture != null:
			made.set_shader_parameter(&"albedo_texture", painted.albedo_texture)
			break
	return made


static func _put(model: Node, look: ShaderMaterial) -> int:
	var count: int = 0
	for mesh_node: MeshInstance3D in _meshes(model):
		for s: int in mesh_node.mesh.get_surface_count():
			mesh_node.set_surface_override_material(s, look)
			count += 1
	return count


static func _meshes(model: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		if (node as MeshInstance3D).mesh != null:
			out.append(node as MeshInstance3D)
	return out
