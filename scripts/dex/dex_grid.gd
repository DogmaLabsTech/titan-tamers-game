class_name DexGrid
extends Container
## The cards of the Titan-dex, in rows over both pages of the book: as many on the left as on the right, with room for
## the fold between them.

const GAP: float = 14.0
## The room round the fold.
const FOLD: float = 58.0

## Always even.
var columns: int = 4:
	set(value):
		columns = maxi(2, value - value % 2)
		update_minimum_size()
		queue_sort()


## The most cards of this width that fit side by side.
static func most_columns(room: float, card: float) -> int:
	return maxi(2, 2 * int((room - FOLD + 2.0 * GAP) / (2.0 * (card + GAP))))


## The widest cards, in whole pixels, of which `many` (an even number) fit side by side.
static func widest_card(room: float, many: int) -> float:
	return floorf((room - FOLD - GAP * (many - 2)) / many)


func _cards() -> Array[Control]:
	var found: Array[Control] = []
	for child: Node in get_children():
		if child is Control and (child as Control).visible:
			found.append(child as Control)
	return found


func _cell(cards: Array[Control]) -> Vector2:
	var most := Vector2.ZERO
	for card: Control in cards:
		most = most.max(card.get_combined_minimum_size())
	return most


func _get_minimum_size() -> Vector2:
	var cards: Array[Control] = _cards()
	var cell: Vector2 = _cell(cards)
	var rows: int = ceili(cards.size() / float(columns))
	return Vector2(cell.x * columns + GAP * (columns - 2) + FOLD, maxf(0.0, (cell.y + GAP) * rows - GAP))


func _notification(what: int) -> void:
	if what != NOTIFICATION_SORT_CHILDREN:
		return
	var cards: Array[Control] = _cards()
	var cell: Vector2 = _cell(cards)
	for i: int in cards.size():
		var column: int = i % columns
		var x: float = column * (cell.x + GAP) + (FOLD - GAP if column >= columns / 2 else 0.0)
		fit_child_in_rect(cards[i], Rect2(Vector2(x, (i / columns) * (cell.y + GAP)), cell))
