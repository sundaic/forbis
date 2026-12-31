/** Camera framing: the whole market stays inside the canvas at any width and fills it. */
import * as THREE from 'three';

/** The outermost things of the market: platform rim, palms, posts, gate, sky. */
const EDGES: THREE.Vector3[] = [
	...Array.from({ length: 24 }, (_, i) => {
		const angle = (i / 24) * Math.PI * 2;
		return new THREE.Vector3(Math.cos(angle) * 5.55, -0.44, Math.sin(angle) * 3.77);
	}),
	...(
		[
			[5.65, 2.1, -0.8],
			[4.25, 2.7, -1.6],
			[5.0, 3.9, -3.6],
			[4.6, 4.0, -3.8],
			[1.25, 3.8, -2.4]
		] as const
	).flatMap(([x, y, z]) => [new THREE.Vector3(x, y, z), new THREE.Vector3(-x, y, z)])
];

/** Share of the half canvas the market may use; the rest absorbs the pointer lean. */
const FILL = 0.96;

/** Where the camera stands and looks for a canvas of this `aspect`. */
export function fit(camera: THREE.PerspectiveCamera, aspect: number) {
	// Narrow canvases look down more, so the depth of the market fills their height.
	const rise = THREE.MathUtils.clamp(0.34 + (1.75 - aspect) * 0.4, 0.3, 0.6);
	const direction = new THREE.Vector3(0, rise, 1).normalize();
	const half = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
	const look = new THREE.Vector3(0, 1, 0);
	const home = new THREE.Vector3();
	const seen = new THREE.Vector3();
	const probe = camera.clone();
	probe.aspect = aspect;
	probe.updateProjectionMatrix();
	let distance = 16;
	for (let pass = 0; pass < 8; pass++) {
		probe.position.copy(home.copy(direction).multiplyScalar(distance).add(look));
		probe.lookAt(look);
		probe.updateMatrixWorld();
		let wide = 0;
		let low = Infinity;
		let high = -Infinity;
		for (const edge of EDGES) {
			seen.copy(edge).project(probe);
			wide = Math.max(wide, Math.abs(seen.x));
			low = Math.min(low, seen.y);
			high = Math.max(high, seen.y);
		}
		look.y += ((high + low) / 2) * distance * half;
		distance *= Math.max(wide, (high - low) / 2) / FILL;
	}
	return { home, look };
}
