import { describe, expect, it } from 'vitest';
import { formatRupiah, formatWib } from './format.js';

describe('format', () => {
	it('writes rupiah without decimals', () => {
		expect(formatRupiah(112_237)).toMatch(/^Rp\s112\.237$/);
	});

	it('writes times in WIB even when the date differs in UTC', () => {
		expect(formatWib('2026-12-31T18:30:00Z')).toMatch(/^1 Januari 2027.*01\.30 WIB$/);
	});
});
