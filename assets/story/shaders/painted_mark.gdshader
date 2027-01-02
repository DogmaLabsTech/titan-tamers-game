shader_type spatial;
// A picture laid flat on the ground (PlaceKit.marks(), a mark with a "paint"): the picture says which colour lies where,
// at a few centimetres a pixel; this gives it its grain up close, from the same paintings as the paths beside it. A
// second small picture, `kinds`, says what each spot is made of (its number, times KIND_STEP; make_ground.py writes
// both); a mark of one stuff only sets `kind`. Where the picture thins out, the grass hangs over it blade by blade.

render_mode blend_mix, depth_draw_never;

#include "res://assets/story/shaders/town_noise.gdshaderinc"
#include "res://assets/story/shaders/grass_paint.gdshaderinc"
#include "res://assets/story/shaders/earth_paint.gdshaderinc"
#include "res://assets/story/shaders/paving_paint.gdshaderinc"
#include "res://assets/story/shaders/water_sky.gdshaderinc"
#include "res://assets/story/shaders/weather_ground.gdshaderinc"

const float KIND_STEP = 16.0;
// 0: as painted. The rest, by what the picture's own maker calls them (GroundPaint.KINDS).
const int KIND_PAVERS = 1;
const int KIND_WALK = 2;
const int KIND_STONE = 3;
const int KIND_BOARDS = 4;
const int KIND_GRAVEL = 5;
const int KIND_EARTH = 6;
const int KIND_GRASS = 7;

uniform sampler2D picture : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D kinds : repeat_disable, filter_nearest;
uniform bool has_kinds = false;
uniform int kind = 0;
uniform vec4 colour : source_color = vec4(1.0);

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

// The lawn's tufts (town_grass(), the same reads at the same spots, so they run on across the mark's edge) as light and
// shade to lay over a colour. Reads by the slopes handed in, so it may be called inside a branch.
vec3 mark_grass(vec2 p, vec2 dx, vec2 dy, out float blade) {
	const mat2 TURN = mat2(vec2(0.8, -0.6), vec2(0.6, 0.8));
	const float MID = 3.7 * 5.0;
	const float FLOWERS = 5.0 * 5.0;
	const float WIDE = GRASS_TILE * 1.31;
	vec2 q = TURN * p;
	float mid = textureGrad(grass_paint, (q + 17.0) / MID, TURN * dx / MID, TURN * dy / MID).b;
	vec4 tuft = mix(textureGrad(grass_paint, p / GRASS_TILE, dx / GRASS_TILE, dy / GRASS_TILE),
			textureGrad(grass_paint, p / WIDE + vec2(0.31, 0.57), dx / WIDE, dy / WIDE), smoothstep(0.44, 0.56, mid));
	blade = tuft.r;
	vec3 c = mix(vec3(0.5, 0.62, 0.6), vec3(1.5, 1.38, 1.3), mix(0.5, tuft.r, grass_depth)) * (1.0 + (tuft.g - 0.5) * vec3(0.26, 0.08, -0.1));
	float open = smoothstep(1.0 - grass_flowers, 1.0 - grass_flowers + 0.12, textureGrad(grass_paint, (q + 41.0) / FLOWERS, TURN * dx / FLOWERS, TURN * dy / FLOWERS).b);
	c = mix(c, grass_petal * 2.0, smoothstep(0.15, 0.45, tuft.a) * open);
	return mix(c, grass_petal_heart * 2.0, smoothstep(0.62, 0.85, tuft.a) * open);
}

void fragment() {
	vec2 p = world_pos.xz;
	vec2 dx = dFdx(p);
	vec2 dy = dFdy(p);
	vec4 paint = texture(picture, UV) * colour;
	int what = has_kinds ? int(textureLod(kinds, UV, 0.0).r * 255.0 / KIND_STEP + 0.5) : kind;
	vec3 c = paint.rgb;
	float rough = 0.95;
	if (what >= KIND_PAVERS && what <= KIND_GRAVEL) {
		vec4 t;
		if (what == KIND_PAVERS) {
			// Herringbone, turned 45 degrees to the street.
			const mat2 TURN = mat2(vec2(0.70710678, 0.70710678), vec2(-0.70710678, 0.70710678));
			t = paving_at(TURN * p, vec2(0.21 * PAVING_HERRING_IN), PAVING_HERRINGBONE, TURN * dx, TURN * dy);
		} else if (what == KIND_WALK) {
			t = paving_at(p.yx, vec2(0.42, 0.21) * PAVING_BRICKS_IN, PAVING_BRICKS, dx.yx, dy.yx);
		} else if (what == KIND_STONE) {
			t = paving_at(p, vec2(PAVING_STONE_TILE), PAVING_STONE, dx, dy);
			// Paint and kerbs are smooth: only a breath of the stone under them.
			t.r = mix(0.5, t.r, 0.3);
		} else if (what == KIND_BOARDS) {
			t = paving_at(p.yx, vec2(0.24 * PAVING_BOARDS_IN), PAVING_BOARDS, dx.yx, dy.yx);
		} else {
			t = paving_at(p, vec2(PAVING_GRAVEL_TILE), PAVING_GRAVEL, dx, dy);
		}
		if (what == KIND_GRAVEL) {
			t.r = mix(0.5, t.r, 0.75);
			c = paving_colour(t, p, c * 1.08, mix(c, vec3(dot(c, vec3(0.34))), 0.4) * 1.12, c * 0.98);
		} else {
			c = mix(c, vec3(dot(c, vec3(0.3, 0.5, 0.2))), 0.12);
			c = paving_colour(t, p, c * 0.98, c * vec3(1.26, 1.2, 1.14), c * 0.74);
		}
		rough = 0.88;
	} else if (what == KIND_EARTH) {
		c = earth_colour(textureGrad(earth_paint, p / EARTH_TILE, dx / EARTH_TILE, dy / EARTH_TILE), c * 0.86, c * 1.18, mix(c, vec3(0.6), 0.4) * 1.1, 0.8);
	}
	// Where earth, gravel or meadow thins out, the blades stand over it. Only there and in the meadow is the grass read.
	float thin = what >= KIND_GRAVEL ? 4.0 * paint.a * (1.0 - paint.a) : 0.0;
	float blade = 0.5;
	if (what == KIND_GRASS || thin > 0.01) {
		vec3 grass = mark_grass(p, dx, dy, blade);
		if (what == KIND_GRASS) {
			c *= grass;
		}
	}
	ALPHA = clamp(paint.a - (blade - 0.5) * 1.1 * thin, 0.0, 1.0);
	// The puddles of the ground round it run on over it.
	float pool = 0.0;
	float shine = 0.0;
	vec2 rings = vec2(0.0);
	if (weather_now.x + weather_now.z > 0.0) {
		float paved = what >= KIND_PAVERS && what <= KIND_GRAVEL ? 1.0 : 0.0;
		c = weather_on(c, p, paved, mix(blade, 0.7, paved), 1.0, pool, shine);
		rings = weather_rings(p, max(length(dx), length(dy)), TIME);
	}
	ALBEDO = c * town_cloud_shade(p, TIME);
	ROUGHNESS = rough;
	SPECULAR = 0.2 * (1.0 - max(pool, shine));
	if (pool + shine > 0.0) {
		vec4 sky = weather_mirror(p, (INV_VIEW_MATRIX * vec4(VIEW, 0.0)).xyz, rings, pool, shine);
		ALBEDO = water_under(ALBEDO, sky.a);
		EMISSION = LOOK_OUT(sky.rgb);
	}
}
