import { afterEach, describe, expect, it, vi } from 'vitest';
import { tiltCards } from './tilt.js';

/** A card with a given size at the page origin, recording the CSS variables set on it. */
function card(width: number, height: number) {
	const vars = new Map<string, string>();
	const element = {
		vars,
		style: {
			setProperty: (name: string, value: string) => vars.set(name, value),
			removeProperty: (name: string) => vars.delete(name)
		},
		getBoundingClientRect: () => ({ left: 0, top: 0, width, height }),
		closest: () => element
	};
	return element;
}

function start(reducedMotion = false) {
	let move: (event: object) => void = () => {};
	vi.stubGlobal('window', { matchMedia: () => ({ matches: reducedMotion }) });
	vi.stubGlobal('document', {
		addEventListener: (_: string, listener: typeof move) => (move = listener),
		documentElement: { addEventListener: () => {} }
	});
	tiltCards();
	return (target: object, x: number, y: number, pointerType = 'mouse') =>
		move({ target, clientX: x, clientY: y, pointerType });
}

describe('tiltCards', () => {
	afterEach(() => vi.unstubAllGlobals());

	it('leans towards the pointer and flattens the card it left', () => {
		const point = start();
		const first = card(100, 100);
		const second = card(100, 100);

		point(first, 100, 0);
		expect(first.vars.get('--tilt-x')).toBe('4.5deg');
		expect(first.vars.get('--tilt-y')).toBe('4.5deg');

		point(second, 50, 50);
		expect(first.vars.has('--tilt-x')).toBe(false);
	});

	it('leans a wide card less', () => {
		const point = start();
		const wide = card(1200, 100);

		point(wide, 1200, 50);

		expect(wide.vars.get('--tilt-y')).toBe('1deg');
	});

	it.each([
		['touch', false],
		['mouse', true]
	])('stays flat for %s with reduced motion %s', (pointerType, reducedMotion) => {
		const point = start(reducedMotion);
		const still = card(100, 100);

		point(still, 100, 0, pointerType);

		expect(still.vars.size).toBe(0);
	});
});
