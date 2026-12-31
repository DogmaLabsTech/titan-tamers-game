shader_type canvas_item;
// Who speaks, for the painted text box (TextFace). part 0: a round dab of paint with dry-brush rays, behind the box.
// part 1: their picture as a cut-out with a cream edge. Over the box's top edge it stands free; below, the box's slanted,
// round corner cuts it. The picture may be a strip of `cells` (a mouth shut and open, eyes shut): `cell` is the one shown.
uniform int part = 1;
uniform vec4 paint : source_color = vec4(0.2, 0.62, 0.24, 1.0);
uniform sampler2D brush : repeat_enable, filter_linear_mipmap;
uniform vec4 panel = vec4(0.0, 0.0, 100.0, 100.0); // the box in this picture's own px
uniform float lean = 0.2;
uniform float radius = 22.0;
uniform float free_over = 60.0; // above this height the picture stands free
uniform float soft = 1.0; // over so many px what stands free outside the box ends (a titan's wide wings)
uniform float words_from = 10000.0; // in the box, a wing that reaches the words fades out before them
uniform float cells = 1.0;
uniform float cell = 0.0;
uniform float edge = 9.0; // the cream edge (texels)

varying vec2 at;
varying vec4 tint; // not the fragment's own COLOR: that is multiplied by the whole strip

void vertex() {
	at = VERTEX;
	tint = COLOR;
}

vec4 dab(vec2 uv) {
	vec2 p = (uv - 0.5) * 2.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	// The strokes run round: the brush's noise pulled along the turn.
	float streak = texture(brush, vec2(a * 0.055, r * 0.40)).r * 0.75 + texture(brush, vec2(a * 0.17 + 0.3, r * 0.8)).r * 0.25;
	float reach = 0.80 + 0.055 * sin(a * 5.0 + 0.8) + 0.035 * sin(a * 9.0 + 2.0) + (streak - 0.5) * 0.34;
	vec3 c = paint.rgb * (1.22 - 0.4 * uv.y + (streak - 0.5) * 0.3);
	c = mix(c, vec3(1.0, 0.95, 0.8), 0.28 * smoothstep(0.55, 0.0, r));
	return vec4(c, paint.a * (1.0 - smoothstep(reach - 0.02, reach + 0.02, r)));
}

void fragment() {
	if (part == 0) {
		COLOR = dab(UV) * tint;
	} else {
		vec2 texel = TEXTURE_PIXEL_SIZE;
		vec2 low = vec2(cell / cells, 0.0) + texel * 0.5;
		vec2 high = vec2((cell + 1.0) / cells, 1.0) - texel * 0.5;
		vec2 uv = vec2((UV.x + cell) / cells, UV.y);
		vec4 c = texture(TEXTURE, clamp(uv, low, high));
		float round_it = 0.0;
		for (int i = 0; i < 12; i++) {
			float t = float(i) * 0.5236;
			round_it = max(round_it, texture(TEXTURE, clamp(uv + vec2(cos(t), sin(t)) * texel * edge, low, high)).a);
		}
		c = vec4(mix(vec3(1.0, 0.96, 0.86), c.rgb, c.a), max(round_it, c.a));
		vec2 p = at - panel.xy - panel.zw * 0.5;
		p.x += lean * p.y;
		vec2 q = abs(p) - vec2(panel.z - lean * panel.w, panel.w) * 0.5 + radius;
		float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
		c.a *= max(clamp(0.5 - d, 0.0, 1.0), clamp((free_over + soft - 1.0 - at.y) / soft, 0.0, 1.0));
		c.a *= 1.0 - smoothstep(words_from - 26.0, words_from, at.x) * step(free_over, at.y);
		COLOR = c * tint;
	}
}
