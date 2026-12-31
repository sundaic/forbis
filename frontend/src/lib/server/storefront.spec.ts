import { describe, expect, it } from 'vitest';
import { catalogFilters, catalogHref, parseMarkdown, scriptJson } from './storefront.js';

describe('storefront helpers', () => {
	it('drops filter values the API would reject', () => {
		const filters = catalogFilters(
			new URLSearchParams('q=+kopi+&kind=x&min_price=-1&max_price=5000&category=A<b&sort=terbaru')
		);

		expect(filters).toEqual({ q: 'kopi', max_price: 5000 });
		expect(catalogHref(filters)).toBe('/katalog?q=kopi&max_price=5000');
	});

	it('cannot be broken out of a script element', () => {
		const json = scriptJson({ name: '</script><script>alert(1)</script>' });

		expect(json).not.toContain('<');
		expect((JSON.parse(json) as { name: string }).name).toBe('</script><script>alert(1)</script>');
	});

	it('reads headings, lists and tables from a legal document', () => {
		const blocks = parseMarkdown(
			'# T\n\n## 1. A\n1. satu\n2. dua\n\n| a | b |\n|---|---|\n| 1 | 2 |'
		);

		expect(blocks).toEqual([
			{ type: 'heading', level: 2, text: '1. A' },
			{ type: 'list', ordered: true, items: ['satu', 'dua'] },
			{ type: 'table', head: ['a', 'b'], rows: [['1', '2']] }
		]);
	});
});
