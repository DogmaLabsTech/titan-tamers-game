class_name PlaceProps
extends PropRows
## Another place's small props (PlaceArea): drawn like Hearthfield's (PropRows: one toon-shaded
## MultiMesh per model, lamps that glow at night, rocks in the style), from the place's own spots
## (PlaceMaps) instead of TownLayout's or WildLayout's. Set `layout` and `place_spots` before it
## enters the tree.

## [model, middle (from this node), turned (degrees), size].
var place_spots: Array[Array] = []


func spots() -> Array[Array]:
	return place_spots
