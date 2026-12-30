// Normal mapping without stored tangents, so any mesh or world-space UV works.
vec3 bump(vec3 n, vec3 v, vec2 uv, vec3 m, float k) {
	vec3 p1 = dFdx(v), p2 = dFdy(v); vec2 u1 = dFdx(uv), u2 = dFdy(uv);
	vec3 a = cross(p2, n), b = cross(n, p1); vec3 t = a * u1.x + b * u2.x, s = a * u1.y + b * u2.y;
	float q = inversesqrt(max(max(dot(t, t), dot(s, s)), 1e-12)); m = m * 2.0 - 1.0; m.xy *= k; m.y = -m.y;
	return normalize(t * q * m.x + s * q * m.y + n * max(m.z, .1));
}
