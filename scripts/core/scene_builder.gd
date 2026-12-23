class_name SceneBuilder
extends SceneTree
## Base for every scene builder (scenes/**/build_*.gd): `extends SceneBuilder`, build the nodes in
## _initialize(), then call save_scene(root, "res://scenes/<section>/<name>.tscn").
## tests/check.sh passes `-- --check` so a check writes into .godot/check/ and never rewrites the
## committed file. Builders hold no game logic.

const CHECK_DIR: String = "res://.godot/check/"


## Where to write: .godot/check/<file name> under --check, else the file's own path.
func out_path(default_path: String) -> String:
	if "--check" in OS.get_cmdline_user_args():
		return CHECK_DIR + default_path.get_file()
	return default_path


## Packs root, checks no node was dropped, saves it and quits (exit 1 on any failure).
func save_scene(root: Node, default_path: String) -> void:
	var path: String = out_path(default_path)
	_set_owner_recursive(root, root)
	var expected: int = _count_nodes(root)
	var packed := PackedScene.new()
	var pack_result: Error = packed.pack(root)
	root.free()
	if pack_result != OK:
		push_error("pack failed: " + path)
		quit(1)
		return
	var test: Node = packed.instantiate()
	var got: int = _count_nodes(test)
	test.free()
	if got < expected:
		push_error("nodes dropped: expected %d, got %d" % [expected, got])
		quit(1)
		return
	if ResourceSaver.save(packed, path) != OK:
		push_error("save failed: " + path)
		quit(1)
		return
	print("saved %s (%d nodes)" % [path, got])
	report_check_copy(default_path, path)
	quit(0)


## Under --check, prints which committed file this build stands for, so tests/check.sh can compare
## the two and catch a scene nobody re-built after changing its builder.
func report_check_copy(default_path: String, written: String) -> void:
	if written != default_path:
		print("CHECK COPY %s %s" % [default_path, written])


func _set_owner_recursive(node: Node, owner_node: Node) -> void:
	for child: Node in node.get_children():
		child.owner = owner_node
		if child.scene_file_path.is_empty():
			_set_owner_recursive(child, owner_node)


func _count_nodes(node: Node) -> int:
	var n: int = 1
	for child: Node in node.get_children():
		n += _count_nodes(child)
	return n
