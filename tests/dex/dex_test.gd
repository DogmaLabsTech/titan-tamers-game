class_name DexTest
extends GameTest
## Shared steps for the Titan-dex tests: a made-up collection (never the player's save) and opening
## the dex from the menu.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var router: GameRouter
var titans: GameTitans


## Gives the player exactly these species (in memory only: nothing is written) and opens the dex.
func open_dex(caught: PackedStringArray) -> TitanDex:
	router = GameRouter.of(root)
	titans = GameTitans.of(root)
	var save: GameSave = GameSave.of(root)
	# A file of its own per checkout that never exists: a fresh, empty collection.
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	save.use_file("user://tests/%s/dex-never-written.json" % checkout)
	for id: String in caught:
		save.add_titan(id, "zorblax")
	if router.current != GameRouter.MENU:
		await router.go(GameRouter.MENU)
		await settle()
	await router.go("dex")
	await settle()
	return current_scene as TitanDex


## Every species id, in dex order.
func all_ids() -> PackedStringArray:
	var ids: PackedStringArray = []
	for t: GameTitans.Titan in titans.all():
		ids.append(t.id)
	return ids


## Waits up to three seconds for `true_now`; what it is then.
func until(true_now: Callable) -> bool:
	var stop: int = Time.get_ticks_msec() + 3000
	while not true_now.call() and Time.get_ticks_msec() < stop:
		await process_frame
	return true_now.call()


## True when the label's text fits its width at its font size.
func text_fits(label: Label) -> bool:
	var width: float = label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x
	return width <= label.size.x + 0.5


## The visible labels under a node, deepest too.
func visible_labels(node: Node) -> Array[Label]:
	var found: Array[Label] = []
	for l: Node in node.find_children("*", "Label", true, false):
		if (l as Label).is_visible_in_tree():
			found.append(l as Label)
	return found
