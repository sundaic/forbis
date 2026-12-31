/**
 * The Forbis cast, built from primitives: no model files to download. Every character shares one
 * body with pivots at the joints, so one `animate` function moves all of them.
 */
import * as THREE from 'three';
import {
	ball,
	bake,
	box,
	capsule,
	GOLD,
	GREEN,
	INK,
	part,
	ramp,
	rod,
	SKIN,
	star,
	turned,
	WHITE,
	WOOD
} from './kit.js';
import { OUTFITS, type Outfit, type Who } from './outfits.js';

export type { Outfit, Who };

export type Character = {
	root: THREE.Group;
	body: THREE.Group;
	head: THREE.Group;
	/** Open eyes blink; `happyEyes` replace them when delighted. */
	eyes: THREE.Group;
	happyEyes: THREE.Group;
	smile: THREE.Group;
	grin: THREE.Group;
	arms: [left: THREE.Group, right: THREE.Group];
	legs: [left: THREE.Group, right: THREE.Group];
	parcel?: THREE.Object3D;
	balloons?: THREE.Group;
};

/** Sarong check, painted once. */
function plaid(base: string, stripe: string) {
	const canvas = document.createElement('canvas');
	canvas.width = canvas.height = 128;
	const context = canvas.getContext('2d')!;
	context.fillStyle = base;
	context.fillRect(0, 0, 128, 128);
	context.fillStyle = stripe;
	context.globalAlpha = 0.55;
	for (const at of [8, 72]) {
		context.fillRect(at, 0, 20, 128);
		context.fillRect(0, at, 128, 20);
	}
	context.globalAlpha = 1;
	context.fillStyle = '#f2b632';
	context.fillRect(44, 0, 3, 128);
	context.fillRect(0, 44, 128, 3);
	const texture = new THREE.CanvasTexture(canvas);
	texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
	texture.repeat.set(5, 1.5);
	texture.colorSpace = THREE.SRGBColorSpace;
	return new THREE.MeshToonMaterial({ map: texture, gradientMap: ramp });
}

const arc = (radius: number, tube: number, sweep: number) =>
	new THREE.TorusGeometry(radius, tube, 5, 14, sweep);

function face(head: THREE.Group, outfit: Outfit) {
	// Both eyes share one pivot at eye height, so a blink is a single squash.
	const eyes = new THREE.Group();
	const happyEyes = new THREE.Group();
	for (const group of [eyes, happyEyes]) group.position.set(0, 0.02, 0.505);
	for (const side of [-1, 1]) {
		part(eyes, ball(0.068), INK, [side * 0.18, 0, 0], { line: false, scale: [0.85, 1.15, 0.5] });
		part(eyes, ball(0.022), 0xffffff, [side * 0.18 + 0.02, 0.03, 0.038], { line: false });
		part(happyEyes, arc(0.068, 0.02, Math.PI), INK, [side * 0.18, -0.02, 0.02], { line: false });

		part(head, ball(0.075), 0xf4a08f, [side * 0.31, -0.13, 0.44], {
			line: false,
			scale: [1, 0.62, 0.35]
		});
		const brow = part(head, capsule(0.018, 0.09), INK, [side * 0.18, 0.17, 0.515], {
			line: false
		});
		brow.rotation.z = Math.PI / 2 - side * 0.12;
		if (outfit.glasses) {
			part(head, new THREE.TorusGeometry(0.112, 0.009, 5, 22), INK, [side * 0.18, 0.02, 0.575], {
				line: false
			});
		}
	}

	const smile = new THREE.Group();
	const curve = part(smile, arc(0.11, 0.02, Math.PI * 0.8), INK, [0, -0.1, 0.53], { line: false });
	curve.rotation.z = Math.PI * 1.1;
	// Open mouth with a tongue.
	const grin = new THREE.Group();
	const mouth = part(
		grin,
		new THREE.CircleGeometry(0.105, 16, Math.PI, Math.PI),
		INK,
		[0, -0.12, 0.55],
		{
			line: false
		}
	);
	mouth.rotation.x = -0.12;
	part(grin, ball(0.05), 0xf06a6a, [0, -0.2, 0.545], { line: false, scale: [1, 0.55, 0.25] });

	part(head, ball(0.045), 0xeeb48d, [0, -0.06, 0.55], { line: false });
	if (outfit.beard) {
		part(head, ball(0.25), 0xd9d6cc, [0, -0.36, 0.3], { scale: [1, 0.75, 0.75] });
	}
	if (outfit.beard || outfit.moustache) {
		for (const side of [-1, 1]) {
			part(head, capsule(0.032, 0.08), outfit.beard ? 0xd9d6cc : INK, [side * 0.07, -0.1, 0.55], {
				line: false
			}).rotation.z = Math.PI / 2 + side * 0.35;
		}
	}
	for (const group of [eyes, happyEyes, smile, grin]) {
		bake(group);
		head.add(group);
	}
	return { eyes, happyEyes, smile, grin };
}

function headwear(head: THREE.Group, outfit: Outfit) {
	const color = outfit.coverColor;
	if (outfit.cover === 'hijab') {
		// A second sphere set back from the head: the face shows through where the head pokes out.
		part(head, ball(0.63), color, [0, 0.01, -0.12]);
		part(head, new THREE.TorusGeometry(0.44, 0.032, 6, 28), color, [0, 0.01, 0.335], {
			line: false
		});
		const pin = part(head, star(0.09, 0.02), color === GOLD ? GREEN : GOLD, [0.29, 0.37, 0.4], {
			line: false
		});
		pin.lookAt(0.9, 1.15, 1.4);
		return;
	}
	for (const side of [-1, 1]) part(head, ball(0.1), SKIN, [side * 0.53, -0.02, 0]);
	part(head, ball(0.56), outfit.beard ? 0xcfccc2 : INK, [0, 0.07, -0.06], {
		line: false,
		scale: [1.02, 0.98, 0.98]
	});
	const dome = (radius: number, depth: number) =>
		new THREE.SphereGeometry(radius, 20, 10, 0, Math.PI * 2, 0, Math.PI * depth);
	switch (outfit.cover) {
		case 'helmet':
			part(head, dome(0.62, 0.46), color, [0, 0.06, -0.02]);
			part(head, box(0.72, 0.07, 0.24, 0.03), color, [0, 0.2, 0.56]).rotation.x = 0.12;
			part(head, star(0.1), GOLD, [0, 0.46, 0.45]).rotation.x = -0.68;
			return;
		case 'cap':
			part(head, dome(0.58, 0.4), color, [0, 0.09, -0.04]);
			part(head, box(0.5, 0.06, 0.36, 0.025), color, [0, 0.33, 0.55]).rotation.x = 0.16;
			return;
		case 'chef':
			part(head, rod(0.36, 0.26), color, [0, 0.56, -0.05]);
			for (const [x, z] of [
				[-0.24, 0],
				[0, 0.1],
				[0.24, 0],
				[0, -0.2]
			] as const) {
				part(head, ball(0.25), color, [x, 0.8, z - 0.05]);
			}
			part(head, star(0.08, 0.02), 0xd8574a, [0, 0.57, 0.32], { line: false });
			return;
		case 'caping':
			part(head, new THREE.ConeGeometry(0.86, 0.46, 20), color, [0, 0.55, -0.02]);
			part(head, new THREE.TorusGeometry(0.55, 0.02, 5, 28), WOOD, [0, 0.5, -0.02], {
				line: false
			}).rotation.x = Math.PI / 2;
			return;
		default:
			part(
				head,
				turned([
					[0.47, 0],
					[0.47, 0.22],
					[0.42, 0.33],
					[0.26, 0.38],
					[0, 0.39]
				]),
				color,
				[0, 0.33, -0.04]
			);
			part(head, star(0.09), GOLD, [0, 0.47, 0.44]);
	}
}

/** A soft limb hanging from its joint, with a hand or a shoe at the end. */
function limb(color: number, length: number, radius: number, end: number, shoe: boolean) {
	const joint = new THREE.Group();
	part(joint, capsule(radius, length), color, [0, -length / 2, 0]);
	if (shoe) {
		part(joint, ball(radius * 1.5), end, [0, -length - radius * 0.6, 0.07], {
			scale: [1, 0.62, 1.5]
		});
	} else {
		part(joint, ball(radius * 1.12), end, [0, -length - radius * 0.7, 0]);
	}
	return joint;
}

/** Things in the hands move with the arm that holds them. */
function prop(holds: Outfit['holds'], [left, right]: Character['arms']) {
	switch (holds) {
		case 'book':
			part(left, box(0.3, 0.38, 0.08, 0.02), 0xd8574a, [0.02, -0.52, 0.14]);
			part(left, star(0.07, 0.02), GOLD, [0.02, -0.52, 0.19], { line: false });
			break;
		case 'laptop':
			part(left, box(0.44, 0.3, 0.05, 0.015), 0xb8c2cc, [0.04, -0.5, 0.16]);
			part(left, star(0.06, 0.02), GREEN, [0.04, -0.5, 0.2], { line: false });
			break;
		case 'basket':
			part(
				left,
				turned(
					[
						[0, 0],
						[0.13, 0],
						[0.19, 0.22],
						[0, 0.22]
					],
					14
				),
				0xc99a63,
				[0, -0.84, 0.04]
			);
			part(left, new THREE.TorusGeometry(0.15, 0.022, 5, 16, Math.PI), WOOD, [0, -0.62, 0.04]);
			part(left, ball(0.075), 0x6aa84f, [-0.06, -0.62, 0.04]);
			part(left, ball(0.075), 0xd8574a, [0.07, -0.61, 0.04]);
			break;
		case 'spoon':
			part(right, rod(0.022, 0.4), WOOD, [0, -0.62, 0.14]).rotation.x = 0.9;
			part(right, ball(0.07), WOOD, [0, -0.74, 0.3], { scale: [1, 0.5, 1] });
			break;
		case 'stick':
			part(left, rod(0.028, 0.66), WOOD, [-0.04, -0.72, 0.12]);
			break;
	}
}

/** `wear` recolours or changes an outfit, so one builder makes a whole crowd. */
export function character(who: Who, wear?: Partial<Outfit>): Character {
	const outfit: Outfit = { ...OUTFITS[who], ...wear };
	const root = new THREE.Group();
	const body = new THREE.Group();
	root.add(body);

	const long = outfit.legs === 'gamis';
	part(
		body,
		turned(
			long
				? [
						[0, 0.1],
						[0.55, 0.13],
						[0.47, 0.55],
						[0.38, 1.0],
						[0.22, 1.22],
						[0, 1.24]
					]
				: [
						[0, 0.6],
						[0.42, 0.62],
						[0.4, 0.95],
						[0.3, 1.18],
						[0, 1.24]
					]
		),
		outfit.top
	);
	if (outfit.legs === 'sarong') {
		part(
			body,
			turned([
				[0, 0.2],
				[0.36, 0.22],
				[0.425, 0.66],
				[0.43, 0.72],
				[0, 0.72]
			]),
			plaid(...outfit.sarong!)
		);
	}
	for (let i = 0; i < 3; i++) {
		const depth = long ? 0.375 + i * 0.022 : 0.368 + i * 0.012;
		part(body, ball(0.028), GOLD, [0, 1.02 - i * 0.12, depth], { line: false });
	}
	if (outfit.apron !== undefined) {
		const apron = part(body, box(0.5, 0.52, 0.05, 0.025), outfit.apron, [0, 0.55, 0.46]);
		apron.rotation.x = -0.14;
		part(apron, star(0.08), outfit.apron === WHITE ? GREEN : GOLD, [0, 0.05, 0.05], {
			line: false
		});
	}
	if (outfit.cover === 'hijab') {
		part(
			body,
			turned([
				[0.56, 0.86],
				[0.5, 1.05],
				[0.33, 1.3],
				[0.2, 1.42]
			]),
			outfit.coverColor
		);
	}
	if (outfit.wears === 'tape') {
		for (const side of [-1, 1]) {
			part(body, box(0.07, 0.56, 0.03, 0.01), GOLD, [side * 0.17, 0.9, 0.5]).rotation.set(
				-0.16,
				0,
				side * 0.1
			);
		}
	} else if (outfit.wears === 'backpack') {
		part(body, box(0.56, 0.6, 0.32, 0.12), GREEN, [0, 0.9, -0.44]);
		part(body, star(0.11), GOLD, [0, 0.94, -0.62], { line: false });
	}

	const head = new THREE.Group();
	head.position.set(0, 1.68, 0);
	part(head, ball(0.55), SKIN);
	const features = face(head, outfit);
	headwear(head, outfit);
	if (outfit.wears === 'headset') {
		part(head, new THREE.TorusGeometry(0.6, 0.04, 5, 24, Math.PI), INK, [0, 0.02, 0]);
		for (const side of [-1, 1])
			part(head, ball(0.15), GOLD, [side * 0.6, 0, 0], { scale: [0.6, 1, 1] });
	}
	body.add(head);

	const arms = [-1, 1].map((side) => {
		const arm = limb(outfit.top, 0.38, 0.11, SKIN, false);
		arm.position.set(side * (long ? 0.4 : 0.38), outfit.cover === 'hijab' ? 0.95 : 1.06, 0);
		arm.rotation.z = side * 0.28;
		body.add(arm);
		return arm;
	}) as Character['arms'];
	prop(outfit.holds, arms);

	const trousers = outfit.legs === 'trousers';
	const legs = [-1, 1].map((side) => {
		const leg = limb(trousers ? outfit.bottom : SKIN, trousers ? 0.46 : 0.12, 0.12, 0x4a372b, true);
		leg.position.set(side * 0.18, trousers ? 0.66 : 0.3, 0);
		root.add(leg);
		return leg;
	}) as Character['legs'];

	let parcel: THREE.Object3D | undefined;
	if (outfit.parcel) {
		parcel = new THREE.Group();
		parcel.position.set(0, 0.82, 0.56);
		body.add(parcel);
		part(parcel, box(0.56, 0.4, 0.4), 0xc99a63);
		part(parcel, box(0.12, 0.405, 0.405, 0.02), GREEN, [0, 0, 0], { line: false });
		part(parcel, star(0.09), GOLD, [0.17, 0.02, 0.23], { line: false });
	}

	let balloons: THREE.Group | undefined;
	if (outfit.holds === 'balloons') {
		balloons = new THREE.Group();
		balloons.position.set(0.55, 0.75, 0);
		[
			[0xd8574a, 0.08, 1.45],
			[GOLD, 0.42, 1.7],
			[0x3d7fb8, 0.55, 1.28]
		].forEach(([colour, x, y]) => {
			part(balloons!, ball(0.24), colour, [x, y, 0], { scale: [1, 1.18, 1] });
			const string = part(balloons!, rod(0.008, Math.hypot(x, y)), INK, [x / 2, y / 2, 0], {
				line: false
			});
			string.rotation.z = -Math.atan2(x, y);
		});
		bake(balloons);
		body.add(balloons);
	}

	for (const group of [body, head, ...arms, ...legs]) bake(group);
	body.scale.set(outfit.build?.[0] ?? 1, outfit.build?.[1] ?? 1, outfit.build?.[0] ?? 1);
	features.happyEyes.visible = false;
	features.grin.visible = false;

	return { root, body, head, ...features, arms, legs, parcel, balloons };
}
