/** A single character facing the viewer: used live in pages and for the still pictures. */
import * as THREE from 'three';
import { animate, type Action } from './animate.js';
import { character, type Who } from './characters.js';
import { lights, type Scene } from './stage.js';

export function portrait(who: Who, action: Action): Scene {
	const scene = new THREE.Scene();
	lights(scene);
	const figure = character(who);
	figure.root.position.y = -1.16;
	figure.root.rotation.y = action === 'walk' ? 0.7 : -0.12;
	scene.add(figure.root);

	const shadow = new THREE.Mesh(
		new THREE.CircleGeometry(0.62, 40),
		new THREE.MeshBasicMaterial({ color: 0x1c2420, transparent: true, opacity: 0.14 })
	);
	shadow.rotation.x = -Math.PI / 2;
	shadow.position.y = -1.16;
	scene.add(shadow);

	const camera = new THREE.PerspectiveCamera(28, 1, 0.1, 30);
	camera.position.set(0, 0.55, 6.2);
	camera.lookAt(0, 0.06, 0);
	return { scene, camera, update: (time) => animate(figure, action, time) };
}
