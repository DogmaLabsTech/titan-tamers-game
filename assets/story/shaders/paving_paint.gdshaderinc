// The paving every town's paths are laid with: bricks, herringbone, flagstones, boards, gravel and plain stone, each a
// painted tile of light and shape (scripts/story/paint/make_paving_paint.py says what each channel holds) that a place
// colours its own way. One read of the picture a pixel, and only on the paths: its smaller copies are picked by the
// slopes `dx`, `dy` handed in, so it may be called inside a branch, and it never shimmers far off.
// GroundPaint.paving() hands the picture to the material. Needs town_noise.gdshaderinc.

uniform sampler2DArray paving_paint : repeat_enable, filter_linear_mipmap_anisotropic;

const int PAVING_BRICKS = 0;
const int PAVING_HERRINGBONE = 1;
const int PAVING_FLAGS = 2;
const int PAVING_BOARDS = 3;
const int PAVING_GRAVEL = 4;
const int PAVING_STONE = 5;
// How many pieces one tile holds (make_paving_paint.py), so a place says how big one piece is.
const vec2 PAVING_BRICKS_IN = vec2(10.0, 20.0);
const float PAVING_HERRING_IN = 20.0;
const float PAVING_FLAG_ROWS = 7.0;
const float PAVING_BOARDS_IN = 8.0;
// Metres one tile of gravel or plain stone covers.
const float PAVING_GRAVEL_TILE = 3.0;
const float PAVING_STONE_TILE = 3.0;

// The paint at `q` (metres in the path's own frame) for a tile `tile` metres wide and deep; `dx`, `dy`: how `q` moves
// from pixel to pixel.
vec4 paving_at(vec2 q, vec2 tile, int layer, vec2 dx, vec2 dy) {
	return textureGrad(paving_paint, vec3(q / tile, float(layer)), dx / tile, dy / tile);
}

// The paint `t` in colours: pieces between `a` and `b` (each leans its own way, and whole stretches lean together, so
// the tile's repeat never shows at `p`), `gap` in the joints.
vec3 paving_colour(vec4 t, vec2 p, vec3 a, vec3 b, vec3 gap) {
	float lean = clamp(t.g + (town_noise(p * 0.55 + 3.0) - 0.5) * 0.7, 0.0, 1.0);
	// Each piece a touch lighter or darker than its neighbour, too.
	vec3 c = mix(gap * (0.55 + 0.9 * t.r), mix(a, b, lean) * (0.4 + 1.04 * t.r + 0.16 * t.g), t.b);
	return c * (0.86 + 0.28 * town_noise(p * 0.37 + 11.0));
}

// Where feet go the paving is rubbed pale and its joints are full of sand: `walked` 0 to 1.
vec3 paving_worn(vec3 c, vec4 t, vec3 sand, float walked) {
	c = mix(c, sand * (0.5 + t.r), (1.0 - t.b) * walked * 0.6);
	return mix(c, mix(c, vec3(dot(c, vec3(0.3, 0.5, 0.2))), 0.18) * 1.24 + 0.022, walked * t.a);
}

// A row of kerb blocks `long` metres each: `along` the edge, `across` it from 0 at the outside to 1 at the paving.
// `face` is the plain stone's paint here, `px` how much ground a pixel covers (so far joints melt away). `height`
// gets the block's top.
vec3 paving_kerb(float along, float across, float long, vec3 colour, vec4 face, float px, out float height) {
	float nth = floor(along / long);
	float own = town_hash(vec2(nth, 3.7));
	float from_joint = (0.5 - abs(along / long - nth - 0.5)) * long;
	float soft = 0.012 + px;
	float top = smoothstep(0.004, 0.004 + soft, from_joint - 0.006 * own);
	float seen = clamp(0.03 / (px + 0.001), 0.0, 1.0);
	vec3 c = colour * (0.84 + 0.26 * own) * (0.62 + 0.76 * face.r);
	// Its worn upper rim catches the light, its foot by the paving lies in shade.
	c *= 1.0 + 0.16 * (smoothstep(0.02, 0.14, across) - smoothstep(0.2, 0.42, across)) - 0.24 * smoothstep(0.86, 1.0, across);
	height = 0.9 * mix(1.0, top, seen);
	return c * mix(1.0, mix(0.45, 1.0, top), seen);
}
