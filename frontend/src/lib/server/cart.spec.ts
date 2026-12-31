import { describe, expect, it } from 'vitest';
import { addToCart, CART_COOKIE, MAX_LINES, MAX_QTY, readCart } from './cart.js';
import { safeNext } from './session.js';

function jar(initial?: string) {
	let value = initial;
	return {
		get: (name: string) => (name === CART_COOKIE ? value : undefined),
		set: (_: string, next: string) => void (value = next)
	};
}

describe('cart cookie', () => {
	it.each(['not json', '{}', '[null]', '[{"slug":"../x","qty":1}]', '[{"slug":"a","qty":-1}]'])(
		'ignores tampered content %s',
		(content) => {
			expect(readCart(jar(content))).toEqual([]);
		}
	);

	it('adds up quantities of the same product and caps them', () => {
		const cookies = jar();
		addToCart(cookies, 'kurma', 60);
		addToCart(cookies, 'kurma', 60);

		expect(readCart(cookies)).toEqual([{ slug: 'kurma', qty: MAX_QTY }]);
	});

	it('refuses a new line once full', () => {
		const cookies = jar();
		for (let i = 0; i < MAX_LINES; i++) addToCart(cookies, `p-${i}`);

		expect(addToCart(cookies, 'extra')).toBe(false);
		expect(readCart(cookies)).toHaveLength(MAX_LINES);
	});
});

describe('safeNext', () => {
	it.each(['//evil.example', '/\\evil.example', 'https://evil.example', '', null])(
		'rejects %s',
		(next) => {
			expect(safeNext(next)).toBe('/');
		}
	);

	it('keeps a local path', () => {
		expect(safeNext('/pesanan/7?x=1')).toBe('/pesanan/7?x=1');
	});
});
