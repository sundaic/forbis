import { describe, expect, it } from 'vitest';
import { animate, type Action } from './animate.js';
import { character, type Character } from './characters.js';

// The kurir and annisa wear no sarong, the only part that needs a DOM canvas to paint.
function stance(who: Character) {
	const joints = [who.body, who.head, ...who.arms, ...who.legs];
	return [who.body.position.y, ...joints.flatMap((joint) => joint.rotation.toArray().slice(0, 3))];
}

describe('animate', () => {
	it('gives the same still picture whatever came before, at ease 1', () => {
		const fresh = character('kurir');
		const used = character('kurir');
		animate(used, 'cheer', 7.3);

		animate(fresh, 'think', 0.4);
		animate(used, 'think', 0.4);

		expect(stance(used)).toEqual(stance(fresh));
	});

	it('glides only part of the way below ease 1', () => {
		const who = character('kurir');
		animate(who, 'idle', 0);
		const from = who.arms[1].rotation.z;
		const target = character('kurir');
		animate(target, 'wave', 0);

		animate(who, 'wave', 0, 0.5);

		expect(who.arms[1].rotation.z).toBeCloseTo((from + target.arms[1].rotation.z) / 2);
	});

	it.each<[Action, boolean, boolean]>([
		['idle', false, false],
		['wave', false, true],
		['point', false, true],
		['cheer', true, true],
		['clap', true, true],
		['dance', true, true],
		['read', false, false]
	])('face for %s: delighted eyes %s, open mouth %s', (action, delighted, talking) => {
		const who = character('kurir');

		animate(who, action, 1);

		expect([who.happyEyes.visible, who.eyes.visible]).toEqual([delighted, !delighted]);
		expect([who.grin.visible, who.smile.visible]).toEqual([talking, !talking]);
	});

	it('shows the parcel only while carrying or walking', () => {
		const who = character('kurir');
		const seen = (['carry', 'walk', 'wave'] as const).map((action) => {
			animate(who, action, 1);
			return who.parcel!.visible;
		});

		expect(seen).toEqual([true, true, false]);
	});
});
