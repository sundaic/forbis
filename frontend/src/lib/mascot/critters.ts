/** The small life of the market: cats, birds, clouds, lanterns, a food cart, and star confetti. */
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { ball, bake, box, GOLD, INK, part, rod, star, toon, WOOD } from './kit.js';

export function cat(coat: number) {
	const root = new THREE.Group();
	part(root, ball(0.22), coat, [0, 0.2, -0.05], { scale: [0.95, 0.9, 1.25] });
	const head = new THREE.Group();
	head.position.set(0, 0.45, 0.17);
	part(head, ball(0.19), coat, [0, 0, 0], { scale: [1.1, 0.95, 0.95] });
	for (const side of [-1, 1]) {
		part(head, new THREE.ConeGeometry(0.07, 0.14, 8), coat, [side * 0.12, 0.17, 0]);
		part(head, ball(0.03), INK, [side * 0.075, 0.02, 0.175], { line: false });
		part(head, ball(0.035), 0xfdfaf0, [side * 0.035, -0.06, 0.17], { line: false });
	}
	part(head, ball(0.022), 0xf4a08f, [0, -0.035, 0.195], { line: false });
	bake(head);
	for (const [x, z] of [
		[-0.11, 0.14],
		[0.11, 0.14],
		[-0.11, -0.2],
		[0.11, -0.2]
	] as const) {
		part(root, ball(0.065), 0xfdfaf0, [x, 0.05, z]);
	}
	bake(root);
	const tail = new THREE.Group();
	tail.position.set(0, 0.26, -0.3);
	part(tail, new THREE.CapsuleGeometry(0.045, 0.3, 4, 10), coat, [0, 0.17, -0.06]).rotation.x =
		-0.35;
	root.add(head, tail);
	const update = (time: number) => {
		tail.rotation.z = Math.sin(time * 2.6) * 0.5;
		head.rotation.z = Math.sin(time * 0.8) * 0.14;
	};
	return { root, update };
}

export function bird(color: number) {
	const root = new THREE.Group();
	part(root, ball(0.11), color, [0, 0, 0], { scale: [1, 0.8, 1.4] });
	part(root, ball(0.075), color, [0, 0.06, 0.15]);
	part(root, new THREE.ConeGeometry(0.03, 0.09, 8), 0xf2b632, [0, 0.05, 0.24]).rotation.x =
		Math.PI / 2;
	bake(root);
	const wings = [-1, 1].map((side) => {
		const wing = new THREE.Group();
		part(wing, ball(0.13), color, [side * 0.13, 0, 0], { scale: [1, 0.16, 0.6] });
		root.add(wing);
		return wing;
	});
	const update = (time: number) => {
		const flap = Math.sin(time * 11) * 0.65;
		wings[0].rotation.z = -flap;
		wings[1].rotation.z = flap;
	};
	return { root, update };
}

export function cloud() {
	const root = new THREE.Group();
	for (const [x, y, radius] of [
		[0, 0, 0.34],
		[0.36, -0.06, 0.26],
		[-0.34, -0.08, 0.24],
		[0.12, 0.16, 0.24]
	] as const) {
		part(root, ball(radius), 0xffffff, [x, y, 0], { line: false, scale: [1, 0.75, 0.6] });
	}
	bake(root);
	return root;
}

export function lantern(color: number) {
	const root = new THREE.Group();
	part(root, rod(0.012, 0.3), INK, [0, -0.15, 0], { line: false });
	part(root, rod(0.09, 0.05), 0xf2b632, [0, -0.32, 0]);
	part(root, ball(0.16), color, [0, -0.48, 0], { scale: [1, 1.15, 1] });
	part(root, rod(0.09, 0.05), 0xf2b632, [0, -0.65, 0]);
	part(root, star(0.07, 0.03), 0xf2b632, [0, -0.76, 0]);
	bake(root);
	return root;
}

export function cart() {
	const root = new THREE.Group();
	part(root, box(1.05, 0.5, 0.55), 0x2f8f6b, [0, 0.52, 0]);
	part(root, box(1.15, 0.07, 0.65, 0.02), 0xfdf3d8, [0, 0.8, 0]);
	for (const x of [-0.45, 0.45]) part(root, rod(0.028, 0.6), 0xa9714a, [x, 1.1, 0]);
	part(root, box(1.25, 0.1, 0.7), 0xf2b632, [0, 1.44, 0]);
	for (let i = 0; i < 3; i++) {
		part(root, ball(0.12), 0xfdfaf0, [-0.3 + i * 0.3, 0.93, 0], { scale: [1, 0.8, 1] });
	}
	part(root, star(0.11, 0.04), 0xf2b632, [0, 0.52, 0.3], { line: false });
	bake(root);
	const wheels = [-0.34, 0.34].map((x) => {
		const wheel = new THREE.Group();
		wheel.position.set(x, 0.22, 0.31);
		part(wheel, new THREE.TorusGeometry(0.19, 0.04, 8, 24), INK, [0, 0, 0], { line: false });
		for (const turn of [0, Math.PI / 2]) {
			part(wheel, rod(0.016, 0.36), 0xf2b632, [0, 0, 0], { line: false }).rotation.z = turn;
		}
		bake(wheel);
		root.add(wheel);
		return wheel;
	});
	const roll = (angle: number) => {
		for (const wheel of wheels) wheel.rotation.z = angle;
	};
	return { root, roll };
}

/** Gold stars thrown from a point; hidden until `burst` is called. */
export function confetti() {
	const root = new THREE.Group();
	const geometry = star(0.09, 0.03);
	const pieces = Array.from({ length: 18 }, (_, i) => {
		const piece = new THREE.Mesh(geometry, toon(i % 3 ? 0xf2b632 : 0xfdf3d8));
		root.add(piece);
		return piece;
	});
	root.visible = false;
	let started = -1;
	let now = 0;
	return {
		root,
		burst(position: THREE.Vector3) {
			root.position.copy(position);
			root.visible = true;
			started = now;
		},
		update(time: number) {
			now = time;
			const age = time - started;
			root.visible &&= age < 1.1;
			if (!root.visible) return;
			pieces.forEach((piece, i) => {
				const angle = (i / pieces.length) * Math.PI * 2;
				const reach = age * (1 + (i % 4) * 0.25);
				piece.position.set(
					Math.cos(angle) * reach,
					age * (2.2 + (i % 3) * 0.5) - age * age * 2.6,
					Math.sin(angle) * reach * 0.6
				);
				piece.rotation.set(age * 5 + i, age * 4, i);
				piece.scale.setScalar(1.1 - age * 0.7);
			});
		}
	};
}

/** A pedal rickshaw: the hood in front, the rider behind. Faces +x. */
export function becak() {
	const root = new THREE.Group();
	part(root, box(0.62, 0.34, 0.62), 0x3d7fb8, [0.28, 0.46, 0]);
	part(root, box(0.16, 0.6, 0.62), 0x3d7fb8, [-0.02, 0.8, 0]);
	part(root, box(0.62, 0.08, 0.7), GOLD, [0.14, 1.42, 0]);
	for (const z of [-0.29, 0.29]) part(root, rod(0.022, 0.55), WOOD, [-0.06, 1.14, z]);
	part(root, rod(0.028, 0.72), INK, [-0.42, 0.42, 0]).rotation.z = Math.PI / 2;
	part(root, box(0.22, 0.07, 0.16), INK, [-0.72, 0.68, 0]);
	part(root, rod(0.025, 0.3), INK, [-0.72, 0.52, 0]);
	part(root, star(0.1, 0.03), GOLD, [0.28, 0.48, 0.33], { line: false });
	bake(root);
	const wheels = [
		[0.34, 0.36],
		[0.34, -0.36],
		[-0.82, 0]
	].map(([x, z]) => {
		const wheel = new THREE.Group();
		wheel.position.set(x, 0.24, z);
		part(wheel, new THREE.TorusGeometry(0.2, 0.035, 6, 20), INK, [0, 0, 0], { line: false });
		for (const turn of [0, Math.PI / 2]) {
			part(wheel, rod(0.014, 0.38), GOLD, [0, 0, 0], { line: false }).rotation.z = turn;
		}
		bake(wheel);
		root.add(wheel);
		return wheel;
	});
	const roll = (angle: number) => {
		for (const wheel of wheels) wheel.rotation.z = angle;
	};
	return { root, roll };
}

/** A circle with a second circle, set aside and up, bitten out of it. */
function crescent() {
	const tilt = 0.44;
	const shape = new THREE.Shape();
	shape.absarc(0, 0, 0.36, tilt + 1.037, tilt - 1.037 + Math.PI * 2, false);
	shape.absarc(0.17, 0.08, 0.31, tilt + Math.PI + 1.555, tilt + Math.PI - 1.555, true);
	return new THREE.ShapeGeometry(shape, 24);
}

/** The sun by day, a crescent and stars by night. */
export function sky(night: boolean) {
	const root = new THREE.Group();
	const light = new THREE.MeshBasicMaterial({ color: night ? 0xfff3c4 : 0xffd45e });
	part(root, night ? crescent() : new THREE.CircleGeometry(0.36, 28), light, [0, 0, 0], {
		line: false
	});
	if (night) {
		for (const [x, y] of [
			[-7.4, -0.2],
			[-6.1, 0.35],
			[-4.6, -0.3],
			[-2.9, 0.2],
			[-1.2, -0.1],
			[0.9, 0.3]
		]) {
			part(root, star(0.07, 0.01), light, [x, y, 0], { line: false });
		}
	} else {
		for (let i = 0; i < 8; i++) {
			const ray = part(root, box(0.07, 0.18, 0.02, 0.01), light, [0, 0, 0], { line: false });
			ray.position.set(Math.cos((i * Math.PI) / 4) * 0.55, Math.sin((i * Math.PI) / 4) * 0.55, 0);
			ray.rotation.z = (i * Math.PI) / 4 - Math.PI / 2;
		}
	}
	return root;
}

/** Butterflies by day, fireflies by night: one draw call for the whole swarm. */
export function flutter(night: boolean, count: number) {
	const geometry = night
		? new THREE.SphereGeometry(0.035, 8, 6)
		: mergeGeometries(
				[-1, 1].map((side) =>
					new THREE.CircleGeometry(0.09, 8).scale(1, 0.75, 1).translate(side * 0.08, 0, 0)
				)
			);
	const root = new THREE.InstancedMesh(
		geometry,
		new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }),
		count
	);
	const colors = night ? [0xfff3a0, 0xd9ff9a] : [0xf2a0b4, 0xf2b632, 0x8fd0f0];
	const color = new THREE.Color();
	for (let i = 0; i < count; i++) root.setColorAt(i, color.set(colors[i % colors.length]));
	// Instances roam: the bounds computed from the first frame would cull them wrongly.
	root.frustumCulled = false;
	const dummy = new THREE.Object3D();
	const update = (time: number) => {
		for (let i = 0; i < count; i++) {
			const t = time * (0.22 + (i % 3) * 0.05) + i * 2.4;
			dummy.position.set(
				Math.sin(t) * 4.4,
				1.55 + Math.sin(t * 2.7 + i) * 0.45 + (i % 2) * 0.5,
				Math.cos(t * 1.6 + i) * 1.6
			);
			if (night) dummy.scale.setScalar(0.6 + Math.abs(Math.sin(time * 2 + i * 1.7)) * 0.7);
			else dummy.scale.set(0.25 + Math.abs(Math.sin(time * 9 + i)) * 0.75, 1, 1);
			dummy.updateMatrix();
			root.setMatrixAt(i, dummy.matrix);
		}
		root.instanceMatrix.needsUpdate = true;
	};
	return { root, update };
}

/** Puffs rising from what is cooking. */
export function steam(sources: [x: number, y: number, z: number][]) {
	const each = 3;
	const root = new THREE.InstancedMesh(
		ball(0.09),
		new THREE.MeshBasicMaterial({
			color: 0xffffff,
			transparent: true,
			opacity: 0.6,
			depthWrite: false
		}),
		sources.length * each
	);
	root.frustumCulled = false;
	const dummy = new THREE.Object3D();
	const update = (time: number) => {
		sources.forEach(([x, y, z], s) => {
			for (let i = 0; i < each; i++) {
				const age = (time * 0.45 + i / each + s * 0.2) % 1;
				dummy.position.set(x + Math.sin(age * 6 + i) * 0.08, y + age * 0.7, z + 0.1);
				dummy.scale.setScalar(Math.sin(age * Math.PI) * (0.5 + age));
				dummy.updateMatrix();
				root.setMatrixAt(s * each + i, dummy.matrix);
			}
		});
		root.instanceMatrix.needsUpdate = true;
	};
	return { root, update };
}

/** Soft halos around the lamps after dark. */
export function glow(places: THREE.Vector3[]) {
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = 64;
	const context = canvas.getContext('2d')!;
	const fade = context.createRadialGradient(32, 32, 0, 32, 32, 32);
	fade.addColorStop(0, 'rgba(255, 214, 110, 0.7)');
	fade.addColorStop(1, 'rgba(255, 214, 110, 0)');
	context.fillStyle = fade;
	context.fillRect(0, 0, 64, 64);
	// The lantern body hangs a little below its cord.
	const points = places.map((place) => new THREE.Vector3(place.x, place.y - 0.29, place.z + 0.15));
	return new THREE.Points(
		new THREE.BufferGeometry().setFromPoints(points),
		new THREE.PointsMaterial({
			map: new THREE.CanvasTexture(canvas),
			size: 1.1,
			transparent: true,
			depthWrite: false,
			blending: THREE.AdditiveBlending
		})
	);
}
