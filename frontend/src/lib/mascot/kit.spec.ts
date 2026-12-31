import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { ball, bake, box, GOLD, GREEN, part } from './kit.js';

function meshes(group: THREE.Object3D) {
	const found: THREE.Mesh[] = [];
	group.traverse((object) => {
		if (object instanceof THREE.Mesh) found.push(object as THREE.Mesh);
	});
	return found;
}

function triangles(group: THREE.Object3D) {
	return meshes(group).reduce(
		(sum, { geometry }) =>
			sum + (geometry.index?.count ?? geometry.getAttribute('position').count) / 3,
		0
	);
}

describe('bake', () => {
	it('merges parts and their ink lines into one mesh without losing triangles', () => {
		const group = new THREE.Group();
		part(group, ball(0.5), GREEN);
		part(group, box(1, 1, 1), GOLD, [2, 0, 0]);
		part(group, ball(0.1), GOLD, [0, 1, 0], { line: false });
		const before = triangles(group);

		bake(group);

		expect(group.children).toHaveLength(1);
		expect(triangles(group)).toBe(before);
	});

	it('keeps textured materials apart and leaves joints to move on their own', () => {
		const group = new THREE.Group();
		const joint = new THREE.Group();
		part(joint, ball(0.2), GREEN);
		group.add(joint);
		part(group, ball(0.5), GREEN, [0, 0, 0], { line: false });
		const textured = new THREE.MeshToonMaterial({ map: new THREE.Texture() });
		part(group, box(1, 1, 1), textured, [0, 0, 0], { line: false });

		bake(group);

		expect(meshes(group).length - meshes(joint).length).toBe(2);
		expect(joint.parent).toBe(group);
		expect(joint.children).toHaveLength(1);
	});
});
