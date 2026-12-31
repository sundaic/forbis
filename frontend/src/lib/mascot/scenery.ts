/** The fixed things of the market: stalls with their goods, and the backdrop. */
import * as THREE from 'three';
import { ball, bake, box, GOLD, GREEN, part, rod, star, WOOD } from './kit.js';

export type Category = { slug: string; name: string };

const CREAM = 0xfdf3d8;
export const AWNINGS = [0xd8574a, 0x1f8a68, 0xf2b632, 0x3d7fb8, 0x8a5aa8];
/** Back row of three, two in front at the sides, so the walkway stays open. */
export const SPOTS: [x: number, z: number][] = [
	[-3.2, 0.5],
	[-2.2, -1.8],
	[0, -2.1],
	[2.2, -1.8],
	[3.2, 0.5]
];

/** The stall's name, painted on its board. */
function board(name: string) {
	const canvas = document.createElement('canvas');
	canvas.width = 512;
	canvas.height = 128;
	const context = canvas.getContext('2d')!;
	context.fillStyle = '#fdf3d8';
	context.strokeStyle = '#26221f';
	context.lineWidth = 10;
	context.beginPath();
	context.roundRect(5, 5, 502, 118, 40);
	context.fill();
	context.stroke();
	context.fillStyle = '#0f6b4f';
	context.textAlign = 'center';
	context.textBaseline = 'middle';
	context.font = '800 64px "Plus Jakarta Sans Variable", system-ui, sans-serif';
	context.fillText(name, 256, 68, 460);
	const texture = new THREE.CanvasTexture(canvas);
	texture.colorSpace = THREE.SRGBColorSpace;
	texture.anisotropy = 8;
	return new THREE.Mesh(
		new THREE.PlaneGeometry(1.3, 0.325),
		new THREE.MeshBasicMaterial({ map: texture, transparent: true })
	);
}

/** What lies on the table, by category. */
const GOODS: Record<string, (table: THREE.Group) => void> = {
	makanan: (table) => {
		[0xd8574a, 0xf2b632, 0x1f8a68].forEach((color, i) => {
			part(table, rod(0.13, 0.28), color, [-0.5 + i * 0.3, 0.14, 0]);
			part(table, rod(0.14, 0.05), CREAM, [-0.5 + i * 0.3, 0.3, 0]);
		});
		for (const x of [0.42, 0.6]) {
			part(table, ball(0.13), 0xc98a4b, [x, 0.07, x > 0.5 ? 0.08 : -0.06], { scale: [1, 0.6, 1] });
		}
	},
	fashion: (table) => {
		[0x3d7fb8, CREAM, 0xc8655a].forEach((color, i) => {
			part(table, box(0.42, 0.09, 0.36), color, [-0.38, 0.05 + i * 0.095, 0]);
		});
		[0x1f8a68, 0x8a5aa8].forEach((color, i) => {
			part(table, box(0.42, 0.09, 0.36), color, [0.25, 0.05 + i * 0.095, 0]);
		});
		part(table, ball(0.13), 0x23262d, [0.6, 0.08, 0.05], { scale: [1, 0.7, 1] });
	},
	jasa: (table) => {
		part(table, box(0.5, 0.04, 0.34, 0.015), 0x9aa4ad, [-0.3, 0.02, 0.02]);
		const screen = part(table, box(0.5, 0.34, 0.03, 0.012), 0x30424f, [-0.3, 0.19, -0.17]);
		screen.rotation.x = -0.18;
		part(table, box(0.46, 0.22, 0.26), 0xd8574a, [0.35, 0.11, 0]);
		part(table, new THREE.TorusGeometry(0.1, 0.025, 8, 20, Math.PI), 0x26221f, [0.35, 0.23, 0]);
	},
	pendidikan: (table) => {
		[0x1f8a68, 0xd8574a, 0xf2b632, 0x3d7fb8].forEach((color, i) => {
			part(table, box(0.44, 0.08, 0.32, 0.015), color, [-0.32, 0.04 + i * 0.083, 0]);
		});
		[0x8a5aa8, 0x3d7fb8, 0xd8574a].forEach((color, i) => {
			part(table, box(0.09, 0.34, 0.26, 0.015), color, [0.2 + i * 0.11, 0.17, 0]);
		});
	},
	lainnya: (table) => {
		for (const x of [-0.35, 0.35]) {
			part(table, new THREE.CylinderGeometry(0.24, 0.17, 0.2, 20), 0xc99a63, [x, 0.1, 0]);
			[0xd8574a, 0xf2b632, 0x6aa84f].forEach((color, i) => {
				part(table, ball(0.1), color, [x - 0.1 + i * 0.1, 0.23 + (i % 2) * 0.05, 0]);
			});
		}
	}
};

export function stall({ slug, name }: Category, color: number) {
	const group = new THREE.Group();
	part(group, box(1.6, 0.62, 0.7, 0.06), WOOD, [0, 0.31, 0]);
	part(group, box(1.72, 0.08, 0.82), CREAM, [0, 0.66, 0]);
	for (const x of [-0.74, 0.74]) part(group, rod(0.045, 1.75), WOOD, [x, 0.87, -0.3]);
	for (let i = 0; i < 6; i++) {
		const stripe = part(group, box(0.3, 0.08, 0.9, 0.035), i % 2 ? CREAM : color, [
			-0.75 + i * 0.3,
			1.76,
			-0.05
		]);
		stripe.rotation.x = 0.28;
		part(group, ball(0.15), i % 2 ? CREAM : color, [-0.75 + i * 0.3, 1.62, 0.38], {
			scale: [1, 0.8, 0.3]
		});
	}
	const goods = new THREE.Group();
	goods.position.y = 0.7;
	(GOODS[slug] ?? GOODS.lainnya)(goods);
	bake(goods);
	bake(group);
	const sign = board(name);
	sign.position.set(0, 0.36, 0.362);
	group.add(goods, sign);
	return group;
}

/** Ground, a small mosque, palms, and a string of lamps. Nothing here moves. */
export function scenery() {
	const still = new THREE.Group();
	part(still, new THREE.CylinderGeometry(5.6, 5.2, 0.42, 48), 0x8a6a48, [0, -0.23, 0], {
		scale: [1, 1, 0.68]
	});
	part(still, new THREE.CylinderGeometry(5.5, 5.5, 0.04, 48), 0xe8d3a6, [0, -0.015, 0], {
		scale: [1, 1, 0.68],
		line: false
	});
	// Mosque behind the back row.
	part(still, box(1.5, 0.9, 0.5), CREAM, [-1.1, 0.45, -3.0]);
	part(
		still,
		new THREE.SphereGeometry(0.55, 24, 16, 0, Math.PI * 2, 0, Math.PI / 2),
		0x1f8a68,
		[-1.1, 0.9, -3.0]
	);
	part(still, star(0.14, 0.05), 0xf2b632, [-1.1, 1.62, -3.0]);
	for (const x of [-2.1, -0.1]) {
		part(still, rod(0.11, 1.8), CREAM, [x, 0.9, -3.0]);
		part(still, new THREE.ConeGeometry(0.17, 0.34, 16), 0x1f8a68, [x, 1.96, -3.0]);
	}
	for (const [x, z, height] of [
		[-4.85, -0.9, 1.7],
		[4.85, -0.7, 1.9],
		[1.7, -2.9, 1.5]
	] as const) {
		part(still, rod(0.09, height), WOOD, [x, height / 2, z]);
		for (let i = 0; i < 6; i++) {
			const leaf = part(
				still,
				ball(0.34),
				0x3f9a5f,
				[x + Math.cos((i * Math.PI) / 3) * 0.34, height, z + Math.sin((i * Math.PI) / 3) * 0.34],
				{ scale: [1.35, 0.22, 0.5] }
			);
			leaf.rotation.set(0, (-i * Math.PI) / 3, -0.35);
		}
	}
	for (const x of [-4.6, -2.6, 4.9]) {
		part(still, ball(0.22), 0x4fa86a, [x, 0.12, 1.7], { scale: [1.2, 0.8, 1] });
	}
	const glow = new THREE.MeshBasicMaterial({ color: 0xffe08a });
	for (const x of [-4.2, 4.2]) part(still, rod(0.04, 2.6), WOOD, [x, 1.3, -1.6]);
	for (let i = 0; i <= 20; i++) {
		const along = i / 10 - 1;
		part(still, ball(0.055), glow, [along * 4.2, 2.1 + along * along * 0.5, -1.6], { line: false });
	}
	// Bedug: the mosque drum on its stand.
	for (const x of [1.0, 1.7]) part(still, box(0.08, 0.55, 0.3), WOOD, [x, 0.27, -2.95]);
	part(still, rod(0.3, 0.75), 0x8a5a36, [1.35, 0.78, -2.95]).rotation.z = Math.PI / 2;
	for (const x of [0.96, 1.74]) {
		part(still, rod(0.31, 0.05), 0xfdf3d8, [x, 0.78, -2.95]).rotation.z = Math.PI / 2;
	}
	// The gate with the market's name.
	for (const x of [-1.05, 1.05]) part(still, rod(0.07, 3.2), WOOD, [x, 1.6, -2.45]);
	part(still, box(2.5, 0.13, 0.36), GREEN, [0, 3.27, -2.42]);
	// Bunting swags from the gate to the lamp posts, clear of the name.
	const flags = [0xd8574a, GOLD, GREEN, 0x3d7fb8, 0x8a5aa8];
	for (const side of [-1, 1]) {
		for (let i = 1; i < 12; i++) {
			const along = i / 12;
			const flag = part(
				still,
				new THREE.ConeGeometry(0.11, 0.24, 3),
				flags[i % flags.length],
				[
					side * (1.05 + along * 3.15),
					2.72 - along * 0.2 - Math.sin(along * Math.PI) * 0.25,
					-2.45 + along * 0.85
				],
				{ line: false }
			);
			flag.rotation.x = Math.PI;
		}
	}
	bake(still);
	const sign = board('PASAR SANTRI');
	sign.position.set(0, 2.92, -2.34);
	sign.scale.setScalar(1.5);
	still.add(sign);
	return still;
}
