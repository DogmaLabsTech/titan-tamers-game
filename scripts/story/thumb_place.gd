class_name ThumbPlace
extends RefCounted
## Where Story Mode's prompts (Talk, Heal, Fight, Shop, Rip a pack, Travel) stand on the iPad. Held sideways by its two
## ends, a thumb does not reach the middle of its bottom edge, where they stand on the ROG and the PC (half on the walking
## stick's side): here they stand at the right thumb, over the bike button.

## The room under the lowest prompt (clear of the bike button), and between two, one over the other.
const LIFT: float = RideButton.FROM_CORNER.y + RideButton.RADIUS + 24.0
const GAP: float = 24.0


## True where the prompts go to the right thumb.
static func wanted(node: Node) -> bool:
	return GameInput.of(node).device == GameInput.IPAD


## Puts `prompt` at the right thumb, `row` prompts up from the lowest.
static func put(prompt: Control, row: int) -> void:
	var room: Vector2 = prompt.custom_minimum_size
	var lift: float = LIFT + row * (room.y + GAP)
	prompt.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	prompt.offset_left = -ScreenKit.MARGIN - room.x
	prompt.offset_right = -ScreenKit.MARGIN
	prompt.offset_top = -lift - room.y
	prompt.offset_bottom = -lift
	prompt.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	prompt.grow_vertical = Control.GROW_DIRECTION_BEGIN
