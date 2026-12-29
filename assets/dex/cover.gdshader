shader_type canvas_item;
// The Titan-dex's cover, lying open under its pages: bookbinder's linen, a gold line round it, gold corners, sun from the
// upper left and the shade of leaves moving over it. DexLook.wear() keeps `size` (pixels) true.

uniform sampler2D cloth : filter_linear_mipmap, repeat_enable;
uniform sampler2D leaves : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(1366.0, 1024.0);
uniform vec4 dye : source_color = vec4(0.118, 0.470, 0.478, 1.0);
uniform vec4 gold : source_color = vec4(0.93, 0.70, 0.29, 1.0);

float box(vec2 p, float inset, float r) {
	vec2 q = abs(p - size * 0.5) - size * 0.5 + inset + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void fragment() {
	vec2 p = UV * size;
	float thread = texture(cloth, p / 400.0).r;
	float worn = texture(cloth, p.yx / 2300.0 + 0.3).r;
	vec3 c = dye.rgb * (0.70 + 0.44 * thread) * (0.90 + 0.22 * worn);
	// Rubbed paler along its edge.
	float in_from_edge = -box(p, 0.0, 18.0);
	c = mix(c, c * 1.35 + 0.03, 0.45 * (1.0 - smoothstep(0.0, 9.0, in_from_edge)));
	// Pressed gold: a line, a hair line, and a corner plate with a small round boss.
	float line = 1.0 - smoothstep(1.1, 2.2, abs(box(p, 13.0, 16.0)));
	line = max(line, 0.7 * (1.0 - smoothstep(0.4, 1.3, abs(box(p, 20.0, 12.0)))));
	vec2 q = min(p, size - p);
	float cut = q.x + q.y - 74.0 + 13.0 * (1.0 - smoothstep(0.0, 20.0, abs(q.x - q.y) * 0.7));
	float plate = 1.0 - smoothstep(-0.7, 0.7, cut);
	float metal = max(line, plate);
	float shine = 0.74 + 0.30 * sin((p.x + p.y) * 0.012 + 0.7) + 0.16 * (thread - 0.5) * (1.0 - plate);
	vec3 g = gold.rgb * shine;
	g = mix(g, vec3(1.0, 0.94, 0.68), 0.64 * smoothstep(0.89, 1.04, shine));
	g = mix(g, vec3(1.0, 0.94, 0.70), 0.55 * plate * (1.0 - smoothstep(0.5, 3.5, abs(cut + 4.0))));
	float boss = length(q - vec2(21.0));
	g = mix(g, gold.rgb * (0.62 + 0.55 * (1.0 - smoothstep(-5.0, 7.0, (p.x + p.y) - (size.x * step(size.x * 0.5, p.x) + size.y * step(size.y * 0.5, p.y)) - (p.x > size.x * 0.5 ? -21.0 : 21.0) - (p.y > size.y * 0.5 ? -21.0 : 21.0)))), 1.0 - smoothstep(6.0, 7.2, boss));
	c *= 1.0 - 0.42 * (1.0 - metal) * (1.0 - smoothstep(0.0, 7.0, cut));
	c = mix(c, g, metal);
	// Sun, then the leaves' shade over all of it. (Gold keeps its light in the far corners.)
	c *= mix(1.20, 0.74 + 0.20 * metal, smoothstep(0.0, 1.25, length((UV - vec2(0.20, 0.0)) * vec2(1.0, 0.85))));
	vec2 way = vec2(sin(TIME * 0.50), cos(TIME * 0.37)) * 0.010;
	float open_sky = texture(leaves, p / 900.0 + way + vec2(0.05, 0.12)).r * 0.6 + 0.4 * texture(leaves, p.yx / 1300.0 - way * 1.4).r;
	c = mix(c * vec3(0.45, 0.57, 0.74), c * vec3(1.15, 1.09, 0.96), open_sky);
	COLOR = vec4(c, COLOR.a);
}
