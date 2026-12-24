extends DexTest
## The grid shows every titan in data/titans.json, in its order: caught ones with their photo and
## name, the others a dark shape and "???". The count is right, a titan caught twice counts once,
## an unknown id in the save is skipped, and the layout fits 4:3 and 16:9 with nothing cut off.

const CAUGHT: PackedStringArray = ["cinderpup", "rockcor", "hackeen"]


func run() -> void:
	var dex: TitanDex = await open_dex(CAUGHT + PackedStringArray(["rockcor", "zorblax-not-a-titan"]))
	check(dex != null, "the dex screen opens")
	if dex == null:
		return
	check(dex.cells[0].picture != null and dex.cells[dex.cells.size() - 1].picture == null, "only the cards in sight have their picture made")
	check_order_and_faces(dex)
	var count: Label = dex.find_child("Count", true, false) as Label
	check(count.text == "Caught 3 / %d" % titans.count(), "the count says Caught 3 / %d (got %s)" % [titans.count(), count.text])
	for size: Vector2i in SIZES + IPAD_SIZES:
		await check_layout(dex, size)
	await six_in_a_row_where_they_fit(dex)
	root.size = BASE_SIZE
	await empty_collection()


func check_order_and_faces(dex: TitanDex) -> void:
	var ids: PackedStringArray = all_ids()
	check(ids.size() >= 39, "the data has every titan (got %d)" % ids.size())
	check(dex.cells.size() == ids.size(), "one card per titan (got %d of %d)" % [dex.cells.size(), ids.size()])
	var in_grid: Array[Node] = dex.grid.get_children()
	for i: int in mini(dex.cells.size(), ids.size()):
		var cell: Button = dex.cells[i]
		var t: GameTitans.Titan = titans.get_titan(ids[i])
		check(str(cell.get_meta("titan")) == t.id and in_grid[i] == cell, "card %d is %s, in the data's order" % [i, t.id])
		(cell as DexCard).wake()  # Pictures are made when a card comes into sight.
		var picture: TextureRect = (cell as DexCard).picture
		var label: Label = cell.find_child("Name", true, false) as Label
		if t.id in CAUGHT:
			check(picture is DexPhoto and (picture as DexPhoto).species.id == t.id, "%s (caught) shows its photo" % t.id)
			check(picture.texture != null and picture.texture.resource_path == DexLook.PHOTO % t.id and picture.self_modulate == Color.WHITE, "%s (caught) is in colour" % t.id)
			check((cell.find_child("Home", true, false) as DexHome).type == t.type, "%s (caught) stands in its %s home" % [t.id, t.type])
			check(label.text == t.name, "%s (caught) shows its name" % t.id)
		else:
			check(picture.texture.resource_path == DexLook.OUTLINE % t.id, "%s (not caught) shows its shape" % t.id)
			check((picture.material as ShaderMaterial).shader.resource_path == DexLook.SHAPE, "%s (not caught) shows none of its colours" % t.id)
			check(picture.self_modulate == DexDetail.SILHOUETTE and picture.material is ShaderMaterial, "%s (not caught) is ink" % t.id)
			check(cell.find_child("Home", true, false) == null and cell.find_child("Stamp", true, false) == null, "%s (not caught) does not tell its type" % t.id)
			check(label.text == DexDetail.UNKNOWN, "%s (not caught) is named ??? (got %s)" % [t.id, label.text])


## Every card is fully inside the grid area's width, clear of the others, under the header, with its
## name fitting; Back, the title and the count do not overlap.
func check_layout(dex: TitanDex, size: Vector2i) -> void:
	root.size = size
	await wait_frames(30)
	var visible: Rect2 = root.get_visible_rect()
	var area: Rect2 = dex.scroll.get_global_rect()
	check((dex.get_node("BackButton") as Control).size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: a finger finds Back" % size)
	var header: Array[Rect2] = []
	for node_name: String in ["BackButton", "Title", "Count"]:
		var node: Control = dex.get_node(node_name) as Control if node_name != "Count" else dex.get_node("CountPlate") as Control
		var r: Rect2 = text_rect(node as Label) if node is Label else node.get_global_rect()
		check(visible.encloses(r), "%s: %s is on screen" % [size, node_name])
		for other: Rect2 in header:
			check(not other.intersects(r), "%s: %s overlaps nothing in the header" % [size, node_name])
		header.append(r)
		check(r.end.y <= area.position.y, "%s: %s is above the grid" % [size, node_name])
	var count: Label = dex.find_child("Count", true, false) as Label
	check(text_fits(count), "%s: the count fits" % size)
	check(visible.encloses(area), "%s: the grid area is on screen" % size)
	check(dex.grid.columns >= 4, "%s: at least 4 cards per row (got %d)" % [size, dex.grid.columns])
	var seen: Array[Rect2] = []
	for cell: Button in dex.cells:
		var r: Rect2 = cell.get_global_rect()
		check(r.position.x >= area.position.x and r.end.x <= area.end.x, "%s: %s fits the grid's width" % [size, cell.name])
		var label: Label = cell.find_child("Name", true, false) as Label
		check(text_fits(label), "%s: the name on %s fits (%s)" % [size, cell.name, label.text])
		for other: Rect2 in seen:
			check(not other.intersects(r), "%s: %s overlaps no other card" % [size, cell.name])
		seen.append(r)


## The 11-inch iPad and the mini show as many titans in a row as 16:9 does, a little smaller; the 13-inch keeps four big
## ones, and 16:9 its own size.
func six_in_a_row_where_they_fit(dex: TitanDex) -> void:
	for one: Array in [[IPAD_SIZES[0], 4, true], [IPAD_SIZES[1], 6, false], [IPAD_SIZES[2], 6, false], [Vector2i(1920, 1080), 6, true]]:
		root.size = one[0]
		await wait_frames(6)
		check(dex.grid.columns == one[1], "%s: %d in a row (got %d)" % [one[0], one[1], dex.grid.columns])
		check((dex.cell_size == TitanDex.CELL_SIZE) == one[2] and dex.cell_size.x >= TitanDex.SNUG, "%s: their size (%s)" % [one[0], dex.cell_size])
		check(dex.cells.all(func(c: DexCard) -> bool: return c.size.is_equal_approx(dex.cell_size)), "%s: every card has it" % one[0])


## Where a one-line label's text really is (the title's box spans the whole width; its text is
## centred in it).
func text_rect(label: Label) -> Rect2:
	var box: Rect2 = label.get_global_rect()
	var width: float = label.get_theme_font("font").get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x
	var x: float = box.position.x
	if label.horizontal_alignment == HORIZONTAL_ALIGNMENT_CENTER:
		x += (box.size.x - width) / 2.0
	elif label.horizontal_alignment == HORIZONTAL_ALIGNMENT_RIGHT:
		x = box.end.x - width
	return Rect2(x, box.position.y, width, box.size.y)


## With no titans caught every card is "???" and the count is 0.
func empty_collection() -> void:
	var dex: TitanDex = await open_dex([])
	var count: Label = dex.find_child("Count", true, false) as Label
	check(count.text == "Caught 0 / %d" % titans.count(), "an empty collection counts 0 (got %s)" % count.text)
	for cell: Button in dex.cells:
		var label: Label = cell.find_child("Name", true, false) as Label
		check(label.text == DexDetail.UNKNOWN, "with nothing caught, %s is ???" % cell.name)
