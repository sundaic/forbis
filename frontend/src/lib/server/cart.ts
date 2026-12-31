import { dev } from '$app/env';
import type { Cookies } from '@sveltejs/kit';

export interface CartLine {
	slug: string;
	qty: number;
}

export const CART_COOKIE = 'forbis_cart';
export const MAX_LINES = 20;
export const MAX_QTY = 99;

const options = { path: '/', httpOnly: true, sameSite: 'lax', secure: !dev } as const;

function isLine(value: unknown): value is CartLine {
	const line = value as CartLine | null;
	return (
		typeof line?.slug === 'string' &&
		/^[a-z0-9-]{1,150}$/.test(line.slug) &&
		Number.isInteger(line.qty) &&
		line.qty >= 1 &&
		line.qty <= MAX_QTY
	);
}

/** The cookie is visitor-controlled: anything unexpected is dropped, never trusted. */
export function readCart(cookies: Pick<Cookies, 'get'>): CartLine[] {
	try {
		const parsed: unknown = JSON.parse(cookies.get(CART_COOKIE) ?? '[]');
		return Array.isArray(parsed) ? parsed.filter(isLine).slice(0, MAX_LINES) : [];
	} catch {
		return [];
	}
}

export function writeCart(cookies: Pick<Cookies, 'set'>, lines: CartLine[]): void {
	cookies.set(CART_COOKIE, JSON.stringify(lines.slice(0, MAX_LINES)), {
		...options,
		maxAge: 60 * 60 * 24 * 30
	});
}

/** Adds to an existing line or starts one; returns false when the cart is full. */
export function addToCart(cookies: Pick<Cookies, 'get' | 'set'>, slug: string, qty = 1): boolean {
	const lines = readCart(cookies);
	const current = lines.find((line) => line.slug === slug);
	if (!current && lines.length >= MAX_LINES) return false;
	const next = { slug, qty: Math.min(MAX_QTY, Math.max(1, (current?.qty ?? 0) + qty)) };
	writeCart(
		cookies,
		current ? lines.map((line) => (line.slug === slug ? next : line)) : [...lines, next]
	);
	return true;
}
