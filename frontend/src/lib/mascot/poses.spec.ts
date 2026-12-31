import { readdirSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { Action } from './animate.js';
import { OUTFITS } from './outfits.js';
import { poses } from './poses.js';

// A Record so that the type check fails here when an action is added or removed.
const ACTIONS: Record<Action, true> = {
	idle: true,
	wave: true,
	walk: true,
	cheer: true,
	think: true,
	carry: true,
	point: true,
	clap: true,
	dance: true,
	look: true,
	work: true,
	read: true
};

const stills = readdirSync(new URL('../../../static/mascot', import.meta.url));

describe('poses', () => {
	it('has exactly one still picture for every pose', () => {
		expect(stills.toSorted()).toEqual(poses.map((pose) => `${pose.name}.webp`).toSorted());
	});

	// MascotStage rebuilds the character and movement by splitting the name.
	it.each(poses)('$name names a known character and action', ({ name, who, action }) => {
		expect(name).toBe(`${who}-${action}`);
		expect(Object.keys(OUTFITS)).toContain(who);
		expect(Object.keys(ACTIONS)).toContain(action);
	});
});
