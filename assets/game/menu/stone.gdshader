shader_type spatial;
// Weathered stone on the menu's pictures: a badge that is not won yet (MenuIcon.carve). One warm light from the
// upper left, warm grey with dark and pale grains, small dents and worn spots, darker where it is cut deep;
// nothing shines. tone: the rim and the emblem are paler than the field behind them, so the badge is read by its
// shape.
render_mode unshaded, shadows_disabled;

#include "res://assets/titans/look/look_space.gdshaderinc"

uniform vec4 tone : source_color = vec4(0.80, 0.78, 0.74, 1.0);
// How far a badge's front goes (metres in its own file): the bottom of its cuts, and its raised parts.
uniform vec2 cuts = vec2(0.0034, 0.0064);

varying vec3 spot;
varying vec3 own;
varying float raised;

float hash(vec3 p) {
	p = fract(p * 0.3183 + 0.1) * 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	vec4 low = vec4(hash(i), hash(i + vec3(1.0, 0.0, 0.0)), hash(i + vec3(0.0, 1.0, 0.0)), hash(i + vec3(1.0, 1.0, 0.0)));
	vec4 high = vec4(hash(i + vec3(0.0, 0.0, 1.0)), hash(i + vec3(1.0, 0.0, 1.0)), hash(i + vec3(0.0, 1.0, 1.0)), hash(i + vec3(1.0)));
	vec4 mid = mix(low, high, f.z);
	return mix(mix(mid.x, mid.y, f.x), mix(mid.z, mid.w, f.x), f.y);
}

// How high the worn face stands: soft waves, and small dents knocked out of it.
float worn(vec3 p) {
	return noise(p * 11.0) * 0.9 - 0.55 * smoothstep(0.60, 0.78, noise(p * 27.0 + 5.0)) + 0.20 * noise(p * 60.0);
}

void vertex() {
	spot = VERTEX * length(MODEL_MATRIX[0].xyz);
	own = NORMAL;
	raised = smoothstep(cuts.x, cuts.y, VERTEX.z);
}

void fragment() {
	const float e = 0.006;
	float here = worn(spot);
	vec3 slope = vec3(worn(spot + vec3(e, 0.0, 0.0)), worn(spot + vec3(0.0, e, 0.0)), worn(spot + vec3(0.0, 0.0, e))) - here;
	vec3 n = normalize(normalize(own) - slope * 1.5);
	n = normalize((MODEL_MATRIX * vec4(n, 0.0)).xyz);
	float sun = clamp(dot(n, normalize(vec3(-0.55, 0.62, 0.56))), 0.0, 1.0);
	float sky = clamp(n.y * 0.5 + 0.5, 0.0, 1.0);
	vec3 c = LOOK_IN(tone.rgb) * (vec3(0.23, 0.25, 0.33) + vec3(0.17, 0.19, 0.23) * sky + vec3(0.89, 0.80, 0.64) * sun);
	c *= mix(0.60, 1.0, raised);
	// Grains: dark and pale ones, and broad stains.
	float grain = noise(spot * 105.0);
	c *= 1.0 - 0.17 * smoothstep(0.66, 0.80, grain);
	c += LOOK_IN(tone.rgb) * 0.16 * smoothstep(0.68, 0.82, noise(spot * 120.0 + 31.0));
	c *= mix(vec3(0.90, 0.92, 0.90), vec3(1.05, 1.03, 1.0), smoothstep(0.30, 0.70, noise(spot * 5.0 + 9.0)));
	// The dents hold a little shade.
	c *= 1.0 - 0.16 * smoothstep(0.60, 0.78, noise(spot * 27.0 + 5.0));
	ALBEDO = LOOK_OUT(c);
}
