class_name DexPhoto
extends TextureRect
## A caught titan on its card: its photo (taken from its 3D model by scripts/dex/take_photos.gd) on the ground of its home.

## How far over the photo's bottom the titan's feet stand (a share of it).
const FEET: float = 0.10

var species: GameTitans.Titan
var _hop: Tween


static func make(of: GameTitans.Titan) -> DexPhoto:
	var made := DexPhoto.new()
	made.name = "Photo"
	made.species = of
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	made.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	made.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	made.texture = DexLook.photo_of(of)
	var look: ShaderMaterial = DexLook.titan_look(false)
	look.set_shader_parameter(&"shadow_at", Vector2(0.5, 1.0 - FEET + 0.005))
	look.set_shader_parameter(&"shadow_size", Vector2(0.33, 0.055))
	DexLook.grow(look, of.type, 0.8)
	made.material = look
	return made


## A happy hop inside its window (its card was picked).
func hop() -> void:
	if not is_inside_tree():
		return
	if _hop != null:
		_hop.kill()
	_hop = DexLook.hop(self, material as ShaderMaterial)
