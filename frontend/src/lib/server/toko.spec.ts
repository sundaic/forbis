import { expect, test } from 'vitest';
import { int, moved } from './toko.js';

test('int reads rupiah with thousand separators and rejects anything else', () => {
	const form = new FormData();
	form.set('price', '15.000');
	form.set('bad', '-5');

	expect(int(form, 'price')).toBe(15000);
	expect(int(form, 'bad')).toBeNaN();
	expect(int(form, 'missing')).toBeNaN();
});

test('moved swaps a neighbour and ignores moves past the ends', () => {
	expect(moved([1, 2, 3], 2, -1)).toEqual([2, 1, 3]);
	expect(moved([1, 2, 3], 2, 1)).toEqual([1, 3, 2]);
	expect(moved([1, 2, 3], 1, -1)).toEqual([1, 2, 3]);
	expect(moved([1, 2, 3], 9, 1)).toEqual([1, 2, 3]);
});
