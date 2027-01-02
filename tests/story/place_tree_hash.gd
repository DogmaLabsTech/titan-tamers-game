class_name PlaceTreeHash
extends RefCounted
## A fingerprint of a built place's node tree (PlaceArea): every node's name, kind and place, each
## mesh's kind, file and size, each MultiMesh's copies, each collision shape and each label's words,
## rounded to millimetres. Two builds of the same data give the same hash; the world kit's test
## (test_world_kit.gd) compares a place built without any of the kit's keys with the hash
## kept for it. The wild titans (WildLife) and the arrows at the doors (DoorHint) are left out:
## they come and go on their own.


static func of(root: Node) -> String:
	var lines: PackedStringArray = []
	_walk(root, "", lines)
	return "\n".join(lines).sha256_text()


## The lines the hash is made from (a failing test prints the first ones that differ).
static func lines_of(root: Node) -> PackedStringArray:
	var lines: PackedStringArray = []
	_walk(root, "", lines)
	return lines


static func _walk(node: Node, path: String, lines: PackedStringArray) -> void:
	if node is WildLife or node is DoorHint:
		return
	var here: String = path + "/" + str(node.name)
	var line: String = "%s %s" % [here, node.get_class()]
	if node is Node3D:
		line += " " + _transform((node as Node3D).transform)
		line += " v" if (node as Node3D).visible else " h"
	if node is GeometryInstance3D:
		var g := node as GeometryInstance3D
		line += " shadow%d %s" % [g.cast_shadow, _material(g.material_override)]
	if node is MeshInstance3D and (node as MeshInstance3D).mesh != null:
		line += " " + _mesh((node as MeshInstance3D).mesh)
	if node is MultiMeshInstance3D and (node as MultiMeshInstance3D).multimesh != null:
		var multi: MultiMesh = (node as MultiMeshInstance3D).multimesh
		line += " %s n%d" % [_mesh(multi.mesh), multi.instance_count]
		for i: int in multi.instance_count:
			line += " " + _transform(multi.get_instance_transform(i))
	if node is CollisionShape3D and (node as CollisionShape3D).shape != null:
		line += " " + _shape((node as CollisionShape3D).shape)
	if node is Label3D:
		line += " '%s' %d" % [(node as Label3D).text, (node as Label3D).font_size]
	lines.append(line)
	for child: Node in node.get_children():
		_walk(child, here, lines)


static func _transform(t: Transform3D) -> String:
	var parts: PackedStringArray = []
	for v: Vector3 in [t.basis.x, t.basis.y, t.basis.z, t.origin]:
		parts.append("%.3f,%.3f,%.3f" % [v.x, v.y, v.z])
	return "[" + ";".join(parts) + "]"


static func _mesh(mesh: Mesh) -> String:
	if mesh == null:
		return "nomesh"
	var box: AABB = mesh.get_aabb()
	var out: String = "%s(%s) %s" % [mesh.get_class(), mesh.resource_path, _transform(Transform3D(Basis(), box.size))]
	if mesh.get_surface_count() > 0:
		out += " " + _material(mesh.surface_get_material(0))
	return out


static func _material(material: Material) -> String:
	if material == null:
		return "nomat"
	if material is ShaderMaterial:
		var shader: Shader = (material as ShaderMaterial).shader
		return "shader(%s)" % (shader.resource_path if shader != null else "")
	if material is StandardMaterial3D:
		var s := material as StandardMaterial3D
		return "std(%s)" % s.albedo_color.to_html()
	return material.get_class()


static func _shape(shape: Shape3D) -> String:
	if shape is BoxShape3D:
		var size: Vector3 = (shape as BoxShape3D).size
		return "box %.3f,%.3f,%.3f" % [size.x, size.y, size.z]
	if shape is CylinderShape3D:
		var c := shape as CylinderShape3D
		return "cyl %.3f,%.3f" % [c.radius, c.height]
	return shape.get_class()
