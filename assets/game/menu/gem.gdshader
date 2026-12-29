shader_type spatial;
// Crystal, enamel, juice and berry skin on the menu's pictures: a deep core, light gathering on the side away
// from the sun as it does inside a stone, a bright rim, and small sharp glints that jump from facet to facet.
// level: the liquid in a potion (MenuBottle) is drawn up to this height (metres in its own picture) with a flat
// top, so a bottle can be poured out.
render_mode unshaded, shadows_disabled, cull_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform sampler2D paint : source_color, filter_linear_mipmap;
uniform float level = 100.0;
// A cut crystal: every facet is flat and sharp, whatever the model's own shading.
uniform bool cut = false;

varying float height;
// Where it is on the front of a badge (metres from its middle), and how much it faces the front.
varying vec2 plate;
varying float front;

void vertex() {
	height = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
	plate = vec2(VERTEX.x * length(MODEL_MATRIX[0].xyz), height - 0.5);
	front = NORMAL.z;
}

void fragment() {
	if (height > level) {
		discard;
	}
	vec3 base = LOOK_IN(texture(paint, UV).rgb);
	float pale = smoothstep(0.50, 0.75, min(base.r, min(base.g, base.b)));
	base = mix(base, base * vec3(0.74, 0.87, 1.0), pale);
	vec3 n = NORMAL;
	if (cut) {
		vec3 face = normalize(cross(dFdx(VERTEX), dFdy(VERTEX)));
		face *= sign(dot(face, VIEW));
		n = normalize(mix(NORMAL, face, 0.94));
	}
	vec3 rich = pow(base, vec3(1.22)) * 1.12;
	if (!FRONT_FACING) {
		// Seen from above through the cut: the liquid's flat top.
		ALBEDO = LOOK_OUT(mix(base, vec3(1.0), 0.28));
	} else {
		vec3 sun = normalize(vec3(-0.5, 0.62, 0.62));
		float lit = clamp(dot(n, sun) * 0.5 + 0.5, 0.0, 1.0);
		vec3 c = rich * mix(mix(0.31, 0.27, pale), 1.22, lit * lit * 0.55 + lit * 0.45);
		if (cut) {
			// Each facet sends back its own bit of the light inside.
			vec3 deep = refract(-VIEW, n, 0.62);
			float fire = 0.5 + 0.5 * sin(dot(deep, vec3(9.0, 13.0, 5.0)) + height * 5.0);
			c *= 0.70 + 0.72 * fire * fire;
			c += base * vec3(0.55, 0.75, 1.0) * 0.45 * smoothstep(0.78, 1.0, fire);
		}
		// Enamel is poured glass: light in its middle, deep towards the gold.
		float flat_face = smoothstep(0.965, 0.995, front) * (1.0 - pale);
		c *= mix(1.0, mix(1.37, 0.46, smoothstep(0.02, 0.36, length(plate - vec2(-0.05, 0.06)))), flat_face);
		// Light that went through comes out low on the right.
		float through = clamp(dot(NORMAL, normalize(vec3(0.55, -0.62, 0.55))), 0.0, 1.0);
		c += base * vec3(1.05, 1.0, 1.12) * pow(through, 2.6) * 0.62;
		float edge = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 2.6);
		c += mix(base, vec3(0.82, 0.92, 1.0), 0.35) * edge * 0.30;
		vec3 r = reflect(-VIEW, n);
		// A gloss that sweeps over flat enamel as it turns.
		float sweep = r.x * 0.75 + r.y * 0.55 + (height - 0.5) * 0.55;
		c += mix(base, vec3(1.0), 0.5) * 0.20 * smoothstep(0.24, 0.0, abs(sweep - 0.12));
		// The window it stands by, mirrored in the enamel: two soft panes that slide as it turns.
		float pane = plate.x * 0.86 - plate.y * 0.50 + 0.25 + r.x * 0.45;
		float panes = smoothstep(0.050, 0.042, abs(pane)) + 0.7 * smoothstep(0.014, 0.008, abs(pane - 0.080));
		c = mix(c, mix(base, vec3(1.0), 0.70), flat_face * 0.50 * clamp(panes, 0.0, 1.0) * smoothstep(-0.22, 0.10, plate.y));
		// Small lights: never a flat white patch, some of the stone's own colour stays.
		float glint = smoothstep(mix(0.955, 0.86, pale), mix(0.995, 0.90, pale), dot(r, normalize(vec3(-0.40, 0.60, 0.69))));
		glint += 0.45 * smoothstep(0.975, 0.995, dot(r, normalize(vec3(0.62, 0.30, 0.72))));
		c = mix(c, mix(base, vec3(1.0), 0.82), clamp(glint, 0.0, 1.0) * 0.8 * (1.0 - pale));
		if (pale > 0.5) {
			// A small clear stone: some facets are deep, some are bright, and one or two flash as it turns.
			float fire = 0.5 + 0.5 * sin(dot(n, vec3(9.0, 13.0, 4.0)) + dot(r, vec3(3.0, 5.0, 2.0)) + 1.0);
			c = mix(vec3(0.16, 0.30, 0.62), vec3(0.74, 0.88, 1.0), smoothstep(0.05, 0.75, fire));
			c = mix(c, vec3(1.0), smoothstep(0.80, 0.95, fire));
		}
		ALBEDO = LOOK_OUT(c);
	}
}
