import { MAX_QTY } from './cart.js';

export const SORTS = [
	{ value: 'terbaru', label: 'Terbaru' },
	{ value: 'termurah', label: 'Termurah' },
	{ value: 'termahal', label: 'Termahal' }
] as const;

export const KINDS = [
	{ value: 'produk', label: 'Barang' },
	{ value: 'jasa', label: 'Jasa' }
] as const;

export type CatalogFilters = {
	q?: string;
	category?: string;
	city?: string;
	kind?: 'produk' | 'jasa';
	min_price?: number;
	max_price?: number;
	sort?: 'termurah' | 'termahal';
};

const MAX_PRICE = 1_000_000_000;

/** A hand-edited URL must not turn into an error page: anything invalid is ignored. */
export function catalogFilters(params: URLSearchParams): CatalogFilters {
	const value = (name: string) => params.get(name)?.trim() || undefined;
	const price = (name: string) => {
		const raw = value(name);
		return raw && /^\d+$/.test(raw) && Number(raw) <= MAX_PRICE ? Number(raw) : undefined;
	};
	const category = value('category');
	const kind = value('kind');
	const sort = value('sort');
	const filters: CatalogFilters = {
		q: value('q')?.slice(0, 100),
		category: category && /^[a-z0-9-]{1,150}$/.test(category) ? category : undefined,
		city: value('city')?.slice(0, 100),
		kind: kind === 'produk' || kind === 'jasa' ? kind : undefined,
		min_price: price('min_price'),
		max_price: price('max_price'),
		sort: sort === 'termurah' || sort === 'termahal' ? sort : undefined
	};
	return Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== undefined));
}

export function catalogHref(filters: CatalogFilters): string {
	const query = new URLSearchParams(
		Object.entries(filters)
			.filter(([, v]) => v !== undefined)
			.map(([name, v]): [string, string] => [name, String(v)])
	).toString();
	return query ? `/katalog?${query}` : '/katalog';
}

export function clampQty(value: unknown): number {
	const qty = Math.trunc(Number(value));
	return Number.isFinite(qty) ? Math.min(MAX_QTY, Math.max(1, qty)) : 1;
}

/** JSON for a <script> block: no character in the data can close the element. */
export function scriptJson(value: unknown): string {
	return JSON.stringify(value).replace(
		/[<>&\u2028\u2029]/g,
		(char) => `\\u${char.charCodeAt(0).toString(16).padStart(4, '0')}`
	);
}

export const whatsappUrl = (phone: string, message: string): string =>
	`https://wa.me/${phone.replace(/\D/g, '')}?text=${encodeURIComponent(message)}`;

export type Block =
	| { type: 'heading'; level: 2 | 3; text: string }
	| { type: 'paragraph'; text: string }
	| { type: 'list'; ordered: boolean; items: string[] }
	| { type: 'table'; head: string[]; rows: string[][] };

const cells = (line: string) =>
	line
		.replace(/^\||\|$/g, '')
		.split('|')
		.map((cell) => cell.trim());

/** Only the markdown our own legal documents use. The `# title` is left to the page header. */
export function parseMarkdown(source: string): Block[] {
	const blocks: Block[] = [];
	for (const chunk of source.replace(/\r/g, '').split(/\n{2,}|\n(?=#)|(?<=^#.*)\n/m)) {
		const lines = chunk.split('\n').filter((line) => line.trim());
		let text: string[] = [];
		const flush = () => {
			if (text.length) blocks.push({ type: 'paragraph', text: text.join('\n') });
			text = [];
		};
		for (const line of lines) {
			const heading = /^(#{1,6})\s+(.*)/.exec(line);
			const item = /^(?:(\d+)\.|-)\s+(.*)/.exec(line);
			const last = blocks.at(-1);
			if (heading) {
				flush();
				if (heading[1].length > 1) {
					const level = heading[1].length === 2 ? 2 : 3;
					blocks.push({ type: 'heading', level, text: heading[2] });
				}
			} else if (item) {
				flush();
				const ordered = item[1] !== undefined;
				if (last?.type === 'list' && last.ordered === ordered) last.items.push(item[2]);
				else blocks.push({ type: 'list', ordered, items: [item[2]] });
			} else if (line.startsWith('|')) {
				flush();
				if (/^[|\s:-]+$/.test(line)) continue;
				if (last?.type === 'table') last.rows.push(cells(line));
				else blocks.push({ type: 'table', head: cells(line), rows: [] });
			} else text.push(line);
		}
		flush();
	}
	return blocks;
}
