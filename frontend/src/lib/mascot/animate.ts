/** How the cast moves. Targets come from `time` alone; `ease` blends towards them for live scenes. */
import type { Character } from './characters.js';

export type Action =
	| 'idle'
	| 'wave'
	| 'walk'
	| 'cheer'
	| 'think'
	| 'carry'
	| 'point'
	| 'clap'
	| 'dance'
	| 'look'
	| 'work'
	| 'read';

const DELIGHTED: Action[] = ['cheer', 'clap', 'dance'];
const TALKING: Action[] = ['wave', 'point', ...DELIGHTED];

/**
 * Poses `who` for `action` at `time` seconds. With `ease` 1 (the default) the pose is exact, so the
 * same call gives the same still picture; below 1 the joints glide from where they were.
 */
export function animate(who: Character, action: Action, time: number, ease = 1) {
	const {
		body,
		head,
		arms: [left, right],
		legs
	} = who;
	const joints = [body, head, left, right, legs[0], legs[1]];
	const before = ease < 1 ? joints.map((joint) => joint.rotation.clone()) : [];
	const height = body.position.y;

	const breathe = Math.sin(time * 2.2);
	body.position.y = breathe * 0.012;
	body.rotation.set(0, 0, 0);
	head.rotation.set(0, Math.sin(time * 0.7) * 0.18, Math.sin(time * 0.9) * 0.05);
	left.rotation.set(0, 0, -0.28 - breathe * 0.03);
	right.rotation.set(0, 0, 0.28 + breathe * 0.03);
	for (const leg of legs) leg.rotation.set(0, 0, 0);

	switch (action) {
		case 'wave':
			right.rotation.set(-0.35, 0, 2.05 + Math.sin(time * 9) * 0.3);
			head.rotation.z = 0.1;
			break;
		case 'walk': {
			const step = Math.sin(time * 6.5);
			legs[0].rotation.x = step * 0.55;
			legs[1].rotation.x = -step * 0.55;
			left.rotation.x = -step * 0.6;
			right.rotation.x = step * 0.6;
			body.position.y = Math.abs(Math.cos(time * 6.5)) * 0.06;
			body.rotation.z = step * 0.03;
			head.rotation.y = 0;
			break;
		}
		case 'cheer': {
			const hop = Math.abs(Math.sin(time * 4.2));
			body.position.y = hop * 0.16;
			for (const leg of legs) leg.rotation.x = -hop * 0.15;
			left.rotation.set(-0.3, 0, -2.05 - hop * 0.25);
			right.rotation.set(-0.3, 0, 2.05 + hop * 0.25);
			head.rotation.x = -0.14;
			break;
		}
		case 'clap': {
			const meet = Math.abs(Math.sin(time * 7));
			left.rotation.set(-1.35, 0, 0.1 + meet * 0.45);
			right.rotation.set(-1.35, 0, -0.1 - meet * 0.45);
			head.rotation.z = Math.sin(time * 3.5) * 0.1;
			break;
		}
		case 'dance': {
			const sway = Math.sin(time * 4);
			body.position.y = Math.abs(sway) * 0.08;
			body.rotation.set(0, sway * 0.25, sway * 0.12);
			left.rotation.set(0, 0, -1.3 - sway * 0.6);
			right.rotation.set(0, 0, 1.3 - sway * 0.6);
			head.rotation.z = -sway * 0.14;
			break;
		}
		case 'look': {
			const turn = Math.sin(time * 1.6);
			head.rotation.set(-0.08, turn * 0.75, 0);
			body.rotation.y = turn * 0.18;
			break;
		}
		case 'work':
			right.rotation.set(-1.05 + Math.sin(time * 6) * 0.22, 0, 0.1 + Math.cos(time * 6) * 0.22);
			left.rotation.set(-0.75, 0, 0.05);
			head.rotation.set(0.22, Math.sin(time * 1.3) * 0.1, 0);
			break;
		case 'read':
			left.rotation.set(-1.2, 0, 0.3);
			right.rotation.set(-1.15, 0, -0.3);
			head.rotation.set(0.28, Math.sin(time * 1.1) * 0.12, 0);
			break;
		case 'think':
			right.rotation.set(-2.15, 0, -0.42);
			head.rotation.set(0.06, 0.12, 0.2 + Math.sin(time * 1.2) * 0.05);
			break;
		case 'carry':
			left.rotation.set(-1.15, 0, 0.14);
			right.rotation.set(-1.15, 0, -0.14);
			break;
		case 'point':
			right.rotation.set(-0.35, 0, 1.6 + Math.sin(time * 3) * 0.06);
			head.rotation.y = 0.3;
			break;
	}
	if (who.parcel) {
		if (action === 'walk') {
			left.rotation.set(-1.15, 0, 0.14);
			right.rotation.set(-1.15, 0, -0.14);
		}
		who.parcel.visible = action === 'carry' || action === 'walk';
	}
	if (who.balloons) who.balloons.rotation.z = Math.sin(time * 1.3) * 0.07;

	before.forEach((from, i) => {
		const to = joints[i].rotation;
		to.set(
			from.x + (to.x - from.x) * ease,
			from.y + (to.y - from.y) * ease,
			from.z + (to.z - from.z) * ease
		);
	});
	if (ease < 1) body.position.y = height + (body.position.y - height) * ease;

	// Faces: blink now and then, smile with the eyes when delighted, open the mouth to talk.
	const delighted = DELIGHTED.includes(action);
	const talking = TALKING.includes(action);
	who.eyes.visible = !delighted;
	who.happyEyes.visible = delighted;
	who.eyes.scale.y = (time + 1) % 3.6 < 0.12 ? 0.12 : 1;
	who.grin.visible = talking;
	who.smile.visible = !talking;
}
