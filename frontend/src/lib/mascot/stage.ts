/** One WebGL stage for every scene: sizing, pausing off screen, and freeing the GPU on leave. */
import * as THREE from 'three';

export type Scene = {
	scene: THREE.Scene;
	camera: THREE.PerspectiveCamera;
	/** Moves everything to where it is at `time` seconds. */
	update: (time: number) => void;
	/** Called after a resize, to keep the whole scene in frame. */
	frame?: (aspect: number) => void;
};

export function createRenderer(canvas: HTMLCanvasElement) {
	const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
	// Phones have dense screens and small GPUs: a lower ceiling keeps motion smooth.
	const ceiling = window.innerWidth < 640 ? 1.5 : 2;
	renderer.setPixelRatio(Math.min(window.devicePixelRatio, ceiling));
	return renderer;
}

/** Sun from the front left, soft sky fill: enough for the toon tones. */
export function lights(scene: THREE.Scene) {
	const sun = new THREE.DirectionalLight(0xfff1d6, 2.1);
	sun.position.set(-3, 5, 6);
	scene.add(sun, new THREE.HemisphereLight(0xffffff, 0x9aa98f, 1.35));
}

export function mountStage(canvas: HTMLCanvasElement, { scene, camera, update, frame }: Scene) {
	const renderer = createRenderer(canvas);
	let paused = false;
	let onScreen = true;
	// Scene time only advances while animating, so resuming does not jump.
	let time = 0;
	let last = 0;

	const draw = (now: number) => {
		if (last) time += Math.min(now - last, 100) / 1000;
		last = now;
		update(time);
		renderer.render(scene, camera);
	};
	const run = () => {
		last = 0;
		renderer.setAnimationLoop(!paused && onScreen ? draw : null);
	};
	const redraw = () => {
		update(time);
		renderer.render(scene, camera);
	};

	const resize = () => {
		const { clientWidth: width, clientHeight: height } = canvas;
		if (!width || !height) return;
		renderer.setSize(width, height, false);
		camera.aspect = width / height;
		frame?.(camera.aspect);
		camera.updateProjectionMatrix();
		redraw();
	};
	const sizes = new ResizeObserver(resize);
	sizes.observe(canvas);
	resize();

	const visibility = new IntersectionObserver((entries) => {
		onScreen = entries.at(-1)!.isIntersecting;
		run();
	});
	visibility.observe(canvas);
	run();

	return {
		redraw,
		setPaused: (value: boolean) => {
			paused = value;
			run();
		},
		destroy() {
			renderer.setAnimationLoop(null);
			sizes.disconnect();
			visibility.disconnect();
			scene.traverse((object) => {
				if (!(object instanceof THREE.Mesh || object instanceof THREE.Points)) return;
				const mesh = object as THREE.Mesh<THREE.BufferGeometry, THREE.Material | THREE.Material[]>;
				// Disposed materials and textures upload again if another scene reuses them.
				mesh.geometry.dispose();
				for (const material of [mesh.material].flat()) {
					(material as THREE.MeshToonMaterial).map?.dispose();
					material.dispose();
				}
			});
			renderer.dispose();
			// Browsers allow only a few live contexts: hand this one back now, not at garbage collection.
			renderer.forceContextLoss();
		}
	};
}
