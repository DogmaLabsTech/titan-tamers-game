class_name PhotoPrep
extends RefCounted
## Gets a picked or taken photo ready to keep and send:
## turned the right way up, shrunk so the long edge is at most MAX_EDGE px (never enlarged) and
## saved again as a fresh JPEG. The fresh JPEG is made from the pixels only, so nothing else in the
## original file comes along: no GPS place, camera name, date or other photo metadata.
## Returns the JPEG bytes, or an empty array when the file is not a picture we can read.

const MAX_EDGE: int = 1600
const JPEG_QUALITY: float = 0.85
## Bigger files are refused before decoding (a tablet camera shot is 3 to 12 MB).
const MAX_INPUT_BYTES: int = 40 * 1024 * 1024
## Pictures wider or taller than this, or with more pixels than MAX_INPUT_PIXELS, are refused
## before decoding (decoding them would need gigabytes). A tablet camera makes about 12 MP, a big
## phone or camera photo 48 MP.
const MAX_INPUT_EDGE: int = 16384
const MAX_INPUT_PIXELS: int = 50_000_000


## The ready JPEG, or [] when `data` is not a JPEG, PNG or WebP picture.
static func prepare(data: PackedByteArray) -> PackedByteArray:
	if data.is_empty() or data.size() > MAX_INPUT_BYTES:
		return PackedByteArray()
	if not fits(declared_size(data)):
		return PackedByteArray()
	var image := Image.new()
	var err: Error = ERR_FILE_UNRECOGNIZED
	var orientation: int = 1
	if is_jpeg(data):
		err = image.load_jpg_from_buffer(data)
		orientation = jpeg_orientation(data)
	elif is_png(data):
		err = image.load_png_from_buffer(data)
	elif is_webp(data):
		err = image.load_webp_from_buffer(data)
	if err != OK or image.is_empty():
		return PackedByteArray()
	if not fits(image.get_size()):
		return PackedByteArray()
	image = _flatten(image)
	_turn_upright(image, orientation)
	var fit: Vector2i = fit_size(image.get_width(), image.get_height())
	if fit != image.get_size():
		image.resize(fit.x, fit.y, Image.INTERPOLATE_LANCZOS)
	var out: PackedByteArray = image.save_jpg_to_buffer(JPEG_QUALITY)
	return out if is_jpeg(out) else PackedByteArray()


## The size to save at: the long edge capped at `max_edge`, never enlarged, at least 1 px.
static func fit_size(width: int, height: int, max_edge: int = MAX_EDGE) -> Vector2i:
	var long_edge: int = maxi(width, height)
	var scale: float = float(max_edge) / long_edge if long_edge > max_edge else 1.0
	return Vector2i(maxi(1, roundi(width * scale)), maxi(1, roundi(height * scale)))


static func is_jpeg(b: PackedByteArray) -> bool:
	return b.size() >= 3 and b[0] == 0xff and b[1] == 0xd8 and b[2] == 0xff


static func is_png(b: PackedByteArray) -> bool:
	return b.size() >= 8 and b.slice(0, 8) == PackedByteArray([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])


static func is_webp(b: PackedByteArray) -> bool:
	return b.size() >= 12 and b.slice(0, 4).get_string_from_ascii() == "RIFF" \
		and b.slice(8, 12).get_string_from_ascii() == "WEBP"


## Paints a see-through picture onto white paper and drops the alpha: JPEG has none.
static func _flatten(image: Image) -> Image:
	if image.is_compressed():
		image.decompress()
	if not image.detect_alpha():
		image.convert(Image.FORMAT_RGB8)
		return image
	image.convert(Image.FORMAT_RGBA8)
	var paper := Image.create_empty(image.get_width(), image.get_height(), false, Image.FORMAT_RGBA8)
	paper.fill(Color.WHITE)
	paper.blend_rect(image, Rect2i(Vector2i.ZERO, image.get_size()), Vector2i.ZERO)
	paper.convert(Image.FORMAT_RGB8)
	return paper


## Applies the camera's EXIF orientation (1 to 8), which Godot's JPEG loader ignores, so a photo
## taken with the tablet held sideways is not sent lying on its side.
static func _turn_upright(image: Image, orientation: int) -> void:
	match orientation:
		2:
			image.flip_x()
		3:
			image.rotate_180()
		4:
			image.flip_y()
		5:
			image.rotate_90(CLOCKWISE)
			image.flip_x()
		6:
			image.rotate_90(CLOCKWISE)
		7:
			image.rotate_90(COUNTERCLOCKWISE)
			image.flip_x()
		8:
			image.rotate_90(COUNTERCLOCKWISE)


## True for a size we may decode: known (not 0), each edge and the pixel count within the caps.
static func fits(size: Vector2i) -> bool:
	return size.x > 0 and size.y > 0 and size.x <= MAX_INPUT_EDGE and size.y <= MAX_INPUT_EDGE \
		and size.x * size.y <= MAX_INPUT_PIXELS


## The width and height a PNG, WebP or JPEG says it has, read from its header before decoding it
## (0 x 0 when it cannot be read, and such a picture is refused).
static func declared_size(b: PackedByteArray) -> Vector2i:
	if is_png(b) and b.size() >= 24:
		return Vector2i(_read_u32(b, 16, false), _read_u32(b, 20, false))
	if is_webp(b):
		return _webp_size(b)
	if not is_jpeg(b):
		return Vector2i.ZERO
	for seg: Vector3i in _jpeg_segments(b):
		var marker: int = seg.x
		# SOF0..SOF15 hold the frame size; C4 (DHT), C8 and CC (DAC) are other tables.
		if marker >= 0xc0 and marker <= 0xcf and marker != 0xc4 and marker != 0xc8 and marker != 0xcc \
				and seg.z >= 5:
			# precision (1 byte), then height and width (2 bytes each)
			return Vector2i(_read_u16(b, seg.y + 3, false), _read_u16(b, seg.y + 1, false))
	return Vector2i.ZERO


## A WebP's size from its first chunk: VP8X (extended), VP8L (lossless) or VP8 (lossy).
static func _webp_size(b: PackedByteArray) -> Vector2i:
	if b.size() < 30:
		return Vector2i.ZERO
	match b.slice(12, 16).get_string_from_ascii():
		"VP8X":
			return Vector2i(1 + (b[24] | b[25] << 8 | b[26] << 16), 1 + (b[27] | b[28] << 8 | b[29] << 16))
		"VP8L":
			if b[20] != 0x2f:
				return Vector2i.ZERO
			var bits: int = b[21] | b[22] << 8 | b[23] << 16 | b[24] << 24
			return Vector2i(1 + (bits & 0x3fff), 1 + ((bits >> 14) & 0x3fff))
		"VP8 ":
			if b[23] != 0x9d or b[24] != 0x01 or b[25] != 0x2a:
				return Vector2i.ZERO
			return Vector2i(_read_u16(b, 26, true) & 0x3fff, _read_u16(b, 28, true) & 0x3fff)
	return Vector2i.ZERO


## The EXIF orientation (1 to 8) of a JPEG, 1 when it has none or it cannot be read.
static func jpeg_orientation(b: PackedByteArray) -> int:
	for seg: Vector3i in _jpeg_segments(b):
		if seg.x == 0xe1 and seg.z >= 8 and b.slice(seg.y, seg.y + 6) == "Exif".to_ascii_buffer() + PackedByteArray([0, 0]):
			return _tiff_orientation(b.slice(seg.y + 6, seg.y + seg.z))
	return 1


## The header segments of a JPEG up to its picture data, each as (marker, start of its content,
## content length). Stops at anything that does not look like a segment.
static func _jpeg_segments(b: PackedByteArray) -> Array[Vector3i]:
	var found: Array[Vector3i] = []
	var at: int = 2
	while at + 4 <= b.size() and b[at] == 0xff:
		if b[at + 1] == 0xff: # fill byte before a marker
			at += 1
			continue
		var marker: int = b[at + 1]
		if marker == 0xda or marker == 0xd9:
			break
		var length: int = (b[at + 2] << 8) | b[at + 3]
		if length < 2 or at + 2 + length > b.size():
			break
		found.append(Vector3i(marker, at + 4, length - 2))
		at += 2 + length
	return found


static func _tiff_orientation(t: PackedByteArray) -> int:
	if t.size() < 8:
		return 1
	var little: bool = t[0] == 0x49 and t[1] == 0x49
	if not little and not (t[0] == 0x4d and t[1] == 0x4d):
		return 1
	var ifd: int = _read_u32(t, 4, little)
	if ifd < 8 or ifd + 2 > t.size():
		return 1
	var count: int = _read_u16(t, ifd, little)
	for i: int in count:
		var entry: int = ifd + 2 + i * 12
		if entry + 12 > t.size():
			return 1
		if _read_u16(t, entry, little) == 0x0112:
			var value: int = _read_u16(t, entry + 8, little)
			return value if value >= 1 and value <= 8 else 1
	return 1


static func _read_u16(t: PackedByteArray, at: int, little: bool) -> int:
	return (t[at + 1] << 8 | t[at]) if little else (t[at] << 8 | t[at + 1])


static func _read_u32(t: PackedByteArray, at: int, little: bool) -> int:
	if little:
		return t[at + 3] << 24 | t[at + 2] << 16 | t[at + 1] << 8 | t[at]
	return t[at] << 24 | t[at + 1] << 16 | t[at + 2] << 8 | t[at + 3]
